"""Trust for every https request: the system's root certificates plus certifi's.

A fresh Windows installs a missing root only when a browser asks for one, so Python alone can fail
certificate verification. Extra roots change no check: name, dates and chain are still verified."""

import functools
import http.client
import itertools
import logging
import socket
import ssl
import urllib.error
import urllib.request
from typing import IO, Any

log = logging.getLogger("neoaprs.update")

# one address of a host may take this long to connect before the next is tried
CONNECT_SEC = 4.0
# host -> the address family that last connected
_answered: dict[str, int] = {}
USER_AGENT = "NeoAPRS (+https://github.com/oh2gba/neoaprs)"


@functools.cache
def https_context() -> ssl.SSLContext:
    """Return the SSL context: the system's roots, plus certifi's when it is installed."""
    context = ssl.create_default_context()
    try:
        import certifi

        context.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError) as e:
        log.info("the https requests trust the system's root certificates only: %s", e)
    return context


def connect_any(
    address: tuple[str, int],
    timeout: float | None = None,
    source_address: tuple[str, int] | None = None,
    each_sec: float = CONNECT_SEC,
) -> socket.socket:
    """Connect to the first of the host's addresses that answers, IPv6 and IPv4 by turns.

    An address gets `each_sec` at most, so one family that is routed nowhere does not use up the
    request's whole time; the socket then has `timeout`. The family that answered goes first the next time."""
    host, port = address
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    families = sorted(dict.fromkeys(info[0] for info in found), key=lambda family: family != _answered.get(host))
    by_family = [[info for info in found if info[0] == family] for family in families]
    turns = [info for group in itertools.zip_longest(*by_family) for info in group if info is not None]
    last: OSError = OSError(f"no address for {host}")
    for family, kind, proto, _name, where in turns:
        sock = socket.socket(family, kind, proto)
        try:
            sock.settimeout(each_sec if timeout is None else min(each_sec, timeout))
            if source_address is not None:
                sock.bind(source_address)
            sock.connect(where)
            sock.settimeout(timeout)
            _answered[host] = family
            return sock
        except OSError as e:
            sock.close()
            last = e
    raise last


class _Connection(http.client.HTTPSConnection):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._create_connection = connect_any


class _Handler(urllib.request.HTTPSHandler):
    def https_open(self, req: urllib.request.Request) -> http.client.HTTPResponse:
        return self.do_open(_Connection, req, context=https_context())


def https_handler() -> urllib.request.HTTPSHandler:
    """Return an https handler that uses `https_context` and `connect_any`."""
    return _Handler(context=https_context())


class NotDowngraded(urllib.request.HTTPRedirectHandler):
    """Refuse a redirect from https to http. `check` sees each redirect target."""

    def check(self, newurl: str) -> None:
        """Raise to refuse the address."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        if req.full_url.startswith("https://") and not newurl.startswith("https://"):
            raise urllib.error.HTTPError(req.full_url, code, "redirect from https to http", headers, fp)
        self.check(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)
