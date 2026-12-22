"""Neo in the daemon (neoaprs/neo.py, neoaprs/services/neo.py): the chat file held to its rules, the
reading (with the id and the chat's key in headers, only once there is a chat: fast after a line, hourly for good,
at a look), and a line said from every state the server can be in: it answers, gives the fixed reply, queues, takes
the line later, refuses it, or is down."""

import asyncio
import hashlib
import io
import json
import re
import zipfile
from datetime import UTC, datetime
from typing import Any

import pytest

from neoaprs.config import NEO_KEY
from neoaprs.neo import MAX_LOGS, chat_of, digest_of, line_of
from neoaprs.services.alerts import neo_environment
from neoaprs.config import Config
from neoaprs.services.registration import Registration, RegistrationError
from neoaprs.services.neo import FAST_FOR_SEC, FAST_SEC, RETRY_SEC, SLOW_SEC, NeoChat, NeoError
from neoaprs.services.updatecheck import ENV_SWITCH
from neoaprs.updatefetch import Fresh
from neoaprs.web.neowire import NeoState
from tests.support.env import remember_stop, until
from tests.support.fakeregister import FakeRegistrar


IDENT = "0123456789abcdef0123456789abcdef"
KEY = "fedcba9876543210fedcba9876543210"
AT = "2026-12-06T10:00:00Z"


def state_of(chat: NeoChat) -> dict[str, Any]:
    return NeoState.of(chat.state, chat.can_say, chat.lines(), chat.pending())


def user(ident: int, text: str = "How do I set my call?", state: str = "queued") -> dict[str, Any]:
    return {"id": ident, "at": AT, "from": "user", "text": text, "state": state}


def neo(ident: int, text: str = "", code: str = "") -> dict[str, Any]:
    return {"id": ident, "at": AT, "from": "neo", **({"code": code} if code else {"text": text})}


class Kept:
    """The rows of the settings table that the chat keeps."""

    def __init__(self, rows: dict[str, str]) -> None:
        self.rows = rows

    async def setting(self, key: str) -> str | None:
        return self.rows.get(key)

    async def put_settings(self, data: dict[str, str]) -> bool:
        self.rows.update(data)
        return True


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class Server:
    """The project's server as the daemon sees it: the chat file and say.php."""

    def __init__(self) -> None:
        self.chat: dict[str, Any] | None = None
        self.etag = ""
        self.down = False
        self.fetched: list[tuple[str, str]] = []
        self.headers: list[dict[str, str]] = []
        self.posted: list[tuple[str, dict[str, str], dict[str, tuple[str, bytes]]]] = []
        self.answer: tuple[int, dict[str, Any]] | None = None
        self.registrar = FakeRegistrar()
        self.refuse_key = False
        self.young = False

    async def fetch(
        self, url: str, version: str, platform: str, etag: str, modified: str, most: int, headers: dict[str, str]
    ) -> Fresh | None:
        self.fetched.append((url, etag))
        self.headers.append(dict(headers))
        if self.down:
            return None
        if self.refuse_key:
            return Fresh(403, json.dumps({"ok": False, "reason": "key"}).encode())
        if self.young:
            return Fresh(403, json.dumps({"ok": False, "reason": "young"}).encode())
        if self.chat is None:
            return Fresh(404)
        body = json.dumps(self.chat).encode()
        tag = hashlib.sha1(body).hexdigest()
        return Fresh(304) if etag == tag else Fresh(200, body, tag)

    async def post(
        self, url: str, fields: dict[str, str], files: dict[str, tuple[str, bytes]], version: str, platform: str
    ) -> tuple[int, bytes] | None:
        self.posted.append((url, fields, files))
        if self.down:
            return None
        if self.refuse_key:
            return 403, json.dumps({"ok": False, "reason": "key"}).encode()
        if self.answer is not None:
            return self.answer[0], json.dumps(self.answer[1]).encode()
        if (refused := self.registrar.write(fields["id"])) is not None:
            return refused[0], json.dumps(refused[1]).encode()
        lines = (self.chat or {"lines": []})["lines"] + [
            user(len((self.chat or {"lines": []})["lines"]) + 1, fields["text"])
        ]
        self.chat = {"v": 1, "lines": lines}
        return 200, json.dumps({"ok": True, "state": "queued", "line": len(lines)}).encode()


