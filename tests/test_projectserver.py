"""The one switch for all contact with the project's server (neoaprs/projectserver.py, the setting
`update/server`): while it is off no part asks the server anything, at the start, on a timer or on a
press; a 0.42.0 database has it on; a change in force tells the parts that ask."""

import asyncio
import json
import time
import urllib.request
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from neoaprs import projectserver, updatefetch
from neoaprs.chat import CHAT_URL
from neoaprs.clock import utcnow
from neoaprs.config import BY_KEY, DEFAULTS, Config
from neoaprs.services.chat import ChatError, ChatRoom
from neoaprs.services.frequencies import Frequencies
from neoaprs.services.neo import NeoChat, NeoError
from neoaprs.services.registration import Registration, RegistrationError
from neoaprs.services.satellites import Satellites
from neoaprs.services.selfupdate import SelfUpdate, UpdateNowError
from neoaprs.services.skeds import SkedError, Skeds
from neoaprs.services.updatecheck import UpdateCheck
from neoaprs.skeds import SKEDS_URL
from neoaprs.updateasset import RELEASES, url_allowed
from neoaprs.updatedownload import DownloadError, open_url
from neoaprs.updatefetch import Fresh
from neoaprs.versions import UPDATE_URL, InstallInfo, Update
from neoaprs.web.protocol import TOPIC_NAMES
from tests.support.env import Env, until
from tests.support.fakerelease import FakeInstaller, FakeRelease, public

IDENT = "0123456789abcdef0123456789abcdef"
OURS = replace(DEFAULTS, station_call="OH2GBA")


