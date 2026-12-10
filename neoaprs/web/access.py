"""Who may use the page: this computer's own window and programs, and devices with the access key.

This computer is a loopback request with a program's Bearer header of the daemon's secret
(cli/localsecret.py), or with the cookie a one-time ticket gave its window or browser: a token of its own
under the secret, never the secret, since a loopback cookie goes to every port of the loopback. Another device needs, while
`web/network` is on, the session cookie the access key bought. On Android only the app's WebView, with the
token the shell gave (`APP_COOKIE`), is this computer. Page files are free; data routes and `LOCAL_ONLY`
settings are guarded.
"""

import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
from collections.abc import Callable
from enum import Enum
from typing import Any

import tornado.httputil
import tornado.web

from neoaprs import androidbt
from neoaprs.cli.localsecret import PROOF, proof_mac
from neoaprs.clock import Clock
from neoaprs.config import Config
from neoaprs.configtypes import KEY_ALPHABET, KEY_GROUP_SIZE, KEY_GROUPS, access_key

from .addresses import as_address, is_loopback
from .headers import host_name, refuse_foreign_origin
from .pagefiles import Secured

log = logging.getLogger("neoaprs.web")

COOKIE = "neoaprs_session"
# The Android shell's WebView sends APP_COOKIE with the token it gave the daemon in APP_TOKEN_ENV.
APP_COOKIE = "neoaprs_app"
APP_TOKEN_ENV = "NEOAPRS_ANDROID_PAGE"  # noqa: S105  (the name of a variable, not a secret)
SESSION_DAYS = 365
# The cookie a ticket gives is named after the secret, so two daemons on one computer keep their own.
LOCAL_COOKIE = "neoaprs_local_"
LOCAL_DAYS = 30
LOCAL_RENEW_DAYS = 90  # the cookie is renewed on a load until this long after a ticket first gave it
BEARER = "Bearer "
TICKET_SEC = 60.0
MAX_TICKETS = 20
# A proof that asks for a ticket (localsecret.proof) is good this long either side of now, once.
PROOF_SEC = 60.0
MAX_PROOFS = 100
_PROOF_FORM = re.compile(r"(\d{1,5})\.(\d{1,12})\.[0-9a-f]{32}\.[0-9a-f]{64}")
SECURE_MARK = "s"  # token part that marks a session bought over https
_EXPIRES_DIGITS = 12
# Wrong keys from one address within WRONG_WINDOW_SEC, then it is shut out for BLOCK_SEC.
MAX_WRONG = 5
WRONG_WINDOW_SEC = 60.0
BLOCK_SEC = 300.0
# In a container all visitors may share the forwarder's address: there, MAX_WRONG wrong keys slow that address to
# one try in this many seconds instead of shutting it out
SHARED_TRY_EVERY_SEC = 5.0
MAX_TRACKED = 500  # addresses kept in the counts
# A request carrying one of these came through a proxy, whose address is not the visitor's.
PROXY_HEADERS = ("X-Forwarded-For", "Forwarded", "X-Real-Ip", "X-Forwarded-Host", "X-Forwarded-Proto", "Via")
# Names of this computer a request may carry in its Host, besides loopback addresses.
OWN_NAMES = ("localhost",)
# Settings a page on another device may not change; they name a program or address the daemon uses.
LOCAL_ONLY = frozenset(
    {
        "messages/alert_command",
        "messages/alert_command_on",
        "messages/alert_popup",
        "update/url",
        "map/source",
        "map/aircraft_host",
        "map/ships_host",
        "web/allowed_hosts",
        "web/proxy",
    }
)


def new_key() -> str:
    return access_key("".join(secrets.choice(KEY_ALPHABET) for _ in range(KEY_GROUPS * KEY_GROUP_SIZE)))


def through_proxy(request: tornado.httputil.HTTPServerRequest) -> bool:
    """Return True if the request came from this computer with a forwarding header: a proxy on it passed it on."""
    return is_loopback(request.remote_ip or "") and any(name in request.headers for name in PROXY_HEADERS)


def _last(value: str) -> str:
    """The last entry of a header a proxy appends to: the one the proxy on this computer wrote."""
    return value.rsplit(",", 1)[-1].strip()


