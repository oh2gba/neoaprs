"""This computer's own window and programs (neoaprs/cli/localsecret.py, neoaprs/web/access.py): the secret in an
owner-only file of the data folder, sent as a Bearer header; a one-time ticket, asked for with a proof bound to the
port, gives a cookie of a token of its own. A loopback request without either is not this computer, and a request
from elsewhere never is, secret or not.
"""

import asyncio
import json
import logging
import os
import stat
import sys
from pathlib import Path

import pytest
from tornado.httpclient import HTTPClientError

from neoaprs.cli import localsecret
from neoaprs.cli.localsecret import SECRET_FILE, ensure_secret, open_url, read_secret
from neoaprs.cli.supportmake import make_bundle
from neoaprs.clock import utcnow
from neoaprs.web import access as web_access
from neoaprs.cli.localsecret import PROOF, proof
from neoaprs.web.access import LOCAL_DAYS, LOCAL_RENEW_DAYS, MAX_TICKETS, TICKET_SEC, local_cookie
from tests.support.clock import FixedClock
from tests.support.env import Env
from tests.support.supportdata import zip_members

KEY = "k7m2-x9pq-4hrt"
NETWORK = {"web/network": "true", "web/key": KEY}
LAN = "192.168.1.20"


@pytest.fixture(autouse=True)
def lan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("neoaprs.web.server.lan_addresses", lambda: [LAN])
    monkeypatch.setattr("neoaprs.web.secureside.lan_addresses", lambda: [LAN])
    monkeypatch.setattr("neoaprs.web.server.name_loopbacks", lambda: [])