class Neo:
    def __init__(
        self, server: Server, ident: str | None = IDENT, environ: dict[str, str] | None = None, **more: Any
    ) -> None:
        self.server, self.ident, self.clock = server, ident, Clock()
        self.service = NeoChat(
            "0.40.0",
            "linux",
            self.install_id,
            server.fetch,
            server.post,
            environ={} if environ is None else environ,
            monotonic=self.clock,
            draw=lambda low, high: 0.0,
            now=lambda: datetime(2026, 12, 6, 10, 0, tzinfo=UTC),
            **more,
        )
        self.service.report = self.report
        self.reports: list[dict[str, Any]] = []
        self.fresh: list[list[str]] = []
        self.service.fresh.connect(lambda lines: self.fresh.append([x.text or x.code for x in lines]))
        remember_stop(self.service.stop)

    async def install_id(self) -> str | None:
        return self.ident

    async def report(self, page: dict[str, Any]) -> tuple[str, tuple[str, bytes] | None]:
        self.reports.append(page)
        return "LOGS", ("neoaprs-support.zip", b"PK\x03\x04zip")

    def rows(self) -> list[tuple[int, str, str, str]]:
        state = NeoState.model_validate(state_of(self.service))
        return [(row.id, row.sender, row.text or row.code, row.state) for row in state.lines]


def test_a_line_is_held_to_the_rules_and_a_bad_one_dropped_alone() -> None:
    good = [user(1), neo(2, "Open Settings.\n\n\n\nThen Radio."), neo(3, code="received")]
    bad = [
        user(4, state="lost"),
        neo(5, code="other"),
        {"id": 0, "at": AT, "from": "neo", "text": "x"},
        {"id": 6, "at": "yesterday", "from": "neo", "text": "x"},
        {"id": 7, "at": AT, "from": "else", "text": "x"},
        user(8, text="​⁠"),
        "line",
    ]
    lines = chat_of({"v": 1, "lines": good + bad})
    assert lines is not None
    assert [(x.id, x.sender, x.text, x.code, x.state) for x in lines] == [
        (1, "user", "How do I set my call?", "", "queued"),
        (2, "neo", "Open Settings.\n\nThen Radio.", "", "done"),
        (3, "neo", "", "received", "done"),
    ]
    assert chat_of({"v": 2, "lines": []}) is None and chat_of([]) is None
    assert line_of(neo(9, "<b>x</b>\x07")) is not None and line_of(neo(9, "<b>x</b>\x07")).text == "<b>x</b>"  # type: ignore[union-attr]


def test_a_line_the_owner_wrote_carries_his_call_to_the_page_and_a_by_that_is_no_call_is_neos_own() -> None:
    lines = chat_of(
        {
            "v": 1,
            "lines": [
                user(1, state="done"),
                {**neo(2, "I will look at it tonight."), "by": "OH2GBA"},
                {**neo(3, "Also Neo"), "by": "<b>"},
                {**neo(4, "Also Neo"), "by": 5},
                {**neo(5, "Also Neo"), "by": "oh2gba"},
                {**neo(6, code="received"), "by": "OH2GBA"},
                {**user(7, state="done"), "by": "OH2GBA"},
                neo(8, "Neo again"),
            ],
        }
    )
    assert lines is not None
    assert [(x.id, x.sender, x.by) for x in lines] == [
        (1, "user", ""),
        (2, "neo", "OH2GBA"),
        (3, "neo", ""),
        (4, "neo", ""),
        (5, "neo", ""),
        (6, "neo", ""),
        (7, "user", ""),
        (8, "neo", ""),
    ]
    rows = NeoState.model_validate(NeoState.of("ok", True, lines, [])).lines
    assert [(row.sender, row.by) for row in rows][:3] == [("user", ""), ("neo", "OH2GBA"), ("neo", "")]
    assert neo_environment(list(lines[1:2]), {})["NEOAPRS_FROM"] == "OH2GBA", "the alert names him"
    assert neo_environment(list(lines[-1:]), {})["NEOAPRS_FROM"] == "Neo"


def test_the_logs_that_go_with_a_line_are_the_ends_of_the_bundles_members() -> None:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as made:
        made.writestr("summary.txt", "SUMMARY")
        made.writestr("packets.txt", "old packet\n" * 5000 + "NEWEST PACKET")
        made.writestr("logs/neoaprs.log", "x" * 100_000 + "LAST LOG LINE")
        made.writestr("settings.json", "{}")
    text = digest_of(data.getvalue())
    assert "=== summary.txt\nSUMMARY" in text and "NEWEST PACKET" in text and text.endswith("LAST LOG LINE")
    assert "settings.json" not in text and len(text.encode()) <= MAX_LOGS
    assert digest_of(b"not a zip") == ""


