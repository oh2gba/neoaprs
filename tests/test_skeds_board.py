"""The test board of Sked in the daemon (neoaprs/services/skeds.py): the service's rhythm, its posts and
deletes, the refusals of the server, the secret token, the past tests and those taken off this installation's
list, and the real calls against a small server on this computer (support/fakeskeds.py).
"""

import json
import logging
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from neoaprs import nodevices, updatefetch
from neoaprs.clock import iso, utc
from neoaprs.config import Config
from neoaprs.services.skeds import ENV_URL, EVERY_SEC, MAX_BYTES, RETRY_SEC, SKEDS_EVERY_SEC, SkedError, Skeds
from neoaprs.services.updatecheck import ENV_SWITCH
from neoaprs.skeds import (
    HIDDEN_ROW,
    OURS_ROW,
    SKED_TOKEN,
    SKEDS_ROW,
    SKEDS_URL,
    TOKEN,
    endpoint_url,
    kept_board,
    request_body,
)
from neoaprs.updatefetch import fetch_answer, post_board
from tests.support.env import remember_stop, until
from tests.support.fakeskeds import skeds_server
from tests.support.storedb import store_at
from tests.test_skeds import hostile_rows

NOW = utc(2026, 11, 14, 12, 0, 0)
CALL = "OH2GBA"
# the installation id the update check keeps, which goes with an add
NUMBER = "0123456789abcdef0123456789abcdef"


async def number() -> str:
    return NUMBER


def at(hours: float) -> str:
    return iso(NOW + timedelta(hours=hours)) or ""


def row(
    ident: str = "7f3a9c21d4e0",
    call: str = "OH2XYZ",
    start: float = 6.0,
    end: float | None = None,
    dial: str = "7.0541 MHz USB",
    note: str = "Mercury, 10 W",
) -> dict[str, Any]:
    return {
        "id": ident,
        "call": call,
        "from": at(start),
        "to": at(start + 2 if end is None else end),
        "dial": dial,
        "note": note,
    }


def board(*rows: Any, **more: Any) -> bytes:
    return json.dumps({"v": 1, "written": at(0), "closed": False, "skeds": list(rows), **more}).encode()


GOOD = row()


# ---- the service with fakes of the two calls -----------------------------------------------------


class Net:
    """The two network calls as fakes: the answers in turn (None is a server that is not there), and
    what was asked."""

    def __init__(self, *reads: tuple[int, bytes] | None, posts: list[tuple[int, Any] | None] | None = None) -> None:
        self.reads = list(reads)
        self.posts = list(posts or [])
        self.read_calls: list[tuple[str, str, str, int]] = []
        self.post_calls: list[tuple[str, dict[str, Any], str, str]] = []
        self.post_limits: list[int] = []
        self.last_read: tuple[int, bytes] | None = (200, board())
        # the past tests beside the board: asked after each board that was read; a server without them by default
        self.past_reads: list[tuple[int, bytes] | None] = []
        self.past_read: tuple[int, bytes] | None = (404, b"")
        self.past_calls: list[tuple[str, int]] = []

    async def fetch(self, url: str, version: str, platform: str, max_bytes: int) -> tuple[int, bytes] | None:
        if url.endswith("/skeds-past.json"):
            self.past_calls.append((url, max_bytes))
            return self.past_reads.pop(0) if self.past_reads else self.past_read
        self.read_calls.append((url, version, platform, max_bytes))
        return self.reads.pop(0) if self.reads else self.last_read

    async def post(
        self, url: str, body: bytes, version: str, platform: str, max_bytes: int
    ) -> tuple[int, bytes] | None:
        self.post_calls.append((url, json.loads(body), version, platform))
        self.post_limits.append(max_bytes)
        answer = self.posts.pop(0) if self.posts else None
        return (
            None
            if answer is None
            else (answer[0], answer[1] if isinstance(answer[1], bytes) else json.dumps(answer[1]).encode())
        )


class Moment:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class Mono:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class Setup:
    def __init__(self, net: Net, **more: Any) -> None:
        self.clock, self.mono = Moment(), Mono()
        self.call = CALL
        self.service = Skeds(
            "0.18.2",
            "linux",
            lambda: self.config(),
            number,
            net.fetch,
            net.post,
            first_sec=0.05,
            expire_sec=0.02,
            environ=more.pop("environ", {}),
            clock=self.clock,
            monotonic=self.mono,
            **more,
        )
        remember_stop(self.service.stop)
        self.told: list[list[str]] = []
        self.service.changed.connect(lambda: self.told.append([s.id for s in self.service.rows()]))

    def config(self) -> Config:
        return Config.from_data({"station/call": self.call})


def good(*rows: Any) -> tuple[int, bytes]:
    return 200, board(*rows)


async def test_the_board_is_read_a_minute_after_the_start_and_told_with_its_rows() -> None:
    net = Net(good(GOOD))
    s = Setup(net)
    await s.service.start()
    await until(lambda: s.service.asked == 1 and s.told)
    assert (
        net.read_calls == [(SKEDS_URL, "0.18.2", "linux", 131072)]
        and s.service.state == "ok"
        and [r.id for r in s.service.rows()] == ["7f3a9c21d4e0"]
        and s.service.fetched_at == NOW
    )
    assert s.service.ours == frozenset()
    assert EVERY_SEC == 6 * 3600.0 and SKEDS_EVERY_SEC == 900.0