def _node(text: str) -> str | None:
    """The address of a forwarded node (`a.b.c.d`, `a.b.c.d:port`, `v6`, `[v6]`, `[v6]:port`); None if unreadable."""
    text = text.strip().strip('"')
    if text.startswith("["):
        inside, bracket, rest = text[1:].partition("]")
        if not bracket or (rest and not (rest.startswith(":") and rest[1:].isdigit())):
            return None
        text = inside
    elif text.count(":") == 1:
        text, port = text.split(":")
        if not port.isdigit():
            return None
    address = as_address(text)
    return None if address is None else str(address)


def _forwarded_for(value: str) -> str | None:
    """The `for=` of the last element of a `Forwarded` header (RFC 7239)."""
    for pair in _last(value).split(";"):
        name, _, given = pair.partition("=")
        if name.strip().lower() == "for":
            return _node(given)
    return None


# The headers that may name the visitor, in the order they decide: the first present is the one, whatever follows.
VISITOR_HEADERS: tuple[tuple[str, Callable[[str], str | None]], ...] = (
    ("X-Forwarded-For", lambda value: _node(_last(value))),
    ("Forwarded", _forwarded_for),
    ("X-Real-Ip", lambda value: _node(_last(value))),
)


def believe_proxy(request: tornado.httputil.HTTPServerRequest) -> bool:
    """Take the visitor's address and the scheme from a proxy on this computer (`web/proxy`).

    Return False, changing nothing, when no header names a visitor that can be read."""
    for header, read in VISITOR_HEADERS:
        if header in request.headers:
            visitor = read(request.headers[header])
            break
    else:
        visitor = None
    if visitor is None:
        return False
    request.remote_ip = visitor
    scheme = _last(request.headers.get("X-Forwarded-Proto", "")).lower()
    if scheme in ("http", "https"):
        request.protocol = scheme
    return True


def is_local(request: tornado.httputil.HTTPServerRequest) -> bool:
    """Return True if the request comes from this computer's loopback, not through a proxy on it (the address
    alone: `Access.is_local` also wants the secret)."""
    if not is_loopback(request.remote_ip or "") or any(name in request.headers for name in PROXY_HEADERS):
        return False
    name = host_name(request.headers.get("Host", ""))
    return name in OWN_NAMES or is_loopback(name)


def this_computer_target(request: tornado.httputil.HTTPServerRequest, network: bool, port: int) -> str | None:
    """Return `http://127.0.0.1:port` for a loopback request by another computer name, else None.

    Only while the page is closed to the network, when the key screen would be a dead end.
    """
    if (
        network
        or port == 0
        or not is_loopback(request.remote_ip or "")
        or any(name in request.headers for name in PROXY_HEADERS)
        or is_local(request)
    ):
        return None
    return f"http://127.0.0.1:{port}"


def local_cookie(secret: str) -> str:
    """The name of the cookie a ticket gives under `secret`."""
    return LOCAL_COOKIE + hashlib.sha256(secret.encode()).hexdigest()[:8]


def _same(given: str, secret: str) -> bool:
    return hmac.compare_digest(given.encode(), secret.encode())


def _mac(key: str, body: str) -> str:
    return hmac.new(key.encode(), b"neoaprs-session " + body.encode(), hashlib.sha256).hexdigest()


def _local_mac(secret: str, body: str) -> str:
    return hmac.new(secret.encode(), b"neoaprs-local " + body.encode(), hashlib.sha256).hexdigest()


def _typed(text: str) -> str:
    return "".join(c for c in text.lower() if c not in " -")


class Verdict(Enum):
    ACCEPTED = "accepted"
    WRONG = "wrong"
    BLOCKED = "blocked"