def test_the_summary_and_the_check_go_with_a_line_whole_however_long_the_rest_is() -> None:
    data = io.BytesIO()
    summary, doctor = "NeoAPRS 0.44.1\n" + "ä radio\n" * 1500, "FIRST CHECK\n" + "ok\n" * 4000
    with zipfile.ZipFile(data, "w") as made:
        made.writestr("summary.txt", summary)
        made.writestr("doctor.txt", doctor)
        made.writestr("packets.txt", "päcket\n" * 5000)
        made.writestr("logs/neoaprs.log", "ö" * 100_000 + "LAST LOG LINE")
    text = digest_of(data.getvalue())
    assert text.startswith(f"=== summary.txt\n{summary}\n\n=== doctor.txt\n{doctor}\n\n=== packets.txt\n")
    assert text.endswith("LAST LOG LINE") and MAX_LOGS - 8 <= len(text.encode()) <= MAX_LOGS


async def test_a_line_goes_with_the_id_the_language_and_the_logs_and_the_answer_comes_in_the_fast_reads() -> None:
    server = Server()
    me = Neo(server)
    await me.service.start()
    await me.service.poll()
    assert me.service.state == "ok" and me.rows() == [] and server.fetched == [], "no chat yet: nothing is read"
    await me.service.say("How do I set my call?", "fi", {"tab": "messages"})
    [(url, fields, files)] = server.posted
    assert url == "https://neo.oh2gba.eu/neo/say.php"
    key = fields["chat"]
    assert re.fullmatch("[0-9a-f]{32}", key) and key != IDENT
    assert fields == {
        "id": IDENT,
        "chat": key,
        "version": "0.40.0",
        "platform": "linux",
        "lang": "fi",
        "text": "How do I set my call?",
        "logs": "LOGS",
    }
    assert files == {"bundle": ("neoaprs-support.zip", b"PK\x03\x04zip")} and me.reports == [{"tab": "messages"}]
    assert me.rows() == [(1, "user", "How do I set my call?", "queued")]
    assert me.service.wait_sec() == FAST_SEC
    server.chat = {"v": 1, "lines": [user(1, state="working")]}
    await me.service.poll()
    assert me.rows()[-1][3] == "working"
    server.chat = {"v": 1, "lines": [user(1, state="done"), neo(2, "Settings, Station.")]}
    await me.service.poll()
    assert me.rows() == [(1, "user", "How do I set my call?", "done"), (2, "neo", "Settings, Station.", "done")]
    assert me.fresh == [["Settings, Station."]], "a reply is told"
    assert server.fetched[-1][0] == "https://neo.oh2gba.eu/neo/read.php", "nothing of the id or the key in the address"
    assert server.headers[-1] == {"X-NeoAPRS-Id": IDENT, "X-NeoAPRS-Chat": key}
    await me.service.poll()
    assert server.fetched[-1][1] != "", "asked with the fingerprint of the last answer"
    me.clock.now += FAST_FOR_SEC
    assert me.service.wait_sec() == SLOW_SEC, "then once an hour, for good"


async def test_the_fixed_reply_and_the_update_line_come_as_codes() -> None:
    server = Server()
    server.chat = {
        "v": 1,
        "lines": [user(1, state="done"), neo(2, code="received"), user(3, state="done"), neo(4, code="update")],
    }
    me = Neo(server, memory=Kept({NEO_KEY: KEY}))
    await me.service.start()
    await me.service.poll()
    assert [row[2] for row in me.rows()] == ["How do I set my call?", "received", "How do I set my call?", "update"]
    assert me.fresh == [], "what the first read after the start brings is not told"


