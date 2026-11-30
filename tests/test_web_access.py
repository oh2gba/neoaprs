"""Network access to the page (neoaprs/web/access.py): the switch `web/network`, the access key, the
session cookie and what a device that has not logged in is refused. A request is made to look as if
it came from elsewhere by saying that no address is the loopback (`away`).
"""

import json
import logging
import re
import socket
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
import tornado.httputil
from tornado.httpclient import AsyncHTTPClient, HTTPClientError, HTTPRequest, HTTPResponse

from neoaprs.config import DEFAULTS
from neoaprs.web import access as web_access
from neoaprs.web import addresses, server
from neoaprs.web.access import (
    COOKIE,
    LOCAL_ONLY,
    MAX_WRONG,
    SESSION_DAYS,
    SHARED_TRY_EVERY_SEC,
    Access,
    Verdict,
    new_key,
)
from neoaprs.web.protocol import TOPIC_NAMES
from neoaprs.web.server import name_loopbacks
from tests.support.clock import FixedClock
from tests.support.env import Env, until
from tests.support.wsclient import WsClient

KEY = "k7m2-x9pq-4hrt"
NETWORK = {"web/network": "true", "web/key": KEY}
LAN = "192.168.1.20"
KEY_FORM = re.compile(r"^[2-9a-hj-km-np-z]{4}(-[2-9a-hj-km-np-z]{4}){2}$")


@pytest.fixture(autouse=True)
def lan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("neoaprs.web.server.lan_addresses", lambda: [LAN])
    # What this machine's hosts file says is not the test's
    monkeypatch.setattr("neoaprs.web.server.name_loopbacks", lambda: [])