class Access:
    """Settings and clock are read on each call, so a new key or switch takes effect at once."""

    def __init__(self, config: Callable[[], Config], clock: Clock, *, container: bool = False) -> None:
        self._config = config
        self._clock = clock
        # In a container a forwarder may hand a remote connection over from the loopback.
        self._container = container
        self._wrong: dict[str, list[float]] = {}  # per address, times of wrong keys
        self._blocked: dict[str, float] = {}  # per address, when the block ends
        self._proxy_told = False
        self._unread_told = False
        # None off Android; there an empty token (none given) makes no request local.
        self._app_token = os.environ.get(APP_TOKEN_ENV, "") if androidbt.on_android() else None
        self.secret = ""  # the data folder's (server.py sets it); "" makes no request local
        self._tickets: dict[str, float] = {}  # ticket -> when it runs out
        self._proofs: dict[str, float] = {}  # the random part of each proof taken -> when it may be forgotten

    def take_proxy(self, request: tornado.httputil.HTTPServerRequest) -> bool:
        """Return False for a request through a proxy on this computer while `web/proxy` is off.

        With it on, the request is made the visitor's (`believe_proxy`); it is never this computer's."""
        if not through_proxy(request):
            return True
        if self._config().web_proxy:
            if believe_proxy(request):
                return True
            if not self._unread_told:
                self._unread_told = True
                log.warning(
                    "a request through the proxy on this computer was refused: the visitor's address could not be "
                    "read from its headers (%s); the proxy must set X-Forwarded-For to the address it saw",
                    ", ".join(name for name in PROXY_HEADERS if name in request.headers),
                )
            return False
        if not self._proxy_told:
            self._proxy_told = True
            log.warning(
                "a request came through a proxy on this computer (%s) and was refused: a page behind a reverse proxy "
                "needs neoaprs db set web/proxy true",
                ", ".join(name for name in PROXY_HEADERS if name in request.headers),
            )
        return False

    def session(self, secure: bool = False) -> str:
        """Return a new session token; `secure` marks one bought over https."""
        body = f"{int(self._clock().timestamp()) + SESSION_DAYS * 86400}.{secrets.token_hex(8)}{'.' + SECURE_MARK if secure else ''}"
        return f"{body}.{_mac(self._config().web_key, body)}"

    def _session_valid(self, token: str, key: str, secure: bool) -> bool:
        """Return True if the token belongs to the key and has not expired (https only if `secure`)."""
        body, _, mac = token.rpartition(".")
        expires, *rest = body.split(".")
        # A crafted expiry is no session rather than an error.
        if not (expires.isascii() and expires.isdigit() and len(expires) <= _EXPIRES_DIGITS):
            return False
        if secure and rest[1:] != [SECURE_MARK]:
            return False
        return int(expires) > self._clock().timestamp() and hmac.compare_digest(mac.encode(), _mac(key, body).encode())

    def is_local(self, request: tornado.httputil.HTTPServerRequest) -> bool:
        """Return True for this computer's window or program: a loopback request with the secret. Never in a
        container; on Android only the app's own WebView."""
        if self._container or not is_local(request):
            return False
        if self._app_token is None:
            return self.carries_secret(request)
        cookie = request.cookies.get(APP_COOKIE)
        return self._app_token != "" and cookie is not None and _same(cookie.value, self._app_token)

    def carries_secret(self, request: tornado.httputil.HTTPServerRequest) -> bool:
        """Whether the request has the secret in its Bearer header, or a cookie a ticket gave under it."""
        if self.secret == "":
            return False
        header = request.headers.get("Authorization", "")
        if header.startswith(BEARER) and _same(header[len(BEARER) :].strip(), self.secret):
            return True
        cookie = request.cookies.get(local_cookie(self.secret))
        return cookie is not None and self._local_valid(cookie.value)

    def local_token(self, first: int | None = None) -> str:
        """A token of this computer for the cookie: `expires.random.first.mac`, the mac under the secret; `first`
        is when a ticket first gave it (now unless given)."""
        now = int(self._clock().timestamp())
        body = f"{now + LOCAL_DAYS * 86400}.{secrets.token_hex(16)}.{now if first is None else first}"
        return f"{body}.{_local_mac(self.secret, body)}"

    def _local_valid(self, token: str) -> bool:
        body, _, mac = token.rpartition(".")
        expires, _, _ = body.partition(".")
        if not (expires.isascii() and expires.isdigit() and len(expires) <= _EXPIRES_DIGITS):
            return False
        return int(expires) > self._clock().timestamp() and _same(mac, _local_mac(self.secret, body))

    def by_cookie(self, request: tornado.httputil.HTTPServerRequest) -> bool:
        """Whether a local request is let in by the cookie a ticket gave (not by the Bearer header)."""
        cookie = request.cookies.get(local_cookie(self.secret)) if self.secret else None
        return (
            self._app_token is None
            and cookie is not None
            and self.is_local(request)
            and self._local_valid(cookie.value)
        )

    def renewal(self, request: tornado.httputil.HTTPServerRequest) -> int | None:
        """When the cookie that lets the request in was first given, if it is renewed now: within LOCAL_RENEW_DAYS
        of that. A token without the time counts as given now."""
        if not self.by_cookie(request):
            return None
        cookie = request.cookies[local_cookie(self.secret)]
        parts = cookie.value.rpartition(".")[0].split(".")
        now = int(self._clock().timestamp())
        given = parts[2] if len(parts) == 3 else ""
        first = int(given) if given.isascii() and given.isdigit() and len(given) <= _EXPIRES_DIGITS else now
        return first if now - first < LOCAL_RENEW_DAYS * 86400 else None

    def proven(self, request: tornado.httputil.HTTPServerRequest, port: int) -> bool:
        """Whether the request carries a proof for `port` (localsecret.proof) made within PROOF_SEC, not used before."""
        header = request.headers.get("Authorization", "")
        if self.secret == "" or port == 0 or not header.startswith(PROOF):
            return False
        given = header[len(PROOF) :].strip()
        form = _PROOF_FORM.fullmatch(given)
        if form is None or int(form[1]) != port:
            return False
        now = self._clock().timestamp()
        if abs(now - int(form[2])) > PROOF_SEC:
            return False
        body, _, mac = given.rpartition(".")
        if not _same(mac, proof_mac(self.secret, body)):
            return False
        self._proofs = {seen: until for seen, until in self._proofs.items() if until > now}
        random = body.rsplit(".", 1)[1]
        if random in self._proofs or len(self._proofs) >= MAX_PROOFS:
            return False
        self._proofs[random] = now + 2 * PROOF_SEC
        return True

    def ticket(self) -> str:
        """Return a new ticket: it opens the page once, within TICKET_SEC."""
        now = self._clock().timestamp()
        self._tickets = {t: until for t, until in self._tickets.items() if until > now}
        while len(self._tickets) >= MAX_TICKETS:
            del self._tickets[next(iter(self._tickets))]
        made = secrets.token_urlsafe(24)
        self._tickets[made] = now + TICKET_SEC
        return made

    def redeem(self, ticket: str) -> bool:
        """Use up the ticket; return True if it was given and has not run out."""
        until = self._tickets.pop(ticket, None)
        return until is not None and until > self._clock().timestamp()

    def give_local(self, handler: tornado.web.RequestHandler, first: int | None = None) -> None:
        """Set the cookie of this computer's token, so that the browser or window is this computer's; `first` is
        when a ticket first gave it, for a renewal."""
        handler.set_cookie(
            local_cookie(self.secret),
            self.local_token(first),
            expires_days=LOCAL_DAYS,
            path="/",
            httponly=True,
            samesite="Strict",
        )

    def allowed(self, request: tornado.httputil.HTTPServerRequest) -> bool:
        """Return True for a local request; others need a valid session while the network is on."""
        if self.is_local(request):
            return True
        config = self._config()
        cookie = request.cookies.get(COOKIE)
        return (
            config.web_network
            and config.web_key != ""
            and cookie is not None
            and self._session_valid(cookie.value, config.web_key, request.protocol == "https")
        )

    def shared_address(self, request: tornado.httputil.HTTPServerRequest) -> bool:
        """Whether the request's address may be every visitor's: a container's, not read from a proxy's header."""
        return self._container and not (
            self._config().web_proxy and any(name in request.headers for name in PROXY_HEADERS)
        )

    def wait_of(self, ip: str) -> float:
        """Seconds until the address may try a key again (0 when it may now)."""
        return max(0.0, self._blocked.get(ip, 0.0) - self._clock().timestamp())

    def try_key(self, ip: str, typed: str, shared: bool = False) -> Verdict:
        """Check a typed key. Wrong keys shut the address out for a while, or, when it is `shared`, slow it."""
        now = self._clock().timestamp()
        self._forget(now)
        if self._blocked.get(ip, 0.0) > now:
            return Verdict.BLOCKED
        config = self._config()
        key = config.web_key.replace("-", "")
        if config.web_network and key and hmac.compare_digest(_typed(typed).encode(), key.encode()):
            self._wrong.pop(ip, None)
            return Verdict.ACCEPTED
        recent = [t for t in self._wrong.get(ip, []) if now - t < WRONG_WINDOW_SEC] + [now]
        self._wrong[ip] = recent
        if shared and len(recent) >= MAX_WRONG:
            self._blocked[ip] = now + SHARED_TRY_EVERY_SEC
            if len(recent) == MAX_WRONG:
                log.warning(
                    "%d wrong access keys in a minute from the address every visitor may share: one try in %g s",
                    MAX_WRONG,
                    SHARED_TRY_EVERY_SEC,
                )
        elif len(recent) >= MAX_WRONG:
            self._wrong.pop(ip)
            self._blocked[ip] = now + BLOCK_SEC
            log.warning(
                "%d wrong access keys from %s in a minute: it is shut out for %d minutes",
                MAX_WRONG,
                ip,
                int(BLOCK_SEC // 60),
            )
        else:
            log.warning("a wrong access key from %s", ip)
        return Verdict.WRONG

    def _forget(self, now: float) -> None:
        if len(self._wrong) + len(self._blocked) > MAX_TRACKED:
            self._blocked = {ip: until for ip, until in self._blocked.items() if until > now}
            self._wrong = {ip: [t for t in times if now - t < WRONG_WINDOW_SEC] for ip, times in self._wrong.items()}
            self._wrong = {ip: times for ip, times in self._wrong.items() if times}

    def give_session(self, handler: tornado.web.RequestHandler) -> None:
        secure = handler.request.protocol == "https"
        handler.set_cookie(
            COOKIE,
            self.session(secure),
            expires_days=SESSION_DAYS,
            path="/",
            httponly=True,
            samesite="Strict",
            secure=secure,
        )


class _Answer(Secured):
    """Routes of the key screen: responses are not cached and foreign-origin writes are refused."""

    def set_default_headers(self) -> None:
        super().set_default_headers()
        self.set_header("Cache-Control", "no-store")

    def prepare(self) -> None:
        super().prepare()
        if self._finished:
            return
        if self.request.method not in ("GET", "HEAD", "OPTIONS"):
            refuse_foreign_origin(self.request)

    @property
    def server(self) -> Any:
        return self.application.settings["neoaprs_server"]


class Login(_Answer):
    """GET: 204 if let in, else 401 with `{"key": bool}`, whether a key is taken now. A page let in by this
    computer's cookie gets it anew until LOCAL_RENEW_DAYS after a ticket gave it; then it runs out and the page
    is opened through NeoAPRS again.

    POST `{"key": "..."}`: 204 and cookie, 403 wrong, 429 shut out."""

    def get(self) -> None:
        if not self.server.access.allowed(self.request):
            self.set_status(401)
            self.set_header("Content-Type", "application/json")
            self.finish(json.dumps({"key": self.server.controller.config.web_network}))
            return
        if (first := self.server.access.renewal(self.request)) is not None:
            self.server.access.give_local(self, first)
        self.set_status(204)

    def post(self) -> None:
        if self.server.access.is_local(self.request):
            self.set_status(204)
            return
        try:
            typed = json.loads(self.request.body).get("key", "")
        except (ValueError, AttributeError, RecursionError):
            typed = None
        if not isinstance(typed, str) or len(typed) > 64:
            raise tornado.web.HTTPError(400)
        ip = self.request.remote_ip or ""
        verdict = self.server.access.try_key(ip, typed, self.server.access.shared_address(self.request))
        if verdict is Verdict.BLOCKED:
            self.set_status(429)
            self.set_header("Retry-After", str(max(1, math.ceil(self.server.access.wait_of(ip)))))
            self.finish("429 Too Many Requests\n")
            return
        if verdict is Verdict.WRONG:
            raise tornado.web.HTTPError(403)
        log.info("a device logged in from %s", ip)
        self.server.access.give_session(self)
        self.set_status(204)


class NewKey(_Answer):
    """POST makes a new access key, ending every session; the caller gets a session of the new one."""

    async def post(self) -> None:
        if not self.server.access.allowed(self.request):
            raise tornado.web.HTTPError(401)
        if not await self.server.renew_key():
            raise tornado.web.HTTPError(500)
        if not self.server.access.is_local(self.request):
            self.server.access.give_session(self)
        self.set_status(204)


class Ticket(_Answer):
    """POST from this computer with a proof for this page's port, or the Bearer: `{"path": "/open/<ticket>"}`,
    else 401."""

    def post(self) -> None:
        access = self.server.access
        local = is_local(self.request) and not self.server.in_container
        if not (local and (access.proven(self.request, self.server.port) or access.is_local(self.request))):
            raise tornado.web.HTTPError(401)
        self.set_header("Content-Type", "application/json")
        self.finish(json.dumps({"path": f"/open/{access.ticket()}"}))


class Opener(_Answer):
    """GET `/open/<ticket>` from this computer: the cookie of this computer, once per ticket; then the page."""

    def get(self, ticket: str) -> None:
        access = self.server.access
        if is_local(self.request) and not self.server.in_container and access.redeem(ticket):
            access.give_local(self)
        self.redirect("/", status=303)