async def test_an_installation_that_never_wrote_reads_nothing_until_the_update_check_says_a_chat_waits() -> None:
    server = Server()
    kept = Kept({})
    me = Neo(server, memory=kept)
    await me.service.start()
    me.service.look()
    await me.service.poll()
    assert server.fetched == [] and me.service.state == "ok" and kept.rows == {}, "no chat, no key, no read"
    server.chat = {"v": 1, "lines": [neo(1, "Hello from the project.")]}
    me.service.told()
    await until(lambda: me.rows() == [(1, "neo", "Hello from the project.", "done")])  # read at once
    key = kept.rows[NEO_KEY]
    assert re.fullmatch("[0-9a-f]{32}", key), "the key is made and kept"
    assert server.headers[-1] == {"X-NeoAPRS-Id": IDENT, "X-NeoAPRS-Chat": key}
    assert me.service.wait_sec() == SLOW_SEC, "then hourly, as one that wrote"
    again = Neo(server, memory=kept)
    await again.service.start()
    again.service.told()
    await again.service.poll()
    assert kept.rows[NEO_KEY] == key and server.headers[-1]["X-NeoAPRS-Chat"] == key, "after a restart the same key"


async def test_a_chat_kept_for_another_key_is_the_state_key_and_not_asked_again_until_a_restart() -> None:
    server = Server()
    kept = Kept({NEO_KEY: KEY})
    me = Neo(server, memory=kept)
    await me.service.start()
    server.refuse_key = True
    await me.service.poll()
    assert me.service.state == "key" and not me.service.can_say and me.rows() == []
    await me.service.poll()
    assert len(server.fetched) == 1, "read once, not for ever"
    with pytest.raises(NeoError):
        await me.service.say("Hello?", "en", {})
    again = Neo(server, memory=kept)
    await again.service.start()
    server.refuse_key = False
    await again.service.poll()
    assert again.service.state == "ok" and server.headers[-1]["X-NeoAPRS-Chat"] == KEY, "a restart tries the key again"


async def test_a_read_refused_while_the_id_is_young_is_offline_and_read_again() -> None:
    server = Server()
    me = Neo(server, memory=Kept({NEO_KEY: KEY}))
    await me.service.start()
    server.young = True
    await me.service.poll()
    assert me.service.state == "offline" and me.service.can_say
    server.young = False
    await me.service.poll()
    assert me.service.state == "ok" and len(server.fetched) == 2


async def test_a_line_the_server_refuses_for_another_key_stays_sent_and_is_not_posted_again() -> None:
    server = Server()
    me = Neo(server, memory=Kept({NEO_KEY: KEY}))
    await me.service.start()
    server.refuse_key = True
    await me.service.say("Is my chat there?", "en", {})
    assert me.service.state == "key" and me.rows() == [(-1, "user", "Is my chat there?", "sent")]
    me.clock.now += RETRY_SEC * 100
    await me.service.retry()
    await me.service.poll()
    assert len(server.posted) == 1 and server.fetched == []


class Refusing(Kept):
    """A database that takes no write."""

    async def put_settings(self, data: dict[str, str]) -> bool:
        return False


async def test_a_key_the_database_did_not_take_is_never_sent_and_the_line_goes_without_one() -> None:
    server = Server()
    kept = Refusing({})
    me = Neo(server, memory=kept)
    await me.service.start()
    await me.service.say("Hello Neo", "en", {})
    ((_, fields, _),) = server.posted
    assert "chat" not in fields and kept.rows == {}
    assert all("X-NeoAPRS-Chat" not in said for said in server.headers), "no read with a key that is not kept"


async def test_a_server_that_is_down_leaves_the_line_sent_and_it_is_posted_again_each_minute() -> None:
    server = Server()
    server.down = True
    me = Neo(server)
    await me.service.start()
    await me.service.say("Is anyone there?", "en", {})
    assert me.rows() == [(-1, "user", "Is anyone there?", "sent")]
    await me.service.poll()
    assert me.service.state == "offline" and me.rows()[-1][3] == "sent", "nothing shown but the state staying Sent"
    assert me.service.wait_sec() == RETRY_SEC
    await me.service.retry()
    assert len(server.posted) == 1, "not before the minute"
    me.clock.now += RETRY_SEC
    server.down = False
    await me.service.retry()
    assert len(server.posted) == 2 and me.reports == [{}], "the same logs go again"
    assert me.rows() == [(1, "user", "Is anyone there?", "queued")]


@pytest.mark.parametrize("reason", ["young", "unknown", "rate", "storage"])
async def test_a_line_the_server_takes_later_waits_here_as_sent(reason: str) -> None:
    server = Server()
    server.answer = (403 if reason in ("young", "unknown") else 429, {"ok": False, "reason": reason})
    me = Neo(server)
    await me.service.start()
    await me.service.say("hi", "en", {})
    assert me.rows() == [(-1, "user", "hi", "sent")]
    server.answer = None
    me.clock.now += RETRY_SEC
    await me.service.retry()
    assert me.rows() == [(1, "user", "hi", "queued")]