async def test_the_pages_ask_at_most_every_fifteen_minutes_however_many_there_are() -> None:
    net = Net(good(GOOD))
    s = Setup(net)
    s.service.wanted()
    s.service.wanted()
    s.service.wanted()
    await until(lambda: len(s.told) >= 1)
    assert s.service.asked == 1 and len(net.read_calls) == 1, "three pages at once ask once"
    s.mono.now += SKEDS_EVERY_SEC - 1
    s.service.wanted()
    assert s.service.asked == 1
    s.mono.now += 2
    net.last_read = good(GOOD, row("aaaaaaaaaaaa", call="OH2ABC", start=1))
    s.service.wanted()
    await until(lambda: len(s.service.rows()) == 2)
    assert s.service.asked == 2


async def test_the_timer_of_the_first_minute_counts_as_a_reading_and_a_page_just_after_it_asks_nothing() -> None:
    net = Net(good(GOOD))
    s = Setup(net)
    await s.service.start()
    await until(lambda: s.service.asked == 1)
    s.service.wanted()
    assert s.service.asked == 1


async def test_nothing_is_read_or_posted_while_the_update_check_is_off_in_the_environment() -> None:
    net = Net(good(GOOD))
    s = Setup(net, environ={ENV_SWITCH: "0"})
    assert not s.service.enabled and s.service.state == "off"
    await s.service.start()
    s.service.wanted()
    await s.service.ask()
    with pytest.raises(SkedError) as refused:
        await s.service.post(NOW + timedelta(hours=1), NOW + timedelta(hours=2), "7.0541 MHz USB", "")
    assert refused.value.code == "sked.unreachable"
    await until(lambda: True)
    assert (
        net.read_calls == []
        and net.post_calls == []
        and s.service.asked == 0
        and s.service.rows() == []
        and s.service.state == "off"
    )


def test_the_address_is_the_projects_unless_a_server_on_this_computer_is_named() -> None:
    assert SKEDS_URL == "https://neo.oh2gba.eu/skeds.json"
    assert Setup(Net()).service.url == SKEDS_URL
    assert (
        Setup(Net(), environ={ENV_URL: "http://127.0.0.1:8123/skeds.json"}).service.url
        == "http://127.0.0.1:8123/skeds.json"
    )
    for bad in (
        "https://evil.example/skeds.json",
        "http://127.0.0.1.evil.example/skeds.json",
        "http://user@127.0.0.1/skeds.json",
        "ftp://127.0.0.1/skeds.json",
        "file:///etc/passwd",
        "",
    ):
        assert Setup(Net(), environ={ENV_URL: bad}).service.url == SKEDS_URL, bad


async def test_a_board_that_is_not_there_or_not_a_board_leaves_the_last_board_and_says_offline_and_a_404_is_an_empty_board() -> (
    None
):
    net = Net(good(GOOD), None, (200, b"<html>"), (500, b""), (403, board(GOOD)), (404, b"not found"))
    s = Setup(net)
    states = []
    for _ in range(6):
        await s.service.ask()
        states.append((s.service.state, [r.id for r in s.service.rows()]))
        s.mono.now += SKEDS_EVERY_SEC + 1
    kept = (
        ("ok", ["7f3a9c21d4e0"]),
        ("offline", ["7f3a9c21d4e0"]),
        ("offline", ["7f3a9c21d4e0"]),
        ("offline", ["7f3a9c21d4e0"]),
        ("offline", ["7f3a9c21d4e0"]),
    )
    assert states[:5] == list(kept) and states[5] == ("ok", []), (
        "a board nobody has posted to yet has no skeds, and the server is there"
    )


async def test_a_read_that_did_not_reach_the_server_is_not_counted_and_the_board_is_read_again_a_minute_later() -> None:
    net = Net(None, good(GOOD))
    s = Setup(net)
    await s.service.ask()
    assert s.service.state == "offline"
    s.mono.now += RETRY_SEC - 1
    s.service.wanted()
    assert s.service.asked == 1, (
        "not at once: a page that is opened again and again does not hammer a server that is away"
    )
    s.mono.now += 2
    s.service.wanted()
    await until(lambda: s.service.state == "ok")
    assert s.service.asked == 2 and [r.id for r in s.service.rows()] == ["7f3a9c21d4e0"], (
        "the network came back two minutes after the start: the page need not wait 15 minutes"
    )
    s.mono.now += RETRY_SEC + 1
    s.service.wanted()
    assert s.service.asked == 2, "a read that reached the server is counted as before"


async def test_a_post_that_did_not_reach_the_server_lets_the_board_be_read_again_a_minute_later() -> None:
    net = Net(good(GOOD), good(GOOD))
    s = Setup(net)
    await s.service.ask()
    with pytest.raises(SkedError):
        await post_one(s)
    assert s.service.state == "offline"
    s.mono.now += RETRY_SEC + 1
    s.service.wanted()
    await until(lambda: s.service.state == "ok")
    assert s.service.asked == 2