@pytest.fixture
def away(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every request comes from an address that is not this computer's."""
    monkeypatch.setattr(web_access, "is_loopback", lambda ip: False)


async def served(tmp_path: Path, settings: dict[str, str] | None = None, clock: FixedClock | None = None) -> Env:
    e = Env(tmp_path, web=True, settings=settings, clock=clock or utcnow)
    await e.start()
    return e


def bearer(secret: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {secret}"}


async def opened(e: Env) -> dict[str, str]:
    """The cookie header a ticket gives."""
    answer = await e.fetch(await ticket(e), secret=False)
    return {"Cookie": answer.headers["Set-Cookie"].split(";", 1)[0]}


def asked(e: Env, secret: str, port: int, now: float | None = None) -> dict[str, str]:
    return {"Authorization": PROOF + proof(secret, port, now)}


async def ticket(e: Env) -> str:
    answer = await e.fetch("/open", method="POST")
    assert answer.code == 200 and answer.headers["Content-Type"] == "application/json"
    path = json.loads(answer.body)["path"]
    assert isinstance(path, str) and path.startswith("/open/")
    return path


# ---- the secret ----------------------------------------------------------------------------------


async def test_the_secret_is_made_once_in_an_owner_only_file_and_kept_across_a_restart(tmp_path: Path) -> None:
    e = await served(tmp_path)
    secret = e.secret
    assert len(secret) == 64 and read_secret(tmp_path) == secret
    if sys.platform != "win32":
        assert stat.S_IMODE(os.stat(tmp_path / SECRET_FILE).st_mode) == 0o600
    assert await e.ctl.store.setting("web/secret") is None, "never in the settings"
    await e.stop()
    again = await served(tmp_path)
    assert again.secret == secret, "a window open across a restart keeps its cookie"


def test_a_secret_file_that_is_not_a_secret_is_made_again_and_a_looser_mode_is_made_owner_only(tmp_path: Path) -> None:
    (tmp_path / SECRET_FILE).write_text("short\n")
    made = ensure_secret(tmp_path)
    assert made != "short" and read_secret(tmp_path) == made
    if sys.platform != "win32":
        (tmp_path / SECRET_FILE).chmod(0o644)
        assert ensure_secret(tmp_path) == made
        assert stat.S_IMODE(os.stat(tmp_path / SECRET_FILE).st_mode) == 0o600


async def test_the_log_never_has_the_secret(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    e = await served(tmp_path, NETWORK)
    path = await ticket(e)
    await e.fetch(path, secret=False)
    await e.fetch("/access", headers=bearer("0" * 64), secret=False)
    assert e.secret not in caplog.text


# ---- who is this computer ------------------------------------------------------------------------


@pytest.mark.parametrize("settings", [{}, NETWORK], ids=["network off", "network on"])
async def test_the_loopback_is_this_computer_with_the_secret_in_the_header_or_the_cookie_and_not_without(
    tmp_path: Path, settings: dict[str, str]
) -> None:
    e = await served(tmp_path, settings)
    for given in (bearer(e.secret), await opened(e)):
        assert (await e.fetch("/access", headers=given, secret=False)).code == 204, given
    for wrong in (
        {},
        bearer("0" * 64),
        bearer(e.secret[:-1]),
        {"Authorization": e.secret},
        {"Cookie": f"{local_cookie(e.secret)}=x"},
        {"Cookie": f"{local_cookie(e.secret)}={e.secret}"},
    ):
        assert (await e.fetch("/access", headers=wrong, secret=False)).code == 401, wrong
    with pytest.raises(HTTPClientError) as refused:
        await e.ws(secret=False)
    assert refused.value.code == 401
    page = await e.ws()
    assert (await page.expect("hello"))["local"] is True


async def test_a_loopback_page_without_the_secret_is_told_whether_a_key_is_taken(tmp_path: Path) -> None:
    e = await served(tmp_path / "off")
    closed = await e.fetch("/access", secret=False)
    assert closed.code == 401 and json.loads(closed.body) == {"key": False}
    await e.stop()
    e = await served(tmp_path / "on", NETWORK)
    opened = await e.fetch("/access", secret=False)
    assert opened.code == 401 and json.loads(opened.body) == {"key": True}
    login = await e.fetch("/access", method="POST", body=json.dumps({"key": KEY}), secret=False)
    assert login.code == 204, "the key works on the loopback too"
    session = login.headers["Set-Cookie"].split(";", 1)[0]
    page = await e.ws(cookie=session, secret=False)
    assert (await page.expect("hello"))["local"] is False, "as another device: not this computer's settings"


async def test_a_request_from_elsewhere_is_never_this_computer_even_with_the_secret(tmp_path: Path) -> None:
    e = await served(tmp_path, NETWORK)
    secret = e.secret
    taken = await opened(e)
    web_access_is_loopback = web_access.is_loopback
    try:
        web_access.is_loopback = lambda ip: False  # type: ignore[assignment]
        for given in (bearer(secret), taken):
            assert (await e.fetch("/access", headers=given, secret=False)).code == 401
            assert (await e.fetch("/open", method="POST", headers=given, secret=False)).code == 401
        with pytest.raises(HTTPClientError):
            await e.ws()
    finally:
        web_access.is_loopback = web_access_is_loopback  # type: ignore[assignment]


async def test_a_proxy_on_this_computer_does_not_make_its_visitor_this_computer_with_the_secret(tmp_path: Path) -> None:
    e = await served(tmp_path, {**NETWORK, "web/proxy": "true"})
    answer = await e.fetch("/access", headers={"X-Forwarded-For": "203.0.113.9"})
    assert answer.code == 401


async def test_a_foreign_origin_is_refused_with_the_secret(tmp_path: Path) -> None:
    e = await served(tmp_path)
    assert (await e.fetch("/open", method="POST", headers={"Origin": "http://evil.example"})).code == 403
    with pytest.raises(HTTPClientError) as refused:
        await e.ws(origin="http://evil.example")
    assert refused.value.code == 403


# ---- the ticket ----------------------------------------------------------------------------------


async def test_a_ticket_is_given_only_for_the_secret_and_opens_the_page_once_with_the_cookie(tmp_path: Path) -> None:
    e = await served(tmp_path)
    assert (await e.fetch("/open", method="POST", secret=False)).code == 401
    assert (await e.fetch("/open", method="POST", headers=bearer("0" * 64), secret=False)).code == 401
    path = await ticket(e)
    first = await e.fetch(path, secret=False)
    assert first.code == 303 and first.headers["Location"] == "/"
    header = first.headers["Set-Cookie"]
    assert header.startswith(f"{local_cookie(e.secret)}=") and e.secret not in header, "the cookie is not the secret"
    assert "HttpOnly" in header and "SameSite=Strict" in header and "Path=/" in header and "expires=" in header.lower()
    taken = header.split(";", 1)[0]
    assert (await e.fetch("/access", headers={"Cookie": taken}, secret=False)).code == 204
    token = taken.split("=", 1)[1]
    assert (await e.fetch("/access", headers=bearer(token), secret=False)).code == 401, "nor is it taken as Bearer"
    assert (await e.fetch("/open", method="POST", headers=bearer(token), secret=False)).code == 401
    again = await e.fetch(path, secret=False)
    assert again.code == 303 and "Set-Cookie" not in again.headers, "a ticket works once"
    assert (await e.fetch("/open/" + "x" * 32, secret=False)).headers.get("Set-Cookie") is None


async def test_a_ticket_runs_out_after_a_minute(tmp_path: Path) -> None:
    clock = FixedClock()
    e = await served(tmp_path, clock=clock)
    path = await ticket(e)
    clock.advance(TICKET_SEC + 1)
    assert "Set-Cookie" not in (await e.fetch(path, secret=False)).headers


async def test_a_ticket_opened_from_elsewhere_gives_nothing_and_stays_for_this_computer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    e = await served(tmp_path, NETWORK)
    path = await ticket(e)
    monkeypatch.setattr(web_access, "is_loopback", lambda ip: False)
    elsewhere = await e.fetch(path, secret=False)
    assert elsewhere.code == 303 and "Set-Cookie" not in elsewhere.headers
    monkeypatch.undo()
    assert "Set-Cookie" in (await e.fetch(path, secret=False)).headers


async def test_the_one_helper_gives_the_address_that_opens_the_page_and_the_plain_one_without_the_secret(
    tmp_path: Path,
) -> None:
    e = await served(tmp_path)
    assert e.server is not None
    page = e.server.url()
    url = await asyncio.to_thread(open_url, tmp_path, page)
    assert url.startswith(page + "open/") and e.secret not in url
    answer = await e.fetch(url.removeprefix(page.rstrip("/")), secret=False)
    assert answer.headers["Set-Cookie"].startswith(local_cookie(e.secret))
    assert await asyncio.to_thread(open_url, tmp_path / "elsewhere", page) == page, "no secret: the plain address"
    await e.stop()
    assert await asyncio.to_thread(open_url, tmp_path, page) == page, "no daemon: the plain address"


def test_the_helper_takes_only_an_answer_of_the_ticket_form(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ensure_secret(tmp_path)

    class Answer:
        def __init__(self, body: bytes) -> None:
            self.body = body

        def __enter__(self) -> "Answer":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def read(self, size: int) -> bytes:
            return self.body

    for body in (b'{"path": "https://evil.example/"}', b'{"path": "/open/../x"}', b"[]", b"no"):
        monkeypatch.setattr(localsecret._DIRECT, "open", lambda request, timeout, body=body: Answer(body))
        assert open_url(tmp_path, "http://127.0.0.1:7303/") == "http://127.0.0.1:7303/", body


async def test_the_cookie_of_this_computer_runs_out_and_an_altered_one_is_refused(tmp_path: Path) -> None:
    clock = FixedClock()
    e = await served(tmp_path, clock=clock)
    taken = (await opened(e))["Cookie"]
    name, token = taken.split("=", 1)
    expires, rest = token.split(".", 1)
    for altered in (f"{int(expires) + 86400}.{rest}", token[:-1] + ("0" if token[-1] != "0" else "1"), token + "."):
        assert (await e.fetch("/access", headers={"Cookie": f"{name}={altered}"}, secret=False)).code == 401, altered
    clock.advance(LOCAL_DAYS * 86400 - 60)
    assert (await e.fetch("/access", headers={"Cookie": taken}, secret=False)).code == 204
    clock.advance(120)
    assert (await e.fetch("/access", headers={"Cookie": taken}, secret=False)).code == 401


async def test_a_page_opened_from_neoaprs_stays_in_across_restarts_and_the_network_switch(tmp_path: Path) -> None:
    e = await served(tmp_path, NETWORK)
    taken = await opened(e)
    for settings in ({"web/network": "false"}, NETWORK, {}):
        await e.stop()
        e = await served(tmp_path, settings)
        assert (await e.fetch("/access", headers=taken, secret=False)).code == 204, settings
        page = await e.ws(cookie=taken["Cookie"], secret=False)
        assert (await page.expect("hello"))["local"] is True, settings


async def test_the_page_of_this_computer_gets_its_cookie_anew_each_time_it_asks(tmp_path: Path) -> None:
    clock = FixedClock()
    e = await served(tmp_path, NETWORK, clock=clock)
    taken = await opened(e)
    clock.advance(LOCAL_DAYS * 86400 - 60)
    await e.stop()
    e = await served(tmp_path, NETWORK, clock=clock)
    answer = await e.fetch("/access", headers=taken, secret=False)
    assert answer.code == 204
    renewed = {"Cookie": answer.headers["Set-Cookie"].split(";", 1)[0]}
    assert renewed["Cookie"].startswith(f"{local_cookie(e.secret)}=") and renewed != taken
    clock.advance(120)
    assert (await e.fetch("/access", headers=taken, secret=False)).code == 401
    assert (await e.fetch("/access", headers=renewed, secret=False)).code == 204
    assert "Set-Cookie" not in (await e.fetch("/access", headers=bearer(e.secret), secret=False)).headers
    login = await e.fetch("/access", method="POST", body=json.dumps({"key": KEY}), secret=False)
    session = {"Cookie": login.headers["Set-Cookie"].split(";", 1)[0]}
    assert "Set-Cookie" not in (await e.fetch("/access", headers=session, secret=False)).headers, "a key's session"


async def test_the_cookie_is_renewed_for_ninety_days_from_its_ticket_and_then_runs_out(tmp_path: Path) -> None:
    clock = FixedClock()
    e = await served(tmp_path, clock=clock)
    cookie = await opened(e)
    for _ in range(4):
        clock.advance(20 * 86400)
        answer = await e.fetch("/access", headers=cookie, secret=False)
        assert answer.code == 204 and "Set-Cookie" in answer.headers
        cookie = {"Cookie": answer.headers["Set-Cookie"].split(";", 1)[0]}
    clock.advance(LOCAL_RENEW_DAYS * 86400 - 80 * 86400 + 60)
    answer = await e.fetch("/access", headers=cookie, secret=False)
    assert answer.code == 204 and "Set-Cookie" not in answer.headers, "no renewal past 90 days"
    clock.advance(LOCAL_DAYS * 86400)
    assert (await e.fetch("/access", headers=cookie, secret=False)).code == 401


async def test_a_cookie_made_before_it_carried_its_first_time_counts_from_its_first_renewal(tmp_path: Path) -> None:
    clock = FixedClock()
    e = await served(tmp_path, clock=clock)
    now = int(clock().timestamp())
    body = f"{now + 86400}.{'ab' * 16}"
    old = {"Cookie": f"{local_cookie(e.secret)}={body}.{web_access._local_mac(e.secret, body)}"}
    answer = await e.fetch("/access", headers=old, secret=False)
    assert answer.code == 204
    renewed = answer.headers["Set-Cookie"].split(";", 1)[0].split("=", 1)[1]
    assert renewed.split(".")[2] == str(now)


async def test_a_new_secret_file_ends_every_cookie(tmp_path: Path) -> None:
    e = await served(tmp_path)
    taken = (await opened(e))["Cookie"]
    old = e.secret
    await e.stop()
    (tmp_path / SECRET_FILE).unlink()
    again = await served(tmp_path)
    assert again.secret != old
    name, token = taken.split("=", 1)
    for cookie in (taken, f"{local_cookie(again.secret)}={token}"):
        assert (await again.fetch("/access", headers={"Cookie": cookie}, secret=False)).code == 401


# ---- the proof that asks for a ticket ------------------------------------------------------------


async def test_a_ticket_is_given_for_a_proof_of_this_port_made_now_and_only_once(tmp_path: Path) -> None:
    e = await served(tmp_path)
    assert e.server is not None
    port = e.server.port
    given = asked(e, e.secret, port)
    first = await e.fetch("/open", method="POST", headers=given, secret=False)
    assert first.code == 200 and json.loads(first.body)["path"].startswith("/open/")
    assert (await e.fetch("/open", method="POST", headers=given, secret=False)).code == 401, "a proof works once"
    now = utcnow().timestamp()
    for wrong in (
        asked(e, e.secret, port + 1),
        asked(e, e.secret, port, now - 120),
        asked(e, e.secret, port, now + 120),
        asked(e, "0" * 64, port),
        {"Authorization": "Bearer " + proof(e.secret, port)},
    ):
        assert (await e.fetch("/open", method="POST", headers=wrong, secret=False)).code == 401, wrong
    assert (await e.fetch("/access", headers=asked(e, e.secret, port), secret=False)).code == 401, "a ticket only"


async def test_whatever_answers_on_a_stale_port_learns_nothing_it_can_pass_on(tmp_path: Path) -> None:
    e = await served(tmp_path)
    assert e.server is not None
    seen: list[str] = []

    class Answer:
        def __enter__(self) -> "Answer":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def read(self, size: int) -> bytes:
            return b"{}"

    def stale(request: object, timeout: float) -> Answer:
        seen.append(dict(request.header_items())["Authorization"])  # type: ignore[attr-defined]
        return Answer()

    real = localsecret._DIRECT.open
    try:
        localsecret._DIRECT.open = stale  # type: ignore[method-assign]
        other = e.server.port + 7
        assert await asyncio.to_thread(open_url, tmp_path, f"http://127.0.0.1:{other}/") == f"http://127.0.0.1:{other}/"
    finally:
        localsecret._DIRECT.open = real  # type: ignore[method-assign]
    assert seen and e.secret not in seen[0] and seen[0].startswith(PROOF)
    passed = await e.fetch("/open", method="POST", headers={"Authorization": seen[0]}, secret=False)
    assert passed.code == 401, "a proof for another port is refused by the real daemon"


async def test_the_ticket_routes_refuse_in_a_container(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    e = await served(tmp_path)
    assert e.server is not None
    path = await ticket(e)
    monkeypatch.setattr(type(e.server), "in_container", property(lambda self: True))
    monkeypatch.setattr(e.server.access, "_container", True)
    for given in (bearer(e.secret), asked(e, e.secret, e.server.port)):
        assert (await e.fetch("/open", method="POST", headers=given, secret=False)).code == 401, given
    answer = await e.fetch(path, secret=False)
    assert answer.code == 303 and "Set-Cookie" not in answer.headers


async def test_only_the_newest_tickets_are_kept(tmp_path: Path) -> None:
    e = await served(tmp_path)
    paths = [await ticket(e) for _ in range(MAX_TICKETS + 1)]
    assert "Set-Cookie" not in (await e.fetch(paths[0], secret=False)).headers, "the oldest went"
    for path in paths[1:]:
        assert "Set-Cookie" in (await e.fetch(path, secret=False)).headers


# ---- the support bundle --------------------------------------------------------------------------


def test_the_support_bundle_carries_no_secret(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    secret = ensure_secret(data)
    (data / "neoaprs.log").write_text(f"2026-12-08 10:00:00Z  INFO  neoaprs.web: a line that holds {secret}\n")
    made = make_bundle(data, tmp_path / "out", now=FixedClock(), journal=lambda: None)
    members = zip_members(made.path)
    assert members and not any(secret in text for text in members.values())
    assert not any(SECRET_FILE in name for name in members)
