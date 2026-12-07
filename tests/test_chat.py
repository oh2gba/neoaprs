"""The chat of the HF tests tab in the daemon (neoaprs/chat.py, neoaprs/services/chat.py): the rules of
a line, hostile chats held to them, the conditional reading, what notifies, and saying a line."""

import asyncio
import json
import logging
import re
import threading
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from neoaprs import nodevices, updatefetch
from neoaprs.chat import CHAT_URL, MAX_LINES, MAX_TEXT, SEEN_ROW, chat_of, clean_text, line_of, request_body, seen_of
from neoaprs.config import Config
from neoaprs.services.alerts import Alerts, chat_environment
from neoaprs.services.chat import CUT_READS_MAX, ENV_URL, EVERY_SEC, JITTER, MAX_WAIT_SEC, ChatError, ChatRoom
from neoaprs.services.updatecheck import ENV_SWITCH
from tests.support.env import remember_stop, until
from tests.support.fakechat import WRITTEN, FakeChat, chat_server
from tests.support.storedb import store_at

ROOT = Path(__file__).resolve().parent.parent
TOKEN = "0123456789abcdef0123456789abcdef"


def line(ident: int = 1, call: str = "OH2XYZ", text: str = "hello", at: str = WRITTEN) -> dict[str, Any]:
    return {"id": ident, "at": at, "call": call, "text": text}


class Room:
    """A chat service on a fake server, with what its signals told."""

    def __init__(self, server: FakeChat, memory: Any = None, call: str = "OH2GBA-7", **more: Any) -> None:
        self.call = call
        environ = more.pop("environ", {ENV_URL: server.url})
        self.service = ChatRoom(
            "0.26.1",
            "linux",
            lambda: Config.from_data({"station/call": self.call}),
            self.token,
            environ=environ,
            memory=memory,
            draw=lambda low, high: 0.0,
            **more,
        )
        remember_stop(self.service.stop)
        self.moved: list[list[int]] = []
        self.fresh: list[list[str]] = []
        self.changed = 0
        self.service.lines_changed.connect(self.moved.append)
        self.service.fresh.connect(lambda lines: self.fresh.append([f"{x.call}: {x.text}" for x in lines]))
        self.service.changed.connect(self._changed)

    def _changed(self) -> None:
        self.changed += 1

    async def token(self) -> str:
        return TOKEN


# ---- the rules of a line ------------------------------------------------------------------------