async def test_a_board_that_is_away_for_a_moment_keeps_our_ids(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    ours = row("aaaaaaaaaaaa", call=CALL, start=5, end=7)
    net = Net((404, b"not found"), good(ours), posts=[added("aaaaaaaaaaaa")])
    s = Setup(net, memory=store)
    await post_one(s)
    s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert (
        s.service.rows() == []
        and s.service.ours == frozenset({"aaaaaaaaaaaa"})
        and json.loads(await store.setting(OURS_ROW) or "") == ["aaaaaaaaaaaa"]
    ), "a 404 (after a deploy, say) is no board to prune by"
    s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert [r.id for r in s.service.rows()] == ["aaaaaaaaaaaa"] and s.service.ours == frozenset({"aaaaaaaaaaaa"}), (
        "when the file is back, ours is still ours to delete"
    )


async def test_offline_is_told_once_and_a_closed_board_is_closed_for_everyone() -> None:
    net = Net(None, None, good(), (200, board(closed=True)))
    s = Setup(net)
    for _ in range(4):
        await s.service.ask()
        s.mono.now += SKEDS_EVERY_SEC + 1
    assert s.told.count([]) == 3 and s.service.state == "closed", "offline once, then ok, then closed"


async def test_the_last_board_is_kept_and_told_at_the_next_start_before_the_server_is_asked(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    first = Setup(Net(good(GOOD)), memory=store)
    await first.service.ask()
    assert (
        kept_board(await store.setting(SKEDS_ROW) or "", NOW) is not None and await store.setting(OURS_ROW) == "[]"
    ), "kept in the settings table, as rows that are no settings"
    net = Net(None)
    again = Setup(net, memory=store)
    again.service.first_sec = 3600.0
    await again.service.start()
    await until(lambda: again.told)
    assert (
        [r.id for r in again.service.rows()] == ["7f3a9c21d4e0"]
        and again.service.fetched_at == NOW
        and net.read_calls == []
        and again.service.state == "ok"
    )
    await store.put_settings({SKEDS_ROW: "garbage", OURS_ROW: "garbage"})
    third = Setup(Net(None), memory=store)
    third.service.first_sec = 3600.0
    await third.service.start()
    await until(lambda: third.told)
    assert third.service.rows() == [] and third.service.ours == frozenset()


async def test_what_has_ended_is_dropped_by_the_daemons_own_clock_and_told() -> None:
    net = Net(good(row("aaaaaaaaaaaa", start=-1, end=1), row("bbbbbbbbbbbb", start=2, end=3)))
    s = Setup(net)
    await s.service.start()
    await until(lambda: s.told)
    assert [r.id for r in s.service.rows()] == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]
    s.clock.now = NOW + timedelta(hours=1, minutes=1)
    await until(lambda: s.told[-1] == ["bbbbbbbbbbbb"])
    s.clock.now = NOW + timedelta(hours=4)
    await until(lambda: s.told[-1] == [])


START, END = NOW + timedelta(hours=5), NOW + timedelta(hours=7)


async def post_one(s: Setup, note: str = "Mercury, 10 W") -> None:
    await s.service.post(START, END, "7.0541 MHz USB", note)


def added(ident: str = "aaaaaaaaaaaa", **more: Any) -> tuple[int, Any]:
    rows = [{**row(ident, call=CALL, start=5, end=7), **more}]
    return 200, {"ok": True, "id": ident, "board": json.loads(board(*rows))}


async def test_a_post_sends_the_call_the_times_the_dial_the_note_and_the_token_and_takes_the_board_from_the_answer() -> (
    None
):
    net = Net(posts=[added()])
    s = Setup(net)
    await post_one(s)
    ((url, body, version, platform),) = net.post_calls
    assert url == "https://neo.oh2gba.eu/api/v1/skeds.php" and (version, platform) == ("0.18.2", "linux")
    assert (
        set(body) == {"action", "token", "installation", "past", "call", "from", "to", "dial", "note"}
        and body["action"] == "add"
        and body["past"] is True
        and TOKEN.fullmatch(body["token"])
        and body["installation"] == NUMBER
    )
    assert (body["call"], body["from"], body["to"], body["dial"], body["note"]) == (
        CALL,
        iso(START),
        iso(END),
        "7.0541 MHz USB",
        "Mercury, 10 W",
    )
    assert (
        [r.id for r in s.service.rows()] == ["aaaaaaaaaaaa"]
        and s.service.ours == frozenset({"aaaaaaaaaaaa"})
        and net.read_calls == []
        and s.service.state == "ok"
    )
    assert s.told[-1] == ["aaaaaaaaaaaa"]


async def test_the_token_is_made_when_it_is_first_needed_kept_and_the_same_after_a_restart(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    net = Net(posts=[added("aaaaaaaaaaaa"), added("bbbbbbbbbbbb")])
    s = Setup(net, memory=store)
    await s.service.ask()
    assert await store.setting(SKED_TOKEN) is None, "made when it is needed, not before: reading needs none"
    await post_one(s)
    token = await store.setting(SKED_TOKEN)
    assert token is not None and TOKEN.fullmatch(token) and net.post_calls[0][1]["token"] == token
    again = Setup(net, memory=store)
    await post_one(again)
    assert net.post_calls[1][1]["token"] == token and await store.setting(SKED_TOKEN) == token
    for bad in ("", "short", "G" * 32, token.upper(), token + "0"):
        await store.put_settings({SKED_TOKEN: bad})
        net.posts.append(added("cccccccccccc"))
        await post_one(Setup(net, memory=store))
        made = await store.setting(SKED_TOKEN)
        assert made is not None and made != bad and TOKEN.fullmatch(made), "a row that is not a token is made again"


async def test_the_token_is_not_the_installations_number_which_goes_with_an_add_alone_and_neither_is_logged(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    net = Net(
        good(GOOD),
        posts=[
            added(),
            (403, {"ok": False, "reason": "bad_request"}),
            None,
            (200, {"ok": True, "board": json.loads(board())}),
        ],
    )
    s = Setup(net, memory=store)
    with caplog.at_level(logging.DEBUG):
        await s.service.ask()
        await post_one(s)
        for _ in range(2):
            with pytest.raises(SkedError):
                await post_one(s)
        await s.service.delete("aaaaaaaaaaaa")
    token = await store.setting(SKED_TOKEN)
    adds = [body for _, body, _, _ in net.post_calls if body["action"] == "add"]
    others = [body for _, body, _, _ in net.post_calls if body["action"] != "add"]
    assert token is not None and token != NUMBER and len(adds) == 3 and len(others) == 1
    assert all(body["installation"] == NUMBER for body in adds), "the server checks it as the chat's"
    assert NUMBER not in json.dumps(others), "a remove needs the token alone"
    assert all(token not in json.dumps(call) and NUMBER not in json.dumps(call) for call in net.read_calls), (
        "reading sends nothing about the installation"
    )
    assert all(token not in record.getMessage() and NUMBER not in record.getMessage() for record in caplog.records), (
        "no line of the log has it"
    )


async def test_a_post_is_refused_before_the_network_when_it_cannot_be_right_and_a_sked_that_has_ended_is_an_error_with_a_code() -> (
    None
):
    net = Net()
    s = Setup(net)
    with pytest.raises(SkedError) as ended:
        await s.service.post(NOW - timedelta(hours=3), NOW - timedelta(hours=1), "7.0541 MHz USB", "")
    assert ended.value.code == "sked.past"
    for start, end in ((START, START), (END, START), (START, START + timedelta(hours=24, seconds=1))):
        with pytest.raises(ValueError, match="cannot be posted"):
            await s.service.post(start, end, "7.0541 MHz USB", "")
    with pytest.raises(SkedError) as far:
        await s.service.post(
            NOW + timedelta(days=30, minutes=30), NOW + timedelta(days=30, hours=1), "7.0541 MHz USB", ""
        )
    assert far.value.code == "sked.far", (
        "the page's clock may be ahead of the daemon's, and a row of the board may begin up to 31 days ahead: Join on it is told why"
    )
    s.call = ""
    with pytest.raises(ValueError, match="no call"):
        await post_one(s)
    s.call = "N0CALL"
    with pytest.raises(ValueError, match="no call"):
        await post_one(s)
    assert net.post_calls == [] and net.read_calls == []


async def test_the_refusals_the_operator_can_do_something_about_are_errors_with_codes() -> None:
    for reason, status, code in (
        ("rate", 429, "sked.rate"),
        ("full", 409, "sked.full"),
        ("call_full", 409, "sked.call_full"),
        ("past", 422, "sked.past"),
        ("too_far", 422, "sked.far"),
    ):
        net = Net(posts=[(status, {"ok": False, "reason": reason})])
        s = Setup(net)
        with pytest.raises(SkedError) as refused:
            await post_one(s)
        assert refused.value.code == code and s.service.ours == frozenset() and s.service.state == "ok", reason


async def test_an_installation_the_server_does_not_know_yet_is_told_to_try_later_as_the_chat_does_and_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    for reason in ("unknown", "young"):
        net = Net(posts=[(403, {"ok": False, "reason": reason})])
        s = Setup(net)
        with caplog.at_level(logging.INFO), pytest.raises(SkedError) as refused:
            await post_one(s)
        assert refused.value.code == "sked.unreachable" and s.service.ours == frozenset(), reason
        assert s.service.state == "ok" and net.read_calls == [], "the board is there: nothing else changes"
    assert any("after its update check" in r.getMessage() for r in caplog.records), "the log says why"
    assert not any(r.levelno >= logging.WARNING for r in caplog.records), "a new installation is no fault"


async def test_the_others_are_the_logs_a_server_that_is_away_or_says_something_odd_is_one_error_and_the_board_closed_for_a_call_is_no_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    odd = [
        (400, {"ok": False, "reason": "bad_request"}),
        (422, {"ok": False, "reason": "too_long"}),
        (500, {"ok": False, "reason": "storage"}),
        (413, {"ok": False, "reason": "too_large"}),
        (500, b"<html>"),
        (200, b"[]"),
        (200, {"ok": False}),
        (200, {"ok": "yes"}),
        (403, {"ok": False, "reason": ["x"]}),
        (403, {"ok": False, "reason": "not_yours"}),
        (302, b""),
    ]
    net = Net(posts=[*odd, None])
    s = Setup(net)
    with caplog.at_level(logging.INFO):
        for _ in range(len(odd) + 1):
            with pytest.raises(SkedError) as refused:
                await post_one(s)
            assert refused.value.code == "sked.unreachable", refused.value
    assert s.service.ours == frozenset() and s.service.state == "offline", "the last try did not reach the server"
    assert any("refused the add" in r.getMessage() for r in caplog.records), "the log has it"


async def test_a_board_closed_to_our_call_is_closed_for_that_call_only_until_the_next_read_and_nothing_is_said_to_the_operator() -> (
    None
):
    net = Net(good(GOOD), good(GOOD), posts=[(403, {"ok": False, "reason": "closed"}), added("aaaaaaaaaaaa")])
    s = Setup(net)
    await s.service.ask()
    await post_one(s)
    assert len(net.read_calls) == 2, "the refusal is told apart by the board read at once"
    assert s.service.state == "closed" and s.told[-1] == ["7f3a9c21d4e0"] and s.service.ours == frozenset(), (
        "no error, no sked: the board is open but closed to this call"
    )
    s.service.wanted()
    assert s.service.asked == 1, "the board read at once counts as a read"
    s.call = "OH2ABC"
    assert s.service.state == "ok", "another call is not blocked"
    s.call = "OH2GBA-7"
    assert s.service.state == "closed", "the SSID makes no other call"
    s.call = CALL
    s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert s.service.state == "ok", "the moderator may have let the call in since: the next read opens the form again"
    await post_one(s)
    assert s.service.state == "ok" and s.service.ours == frozenset({"aaaaaaaaaaaa"})


async def test_a_closed_answer_read_against_a_board_the_moderator_closed_meanwhile_is_closed_by_the_board_and_opens_with_it() -> (
    None
):
    net = Net(good(GOOD), (200, board(GOOD, closed=True)), good(GOOD), posts=[(403, {"ok": False, "reason": "closed"})])
    s = Setup(net)
    await s.service.ask()
    assert s.service.state == "ok"
    await post_one(s)
    assert s.service.state == "closed" and s.service._shut == "", (
        "closed for everyone, by the board: our call is not taken for a blocked one"
    )
    s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert s.service.state == "ok", "the moderator opened the board again, and the next read shows the form"


async def test_an_answer_without_a_usable_board_is_read_again_and_a_hostile_board_in_an_answer_is_held_to_the_same_rules() -> (
    None
):
    net = Net(good(row("aaaaaaaaaaaa", call=CALL, start=5, end=7)), posts=[(200, {"ok": True, "id": "aaaaaaaaaaaa"})])
    s = Setup(net)
    await post_one(s)
    assert (
        len(net.read_calls) == 1
        and s.service.ours == frozenset({"aaaaaaaaaaaa"})
        and [r.id for r in s.service.rows()] == ["aaaaaaaaaaaa"]
    )
    hostile = json.loads(
        board(
            GOOD,
            hostile_rows()["call markup"],
            hostile_rows()["note bidi override"],
            {**GOOD, "id": "bbbbbbbbbbbb", "call": "OH2ABC"},
        )
    )
    net2 = Net(posts=[(200, {"ok": True, "id": "7f3a9c21d4e0", "board": hostile})])
    s2 = Setup(net2)
    await post_one(s2)
    assert [r.id for r in s2.service.rows()] == ["7f3a9c21d4e0", "bbbbbbbbbbbb"]


async def test_a_delete_takes_the_sked_off_and_what_is_not_ours_is_dropped_quietly_and_the_board_read_again() -> None:
    net = Net(
        posts=[
            added("aaaaaaaaaaaa"),
            (200, {"ok": True, "board": json.loads(board())}),
            (403, {"ok": False, "reason": "not_yours"}),
            (429, {"ok": False, "reason": "rate"}),
            None,
        ]
    )
    s = Setup(net)
    await post_one(s)
    assert s.service.ours == frozenset({"aaaaaaaaaaaa"})
    await s.service.delete("aaaaaaaaaaaa")
    assert (
        s.service.ours == frozenset()
        and s.service.rows() == []
        and net.post_calls[1][1]["action"] == "remove"
        and net.post_calls[1][1]["id"] == "aaaaaaaaaaaa"
        and TOKEN.fullmatch(net.post_calls[1][1]["token"])
    )
    net.last_read = good(GOOD)
    await s.service.delete("7f3a9c21d4e0")
    assert [r.id for r in s.service.rows()] == ["7f3a9c21d4e0"] and len(net.read_calls) == 1, (
        "not ours: the board is read again, nothing is said"
    )
    with pytest.raises(SkedError) as limited:
        await s.service.delete("7f3a9c21d4e0")
    assert limited.value.code == "sked.rate"
    with pytest.raises(SkedError) as away:
        await s.service.delete("7f3a9c21d4e0")
    assert away.value.code == "sked.unreachable"


async def test_our_ids_are_kept_and_the_ones_that_are_not_on_the_board_any_more_are_dropped(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    net = Net(posts=[added("aaaaaaaaaaaa"), added("bbbbbbbbbbbb", note="again")])
    s = Setup(net, memory=store)
    await post_one(s)
    assert json.loads(await store.setting(OURS_ROW) or "") == ["aaaaaaaaaaaa"]
    again = Setup(Net(good(row("aaaaaaaaaaaa", call=CALL, start=5, end=7))), memory=store)
    again.service.first_sec = 3600.0
    await again.service.start()
    await until(lambda: again.service.ours == frozenset({"aaaaaaaaaaaa"}))
    assert [r.id for r in again.service.rows()] == ["aaaaaaaaaaaa"], "kept, and told at the start"
    again.mono.now += SKEDS_EVERY_SEC + 1
    again.service._fetch = Net(good()).fetch
    await again.service.ask()
    assert again.service.ours == frozenset() and json.loads(await store.setting(OURS_ROW) or "") == [], (
        "the sked ended or was removed by the moderator: it is not ours to delete any more"
    )


# ---- the real calls against a server on this computer --------------------------------------------


async def test_the_real_calls_read_a_404_as_no_board_post_json_with_the_token_and_read_nothing_about_the_station(
    tmp_path: Path,
) -> None:
    server = await skeds_server()
    store = await store_at(tmp_path / "neoaprs.sqlite")
    clock = Moment()
    clock.now = datetime.now(tz=UTC)
    made = Skeds(
        "0.18.2",
        "linux",
        lambda: Config.from_data({"station/call": CALL}),
        number,
        fetch_answer,
        post_board,
        environ={ENV_URL: server.url},
        memory=store,
        clock=clock,
    )
    remember_stop(made.stop)
    await made.ask()
    assert (
        made.state == "ok"
        and made.rows() == []
        and server.gets[0][0].startswith("GET /skeds.json HTTP/1.1")
        and made.fetched_at is not None
    ), "no board yet is no skeds, and the server is there"
    start = clock.now + timedelta(hours=2)
    await made.post(start, start + timedelta(hours=2), "7.0541 MHz USB", "Mercury, 10 W")
    (posted,) = server.posts
    assert (
        posted["action"] == "add"
        and posted["call"] == CALL
        and posted["note"] == "Mercury, 10 W"
        and TOKEN.fullmatch(posted["token"])
        and posted["installation"] == NUMBER
    )
    assert [(r.call, r.dial, r.note) for r in made.rows()] == [
        (CALL, "7.0541 MHz USB", "Mercury, 10 W")
    ] and made.ours == frozenset(r.id for r in made.rows())
    assert MAX_BYTES == 131072
    token = await store.setting(SKED_TOKEN)
    assert token == posted["token"] and all(
        token not in line and token not in json.dumps(headers) for line, headers in server.gets
    ), "the token goes with a post and nowhere else"
    assert (
        all(set(headers) <= {"host", "user-agent", "accept-encoding", "connection"} for _, headers in server.gets)
        and "NeoAPRS/0.18.2" in server.gets[0][1]["user-agent"]
    ), "a read carries the version and the kind of system only"
    other = Skeds(
        "0.18.2",
        "linux",
        lambda: Config.from_data({"station/call": CALL}),
        number,
        fetch_answer,
        post_board,
        environ={ENV_URL: server.url},
        clock=clock,
    )
    remember_stop(other.stop)
    await other.ask()
    (ident,) = made.ours
    await other.delete(ident)
    assert [r.id for r in other.rows()] == [ident], (
        "another installation's token cannot delete it: the server says not_yours, nothing is said, and the board is read again"
    )
    await made.delete(ident)
    assert made.rows() == [] and made.ours == frozenset() and server.rows == []


async def test_the_answer_to_a_post_is_read_to_the_boards_own_limit_however_long_the_notes_of_the_others_are() -> None:
    server = await skeds_server()
    clock = Moment()
    clock.now = datetime.now(tz=UTC).replace(microsecond=0)
    server.rows = [
        {
            "id": f"{0xFFF000 + n:012x}",
            "call": f"OH{n % 10}A{n:02d}",
            "from": iso(clock.now + timedelta(hours=1 + n)) or "",
            "to": iso(clock.now + timedelta(hours=2 + n)) or "",
            "dial": "7.0541 MHz USB",
            "note": "é" * 80,
        }
        for n in range(40)
    ]
    made = Skeds(
        "0.18.2",
        "linux",
        lambda: Config.from_data({"station/call": CALL}),
        number,
        fetch_answer,
        post_board,
        environ={ENV_URL: server.url},
        clock=clock,
    )
    remember_stop(made.stop)
    start = clock.now + timedelta(hours=2)
    await made.post(start, start + timedelta(hours=2), "7.0541 MHz USB", "Mercury, 10 W")
    assert len(json.dumps({"board": server.board()})) > 8192 * 2, "far more than a few lines"
    assert len(made.ours) == 1 and len(made.rows()) == 41 and made.state == "ok", (
        "the post the server took is ours, and can be deleted"
    )
    await made.delete(next(iter(made.ours)))
    assert made.ours == frozenset() and len(server.rows) == 40


async def test_a_server_that_says_something_else_for_the_board_is_offline_and_a_server_that_is_not_there_too() -> None:
    server = await skeds_server()
    server.rows = [GOOD]
    clock = Moment()
    made = Skeds(
        "0.18.2",
        "linux",
        lambda: Config.from_data({"station/call": CALL}),
        number,
        fetch_answer,
        post_board,
        environ={ENV_URL: server.url},
        clock=clock,
        monotonic=Mono(),
    )
    remember_stop(made.stop)
    server.raw = b'{"v": 1, "skeds": "not a list"}'
    await made.ask()
    assert made.state == "offline" and made.rows() == []
    await server.stop()
    made._last = None
    await made.ask()
    assert made.state == "offline"


def test_the_environment_of_the_tests_switches_the_service_off() -> None:
    assert Skeds("0.18.2", "linux", lambda: Config.from_data({"station/call": CALL}), number).enabled is False


def test_every_error_code_the_service_has_is_a_code_of_the_pattern() -> None:
    assert re.fullmatch(r"sked\.[a-z_]+", SkedError("x", "sked.rate").code)


@pytest.fixture
def under_the_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    """The no-devices switch is on in this test's own process too (tests/conftest.py lifts it for
    every test that does not ask for a fixture of this name)."""
    monkeypatch.setenv(nodevices.ENV, "1")
    monkeypatch.setattr(nodevices, "_told", set())


async def test_under_the_no_devices_switch_nothing_is_read_from_or_posted_to_a_server_that_is_not_this_computer(
    under_the_switch: None,
) -> None:
    assert updatefetch.get_answer(SKEDS_URL, "0.18.2", "linux") is None
    assert (
        updatefetch.post_json(
            endpoint_url(SKEDS_URL), request_body("remove", "a" * 32, {"id": "aaaaaaaaaaaa"}), "0.18.2", "linux"
        )
        is None
    )
    assert (
        updatefetch.post_json("ftp://127.0.0.1/skeds.php", b"{}", "0.18.2", "linux") is None
        and updatefetch.get_answer("file:///etc/passwd", "0.18.2", "linux") is None
    )


# ---- the past tests ------------------------------------------------------------------------------


def past_board(*rows: Any) -> bytes:
    return json.dumps({"v": 1, "written": at(0), "past": list(rows)}).encode()


async def test_the_past_tests_are_read_beside_the_board_and_told_newest_first_and_a_row_the_server_calls_past_leaves_the_board() -> (
    None
):
    net = Net(good(row("aaaaaaaaaaaa", start=-1, end=1), GOOD))
    net.past_read = (
        200,
        past_board(
            row("bbbbbbbbbbbb", start=-5, end=-3),
            row("cccccccccccc", start=-4, end=-2),
            row("aaaaaaaaaaaa", start=-1, end=1),
        ),
    )
    s = Setup(net)
    await s.service.ask()
    assert net.past_calls == [("https://neo.oh2gba.eu/skeds-past.json", MAX_BYTES)]
    assert [r.id for r in s.service.rows()] == ["7f3a9c21d4e0"], "the server's clock said the first one is over"
    assert [p.id for p in s.service.past()] == ["aaaaaaaaaaaa", "cccccccccccc", "bbbbbbbbbbbb"]
    assert s.service.state == "ok"


async def test_a_past_list_that_is_not_there_is_none_and_one_that_cannot_be_read_leaves_the_last_and_the_board_online() -> (
    None
):
    net = Net(good(GOOD))
    net.past_reads = [(200, past_board(row("bbbbbbbbbbbb", start=-5, end=-3))), None, (500, b""), (200, b"<html>")]
    s = Setup(net)
    for _ in range(4):
        await s.service.ask()
        assert [p.id for p in s.service.past()] == ["bbbbbbbbbbbb"] and s.service.state == "ok"
        s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert s.service.past() == [] and s.service.state == "ok", "a server without past tests has none"


async def test_a_sked_that_ends_leaves_the_rows_for_the_past_tests_by_the_daemons_own_clock_and_is_told() -> None:
    net = Net(good(row("aaaaaaaaaaaa", start=-1, end=1), row("bbbbbbbbbbbb", start=2, end=3)))
    s = Setup(net)
    pasts: list[list[str]] = []
    s.service.changed.connect(lambda: pasts.append([p.id for p in s.service.past()]))
    await s.service.start()
    await until(lambda: s.told)
    assert s.service.past() == []
    s.clock.now = NOW + timedelta(hours=1, minutes=1)
    await until(lambda: s.told[-1] == ["bbbbbbbbbbbb"])
    assert pasts[-1] == ["aaaaaaaaaaaa"]
    s.clock.now = NOW + timedelta(days=30, hours=1, minutes=1)
    await until(lambda: pasts[-1] == ["bbbbbbbbbbbb"])
    s.clock.now = NOW + timedelta(days=30, hours=3, minutes=1)
    await until(lambda: pasts[-1] == [])


async def test_a_posts_answer_brings_the_past_tests_and_an_answer_without_them_leaves_the_last() -> None:
    gone = row("bbbbbbbbbbbb", start=-5, end=-3)
    first = {**added()[1], "past": json.loads(past_board(gone))}
    net = Net(posts=[(200, first), added("cccccccccccc")])
    s = Setup(net)
    await post_one(s)
    assert [p.id for p in s.service.past()] == ["bbbbbbbbbbbb"] and net.post_calls[0][1]["past"] is True
    await post_one(s, note="again")
    assert [p.id for p in s.service.past()] == ["bbbbbbbbbbbb"], "an older server's answer has no past tests"


async def test_nothing_of_the_past_tests_is_kept_in_the_database(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    net = Net(good(row("aaaaaaaaaaaa", start=-1, end=1)))
    net.past_read = (200, past_board(row("bbbbbbbbbbbb", start=-5, end=-3)))
    s = Setup(net, memory=store)
    await s.service.ask()
    assert [p.id for p in s.service.past()] == ["bbbbbbbbbbbb"]
    s.clock.now = NOW + timedelta(hours=2)
    assert [p.id for p in s.service.past()] == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]
    assert "bbbbbbbbbbbb" not in (await store.setting(SKEDS_ROW) or ""), "the server's past tests are in memory only"
    again = Setup(Net(None), memory=store)
    again.service.first_sec = 3600.0
    await again.service.start()
    await until(lambda: again.told)
    assert again.service.past() == [], "after a start, none until the board is read"


async def test_while_the_update_check_is_off_there_are_no_past_tests() -> None:
    net = Net(good(GOOD))
    net.past_read = (200, past_board(row("bbbbbbbbbbbb", start=-5, end=-3)))
    s = Setup(net, environ={ENV_SWITCH: "0"})
    await s.service.ask()
    assert s.service.past() == [] and net.past_calls == []


# ---- past tests taken off this installation's list -----------------------------------------------


async def test_a_past_test_taken_off_is_left_out_and_stays_out_after_a_start_and_nothing_is_sent(
    tmp_path: Path,
) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    gone = (row("bbbbbbbbbbbb", start=-5, end=-3), row("cccccccccccc", start=-5, end=-3, call="OH3ABC"))
    net = Net(good(GOOD))
    net.past_read = (200, past_board(*gone, row("dddddddddddd", start=-9, end=-8)))
    s = Setup(net, memory=store)
    await s.service.ask()
    told = len(s.told)
    assert await s.service.hide(["bbbbbbbbbbbb", "cccccccccccc"]) is True
    assert [p.id for p in s.service.past()] == ["dddddddddddd"] and len(s.told) == told + 1
    assert net.post_calls == [] and len(net.read_calls) == 1, "nothing goes to the server"
    assert json.loads(await store.setting(HIDDEN_ROW) or "") == ["bbbbbbbbbbbb", "cccccccccccc"]
    again_net = Net(good(GOOD))
    again_net.past_read = net.past_read
    again = Setup(again_net, memory=store)
    await again.service.start()
    await until(lambda: again.service.asked == 1 and again.service.fetched_at is not None and again.told)
    await until(lambda: [p.id for p in again.service.past()] == ["dddddddddddd"])


async def test_only_a_past_test_of_the_board_as_the_daemon_has_it_can_be_taken_off() -> None:
    net = Net(good(GOOD, row("aaaaaaaaaaaa", start=-1, end=1)))
    net.past_read = (200, past_board(row("bbbbbbbbbbbb", start=-5, end=-3)))
    s = Setup(net)
    await s.service.ask()
    for ids in (["7f3a9c21d4e0"], ["aaaaaaaaaaaa"], ["eeeeeeeeeeee"], ["bbbbbbbbbbbb", "eeeeeeeeeeee"], []):
        assert await s.service.hide(ids) is False, ids
    assert [p.id for p in s.service.past()] == ["bbbbbbbbbbbb"], "a refusal takes nothing off"
    assert [r.id for r in s.service.rows()] == ["aaaaaaaaaaaa", "7f3a9c21d4e0"], "the running and the coming test stay"


async def test_a_test_whose_end_has_passed_by_the_daemons_clock_can_be_taken_off_before_the_list_is_told_again() -> (
    None
):
    """The page moves an ended row to the past tests by its own clock; the daemon's list is told again
    only at its next round: a press on the trash in between is no error."""
    net = Net(good(GOOD, row("aaaaaaaaaaaa", start=-1, end=1)))
    s = Setup(net)
    await s.service.ask()
    s.clock.now = NOW + timedelta(hours=1, seconds=1)
    assert await s.service.hide(["aaaaaaaaaaaa"]) is True
    assert "aaaaaaaaaaaa" not in [p.id for p in s.service.past()]


async def test_what_the_server_no_longer_lists_is_forgotten_and_an_unread_past_list_forgets_nothing(
    tmp_path: Path,
) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    net = Net(good(GOOD))
    net.past_reads = [
        (200, past_board(row("bbbbbbbbbbbb", start=-5, end=-3), row("cccccccccccc", start=-9, end=-8))),
        (500, b""),
        (200, past_board(row("cccccccccccc", start=-9, end=-8))),
    ]
    s = Setup(net, memory=store)
    await s.service.ask()
    assert await s.service.hide(["bbbbbbbbbbbb"]) and await s.service.hide(["cccccccccccc"])
    s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert json.loads(await store.setting(HIDDEN_ROW) or "") == ["cccccccccccc", "bbbbbbbbbbbb"], (
        "the past list could not be read: nothing is forgotten"
    )
    s.mono.now += SKEDS_EVERY_SEC + 1
    await s.service.ask()
    assert s.service.past() == [] and json.loads(await store.setting(HIDDEN_ROW) or "") == ["cccccccccccc"]
