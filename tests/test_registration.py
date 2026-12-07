"""The registration for Sked and Neo in the daemon (neoaprs/services/registration.py): a write the server
refuses with `register` tells where this installation stands, `register` asks the owner, the state is
asked again at most once a minute while a page shows it, and none of it happens under the switch or with
a server that never asks for it."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from neoaprs.config import Config
from neoaprs.services.chat import ENV_URL, ChatRoom
from neoaprs.services.registration import POLL_SEC, REGISTER_PATH, Registration, RegistrationError
from neoaprs.services.skeds import ENV_URL as SKEDS_ENV_URL
from neoaprs.services.skeds import Skeds
from neoaprs.services.updatecheck import ENV_SWITCH
from neoaprs.updatefetch import fetch_answer, post_board
from tests.support.env import Env, remember_stop, until
from tests.support.fakechat import FakeChat, chat_server
from tests.support.fakeskeds import skeds_server

TOKEN = "0123456789abcdef0123456789abcdef"
SERVER = "https://neo.example/chat.json"


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class Server:
    """register.php as the service sees it: each post kept, answered with `said`."""

    def __init__(self) -> None:
        self.said: dict[str, Any] | None = {"ok": True, "registration": "asked"}
        self.posts: list[tuple[str, dict[str, Any]]] = []

    async def post(self, url: str, body: bytes, version: str, platform: str, most: int) -> tuple[int, bytes] | None:
        self.posts.append((url, json.loads(body)))
        return None if self.said is None else (200, json.dumps(self.said).encode())


def made(server: Server, environ: dict[str, str] | None = None, call: str = "oh2gba-7") -> tuple[Registration, Clock]:
    clock = Clock()
    service = Registration(
        "0.41.0",
        "linux",
        lambda: Config.from_data({"station/call": call}),
        token,
        lambda: SERVER,
        server.post,
        environ={} if environ is None else environ,
        monotonic=clock,
    )
    remember_stop(service.stop)
    return service, clock


async def token() -> str:
    return TOKEN


def test_only_a_refusal_for_the_registration_is_taken_and_a_state_it_does_not_know_is_none() -> None:
    service, _ = made(Server())
    told: list[str | None] = []
    service.changed.connect(lambda: told.append(service.state))
    assert not service.heard({"ok": False, "reason": "closed"}) and service.state is None
    assert service.heard({"ok": False, "reason": "register", "registration": "asked"}) and service.state == "asked"
    assert service.heard({"ok": False, "reason": "register", "registration": "<b>"}) and service.state == "none"
    service.taken()
    service.taken()
    assert told == ["asked", "none", None], "each change once"


async def test_register_asks_with_the_installation_the_call_and_the_version_and_keeps_the_answer() -> None:
    server = Server()
    service, _ = made(server)
    service.heard({"reason": "register", "registration": "none"})
    await service.register()
    assert server.posts == [
        (
            "https://neo.example" + REGISTER_PATH,
            {"installation": TOKEN, "call": "OH2GBA-7", "version": "0.41.0"},
        )
    ]
    assert service.state == "asked"
    for said, state in (("refused", "refused"), ("approved", None), ("asked", "asked"), ("not_needed", None)):
        server.said = {"ok": True, "registration": said}
        await service.register()
        assert service.state == state, said


@pytest.mark.parametrize("said", [None, {"ok": False, "reason": "rate"}, {"ok": True, "registration": "maybe"}])
async def test_a_server_that_does_not_answer_where_we_stand_is_an_error_and_changes_nothing(
    said: dict[str, Any] | None,
) -> None:
    server = Server()
    service, _ = made(server)
    service.heard({"reason": "register", "registration": "none"})
    server.said = said
    with pytest.raises(RegistrationError) as e:
        await service.register()
    assert e.value.code == "registration.unreachable" and service.state == "none"


async def test_while_asked_a_look_asks_the_state_at_most_once_a_minute_and_an_approval_clears_it() -> None:
    server = Server()
    service, clock = made(server)
    service.look()
    assert server.posts == [], "nothing is waiting"
    service.heard({"reason": "register", "registration": "asked"})
    service.look()
    service.look()
    await until(lambda: len(server.posts) == 1 and not len(service._tasks))
    assert server.posts[0][1] == {"action": "state", "installation": TOKEN}
    clock.now += POLL_SEC - 1
    service.look()
    assert len(server.posts) == 1
    clock.now += 1
    server.said = {"ok": True, "registration": "approved"}
    service.look()
    await until(lambda: service.state is None)
    clock.now += POLL_SEC
    service.look()
    assert len(server.posts) == 2, "nothing waits any longer"


async def test_a_register_counts_as_the_last_ask_for_the_pace() -> None:
    server = Server()
    service, clock = made(server)
    await service.register()
    service.look()
    clock.now += POLL_SEC
    service.look()
    await until(lambda: len(server.posts) == 2)


async def test_under_the_switch_nothing_is_asked_or_told() -> None:
    server = Server()
    service, clock = made(server, {ENV_SWITCH: "0"})
    assert not service.heard({"reason": "register", "registration": "asked"}) and service.state is None
    with pytest.raises(RegistrationError):
        await service.register()
    clock.now += POLL_SEC
    service.look()
    assert server.posts == []


def room(server: FakeChat, registration: Registration) -> ChatRoom:
    made = ChatRoom(
        "0.41.0",
        "linux",
        lambda: Config.from_data({"station/call": "OH2GBA"}),
        token,
        environ={ENV_URL: server.url},
        draw=lambda low, high: 0.0,
        registration=registration,
    )
    remember_stop(made.stop)
    return made


def on_server(server: FakeChat) -> Registration:
    service = Registration(
        "0.41.0",
        "linux",
        lambda: Config.from_data({"station/call": "OH2GBA"}),
        token,
        lambda: server.url,
        environ={},
    )
    remember_stop(service.stop)
    return service


async def test_a_line_of_an_installation_not_approved_is_refused_and_says_so_until_the_owner_approves() -> None:
    server = await chat_server()
    registration = on_server(server)
    chat = room(server, registration)
    await chat.say("before")
    assert registration.state is None and server.registrar.asks == []
    server.registrar.required = True
    with pytest.raises(RegistrationError) as e:
        await chat.say("hello")
    assert e.value.code == "registration.needed" and registration.state == "none"
    await registration.register()
    assert registration.state == "asked" and server.registrar.states == {TOKEN: "asked"}
    with pytest.raises(RegistrationError):
        await chat.say("hello")
    server.registrar.states[TOKEN] = "approved"
    assert [line.text for line in chat.lines()] == ["before"], "nothing was sent by itself"
    await chat.say("hello")
    assert registration.state is None and [line.text for line in chat.lines()] == ["before", "hello"]


async def test_another_refusal_and_a_server_that_never_asks_leave_the_registration_alone() -> None:
    server = await chat_server()
    registration = on_server(server)
    chat = room(server, registration)
    server.refuse = ("closed", 403)
    with pytest.raises(Exception) as e:
        await chat.say("hello")
    assert getattr(e.value, "code", "") == "chat.closed" and registration.state is None


async def test_a_sked_of_an_installation_not_approved_is_refused_and_one_approved_is_posted() -> None:
    chat = await chat_server()
    board = await skeds_server()
    board.registrar = chat.registrar
    registration = on_server(chat)
    when = datetime.now(UTC).replace(microsecond=0) + timedelta(hours=1)
    skeds = Skeds(
        "0.41.0",
        "linux",
        lambda: Config.from_data({"station/call": "OH2GBA"}),
        token,
        fetch_answer,
        post_board,
        environ={SKEDS_ENV_URL: board.url},
        registration=registration,
    )
    remember_stop(skeds.stop)
    chat.registrar.required = True
    with pytest.raises(RegistrationError) as e:
        await skeds.post(when, when + timedelta(hours=1), "7.0541 MHz USB", "")
    assert e.value.code == "registration.needed" and registration.state == "none" and board.rows is None
    chat.registrar.states[TOKEN] = "refused"
    with pytest.raises(RegistrationError):
        await skeds.post(when, when + timedelta(hours=1), "7.0541 MHz USB", "")
    assert registration.state == "refused"
    chat.registrar.states[TOKEN] = "approved"
    await skeds.post(when, when + timedelta(hours=1), "7.0541 MHz USB", "")
    assert registration.state is None and len(board.rows or []) == 1


async def test_the_page_sees_the_state_in_the_three_topics_and_registers_with_the_command(tmp_path: Path) -> None:
    server = await chat_server()
    e = Env(tmp_path / "data", web=True)
    await e.start()
    e.ctl.chat._environ = {ENV_URL: server.url}
    e.ctl.registration._environ = {}
    clock = e.ctl.registration._monotonic = Clock()
    page = await e.ws()
    for topic in ("chat", "skeds", "neo"):
        await page.expect("state", topic)
    assert all("registration" not in page.topics[topic] for topic in ("chat", "skeds", "neo"))
    server.registrar.required = True
    await page.send({"cmd": "chat_say", "text": "hello"})
    error = await page.expect("error")
    assert (error["cmd"], error["code"]) == ("chat_say", "registration.needed")
    await page.until(lambda: all(page.topics[t].get("registration") == "none" for t in ("chat", "skeds", "neo")))
    await page.send({"cmd": "register"})
    await page.until(lambda: page.topics["neo"].get("registration") == "asked")
    assert server.registrar.asks[-1]["call"] == "OH2GBA"
    server.registrar.states = dict.fromkeys(server.registrar.states, "approved")
    clock.now += POLL_SEC
    await page.send({"cmd": "registration_look"})
    await page.until(lambda: all("registration" not in page.topics[t] for t in ("chat", "skeds", "neo")))
    await e.stop()


async def test_without_a_call_register_is_refused_by_the_interlocks_reason(tmp_path: Path) -> None:
    server = await chat_server()
    e = Env(tmp_path / "data", web=True, settings={"station/call": ""})
    await e.start()
    e.ctl.registration._environ = {}
    page = await e.ws()
    await page.send({"cmd": "register"})
    error = await page.expect("error")
    assert (error["cmd"], error["code"]) == ("register", "transmit.call") and server.registrar.asks == []
    await e.stop()