async def test_a_waiting_line_that_meets_the_day_limit_on_a_retry_waits_on_and_goes_later() -> None:
    server = Server()
    server.down = True
    me = Neo(server)
    await me.service.start()
    await me.service.say("written offline", "en", {})
    server.down = False
    server.answer = (429, {"ok": False, "reason": "day"})
    me.clock.now += RETRY_SEC
    await me.service.retry()
    assert me.rows() == [(-1, "user", "written offline", "sent")] and not me.service.pending()[0].stuck
    server.answer = None
    me.clock.now += RETRY_SEC * 2
    await me.service.retry()
    assert me.rows() == [(1, "user", "written offline", "queued")]


async def test_only_the_day_limit_refuses_a_line_with_a_code_and_any_other_refusal_stays_sent() -> None:
    server = Server()
    me = Neo(server)
    await me.service.start()
    server.answer = (429, {"ok": False, "reason": "day"})
    with pytest.raises(NeoError) as e:
        await me.service.say("one more", "en", {})
    assert e.value.code == "neo.day" and me.rows() == []
    server.answer = (400, {"ok": False, "reason": "bad_request"})
    await me.service.say("odd", "en", {})
    assert me.rows() == [(-2, "user", "odd", "sent")]
    server.answer = (403, {"ok": False, "reason": "blocked"})
    await me.service.say("let me in", "en", {})
    me.clock.now += RETRY_SEC * 10
    await me.service.retry()
    assert len(server.posted) == 3 and me.rows() == [(-2, "user", "odd", "sent"), (-3, "user", "let me in", "sent")]


@pytest.mark.parametrize("why", ["no id", "switch off"])
async def test_a_copy_with_no_installation_id_reads_and_says_nothing(why: str) -> None:
    server = Server()
    me = Neo(server, ident=None) if why == "no id" else Neo(server, environ={ENV_SWITCH: "0"})
    await me.service.start()
    await me.service.poll()
    state = state_of(me.service)
    assert (state["state"], state["can_say"], state["lines"]) == ("off", False, [])
    with pytest.raises(NeoError) as e:
        await me.service.say("hello", "en", {})
    assert e.value.code == "neo.off" and server.fetched == [] and server.posted == []


@pytest.mark.expects_errors
async def test_logs_that_cannot_be_made_do_not_keep_the_line_back() -> None:
    server = Server()
    me = Neo(server)

    async def broken(page: dict[str, Any]) -> tuple[str, tuple[str, bytes] | None]:
        raise OSError("disk full")

    me.service.report = broken
    await me.service.start()
    await me.service.say("hi", "en", {})
    [(_, fields, files)] = server.posted
    assert fields["logs"] == "" and files == {}


async def test_the_answer_to_a_line_is_short_and_the_chat_is_read_by_its_own_file_however_long() -> None:
    server = Server()
    server.chat = {"v": 1, "lines": [user(n, "x" * 900, state="done") for n in range(1, 60)]}
    me = Neo(server)
    await me.service.start()
    await me.service.say("One more", "en", {})
    assert me.service.pending() == [] and me.rows()[-1] == (60, "user", "One more", "queued")


async def test_a_line_waiting_while_the_id_goes_away_waits_its_time_and_the_loop_does_not_spin() -> None:
    server = Server()
    server.answer = (403, {"ok": False, "reason": "young"})
    me = Neo(server)
    await me.service.start()
    await me.service.say("hi", "en", {})
    me.ident = None
    me.clock.now += RETRY_SEC
    await me.service.retry()
    assert me.service.wait_sec() > 0


async def test_a_retry_while_the_first_post_is_on_its_way_posts_the_line_once() -> None:
    server = Server()
    me = Neo(server)
    gate = asyncio.Event()
    posts = server.post

    async def slow(*args: Any) -> tuple[int, bytes] | None:
        await gate.wait()
        return await posts(*args)

    async def install_id() -> str | None:
        await asyncio.sleep(0)  # (the id is read from the database)
        return IDENT

    me.service._send = slow
    me.service._install_id = install_id
    await me.service.start()
    saying = asyncio.ensure_future(me.service.say("hi", "en", {}))
    while not me.service.pending():
        await asyncio.sleep(0)
    # (the retry runs at once, while the first post waits for the id)
    again = asyncio.eager_task_factory(asyncio.get_running_loop(), me.service.retry())
    await asyncio.sleep(0)
    gate.set()
    await asyncio.gather(saying, again)
    assert len(server.posted) == 1 and me.service.pending() == []


