"""Decide which addresses stay in the app's window.

Everything but the daemon's own page opens in the system browser, because the window has no
address bar. Windows routes link clicks with `route`; the Linux and Mac window every navigation with
`in_window`."""

import re
import webbrowser
from collections.abc import Callable
from typing import Literal
from urllib.parse import unquote, urldefrag, urlsplit

from .webzoom import Key

ZOOM_KEYS: dict[str, Key] = {"in": "in", "out": "out", "normal": "normal"}

Route = Literal["window", "browser", "block"]
INSIDE = ("about:blank", "about:srcdoc")
EXTERNAL_SCHEMES = ("http", "https", "mailto")
DEFAULT_PORTS = {"http": 80, "https": 443}
# What the page downloads from its own address besides blob: (ui/src/lib/httpshelp.ts CERT_PATH)
PAGE_DOWNLOADS = ("/neoaprs-ca.crt",)
# Under the page's address: the one-time address the window is loaded through (neoaprs/web/access.py `Opener`),
# and where a page that is not let in goes to ask for another one (ui/src/lib/access.ts `askWindow`)
OPEN_ONCE = re.compile(r"open/[A-Za-z0-9_-]{16,64}")
ASK_AGAIN = "open"
# The fields of a mail link the mail program is given (RFC 6068); `attach` and the rest are dropped
MAILTO_FIELDS = ("subject", "body")
# Longer mail links are not opened: a common limit of URL handlers and of a command line's argument
MAILTO_MAX = 2000


# Address fragment telling the page (ui/src/lib/shell.ts) it runs inside the app,
# so it shows no Daemon mark.
APP_MARK = "app"


def window_url(page: str) -> str:
    """Return the page address with the app mark as a fragment (the daemon never sees it)."""
    return f"{urldefrag(page).url}#{APP_MARK}"


def _origin(url: str) -> tuple[str, str, int | None] | None:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in DEFAULT_PORTS or not parts.hostname:
        return None
    return parts.scheme, parts.hostname.lower(), port if port is not None else DEFAULT_PORTS[parts.scheme]


def same_host(url: str, page: str) -> bool:
    """Return whether `url` has the same scheme and host as `page`, whatever the port.

    A restarted daemon may change only its port."""
    here, there = _origin(page), _origin(url)
    return here is not None and there is not None and here[:2] == there[:2]


def route(url: str, page: str) -> Route:
    """Return where `url` opens: `window` (the page itself), `browser` (http, https, mailto) or `block`."""
    if url in INSIDE:
        return "window"
    if url.startswith("blob:"):  # a blob: address names the origin that made it
        return "window" if route(url[len("blob:") :], page) == "window" else "block"
    here, there = _origin(page), _origin(url)
    if here is not None and there == here:
        return "window"
    try:
        scheme = urlsplit(url).scheme.lower()
    except ValueError:
        return "block"
    return "browser" if scheme == "mailto" or (scheme in EXTERNAL_SCHEMES and there is not None) else "block"


def in_window(url: str, page: str) -> Route:
    """Return where a navigation of the Linux and Mac window goes: `window` only for the page itself
    (its path, with any query and fragment), the one-time address that opens it and its downloads; any other
    address of the daemon is `block`."""
    where = route(url, page)
    if where != "window" or url.startswith("blob:"):
        return where
    if url in INSIDE:
        return "block"
    parts = urlsplit(url)
    if parts.username is not None or parts.password is not None:
        return "block"
    path, base = parts.path or "/", urlsplit(page).path or "/"
    if path == base or path in PAGE_DOWNLOADS:
        return "window"
    return "window" if OPEN_ONCE.fullmatch(_under(path, base)) else "block"


def _under(path: str, base: str) -> str:
    """Return `path` as it stands under the page's path, "" when it is not under it."""
    base = base if base.endswith("/") else base + "/"
    return path[len(base) :] if path.startswith(base) else ""


def asks_again(url: str, page: str) -> bool:
    """Whether `url` is where the page goes when it is not let in: the window then loads it through a new address."""
    if route(url, page) != "window" or url.startswith("blob:") or url in INSIDE:
        return False
    return _under(urlsplit(url).path, urlsplit(page).path or "/") == ASK_AGAIN


def outward(url: str) -> str | None:
    """Return the address the browser or mail program is given: a mail link with its addresses, subject
    and body only, or None when that is longer than MAILTO_MAX; any other address as it is."""
    scheme, _, rest = url.partition(":")
    if scheme.lower() != "mailto":
        return url
    rest = rest.partition("#")[0]
    to, _, query = rest.partition("?")
    kept = [field for field in query.split("&") if unquote(field.partition("=")[0]).lower() in MAILTO_FIELDS]
    mail = "mailto:" + to + ("?" + "&".join(kept) if kept else "")
    return mail if len(mail) <= MAILTO_MAX else None


def open_external(url: str, page: str) -> bool:
    """Open an address that `route` sends to the browser, as `outward` gives it; return False for any other or on
    failure."""
    target = outward(url) if route(url, page) == "browser" else None
    return target is not None and bool(webbrowser.open(target))


# Runs in the page after load: a click on a link to another site is handed to Python, which routes
# it. pywebview already sends `target="_blank"` windows to the browser; this covers links
# without a target.
LINK_SCRIPT = """(function () {
  if (window.__neoaprsLinks) { return; }
  window.__neoaprsLinks = true;
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || new URL(a.href, location.href).origin === location.origin) { return; }
    e.preventDefault();
    e.stopPropagation();
    if (window.pywebview && window.pywebview.api) { window.pywebview.api.open_external(a.href); }
  }, true);
})();"""


class LinkApi:
    """The only API the page's script may call; it opens only what `route` sends to the browser."""

    def __init__(
        self,
        page_url: str = "",
        zoom: Callable[[Key], None] | None = None,
        reopen: Callable[[], None] | None = None,
    ) -> None:
        self.page_url = page_url
        self._zoom = zoom
        self._reopen = reopen

    def open_external(self, url: str) -> bool:
        return open_external(str(url), self.page_url)

    def zoom(self, key: str) -> None:
        if self._zoom is not None and key in ZOOM_KEYS:
            self._zoom(ZOOM_KEYS[key])

    def reopen(self) -> None:
        """The page found itself shut out of this computer's data: load it again through a fresh ticket."""
        if self._reopen is not None:
            self._reopen()