def test_the_text_of_a_line_is_cleaned_as_the_vectors_say_and_the_server_holds() -> None:
    vectors = json.loads((ROOT / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8"))
    cases = vectors["chat_texts"]
    assert cases and all(clean_text(c["input"]) == c["text"] for c in cases)
    texts = {c["input"]: c["text"] for c in cases}
    assert texts["a\u200bb\u2060c\ufeffd"] == "abcd" and texts["\u202eevil\u202c"] == "evil", "invisible ones go"
    assert texts["5° up € \U0001f642 \U0001f4fb x"] == "5° up € \U0001f642 \U0001f4fb x", "symbols stay"
    assert texts["<b>&amp;</b> <script>alert(1)</script>"] == "<b>&amp;</b> <script>alert(1)</script>", "markup is text"
    assert {len(c["text"]) for c in cases} >= {0, MAX_TEXT} and max(len(c["text"]) for c in cases) == MAX_TEXT
    assert texts["e" + "\u0301" * 10] == "e" + "\u0301" * 3, "a run of marks cannot paint over the lines beside it"
    assert texts["\u0301" * (MAX_TEXT + 1)] == "\u0301" * 3
    assert texts["a\u0301\u0302\u0303\u0304b\u0308\u0308"] == "a\u0301\u0302\u0303b\u0308\u0308"


ZWJ = "\u200d"
FAMILY = "\U0001f468" + ZWJ + "\U0001f469" + ZWJ + "\U0001f467"
SCIENTIST = "\U0001f469\U0001f3fd" + ZWJ + "\U0001f52c"
KEYCAP = "1\ufe0f\u20e3"
ENGLAND = "\U0001f3f4\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f"
RAINBOW = "\U0001f3f3\ufe0f" + ZWJ + "\U0001f308"


def test_an_emoji_sequence_keeps_its_joiner_and_its_tags_and_nothing_else_does() -> None:
    vectors = json.loads((ROOT / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8"))
    texts = {c["input"]: c["text"] for c in vectors["chat_texts"]}
    expected = {
        f"family {FAMILY}": f"family {FAMILY}",
        f"{SCIENTIST} at work": f"{SCIENTIST} at work",
        f"press {KEYCAP}": f"press {KEYCAP}",
        f"go {ENGLAND}!": f"go {ENGLAND}!",
        RAINBOW: RAINBOW,
        f"a {ZWJ} b": "a b",
        f"{ZWJ}": "",
        f"a{ZWJ}b": "ab",
        f"\U0001f642{ZWJ}b": "\U0001f642b",
        f"a{ZWJ}\U0001f642": "a\U0001f642",
        "a\U000e0067b": "ab",
        "A\U000e0041": "A",
        "\U0001f3f4\U000e0067\U000e0062": "\U0001f3f4",
        "\U0001f3f4\U000e007f": "\U0001f3f4",
        "x" * (MAX_TEXT - 1) + FAMILY: "x" * (MAX_TEXT - 1) + "\U0001f468",
        "x" * (MAX_TEXT - 5) + ENGLAND: "x" * (MAX_TEXT - 5) + "\U0001f3f4",
    }
    assert {i: clean_text(i) for i in expected} == expected
    assert {i: texts.get(i) for i in expected} == expected, "the vectors hold every case for the page and the server"
    assert all(clean_text(t) == t for t in expected.values()), "a cleaned line stays as it is"


FLAG, CANCEL = "\U0001f3f4", "\U000e007f"


def tags(text: str) -> str:
    return "".join(chr(0xE0000 + ord(c)) for c in text)


def test_a_flag_keeps_at_most_eight_tags_and_a_longer_run_is_dropped_whole() -> None:
    """A run of tags carries hidden ASCII: a real subdivision flag has 5 or 6."""
    vectors = json.loads((ROOT / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8"))
    texts = {c["input"]: c["text"] for c in vectors["chat_texts"]}
    expected = {
        f"{FLAG}{tags('usca')}{CANCEL}": f"{FLAG}{tags('usca')}{CANCEL}",
        f"{FLAG}{tags('abcdefgh')}{CANCEL} 8": f"{FLAG}{tags('abcdefgh')}{CANCEL} 8",
        f"{FLAG}{tags('abcdefghi')}{CANCEL} 9": f"{FLAG} 9",
        f"{FLAG}{tags('visit evil.example for free radios ' * 5)}{CANCEL}!": f"{FLAG}!",
    }
    assert {i: clean_text(i) for i in expected} == expected
    assert {i: texts.get(i) for i in expected} == expected, "the vectors hold every case for the page and the server"


# the blank letters and marks that are not of the class the rule drops, and the braille blank
FILLERS = "\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0"


def test_the_invisible_fillers_go_and_a_line_of_them_alone_is_empty() -> None:
    vectors = json.loads((ROOT / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8"))
    texts = {c["input"]: c["text"] for c in vectors["chat_texts"]}
    expected = {
        "\u3164" * 200: "",
        FILLERS: "",
        f"a{FILLERS}b": "ab",
        "a \u3164 b": "a b",
        "\u2800\u200d\U0001f642": "\U0001f642",
        "e\u034f\u0301": "e\u0301",
        # what the rule removed already: format characters
        "a\u180eb\u2060c\u2061d\u2062e\u2063f\u2064g\ufeffh": "abcdefgh",
    }
    assert {i: clean_text(i) for i in expected} == expected
    assert {i: texts.get(i) for i in expected} == expected, "the vectors hold every case for the page and the server"


# Face with Bags under Eyes, Unicode 16: newer than Python 3.13's tables, known to the page's and the server's
BAGS = "\U0001fae9"


def test_an_emoji_newer_than_this_pythons_tables_is_kept_with_its_joiner_as_the_page_and_the_server_keep_it() -> None:
    assert unicodedata.category(BAGS) == "Cn" or unicodedata.unidata_version >= "16"
    vectors = json.loads((ROOT / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8"))
    texts = {c["input"]: c["text"] for c in vectors["chat_texts"]}
    expected = {f"tired {BAGS}": f"tired {BAGS}", f"\U0001f469{ZWJ}{BAGS}": f"\U0001f469{ZWJ}{BAGS}"}
    assert {i: clean_text(i) for i in expected} == expected
    assert {i: texts.get(i) for i in expected} == expected, "the vectors hold every case for the page and the server"
    assert clean_text("a\U000f0000\u0378b") == "ab", "outside the emoji blocks an unassigned one still goes"


def hostile_lines() -> dict[str, Any]:
    bad: dict[str, Any] = {}
    for name, ident in {"zero": 0, "negative": -1, "text id": "1", "bool": True, "float": 1.5, "huge": 2**60}.items():
        bad[f"{name} id"] = {**line(), "id": ident}
    for name, call in {"lower": "oh2xyz", "ssid 0": "OH2XYZ-0", "slash": "OH2XYZ/P", "none": None, "empty": ""}.items():
        bad[f"{name} call"] = {**line(), "call": call}
    for name, text in {
        "empty": "",
        "spaced": " hi",
        "control": "a\x07b",
        "long": "x" * (MAX_TEXT + 1),
        "number": 5,
    }.items():
        bad[f"{name} text"] = {**line(), "text": text}
    for name, at in {"no zone": "2026-11-28T12:00:00", "no day": "2026-02-30T10:00:00Z", "none": None}.items():
        bad[f"{name} time"] = {**line(), "at": at}
    bad["not an object"] = ["1", "OH2XYZ"]
    return bad


def test_a_line_the_server_kept_is_shown_as_it_is_with_a_character_this_python_does_not_know() -> None:
    """The host's tables may be newer: a character it kept that Python takes as unassigned stays."""
    kept = line_of(line(text="new \u0378 sign"))
    assert kept is not None and kept.text == "new \u0378 sign"
    assert line_of(line(text="a\x07b")) is None, "a control character is no line the server writes"


@pytest.mark.parametrize("entry", list(hostile_lines().values()), ids=list(hostile_lines()))
def test_a_bad_line_is_dropped_alone(entry: Any) -> None:
    assert line_of(entry) is None
    chat = chat_of({"v": 1, "closed": False, "lines": [entry, line(2)]})
    assert chat is not None and [x.id for x in chat.lines] == [2]


def test_a_chat_keeps_the_newest_hundred_lines_oldest_first_and_an_id_once() -> None:
    entries = [line(n, text=f"line {n}") for n in range(150, 0, -1)] + [line(150, text="again")]
    chat = chat_of({"v": 1, "written": WRITTEN, "closed": True, "lines": entries})
    assert chat is not None and chat.closed and len(chat.lines) == MAX_LINES
    assert [x.id for x in chat.lines] == list(range(51, 151)) and chat.lines[-1].text == "line 150"
    for broken in ({"v": 2, "lines": []}, {"v": True, "lines": []}, {"v": 1}, {"v": 1, "lines": {}}, [], "x"):
        assert chat_of(broken) is None, broken
    assert chat_of({"v": 1, "closed": "no", "lines": []}) is None
    assert seen_of("12") == 12 and seen_of(None) is None and seen_of("x") is None and seen_of("0") is None


def test_a_post_is_the_line_with_the_token_the_call_and_the_lines_key() -> None:
    assert json.loads(request_body(TOKEN, "OH2GBA-7", "café", "0123456789abcdef")) == {
        "action": "say",
        "token": TOKEN,
        "call": "OH2GBA-7",
        "text": "café",
        "key": "0123456789abcdef",
    }
    assert "café".encode() in request_body(TOKEN, "OH2GBA", "café", "0" * 16), (
        "UTF-8 as it is, so a line fits 1024 bytes"
    )
    assert len(request_body(TOKEN, "OH2GBA-15", "\U0001f642" * MAX_TEXT, "f" * 32)) <= 1024


# ---- reading ------------------------------------------------------------------------------------


async def test_the_first_reading_of_a_new_installation_tells_the_lines_and_notifies_of_none(tmp_path: Path) -> None:
    server = await chat_server()
    server.add("OH2XYZ", "older")
    server.add("OH3ABC", "newer")
    store = await store_at(tmp_path / "neoaprs.sqlite")
    room = Room(server, store)
    await room.service.poll()
    assert [(x.id, x.text) for x in room.service.lines()] == [(1, "older"), (2, "newer")]
    assert room.moved == [[1, 2]] and room.fresh == [] and room.service.state == "ok"
    assert await store.setting(SEEN_ROW) == "2"


async def test_new_lines_of_others_notify_once_for_a_reading_and_ones_own_never() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "history")
    room = Room(server)
    await room.service.poll()
    server.add("OH2XYZ", "one")
    server.add("OH2GBA-7", "mine, said from elsewhere")
    server.add("OH3ABC", "two")
    await room.service.poll()
    assert room.fresh == [["OH2XYZ: one", "OH3ABC: two"]]
    assert room.moved[-1] == [2, 3, 4]
    assert [room.service.ours(x) for x in room.service.lines()] == [False, False, True, False]


async def test_an_unchanged_chat_is_a_304_by_its_etag_and_nothing_is_told() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "hello")
    room = Room(server)
    await room.service.poll()
    await room.service.poll()
    assert server.gets[0].get("if-none-match") is None and server.gets[1]["if-none-match"] == '"v1"'
    assert server.gets[1]["if-modified-since"] == "Sat, 28 Nov 2026 12:00:01 GMT"
    assert room.moved == [[1]] and room.service.asked == 2 and len(room.service.lines()) == 1
    server.add("OH3ABC", "new")
    await room.service.poll()
    assert room.moved == [[1], [2]] and room.fresh == [["OH3ABC: new"]]


async def test_a_host_without_an_etag_is_asked_by_last_modified_and_one_without_either_by_written_and_newest() -> None:
    server = await chat_server()
    server.etag = False
    server.add("OH2XYZ", "hello")
    room = Room(server)
    await room.service.poll()
    await room.service.poll()
    assert "if-none-match" not in server.gets[1] and server.gets[1]["if-modified-since"].endswith("12:00:01 GMT")
    assert room.moved == [[1]]
    server.modified = False
    await room.service.poll()
    await room.service.poll()
    assert "if-modified-since" not in server.gets[3] and "if-none-match" not in server.gets[3]
    assert room.moved == [[1]], "the same `written` and newest id: nothing changed"
    server.add("OH3ABC", "new")
    server.written = "2026-11-28T12:05:00Z"
    await room.service.poll()
    assert room.moved == [[1], [2]] and room.fresh == [["OH3ABC: new"]]


async def test_after_a_restart_only_lines_newer_than_the_newest_seen_and_after_the_first_read_notify(
    tmp_path: Path,
) -> None:
    server = await chat_server()
    server.add("OH2XYZ", "seen")
    store = await store_at(tmp_path / "neoaprs.sqlite")
    await Room(server, store).service.poll()
    server.add("OH3ABC", "while we were off")
    again = Room(server, store)
    await again.service.poll()
    assert again.fresh == [] and len(again.service.lines()) == 2, (
        "what the first read after a start brings is shown only"
    )
    server.add("OH3ABC", "after the start")
    await again.service.poll()
    assert again.fresh == [["OH3ABC: after the start"]]


async def test_new_lines_notify_at_most_once_a_minute_and_the_lines_held_back_are_told_with_the_next() -> None:
    server = await chat_server()
    now = [1000.0]
    server.add("OH2XYZ", "history")
    room = Room(server, monotonic=lambda: now[0])
    await room.service.poll()
    for n in range(3):
        server.add("OH3ABC", f"flood {n}")
        await room.service.poll()
        now[0] += 10.0
    assert room.fresh == [["OH3ABC: flood 0"]] and len(room.service.lines()) == 4
    now[0] += 60.0
    server.add("OH3ABC", "a minute on")
    await room.service.poll()
    assert room.fresh[-1] == ["OH3ABC: flood 1", "OH3ABC: flood 2", "OH3ABC: a minute on"] and len(room.fresh) == 2


async def test_an_answer_within_the_minute_of_a_notice_is_told_when_the_minute_is_over_without_another_line() -> None:
    server = await chat_server()
    now = [1000.0]
    server.add("OH2XYZ", "history")
    room = Room(server, monotonic=lambda: now[0])
    await room.service.poll()
    server.add("OH3ABC", "hello")
    await room.service.poll()
    now[0] += 30.0
    server.add("OH3DEF", "an answer")
    await room.service.poll()
    assert room.fresh == [["OH3ABC: hello"]]
    now[0] += 30.0
    await room.service.poll()
    assert room.fresh == [["OH3ABC: hello"], ["OH3DEF: an answer"]]


async def test_a_chat_whose_ids_went_back_is_the_new_baseline_and_notifies_of_nothing(tmp_path: Path) -> None:
    server = await chat_server()
    store = await store_at(tmp_path / "neoaprs.sqlite")
    await store.put_settings({SEEN_ROW: "500"})
    server.add("OH2XYZ", "a chat made anew")
    room = Room(server, store)
    await room.service.poll()
    assert room.fresh == [] and await store.setting(SEEN_ROW) == "1"
    server.add("OH3ABC", "next")
    await room.service.poll()
    assert room.fresh == [["OH3ABC: next"]]


async def test_no_chat_yet_is_an_empty_one_and_a_line_the_server_no_longer_has_goes(caplog: Any) -> None:
    server = await chat_server()
    room = Room(server)
    await room.service.poll()
    assert room.service.state == "ok" and room.service.lines() == []
    server.add("OH2XYZ", "a")
    server.add("OH2XYZ", "b")
    await room.service.poll()
    assert server.lines is not None
    server.lines = server.lines[1:]
    server.version += 1
    await room.service.poll()
    assert room.moved[-1] == [1] and [x.id for x in room.service.lines()] == [2]


async def test_a_chat_file_cut_short_on_its_way_is_dropped_and_the_lines_are_kept() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "kept")
    room = Room(server)
    await room.service.poll()
    whole = json.dumps({"written": WRITTEN, "closed": False, "lines": [line(1, text="kept"), line(2, text="new")]})
    assert room.service._parsed(whole.encode()[:-20]) is None
    assert [x.text for x in room.service.lines()] == ["kept"]


@pytest.mark.parametrize("instead", [b"<!doctype html><title>Log in to the hotel's network</title>", b"", b"null"])
async def test_a_200_answer_that_is_no_chat_at_all_is_a_failure_backed_off_and_shown_offline(instead: bytes) -> None:
    server = await chat_server()
    server.add("OH2XYZ", "kept")
    room = Room(server)
    await room.service.poll()
    pace = room.service.wait_sec()
    server.instead = instead
    await room.service.poll()
    await room.service.poll()
    assert room.service.failures == 2 and room.service.state == "offline" and room.service.why == "server"
    assert room.service.wait_sec() > pace * 2 and [x.text for x in room.service.lines()] == ["kept"]
    server.instead = None
    await room.service.poll()
    assert room.service.failures == 0 and room.service.state == "ok" and room.service.why is None


async def test_a_chat_file_that_stays_cut_read_after_read_becomes_a_failure() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "kept")
    room = Room(server)
    await room.service.poll()
    server.add("OH2ABC", "new")
    server.cut = 20
    for _ in range(CUT_READS_MAX):
        await room.service.poll()
    assert room.service.failures == 0 and room.service.state == "ok"
    await room.service.poll()
    assert room.service.failures == 1 and room.service.state == "offline"


async def test_a_chat_file_cut_on_its_way_is_asked_again_at_the_pace_and_the_chat_is_not_unreachable() -> None:
    """A web server can cut a file replaced at the instant it sends it: that is no failure of the server."""
    server = await chat_server()
    server.add("OH2XYZ", "kept")
    room = Room(server)
    await room.service.poll()
    pace, state = room.service.wait_sec(), room.service.state
    server.add("OH2ABC", "new")
    server.cut = 20
    for _ in range(3):
        await room.service.poll()
    assert room.service.failures == 0 and room.service.state == state and room.service.wait_sec() <= pace * 1.5
    assert [x.text for x in room.service.lines()] == ["kept"]
    server.cut = 0
    await room.service.poll()
    assert [x.text for x in room.service.lines()] == ["kept", "new"]


async def test_a_server_that_does_not_answer_is_said_once_in_the_log_and_asked_less_often(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, "neoaprs.chat")
    server = await chat_server()
    server.add("OH2XYZ", "kept")
    room = Room(server)
    await room.service.poll()
    server.down = True
    for _ in range(4):
        await room.service.poll()
    assert room.service.state == "offline" and [x.text for x in room.service.lines()] == ["kept"]
    told = [r for r in caplog.records if "could not be read" in r.getMessage()]
    assert (
        len(told) == 1
        and told[0].levelno == logging.INFO
        and not any(r.levelno >= logging.WARNING for r in caplog.records)
    )
    assert room.service.failures == 4 and room.service.wait_sec() == EVERY_SEC * 16
    room.service.failures = 30
    assert room.service.wait_sec() == MAX_WAIT_SEC
    server.down = False
    await room.service.poll()
    assert room.service.state == "ok" and room.service.failures == 0 and room.service.wait_sec() == EVERY_SEC
    assert sum("is read again" in r.getMessage() for r in caplog.records) == 1


async def test_the_chat_is_connecting_until_a_read_finishes_and_again_once_the_switch_is_back_on() -> None:
    server = await chat_server()
    environ = {ENV_URL: server.url}
    room = Room(server, environ=environ)
    told: list[str] = []
    room.service.changed.connect(lambda: told.append(room.service.state))
    assert room.service.state == "connecting"
    server.cut = 20
    server.add("OH2XYZ", "kept")
    await room.service.poll()
    assert room.service.state == "connecting", "a read cut short on its way has not finished"
    server.cut = 0
    server.down = True
    await room.service.poll()
    assert room.service.state == "offline"
    server.down = False
    await room.service.poll()
    assert room.service.state == "ok" and list(dict.fromkeys(told)) == ["offline", "ok"]
    environ[ENV_SWITCH] = "0"
    await room.service.poll()
    assert room.service.state == "off"
    del environ[ENV_SWITCH]
    assert room.service.state == "connecting"
    await room.service.poll()
    assert room.service.state == "ok"
    fresh = Room(server)
    await fresh.service.say("first")
    assert fresh.service.state == "ok", "a line said brings the chat back: a read has finished"


async def test_the_wait_is_jittered_within_its_share() -> None:
    server = await chat_server()
    drawn: list[tuple[float, float]] = []

    def draw(low: float, high: float) -> float:
        drawn.append((low, high))
        return high

    service = ChatRoom("0.26.1", "linux", lambda: Config.from_data({}), Room(server).token, environ={}, draw=draw)
    assert service.wait_sec() == pytest.approx(EVERY_SEC * (1 + JITTER)) and drawn == [(-JITTER, JITTER)]


async def test_the_daemon_asks_the_chat_at_its_pace_while_it_runs() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "hello")
    room = Room(server, every_sec=0.01)
    await room.service.start()
    await until(lambda: room.service.asked >= 3)
    assert len(room.service.lines()) == 1 and room.moved == [[1]]
    # (a read on its thread when the service stops is answered while the server still serves)
    await room.service.stop()
    await until(lambda: not [t for t in threading.enumerate() if t.name == "chat-fetch"])


async def test_the_switch_and_an_address_of_another_computer_keep_it_from_asking_anyone() -> None:
    server = await chat_server()
    off = Room(server, environ={ENV_SWITCH: "0", ENV_URL: server.url})
    await off.service.start()
    await off.service.poll()
    assert server.gets == [] and off.service.state == "off" and off.service.lines() == []
    with pytest.raises(ChatError) as e:
        await off.service.say("hello")
    assert e.value.code == "chat.unreachable" and server.posts == []
    for bad in ("https://neo.oh2gba.eu.example/chat.json", "http://10.0.0.1/chat.json", "file:///etc/passwd", ""):
        assert Room(server, environ={ENV_URL: bad}).service.url == CHAT_URL, bad
    assert CHAT_URL == "https://neo.oh2gba.eu/chat.json"


@pytest.fixture
def under_the_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    """The no-devices switch is on in this test's own process too (tests/conftest.py lifts it for
    every test that does not ask for a fixture of this name)."""
    monkeypatch.setenv(nodevices.ENV, "1")
    monkeypatch.setattr(nodevices, "_told", set())


async def test_under_the_no_devices_switch_the_real_chat_is_neither_read_nor_posted_to(
    under_the_switch: None,
) -> None:
    assert await updatefetch.fetch_fresh(CHAT_URL, "0.26.1", "linux", "", "", 1024) is None
    assert updatefetch.post_json("https://neo.oh2gba.eu/api/v1/chat.php", b"{}", "0.26.1", "linux") is None


# ---- saying -------------------------------------------------------------------------------------


async def test_a_line_is_said_with_the_token_and_the_call_as_configured_and_is_ours_without_notifying() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "hello")
    room = Room(server, call="oh2gba-7")
    await room.service.poll()
    server.add("OH3ABC", "between")
    await room.service.say("  hi   there\t")
    [posted] = server.posts
    assert re.fullmatch("[0-9a-f]{16}", posted.pop("key")), "each line has its own key"
    assert posted == {"action": "say", "token": TOKEN, "call": "OH2GBA-7", "text": "hi there"}
    last = room.service.lines()[-1]
    assert (last.id, last.text) == (3, "hi there") and room.service.ours(last)
    assert room.fresh == [["OH3ABC: between"]], "the line of another that came with the answer, not ours"


async def test_a_refusal_says_its_code_and_a_closed_chat_is_closed_for_that_call() -> None:
    server = await chat_server()
    server.add("OH2XYZ", "hello")
    room = Room(server)
    await room.service.poll()
    server.refuse = ("rate", 429)
    with pytest.raises(ChatError) as e:
        await room.service.say("hi")
    assert e.value.code == "chat.rate"
    server.refuse = ("closed", 403)
    with pytest.raises(ChatError) as e:
        await room.service.say("hi")
    assert e.value.code == "chat.closed" and room.service.state == "closed", "blocked: closed for this call"
    room.call = "OH3ABC"
    assert room.service.state == "ok"
    server.refuse = ("bad_request", 400)
    with pytest.raises(ChatError) as e:
        await room.service.say("hi")
    assert e.value.code == "chat.refused", "the server did not take the line: not an unreachable server"
    server.refuse = ("storage", 500)
    with pytest.raises(ChatError) as e:
        await room.service.say("hi")
    assert e.value.code == "chat.unreachable"
    server.refuse, server.closed = None, True
    server.version += 1
    await room.service.poll()
    assert room.service.state == "closed"


async def test_a_server_that_cannot_be_reached_keeps_nothing_and_says_so() -> None:
    server = await chat_server()
    room = Room(server)
    server.down = True
    with pytest.raises(ChatError) as e:
        await room.service.say("hi")
    assert e.value.code == "chat.unreachable" and room.service.state == "offline"
    with pytest.raises(ValueError):
        await room.service.say("\u200b ")


async def test_a_line_whose_answer_was_lost_is_said_again_with_its_key_and_kept_once() -> None:
    server = await chat_server()
    room = Room(server)
    server.lose = 1
    with pytest.raises(ChatError) as e:
        await room.service.say("QRV 7.0541")
    assert e.value.code == "chat.unreachable" and len(server.lines or []) == 1, "kept, but the answer never came"
    await room.service.say("QRV 7.0541")
    assert [line["text"] for line in server.lines or []] == ["QRV 7.0541"]
    first, again = server.posts
    assert first["key"] == again["key"], "a line said again goes with the key it was first said with"
    assert room.service.ours(room.service.lines()[-1])
    await room.service.say("QRV 7.0541")
    assert server.posts[-1]["key"] != first["key"] and len(server.lines or []) == 2, "once answered, a new line"


async def test_a_line_said_again_while_it_is_on_its_way_is_posted_once() -> None:
    gate = asyncio.Event()
    posted: list[bytes] = []

    async def post(url: str, body: bytes, version: str, platform: str, max_bytes: int) -> tuple[int, bytes]:
        posted.append(body)
        await gate.wait()
        chat = {"v": 1, "lines": [line(1, "OH2GBA-7", "hi")]}
        return 200, json.dumps({"ok": True, "id": 1, "chat": chat}).encode()

    server = await chat_server()
    room = Room(server, post=post)
    first = asyncio.ensure_future(room.service.say("hi"))
    second = asyncio.ensure_future(room.service.say(" hi "))
    await until(lambda: posted)
    third = asyncio.ensure_future(room.service.say("another"))
    await until(lambda: any(b"another" in body for body in posted))
    gate.set()
    await asyncio.gather(first, second, third)
    assert [json.loads(body)["text"] for body in posted] == ["hi", "another"], "a second press of the same line"


# ---- the alert ----------------------------------------------------------------------------------


def test_the_alert_command_is_told_the_newest_line_and_how_many_came() -> None:
    chat = chat_of({"v": 1, "lines": [line(1, "OH2XYZ", "one"), line(2, "OH3ABC", "two")]})
    assert chat is not None
    one = chat_environment(list(chat.lines[:1]), {})
    assert (one["NEOAPRS_KIND"], one["NEOAPRS_TITLE"], one["NEOAPRS_FROM"], one["NEOAPRS_TEXT"]) == (
        "chat",
        "Sked: OH2XYZ",
        "OH2XYZ",
        "one",
    )
    both = chat_environment(list(chat.lines), {})
    assert both["NEOAPRS_TITLE"] == "Sked: 2 new lines" and both["NEOAPRS_TEXT"] == "OH3ABC: two"
    assert both["NEOAPRS_AT"] == WRITTEN and both["NEOAPRS_MSG_ID"] == ""


async def test_the_alert_runs_for_the_chat_only_while_its_kind_is_on() -> None:
    chat = chat_of({"v": 1, "lines": [line(1)]})
    assert chat is not None
    for value, runs in (("false", 0), ("true", 1)):
        alerts = Alerts(
            lambda v=value: Config.from_data(
                {"messages/chat_alert": v, "messages/alert_command_on": "true", "messages/alert_command": "true"}
            )
        )  # type: ignore[misc]
        remember_stop(alerts.stop)
        alerts.chat(list(chat.lines))
        assert len(alerts._tasks) == runs, value
        await alerts.stop()