@pytest.fixture
def away(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every request comes from an address that is not this computer's."""
    monkeypatch.setattr(web_access, "is_loopback", lambda ip: False)


async def served(tmp_path: Path, settings: dict[str, str] | None = None, clock: FixedClock | None = None) -> Env:
    e = Env(tmp_path, web=True, settings=settings, clock=clock)
    await e.start()
    return e


def login_body(key: str) -> str:
    return json.dumps({"key": key})


async def log_in(e: Env, key: str = KEY) -> HTTPResponse:
    return await e.fetch("/access", method="POST", body=login_body(key))


def cookie_of(answer: HTTPResponse) -> str:
    """The Cookie header a browser sends back for the answer's Set-Cookie."""
    return answer.headers["Set-Cookie"].split(";", 1)[0]


async def refused_at_the_socket(e: Env, cookie: str | None = None) -> int:
    with pytest.raises(HTTPClientError) as refused:
        await e.ws(cookie=cookie)
    return refused.value.code


# ---- what a device that has not logged in gets ---------------------------------------------------


async def test_a_device_that_has_not_logged_in_gets_the_files_of_the_page_and_nothing_that_carries_data(
    tmp_path: Path, away: None
) -> None:
    e = await served(tmp_path, NETWORK)
    (tmp_path / "basemap.pmtiles").write_bytes(b"0123456789")
    (tmp_path / "basemap-world.pmtiles").write_bytes(b"0123456789")
    assert (await e.fetch("/")).code == 200 and (await e.fetch("/index.html")).code == 200, (
        "the page holds the key screen"
    )
    assert (await e.fetch("/access")).code == 401, "it asks whether it is let in, and is told it is not"
    for path in ("/basemap.pmtiles", "/basemap-world.pmtiles"):
        answer = await e.fetch(path)
        assert answer.code == 401 and b"Log in" in answer.body and len(answer.body) < 100, path
        assert (await e.fetch(path, headers={"Range": "bytes=2-4"})).code == 401
    assert await refused_at_the_socket(e) == 401
    assert await refused_at_the_socket(e, cookie=f"{COOKIE}=nonsense") == 401
    assert await refused_at_the_socket(e, cookie=f"{COOKIE}=9999999999.00.{'0' * 64}") == 401, (
        "a session needs the mac of the key"
    )
    assert e.server is not None and len(e.server.api.clients) == 0


async def test_a_wrong_key_is_refused_and_logged_and_gives_no_cookie(
    tmp_path: Path, away: None, caplog: pytest.LogCaptureFixture
) -> None:
    e = await served(tmp_path, NETWORK)
    for typed in ("k7m2-x9pq-4hrs", "", "k7m2", "x" * 100):
        answer = await log_in(e, typed)
        assert answer.code in (400, 403) and "Set-Cookie" not in answer.headers, typed
    assert (await e.fetch("/access", method="POST", body="not json")).code == 400
    assert (await e.fetch("/access", method="POST", body="[1]")).code == 400
    assert await refused_at_the_socket(e) == 401
    assert any("wrong access key" in r.getMessage() for r in caplog.records)
    assert KEY not in caplog.text, "the key is not in the log"


async def test_five_wrong_keys_in_a_minute_shut_the_address_out_for_a_while_and_the_right_key_does_not_help_then(
    tmp_path: Path, away: None, caplog: pytest.LogCaptureFixture
) -> None:
    clock = FixedClock()
    e = await served(tmp_path, NETWORK, clock)
    codes = [(await log_in(e, "aaaa-aaaa-aaaa")).code for _ in range(MAX_WRONG)]
    assert codes == [403] * MAX_WRONG
    shut = await log_in(e)
    assert shut.code == 429 and int(shut.headers["Retry-After"]) >= 60 and "Set-Cookie" not in shut.headers
    assert any("shut out" in r.getMessage() for r in caplog.records)
    clock.advance(120)
    assert (await log_in(e)).code == 429
    clock.advance(300)
    assert (await log_in(e)).code == 204, "the wait is over"


async def test_the_right_key_gives_a_session_cookie_that_opens_the_socket_and_the_map_and_is_not_the_key(
    tmp_path: Path, away: None
) -> None:
    e = await served(tmp_path, NETWORK)
    (tmp_path / "basemap.pmtiles").write_bytes(b"0123456789")
    answer = await log_in(e, " K7M2 x9pq-4HRT ")
    assert answer.code == 204
    header = answer.headers["Set-Cookie"]
    assert (
        header.startswith(f"{COOKIE}=") and "HttpOnly" in header and "SameSite=Strict" in header and "Path=/" in header
    )
    assert "expires=" in header.lower() or "max-age=" in header.lower()
    assert "k7m2" not in header and "x9pq" not in header and "4hrt" not in header, "the cookie is not the key"
    cookie = cookie_of(answer)
    assert (await e.fetch("/access", headers={"Cookie": cookie})).code == 204
    assert (await e.fetch("/basemap.pmtiles", headers={"Cookie": cookie, "Range": "bytes=2-4"})).code == 206
    page: WsClient = await e.ws(cookie=cookie)
    await page.expect("hello")
    await page.until(lambda: "config" in page.topics)
    assert page.topics["config"]["values"]["web/key"] == KEY, "a page that is let in sees the key"
    assert e.server is not None and len(e.server.api.clients) == 1


class Request:
    def __init__(self, value: str, protocol: str = "http") -> None:
        from http.cookies import SimpleCookie

        self.cookies = SimpleCookie()
        self.cookies[COOKIE] = value
        self.remote_ip = "192.168.1.30"
        self.headers: dict[str, str] = {}
        self.protocol = protocol


async def test_a_session_is_kept_across_a_restart_and_ends_after_a_year_or_with_a_changed_token() -> None:
    clock = FixedClock()
    config = replace(DEFAULTS, web_network=True, web_key=KEY)
    first = Access(lambda: config, clock)
    token = first.session()
    assert KEY not in token and KEY.replace("-", "") not in token

    again = Access(lambda: config, clock)
    assert again.allowed(Request(token)) is True, "a session is not stored: another Access with the same key knows it"
    assert again.allowed(Request(token[:-1] + ("0" if token[-1] != "0" else "1"))) is False
    assert again.allowed(Request("x" + token)) is False and again.allowed(Request("")) is False
    assert again.allowed(Request("\u00b2.a.b")) is False and again.allowed(Request("9" * 5000 + ".a.b")) is False, (
        "a crafted cookie is refused quietly, not an error"
    )
    assert Access(lambda: replace(config, web_key="aaaa-bbbb-cccc"), clock).allowed(Request(token)) is False, (
        "a new key ends it"
    )
    assert Access(lambda: replace(config, web_network=False), clock).allowed(Request(token)) is False, (
        "and so does switching the network off"
    )
    clock.advance(SESSION_DAYS * 86400 + 1)
    assert again.allowed(Request(token)) is False


async def test_a_session_bought_over_plain_http_does_not_open_the_secure_page_and_one_bought_over_https_does() -> None:
    """A cookie bought over plain http (perhaps read off the network) does not open the secure port
    once https is on: the device logs in there again. Plain http takes both."""
    clock = FixedClock()
    config = replace(DEFAULTS, web_network=True, web_https=True, web_key=KEY)
    access = Access(lambda: config, clock)
    plain, secure = access.session(), access.session(secure=True)
    assert access.allowed(Request(plain, "https")) is False, "bought over http: refused on the secure port"
    assert access.allowed(Request(secure, "https")) is True, "bought over https: taken there"
    assert access.allowed(Request(plain, "http")) is True and access.allowed(Request(secure, "http")) is True, (
        "plain http takes a session of the key as before"
    )
    body, _, mac = plain.rpartition(".")
    assert (
        access.allowed(Request(f"{body}.s.{mac}", "https")) is False
        and access.allowed(Request(f"{body}.x.{mac}", "http")) is False
    ), "the mark is signed: adding it is no session"
    assert access.allowed(Request(secure.replace(".s.", ".t.", 1), "https")) is False


def test_wrong_keys_are_counted_for_each_address_and_forgotten_after_the_minute_or_a_right_key() -> None:
    clock = FixedClock()
    access = Access(lambda: replace(DEFAULTS, web_network=True, web_key=KEY), clock)
    for _ in range(MAX_WRONG - 1):
        assert access.try_key("10.0.0.1", "wrong") is Verdict.WRONG
    assert access.try_key("10.0.0.2", KEY) is Verdict.ACCEPTED, "another address is not held up"
    assert access.try_key("10.0.0.1", KEY) is Verdict.ACCEPTED, "the right key counts as right"
    for _ in range(MAX_WRONG - 1):
        assert access.try_key("10.0.0.1", "wrong") is Verdict.WRONG, "and wipes the count"
    clock.advance(61)
    assert (
        access.try_key("10.0.0.1", "wrong") is Verdict.WRONG and access.try_key("10.0.0.1", KEY) is Verdict.ACCEPTED
    ), "wrong keys of an earlier minute do not add up"
    for _ in range(MAX_WRONG):
        access.try_key("10.0.0.3", "wrong")
    assert access.try_key("10.0.0.3", KEY) is Verdict.BLOCKED and access.try_key("10.0.0.2", KEY) is Verdict.ACCEPTED


def test_an_address_every_visitor_may_share_is_slowed_to_one_try_in_five_seconds_not_shut_out() -> None:
    clock = FixedClock()
    access = Access(lambda: replace(DEFAULTS, web_network=True, web_key=KEY), clock, container=True)
    for _ in range(MAX_WRONG):
        assert access.try_key("172.17.0.1", "wrong", shared=True) is Verdict.WRONG
    assert access.try_key("172.17.0.1", KEY, shared=True) is Verdict.BLOCKED
    assert access.wait_of("172.17.0.1") == SHARED_TRY_EVERY_SEC
    clock.advance(SHARED_TRY_EVERY_SEC)
    assert access.try_key("172.17.0.1", "wrong", shared=True) is Verdict.WRONG
    assert access.try_key("172.17.0.1", KEY, shared=True) is Verdict.BLOCKED
    clock.advance(SHARED_TRY_EVERY_SEC)
    assert access.try_key("172.17.0.1", KEY, shared=True) is Verdict.ACCEPTED, (
        "the owner is in after seconds, not minutes"
    )


def test_an_address_is_shared_in_a_container_unless_a_proxy_named_the_visitor() -> None:
    class Asked:
        def __init__(self, headers: dict[str, str]) -> None:
            self.headers = headers

    for container, proxy, headers, shared in (
        (False, False, {}, False),
        (True, False, {}, True),
        (True, True, {}, True),
        (True, True, {"X-Forwarded-For": "192.168.1.20"}, False),
    ):
        access = Access(lambda proxy=proxy: replace(DEFAULTS, web_proxy=proxy), FixedClock(), container=container)
        assert access.shared_address(Asked(headers)) is shared  # type: ignore[arg-type]


def test_a_key_is_three_groups_of_four_without_look_alike_characters() -> None:
    keys = {new_key() for _ in range(200)}
    assert len(keys) == 200 and all(KEY_FORM.match(k) for k in keys)
    assert not any(c in "".join(keys) for c in "01ilo")


# ---- a new key -----------------------------------------------------------------------------------


async def test_a_new_key_logs_every_device_out_and_leaves_the_one_that_asked_in(tmp_path: Path, away: None) -> None:
    e = await served(tmp_path, NETWORK)
    phone, laptop = cookie_of(await log_in(e)), cookie_of(await log_in(e))
    page = await e.ws(cookie=phone)
    other = await e.ws(cookie=laptop)
    await page.until(lambda: "config" in page.topics)
    assert (await e.fetch("/access/new", method="POST")).code == 401, "not without a login"
    assert KEY == e.ctl.config.web_key
    renewed = await e.fetch("/access/new", method="POST", headers={"Cookie": phone})
    assert renewed.code == 204
    fresh = e.ctl.config.web_key
    assert fresh != KEY and KEY_FORM.match(fresh) and await e.ctl.store.setting("web/key") == fresh
    assert (await e.fetch("/access", headers={"Cookie": phone})).code == 401 and (
        await e.fetch("/access", headers={"Cookie": laptop})
    ).code == 401
    mine = cookie_of(renewed)
    assert (await e.fetch("/access", headers={"Cookie": mine})).code == 204, (
        "the device that asked is given a session of the new key"
    )
    await other.until(lambda: other.closed_with is not None)
    await page.until(lambda: page.closed_with is not None)
    assert other.closed_with is not None and other.closed_with[0] == 1008, "an open socket of the old key is closed"
    assert await refused_at_the_socket(e, cookie=phone) == 401
    assert (await log_in(e, KEY)).code == 403 and (await log_in(e, fresh)).code == 204
    again = await e.ws(cookie=mine)
    await again.expect("hello")


async def test_a_cross_site_post_is_refused(tmp_path: Path, away: None) -> None:
    e = await served(tmp_path, NETWORK)
    assert (
        await e.fetch("/access", method="POST", body=login_body(KEY), headers={"Origin": "http://evil.example"})
    ).code == 403
    right = await e.fetch(
        "/access", method="POST", body=login_body(KEY), headers={"Origin": f"http://127.0.0.1:{e.port}"}
    )
    assert right.code == 204
    assert (
        await e.fetch(
            "/access/new", method="POST", headers={"Cookie": cookie_of(right), "Origin": "http://evil.example"}
        )
    ).code == 403
    assert e.ctl.config.web_key == KEY


# ---- the loopback --------------------------------------------------------------------------------


async def test_this_computer_is_never_asked_for_the_key(tmp_path: Path) -> None:
    e = await served(tmp_path, NETWORK)
    (tmp_path / "basemap.pmtiles").write_bytes(b"0123456789")
    assert (await e.fetch("/access")).code == 204
    assert (await e.fetch("/basemap.pmtiles")).code == 200
    page = await e.ws()
    await page.expect("hello")
    answer = await log_in(e, "wrong")
    assert answer.code == 204 and "Set-Cookie" not in answer.headers, "nothing to log in to"
    renewed = await e.fetch("/access/new", method="POST")
    assert renewed.code == 204 and "Set-Cookie" not in renewed.headers and e.ctl.config.web_key != KEY


PROXY = {**NETWORK, "web/proxy": "true"}


async def test_a_request_through_a_proxy_on_this_computer_is_refused_while_no_proxy_is_set_and_the_log_says_once(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    e = await served(tmp_path, NETWORK)
    for header in ("X-Forwarded-For", "Forwarded", "X-Real-Ip", "X-Forwarded-Host", "X-Forwarded-Proto", "Via"):
        answer = await e.fetch("/access", headers={header: "203.0.113.9"})
        assert answer.code == 403 and b"web/proxy" in answer.body, header
    socket_ = await e.fetch("/ws", headers={"X-Forwarded-For": "203.0.113.9", "Upgrade": "websocket"})
    assert socket_.code == 403, "(the socket too)"
    assert len([r for r in caplog.records if "web/proxy" in r.getMessage()]) == 1
    assert (await e.fetch("/access")).code == 204, "and without one it is this computer"


async def test_with_web_proxy_on_a_proxied_request_is_its_visitor_s_who_logs_in_and_is_shut_out_alone(
    tmp_path: Path,
) -> None:
    e = await served(tmp_path, PROXY)
    for header, value in (
        ("X-Forwarded-For", "203.0.113.9"),
        ("Forwarded", "for=203.0.113.9"),
        ("X-Real-Ip", "203.0.113.9"),
    ):
        assert (await e.fetch("/access", headers={header: value})).code == 401, header
    # (nginx's $proxy_add_x_forwarded_for: what the visitor sent, then the address the proxy saw)
    guesser = {"X-Forwarded-For": "127.0.0.1, 203.0.113.9"}
    for _ in range(MAX_WRONG):
        await e.fetch("/access", method="POST", body=login_body("wrong"), headers=guesser)
    assert (await e.fetch("/access", method="POST", body=login_body(KEY), headers=guesser)).code == 429
    other = {"X-Forwarded-For": "198.51.100.7"}
    answer = await e.fetch("/access", method="POST", body=login_body(KEY), headers=other)
    assert answer.code == 204 and COOKIE in answer.headers["Set-Cookie"], "(the other visitor is not shut out)"
    assert (await e.fetch("/access", headers={**other, "Cookie": cookie_of(answer)})).code == 204
    assert (await e.fetch("/access")).code == 204, "(this computer is still this computer)"


def proxied(headers: list[tuple[str, str]]) -> tornado.httputil.HTTPServerRequest:
    request = tornado.httputil.HTTPServerRequest(
        start_line=tornado.httputil.RequestStartLine("GET", "/", "HTTP/1.1"),
        headers=tornado.httputil.HTTPHeaders({"Host": "127.0.0.1"}),
    )
    for name, value in headers:
        request.headers.add(name, value)
    request.remote_ip = "127.0.0.1"
    return request


@pytest.mark.parametrize(
    ("headers", "visitor"),
    [
        ([("X-Forwarded-For", "203.0.113.9")], "203.0.113.9"),
        ([("X-Forwarded-For", "203.0.113.9:51234")], "203.0.113.9"),
        ([("X-Forwarded-For", "127.0.0.1, 203.0.113.9:51234")], "203.0.113.9"),
        ([("X-Forwarded-For", "2001:db8::1")], "2001:db8::1"),
        ([("X-Forwarded-For", "[2001:db8::1]")], "2001:db8::1"),
        ([("X-Forwarded-For", "[2001:db8::1]:4711")], "2001:db8::1"),
        ([("X-Forwarded-For", "198.51.100.7"), ("X-Forwarded-For", "203.0.113.9")], "203.0.113.9"),
        ([("Forwarded", "for=203.0.113.9")], "203.0.113.9"),
        ([("Forwarded", 'For="[2001:db8:cafe::17]:4711";proto=https')], "2001:db8:cafe::17"),
        ([("Forwarded", "for=198.51.100.7, for=203.0.113.9;by=127.0.0.1")], "203.0.113.9"),
        ([("Forwarded", 'for="203.0.113.9:80"')], "203.0.113.9"),
        ([("X-Real-Ip", "203.0.113.9")], "203.0.113.9"),
        # The visitor's own header beside the one the proxy appended: the proxy's decides, in the fixed order
        ([("Forwarded", "for=198.51.100.7"), ("X-Forwarded-For", "203.0.113.9")], "203.0.113.9"),
        ([("X-Real-Ip", "198.51.100.7"), ("X-Forwarded-For", "203.0.113.9")], "203.0.113.9"),
        ([("X-Real-Ip", "198.51.100.7"), ("Forwarded", "for=203.0.113.9")], "203.0.113.9"),
        # Unreadable: refused, never this computer's address
        ([("X-Forwarded-For", "unknown")], None),
        ([("X-Forwarded-For", "203.0.113.9, _hidden")], None),
        ([("X-Forwarded-For", "")], None),
        ([("X-Forwarded-For", "aprs.example.org")], None),
        ([("X-Forwarded-For", "unknown"), ("X-Real-Ip", "203.0.113.9")], None),
        ([("Forwarded", "for=unknown")], None),
        ([("Forwarded", "proto=https")], None),
        ([("Forwarded", "for=203.0.113.9"), ("Forwarded", "by=127.0.0.1")], None),
        ([("X-Forwarded-Proto", "https")], None),
        ([("X-Forwarded-Host", "aprs.example.org")], None),
        ([("Via", "1.1 proxy")], None),
    ],
)
def test_with_web_proxy_on_one_forwarding_header_names_the_visitor_and_an_unreadable_one_is_refused(
    headers: list[tuple[str, str]], visitor: str | None
) -> None:
    request = proxied(headers)
    assert web_access.believe_proxy(request) is (visitor is not None)
    assert request.remote_ip == (visitor or "127.0.0.1")


async def test_with_web_proxy_on_a_request_whose_visitor_cannot_be_read_is_refused_and_the_log_says_once(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    e = await served(tmp_path, PROXY)
    for headers in ({"X-Forwarded-For": "unknown"}, {"Via": "1.1 proxy"}, {"Forwarded": "for=_hidden"}):
        assert (await e.fetch("/access", headers=headers)).code == 403, headers
    assert len([r for r in caplog.records if "visitor's address" in r.getMessage()]) == 1
    # Port forms of two visitors are two visitors: one shut out leaves the other in
    for _ in range(MAX_WRONG):
        await e.fetch("/access", method="POST", body=login_body("wrong"), headers={"X-Forwarded-For": "203.0.113.9:5"})
    other = {"X-Forwarded-For": "198.51.100.7:6"}
    assert (await e.fetch("/access", method="POST", body=login_body(KEY), headers=other)).code == 204


async def test_a_request_from_the_loopback_is_this_computer_only_when_it_is_addressed_to_this_computer(
    tmp_path: Path,
) -> None:
    e = await served(tmp_path, {**NETWORK, "web/allowed_hosts": "aprs.example.org"})
    for host in (
        f"127.0.0.1:{e.port}",
        f"localhost:{e.port}",
        "localhost",
        f"[::1]:{e.port}",
        f"127.0.0.2:{e.port}",
        f"LOCALHOST.:{e.port}",
    ):
        assert (await e.fetch("/access", headers={"Host": host})).code == 204, host
    for host in (f"aprs.example.org:{e.port}", "aprs.example.org", f"{LAN}:{e.port}", f"[2001:db8::1]:{e.port}"):
        assert (await e.fetch("/access", headers={"Host": host})).code == 401, (
            f"{host}: a proxy on this computer that passes the visitor's Host on"
        )
    with pytest.raises(HTTPClientError) as refused:
        await e.ws(host=f"aprs.example.org:{e.port}")
    assert refused.value.code == 401, "the socket asks for the key too"
    page = await e.ws(host=f"localhost:{e.port}")
    assert (await page.expect("hello"))["local"] is True


def loopback_request(host: str, ip: str = "127.0.0.1", via: bool = False) -> tornado.httputil.HTTPServerRequest:
    headers = {"Host": host, **({"X-Forwarded-For": "203.0.113.9"} if via else {})}
    request = tornado.httputil.HTTPServerRequest(
        start_line=tornado.httputil.RequestStartLine("GET", "/", "HTTP/1.1"),
        headers=tornado.httputil.HTTPHeaders(headers),
    )
    request.remote_ip = ip
    return request


def test_with_the_network_off_a_page_opened_by_another_name_of_this_computer_is_sent_to_this_computer_instead_of_a_key_screen() -> (
    None
):
    target = web_access.this_computer_target
    own = socket.gethostname().lower()
    for host in (f"{own}:7303", f"{own}.local:7303", "aprs.example.org"):
        assert target(loopback_request(host), False, 7303) == "http://127.0.0.1:7303", host
    assert target(loopback_request(f"{own}:7303"), True, 7303) is None, "with the network on the key is let in"
    assert target(loopback_request("127.0.0.1:7303"), False, 7303) is None, "this computer already"
    assert target(loopback_request("localhost:7303"), False, 7303) is None
    assert target(loopback_request(f"{own}:7303", ip=LAN), False, 7303) is None, "not on the loopback"
    assert target(loopback_request(f"{own}:7303"), False, 0) is None, "not listening"
    assert target(loopback_request("aprs.example.org", via=True), False, 7303) is None, (
        "a proxy's visitor is on another computer"
    )


async def test_with_the_network_off_a_device_that_is_not_this_computer_cannot_log_in_whatever_it_types(
    tmp_path: Path, away: None
) -> None:
    e = await served(tmp_path, {"web/key": KEY})
    assert e.ctl.config.web_network is False
    assert (
        (await log_in(e)).code == 403
        and (await e.fetch("/access")).code == 401
        and await refused_at_the_socket(e) == 401
    )


# ---- the switch ----------------------------------------------------------------------------------


def listening_on(e: Env) -> set[str]:
    assert e.server is not None and e.server._server is not None
    return {str(sock.getsockname()[0]) for sock in e.server._server._sockets.values()}


async def wait_for_address(e: Env, address: str) -> None:
    assert e.server is not None
    server = e.server
    await until(lambda: server.address == address)


async def test_the_switch_listens_on_every_interface_and_makes_a_key_the_first_time_and_goes_back_to_the_loopback(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.web")
    e = await served(tmp_path)
    assert e.server is not None
    port = e.port
    assert listening_on(e) == {"127.0.0.1"} and e.server.reach() == [] and e.ctl.config.web_key == ""
    page = await e.ws()
    await page.until(lambda: len(page.of("state")) == len(TOPIC_NAMES))
    assert page.topics["config"]["urls"] == [] and page.topics["config"]["values"]["web/network"] == "false"
    await page.send({"cmd": "set_config", "values": {"web/network": "true"}})
    await wait_for_address(e, "")
    key = e.ctl.config.web_key
    assert KEY_FORM.match(key) and await e.ctl.store.setting("web/key") == key and e.ctl.config.web_network is True
    assert listening_on(e) <= {"0.0.0.0", "::"} and e.port == port, "every interface, on the port the page was on"
    await page.until(lambda: page.topics["config"]["urls"] != [])
    assert page.topics["config"]["urls"] == [
        f"http://{LAN}:{port}/",
        f"http://{socket.gethostname().lower()}.local:{port}/",
    ]
    assert page.topics["config"]["values"]["web/key"] == key
    assert any(
        "network access is on" in r.getMessage() and f"http://{LAN}:{port}/" in r.getMessage() for r in caplog.records
    )
    assert (await e.fetch("/")).code == 200, "the page is still served on the loopback"
    await page.send({"cmd": "set_config", "values": {"web/network": "false"}})
    await wait_for_address(e, "127.0.0.1")
    await page.until(lambda: page.topics["config"]["urls"] == [])
    assert listening_on(e) == {"127.0.0.1"} and e.port == port and e.ctl.config.web_key == key, (
        "the key is kept for the next time"
    )
    await page.send({"cmd": "set_config", "values": {"web/network": "true"}})
    await wait_for_address(e, "")
    assert e.ctl.config.web_key == key, "and it is not made again"
    assert not any("there is no token" in r.getMessage() for r in caplog.records)


async def test_switching_the_network_off_cuts_off_the_devices_that_came_in_by_it(tmp_path: Path, away: None) -> None:
    e = await served(tmp_path, NETWORK)
    cookie = cookie_of(await log_in(e))
    remote = await e.ws(cookie=cookie)
    await remote.until(lambda: len(remote.of("state")) == len(TOPIC_NAMES))
    await remote.send({"cmd": "set_config", "values": {"web/network": "false"}})
    await remote.until(lambda: remote.closed_with is not None)
    assert remote.closed_with is not None and remote.closed_with[0] == 1008
    assert (await e.fetch("/access", headers={"Cookie": cookie})).code == 401 and await refused_at_the_socket(
        e, cookie=cookie
    ) == 401
    assert e.ctl.config.web_network is False


async def test_a_database_with_a_web_bind_that_was_open_comes_up_on_the_network_with_a_key(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    e = await served(tmp_path, {"web/bind": "*"})
    assert e.ctl.config.web_network is True and KEY_FORM.match(e.ctl.config.web_key)
    assert listening_on(e) <= {"0.0.0.0", "::"}
    assert (
        await e.ctl.store.setting("web/network") == "true"
        and await e.ctl.store.setting("web/key") == e.ctl.config.web_key
    )


async def test_the_address_the_page_listens_on_that_is_taken_leaves_the_old_one_listening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    e = await served(tmp_path)
    assert e.server is not None and e.server._server is not None
    real = e.server._bind

    def refuse_all_interfaces(server: object, port: int) -> OSError | None:
        return (
            OSError(98, "Address already in use")
            if e.server is not None and e.server.address == ""
            else real(server, port)
        )  # type: ignore[arg-type]

    monkeypatch.setattr(e.server, "_bind", refuse_all_interfaces)
    page = await e.ws()
    await page.until(lambda: len(page.of("state")) == len(TOPIC_NAMES))
    await page.send({"cmd": "set_config", "values": {"web/network": "true"}})
    await until(lambda: any("cannot listen" in r.getMessage() for r in caplog.records))
    assert e.server.address == "127.0.0.1" and (await e.fetch("/")).code == 200 and listening_on(e) == {"127.0.0.1"}


# ---- names ---------------------------------------------------------------------------------------


async def test_with_the_network_on_the_page_opens_by_the_address_and_the_name_of_this_computer_and_not_by_a_foreign_name(
    tmp_path: Path,
) -> None:
    e = await served(tmp_path, NETWORK)
    name = socket.gethostname().lower()
    for host in (
        f"{LAN}:{e.port}",
        LAN,
        name,
        f"{name}:{e.port}",
        f"{name}.local",
        f"{name}.local:{e.port}",
        "[fe80::1]:7303",
    ):
        assert (await e.fetch("/", headers={"Host": host})).code == 200, host
    for host in ("evil.example", f"{name}.evil.example", "pi.example"):
        assert (await e.fetch("/", headers={"Host": host})).code == 403, host


# ---- what the addresses are ----------------------------------------------------------------------


def test_the_address_of_this_computer_on_the_network_is_the_one_the_system_would_send_from(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake(answer: str, status: int = 0) -> Callable[..., object]:
        class Sock:
            def __init__(self, *args: object) -> None:
                pass

            def __enter__(self) -> "Sock":
                return self

            def __exit__(self, *exc: object) -> None:
                return None

            def connect_ex(self, address: tuple[str, int]) -> int:
                return status

            def getsockname(self) -> tuple[str, int]:
                return answer, 0

        return Sock

    monkeypatch.setattr(addresses.socket, "socket", fake("192.168.1.20"))
    assert addresses.lan_addresses() == ["192.168.1.20"]
    monkeypatch.setattr(addresses.socket, "socket", fake("192.168.1.20", status=101))
    assert addresses.lan_addresses() == [], "no route"
    monkeypatch.setattr(addresses.socket, "socket", fake("127.0.0.1"))
    assert addresses.lan_addresses() == []


async def test_with_the_network_off_the_page_by_the_name_of_this_computer_is_sent_to_127_0_0_1(tmp_path: Path) -> None:
    e = await served(tmp_path, {"web/allowed_hosts": "aprs.example.org"})
    own = socket.gethostname().lower()
    r = await e.fetch("/", headers={"Host": f"{own}:{e.port}"})
    assert r.code == 307 and r.headers["Location"] == f"http://127.0.0.1:{e.port}/"
    assert (
        await e.fetch("/", headers={"Host": f"aprs.example.org:{e.port}", "X-Forwarded-For": "203.0.113.9"})
    ).code == 403, "(a proxy is not set)"
    assert (await e.fetch("/")).code == 200


async def test_with_the_network_off_the_page_listens_where_the_name_of_this_computer_leads_and_sends_it_to_127_0_0_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("neoaprs.web.server.name_loopbacks", _at_127_0_1_1)
    e = await served(tmp_path)
    own = socket.gethostname().lower()
    request = HTTPRequest(f"http://127.0.1.1:{e.port}/", headers={"Host": f"{own}:{e.port}"}, follow_redirects=False)
    try:
        r = await AsyncHTTPClient().fetch(request)
    except HTTPClientError as error:
        assert error.response is not None
        r = error.response
    assert r.code == 307 and r.headers["Location"] == f"http://127.0.0.1:{e.port}/"
    assert listening_on(e) == {"127.0.0.1", "127.0.1.1"}
    page = await e.ws()
    await page.until(lambda: len(page.of("state")) == len(TOPIC_NAMES))
    await page.send({"cmd": "set_config", "values": {"web/network": "true"}})
    await wait_for_address(e, "")
    assert listening_on(e) <= {"0.0.0.0", "::"}
    await page.send({"cmd": "set_config", "values": {"web/network": "false"}})
    await wait_for_address(e, "127.0.0.1")
    assert listening_on(e) == {"127.0.0.1", "127.0.1.1"}, "and again when the network is off again"


def _at_127_0_1_1() -> list[str]:
    return ["127.0.1.1"]


def test_the_loopback_addresses_of_the_own_name_are_read_from_the_hosts_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(server.socket, "gethostname", lambda: "Shack")
    hosts = tmp_path / "hosts"
    hosts.write_text(
        "127.0.0.1\tlocalhost\n127.0.1.1\tshack.lan shack  # Debian\n::1 localhost ip6-localhost\n192.168.1.20 shack\n127.0.2.1 other\n#127.0.3.1 shack\n\n"
    )
    assert name_loopbacks(hosts) == ["127.0.1.1"]
    hosts.write_text("127.0.0.1 localhost shack\n")
    assert name_loopbacks(hosts) == [], "127.0.0.1 is listened on anyway"
    assert name_loopbacks(tmp_path / "none") == []


def test_the_wire_names_every_setting_a_page_of_another_device_may_not_change() -> None:
    from neoaprs.web import configwire, hostwire

    texts = (configwire.SetConfig.__doc__ or "", str(hostwire.Hello.model_fields["local"].description))
    assert all(key in text for key in LOCAL_ONLY for text in texts)