class Asked(Exception):
    """A request was about to be opened."""


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every request any opener is about to send, and every name looked up; none gets out."""
    seen: list[str] = []

    def open_(self: urllib.request.OpenerDirector, request: Any, *args: Any, **kwargs: Any) -> Any:
        seen.append(request.full_url if isinstance(request, urllib.request.Request) else str(request))
        raise Asked(seen[-1])

    def lookup(host: Any, *args: Any, **kwargs: Any) -> Any:
        seen.append(f"lookup {host}")
        raise Asked(host)

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", open_)
    monkeypatch.setattr("socket.getaddrinfo", lookup)
    return seen


async def ident() -> str:
    return IDENT


def test_a_request_is_opened_while_on(opened: list[str]) -> None:
    """The watch of the tests below sees a request: with the switch on the same call gets as far as opening."""
    with pytest.raises(Asked):
        updatefetch.get_answer(UPDATE_URL, "0.1.0", "linux")
    assert opened == [UPDATE_URL]


def test_the_requests_to_the_server_are_not_opened_while_off(opened: list[str]) -> None:
    projectserver.follow(lambda: False)
    assert updatefetch.get_answer(UPDATE_URL, "0.1.0", "linux") is None
    assert updatefetch.get(UPDATE_URL, "0.1.0", "linux", IDENT) is None
    assert updatefetch.get_fresh(CHAT_URL, "0.1.0", "linux", "", "", 1000) is None
    assert updatefetch.post_json(SKEDS_URL, b"{}", "0.1.0", "linux") is None
    assert updatefetch.post_form(SKEDS_URL, {"a": "b"}, {}, "0.1.0", "linux") is None
    assert opened == []


async def test_no_part_asks_the_server_while_off(opened: list[str], tmp_path: Path) -> None:
    projectserver.follow(lambda: False)
    update = UpdateCheck(lambda: OURS, "0.1.0", "linux", updatefetch.fetch, environ={})
    assert await update.check() is None
    assert (await update.check_now()).outcome == "no_answer"
    assert (await update.release_notes("0.1.0"))[0] == []
    await update._round()

    frequencies = Frequencies("0.1.0", "linux", environ={})
    await frequencies.ask()
    frequencies.wanted()

    registration = Registration("0.1.0", "linux", lambda: OURS, ident, lambda: CHAT_URL, environ={})
    with pytest.raises(RegistrationError):
        await registration.register()
    registration.look()

    chat = ChatRoom("0.1.0", "linux", lambda: OURS, ident, environ={}, registration=registration)
    await chat.poll()
    with pytest.raises(ChatError):
        await chat.say("hello")
    assert chat.state == "off"

    skeds = Skeds("0.1.0", "linux", lambda: OURS, ident, environ={}, registration=registration)
    await skeds.ask()
    skeds.wanted()
    now = utcnow()
    with pytest.raises(SkedError):
        await skeds.post(now + timedelta(hours=1), now + timedelta(hours=2), "14.105", "")
    assert skeds.state == "off"

    neo = NeoChat("0.1.0", "linux", ident, environ={}, registration=registration)
    await neo.poll()
    await neo.retry()
    with pytest.raises(NeoError):
        await neo.say("help", "en", {})
    assert neo.state == "off"

    satellites = Satellites(tmp_path, lambda: None, "0.1.0", "linux", environ={})
    await satellites.round()

    assert opened == []


async def test_the_timed_parts_start_and_wait_while_off(opened: list[str]) -> None:
    """Started while off, the parts that ask on a timer are there to ask once the switch is on."""
    on = [False]
    projectserver.follow(lambda: on[0])
    chat = ChatRoom("0.1.0", "linux", lambda: OURS, ident, environ={})
    skeds = Skeds("0.1.0", "linux", lambda: OURS, ident, environ={}, first_sec=3600.0)
    neo = NeoChat("0.1.0", "linux", ident, environ={})
    try:
        for part in (chat, skeds, neo):
            await part.start()
            assert part._tasks, part
        on[0] = True
        assert chat.enabled and skeds.enabled and neo.enabled
    finally:
        for part in (chat, skeds, neo):
            await part.stop()
    assert opened == []


async def test_a_change_of_the_switch_is_seen_once() -> None:
    on = [True]
    projectserver.follow(lambda: on[0])
    asked: list[str] = []

    async def fetch(*_: Any) -> bytes:
        asked.append("asked")
        return b'{"version": "9.9.9", "url": "https://example.org/"}'

    update = UpdateCheck(lambda: OURS, "0.1.0", "linux", fetch, environ={}, first_sec=3600.0)
    await update.start()
    try:
        await update.check()
        assert update.latest is not None
        assert not update.switched()
        on[0] = False
        assert update.switched()
        assert update.latest is None
        assert not update.switched()
        on[0] = True
        assert update.switched()
        await update.stop()
    finally:
        await update.stop()


def test_a_database_of_0_42_0_has_the_switch_on() -> None:
    """No row of update/server: the stored settings of 0.42.0 keep all contact with the server."""
    assert Config.from_data({"update/url": UPDATE_URL, "web/network": "true"}).update_server is True
    assert Config.from_data({"update/server": "false"}).update_server is False
    assert BY_KEY["update/server"].attr == "update_server"
    assert DEFAULTS.to_data()["update/server"] == "true"


async def test_the_daemon_follows_the_setting_in_force(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False, settings={"update/server": "false"})
    await e.start()
    try:
        assert not projectserver.allowed() and e.ctl.updatecheck._server_on is False
        told: list[str] = []
        for name in ("chat", "skeds", "neo", "registration"):
            getattr(e.ctl, name).changed.connect(lambda name=name: told.append(name))
        assert await e.ctl.save_config(replace(e.ctl.config, station_comment="another comment"))
        assert told == []
        assert await e.ctl.save_config(replace(e.ctl.config, update_server=True))
        assert projectserver.allowed() and sorted(set(told)) == ["chat", "neo", "registration", "skeds"]
        assert (await e.ctl.store.settings())["update/server"] == "true"
        e.ctl.updatecheck.latest = Update("9.9.9", "", "")
        told.clear()
        assert await e.ctl.save_config(replace(e.ctl.config, update_server=False))
        assert not projectserver.allowed() and e.ctl.updatecheck.latest is None
        assert sorted(set(told)) == ["chat", "neo", "registration", "skeds"]
    finally:
        await e.stop()


# ---- an answer that lands after the switch went off is dropped


class Late:
    """The switch, and a fetch whose answer waits until the switch has gone off."""

    def __init__(self, answer: object) -> None:
        self.on = [True]
        projectserver.follow(lambda: self.on[0])
        self.answer = answer
        self.gate = asyncio.Event()
        self.asked = 0

    async def fetch(self, *_: Any) -> Any:
        self.asked += 1
        await self.gate.wait()
        return self.answer

    async def off_while_asking(self, asking: Callable[[], Awaitable[Any]]) -> Any:
        task = asyncio.create_task(asking())
        await until(lambda: self.asked > 0)
        self.on[0] = False
        self.gate.set()
        return await task


NEWER = b'{"version": "9.9.9", "url": "https://example.org/"}'


async def test_a_newer_version_named_after_the_switch_went_off_is_not_offered() -> None:
    late = Late(NEWER)
    update = UpdateCheck(lambda: OURS, "0.1.0", "linux", late.fetch, environ={}, first_sec=3600.0)
    await update.start()
    try:
        assert await late.off_while_asking(update.check) is None
        assert update.latest is None
        late.on[0], late.gate, late.asked = True, asyncio.Event(), 0
        assert (await late.off_while_asking(update.check_now)).outcome == "no_answer"
        assert update.latest is None
    finally:
        await update.stop()


async def test_chat_lines_that_land_after_the_switch_went_off_are_not_taken() -> None:
    body = {"v": 1, "lines": [{"id": 1, "at": "2026-12-06T10:00:00Z", "call": "OH2XYZ", "text": "hello"}]}
    late = Late(Fresh(200, json.dumps(body).encode(), "tag"))
    chat = ChatRoom("0.1.0", "linux", lambda: OURS, ident, late.fetch, environ={})
    told: list[object] = []
    chat.fresh.connect(told.append)
    chat.lines_changed.connect(told.append)
    await late.off_while_asking(chat.poll)
    assert chat.lines() == [] and told == [] and chat.state == "off"
    late.answer = None  # a failed read after the switch went off is no unreached server either
    late.on[0], late.gate, late.asked = True, asyncio.Event(), 0
    await late.off_while_asking(chat.poll)
    late.on[0] = True
    assert chat.state != "offline"


async def test_neo_lines_that_land_after_the_switch_went_off_are_not_taken() -> None:
    body = {"v": 1, "lines": [{"id": 1, "at": "2026-12-06T10:00:00Z", "from": "neo", "text": "Hello"}]}
    late = Late(Fresh(200, json.dumps(body).encode(), "tag"))
    neo = NeoChat("0.1.0", "linux", ident, late.fetch, environ={})
    neo._key_value = "f" * 32  # (a chat that has its key)
    told: list[object] = []
    neo.fresh.connect(told.append)
    neo.changed.connect(lambda: told.append("changed"))
    await late.off_while_asking(neo.poll)
    assert neo.lines() == () and told == [] and neo.state == "off"
    late.answer = None
    late.on[0], late.gate, late.asked = True, asyncio.Event(), 0
    await late.off_while_asking(neo.poll)
    late.on[0] = True
    assert neo.state != "offline"


async def test_a_board_read_refused_by_the_switch_leaves_sked_reached_and_turning_it_on_reads_at_once() -> None:
    late = Late(None)  # what the guard makes of a read while off
    skeds = Skeds("0.1.0", "linux", lambda: OURS, ident, late.fetch, environ={}, first_sec=3600.0)
    try:
        await late.off_while_asking(skeds.ask)
        late.on[0] = True
        assert skeds.state != "offline" and skeds._last is None
        # read a minute ago, then off and on again: the board is read at once, not after a quarter of an hour
        skeds._last = time.monotonic() - 60.0
        late.answer, late.gate, late.asked = (404, b""), asyncio.Event(), 0
        late.gate.set()
        skeds.switched_on()
        await until(lambda: late.asked >= 1 and skeds.state == "ok")
    finally:
        await skeds.stop()


async def test_update_now_is_refused_while_the_switch_is_off(tmp_path: Path) -> None:
    release = FakeRelease()
    job = SelfUpdate(
        InstallInfo("appimage", str(tmp_path / "NeoAPRS-0.6.7-x86_64.AppImage")),
        FakeInstaller(tmp_path),
        lambda: "0.7.0",
        (RELEASES, url_allowed),
        release.fetch_sums,
        release.fetch,
        key=public(),
    )
    projectserver.follow(lambda: False)
    with pytest.raises(UpdateNowError):
        job.begin("0.7.0")
    assert release.asked == [] and job.status().state == "idle"
    await job.stop()


def test_the_release_download_is_not_opened_while_off(opened: list[str]) -> None:
    projectserver.follow(lambda: False)
    with pytest.raises(DownloadError):
        open_url(f"{RELEASES}/v0.7.0/SHA256SUMS", url_allowed)
    assert opened == []


async def test_every_open_page_loses_the_newer_version_at_once_when_the_switch_goes_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("neoaprs.web.api.STATUS_EVERY_SEC", 3600.0)  # no regular status: only the switch tells
    e = Env(tmp_path, web=True, radio=False)
    await e.start()
    try:
        pages = [await e.ws(), await e.ws()]
        for page in pages:
            await page.until(lambda page=page: len(page.of("state")) == len(TOPIC_NAMES))
        e.ctl.updatecheck.latest = Update("9.9.9", "https://example.org/", "")
        await pages[0].send({"cmd": "status"})
        await pages[0].until(lambda: pages[0].of("status")[-1]["update"] is not None)
        await pages[0].send({"cmd": "set_config", "values": {"update/server": "false"}})
        for page in pages:
            await page.until(lambda page=page: page.of("status")[-1]["update"] is None)
    finally:
        await e.stop()


# ---- a first run asks nothing until the setup guide has saved a call


def test_the_switch_counts_as_off_until_the_station_is_set_up() -> None:
    set_up = [False]
    projectserver.follow(lambda: True, lambda: set_up[0])
    assert not projectserver.allowed() and projectserver.waits_for_setup()
    set_up[0] = True
    assert projectserver.allowed() and not projectserver.waits_for_setup()
    projectserver.follow(lambda: False, lambda: False)
    assert not projectserver.allowed() and not projectserver.waits_for_setup()


async def test_a_new_station_asks_nothing_until_set_up_and_then_asks_at_once(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False, operator=False)
    await e.start()
    try:
        assert e.ctl.config.station_call == ""
        asked: list[str] = []

        async def fetch(*_: Any) -> bytes:
            asked.append("update")
            return b'{"version": "0.0.1", "url": ""}'

        e.ctl.updatecheck._fetch, e.ctl.updatecheck._environ = fetch, {}  # (the tests' run has the check off)
        assert not projectserver.allowed() and not e.ctl.updatecheck.enabled
        told: list[str] = []
        for name in ("chat", "skeds", "neo", "registration"):
            getattr(e.ctl, name).changed.connect(lambda name=name: told.append(name))
        # what the guide's Finish saves: the call with the switch ticked
        assert await e.ctl.save_config(replace(e.ctl.config, station_call="OH2GBA", update_server=True))
        assert projectserver.allowed()
        await until(lambda: asked == ["update"])
        assert sorted(set(told)) == ["chat", "neo", "registration", "skeds"]
    finally:
        await e.stop()


async def test_a_new_station_that_unticks_the_switch_in_the_guide_never_asks(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False, operator=False)
    await e.start()
    try:
        asked: list[str] = []

        async def fetch(*_: Any) -> bytes:
            asked.append("update")
            return b"{}"

        e.ctl.updatecheck._fetch, e.ctl.updatecheck._environ = fetch, {}
        assert await e.ctl.save_config(replace(e.ctl.config, station_call="OH2GBA", update_server=False))
        assert not projectserver.allowed() and not e.ctl.updatecheck.switched()
        await e.ctl.updatecheck._round()
        assert asked == []
    finally:
        await e.stop()


async def test_a_station_set_up_before_is_on_from_the_start(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False)
    await e.start()
    try:
        assert projectserver.allowed() and e.ctl.updatecheck._server_on is True
    finally:
        await e.stop()
