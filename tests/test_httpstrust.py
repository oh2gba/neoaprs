"""The trust of the https requests (neoaprs/httpstrust.py): certifi's roots are loaded beside the
system's, every opener of the program that goes out to the internet is built with it, and the
Windows app carries certifi's list."""

import re
import socket
import ssl
import urllib.request
from pathlib import Path
from typing import Any

import certifi
import pytest

from neoaprs import httpstrust

ROOT = Path(__file__).resolve().parent.parent


def test_the_context_verifies_and_has_certifis_roots_beside_the_systems() -> None:
    context = httpstrust.https_context()
    assert context.verify_mode is ssl.CERT_REQUIRED and context.check_hostname
    bare = ssl.create_default_context()
    assert context.cert_store_stats()["x509_ca"] >= bare.cert_store_stats()["x509_ca"]
    alone = ssl.create_default_context(cafile=certifi.where())
    assert context.cert_store_stats()["x509_ca"] >= alone.cert_store_stats()["x509_ca"] > 100, "Mozilla's list is in"


def test_every_opener_that_goes_out_uses_it() -> None:
    for name in ("updatefetch.py", "updatedownload.py", "pmtilesarchive.py", "pmtilesrange.py"):
        text = (ROOT / "neoaprs" / name).read_text(encoding="utf-8")
        assert "urlopen(" not in text, name
        assert len(re.findall(r"build_opener\(\s*https_handler\(\)", text)) == text.count("build_opener("), name


def test_the_windows_app_carries_certifis_list() -> None:
    assert 'collect_data_files("certifi")' in (ROOT / "packaging" / "windows" / "neoaprs.spec").read_text(
        encoding="utf-8"
    )


class FakeSocket:
    """A socket that connects only to the addresses in `alive`; the others run out of time."""

    alive: set[str] = set()
    made: list["FakeSocket"] = []

    def __init__(self, family: int, kind: int, proto: int) -> None:
        self.family, self.timeouts, self.closed, self.to = family, [], False, ""
        FakeSocket.made.append(self)

    def settimeout(self, seconds: float | None) -> None:
        self.timeouts.append(seconds)

    def connect(self, where: tuple[Any, ...]) -> None:
        self.to = where[0]
        if where[0] not in FakeSocket.alive:
            raise TimeoutError("timed out")

    def close(self) -> None:
        self.closed = True


def addresses(*hosts: str) -> list[tuple[Any, ...]]:
    return [
        (socket.AF_INET6 if ":" in host else socket.AF_INET, socket.SOCK_STREAM, 6, "", (host, 443)) for host in hosts
    ]


@pytest.fixture
def net(monkeypatch: pytest.MonkeyPatch) -> type[FakeSocket]:
    FakeSocket.alive, FakeSocket.made = set(), []
    monkeypatch.setattr(httpstrust, "_answered", {})
    monkeypatch.setattr(httpstrust.socket, "socket", FakeSocket)
    return FakeSocket


def test_a_family_that_is_routed_nowhere_costs_a_few_seconds_not_the_requests_time(
    net: type[FakeSocket], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(httpstrust.socket, "getaddrinfo", lambda *a, **k: addresses("2001:db8::2", "192.0.2.1"))
    net.alive = {"192.0.2.1"}
    sock = httpstrust.connect_any(("example.invalid", 443), 30.0)
    dead, used = net.made
    assert sock is used and used.to == "192.0.2.1"
    assert dead.timeouts == [httpstrust.CONNECT_SEC] and dead.closed
    assert used.timeouts == [httpstrust.CONNECT_SEC, 30.0] and not used.closed
    again = httpstrust.connect_any(("example.invalid", 443), 30.0)
    assert net.made[-1] is again and len(net.made) == 3 and net.made[-1].to == "192.0.2.1", (
        "the family that answered goes first"
    )


def test_the_families_take_turns_and_the_last_failure_is_raised(
    net: type[FakeSocket], monkeypatch: pytest.MonkeyPatch
) -> None:
    listed = addresses("2001:db8::1", "2001:db8::2", "192.0.2.1", "192.0.2.2")
    monkeypatch.setattr(httpstrust.socket, "getaddrinfo", lambda *a, **k: listed)
    with pytest.raises(TimeoutError):
        httpstrust.connect_any(("example.invalid", 443), 2.0)
    assert [made.to for made in net.made] == ["2001:db8::1", "192.0.2.1", "2001:db8::2", "192.0.2.2"]
    assert all(made.timeouts == [2.0] and made.closed for made in net.made), "never longer than the request's own time"


def test_every_https_request_connects_this_way() -> None:
    seen: list[Any] = []

    class Handler(type(httpstrust.https_handler())):  # type: ignore[misc]
        def do_open(self, http_class: Any, req: Any, **kwargs: Any) -> Any:
            seen.append((http_class("example.invalid")._create_connection, kwargs["context"]))
            return None

    Handler(context=httpstrust.https_context()).https_open(urllib.request.Request("https://example.invalid/"))
    assert seen == [(httpstrust.connect_any, httpstrust.https_context())]