async def test_two_reads_at_once_never_step_the_chat_back_and_a_reply_is_told_once() -> None:
    server = Server()
    server.chat = {"v": 1, "lines": [user(1, state="done"), neo(2, "Old.")]}
    me = Neo(server, memory=Kept({NEO_KEY: KEY}))
    await me.service.start()
    await me.service.poll()
    gate = asyncio.Event()
    reads = server.fetch

    held: list[bool] = []

    async def slow(*args: Any) -> Fresh | None:
        answer = await reads(*args)  # (the server's chat as it was when asked)
        if not held:  # (only the first answer is slow on its way)
            held.append(True)
            await gate.wait()
        return answer

    me.service._fetch = slow
    server.chat = {"v": 1, "lines": [user(1, state="done"), neo(2, "Old."), user(3)]}
    first = asyncio.ensure_future(me.service.poll())
    await asyncio.sleep(0)
    server.chat = {"v": 1, "lines": [user(1, state="done"), neo(2, "Old."), user(3, state="done"), neo(4, "New.")]}
    second = asyncio.ensure_future(me.service.poll())
    for _ in range(3):
        await asyncio.sleep(0)
    gate.set()
    await asyncio.gather(first, second)
    await me.service.poll()
    assert [row[2] for row in me.rows()][-1] == "New." and me.fresh == [["New."]]


async def test_a_line_the_server_keeps_refusing_for_later_is_posted_less_and_less_often_with_the_support_file_once() -> (
    None
):
    server = Server()
    server.answer = (403, {"ok": False, "reason": "unknown"})
    me = Neo(server)
    await me.service.start()
    await me.service.say("hi", "en", {})
    waits = []
    for _ in range(8):
        waits.append(me.service.wait_sec())
        me.clock.now += me.service.wait_sec()
        await me.service.retry()
    assert waits == [60.0, 120.0, 240.0, 480.0, 960.0, 1920.0, 3600.0, 3600.0]
    assert [bool(files) for _, _, files in server.posted] == [True] + [False] * 8


async def test_a_support_file_larger_than_the_server_takes_stays_back_and_the_logs_go() -> None:
    server = Server()
    me = Neo(server)

    async def big(page: dict[str, Any]) -> tuple[str, tuple[str, bytes] | None]:
        return "LOGS", ("neoaprs-support.zip", b"PK\x03\x04" + b"x" * (10 * 1024 * 1024))

    me.service.report = big
    await me.service.start()
    await me.service.say("hi", "en", {})
    [(_, fields, files)] = server.posted
    assert fields["logs"] == "LOGS" and files == {}


async def test_a_line_of_an_installation_not_approved_goes_back_to_the_box_and_a_waiting_one_stays_sent() -> None:
    server = Server()
    registration = Registration(
        "0.40.0", "linux", lambda: Config.from_data({}), lambda: _ident(), lambda: "", environ={}
    )
    me = Neo(server, registration=registration)
    await me.service.start()
    server.answer = (403, {"ok": False, "reason": "young"})
    await me.service.say("waiting", "en", {})
    server.answer = None
    server.registrar.required = True
    with pytest.raises(RegistrationError) as e:
        await me.service.say("hello", "en", {})
    assert e.value.code == "registration.needed" and registration.state == "none"
    assert me.rows() == [(-1, "user", "waiting", "sent")], "the new line is not kept: the page keeps it in its box"
    chat = me.service
    told = NeoState.of(chat.state, chat.can_say, chat.lines(), chat.pending(), registration.state)
    assert NeoState.model_validate(told).registration == "none"
    me.clock.now += RETRY_SEC * 10
    await me.service.retry()
    await me.service.retry()
    assert len(server.posted) == 3 and me.rows() == [(-1, "user", "waiting", "sent")], "posted once more, then held"
    server.registrar.states[IDENT] = "approved"
    await me.service.say("hello", "en", {})
    assert registration.state is None and (1, "user", "hello", "queued") in me.rows()


async def _ident() -> str:
    return IDENT
