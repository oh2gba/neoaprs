"""The model of the project's sked board (neoaprs/skeds.py), which the server's board and the vectors
are held to: the rules of a row, hostile boards held to them; and the installation's token, which Sked's
lines carry.
"""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from neoaprs.cli.redaction import hides, shown_value
from neoaprs.cli.supportgather import secrets_of, settings_json
from neoaprs.clock import iso, utc
from neoaprs.services.installtoken import InstallToken
from neoaprs.skeds import (
    MAX_ROWS,
    SKED_TOKEN,
    SKEDS_URL,
    TIME,
    TOKEN,
    Board,
    Sked,
    board_text,
    clean_note,
    endpoint_url,
    kept_board,
    kept_ids,
    our_call,
    parse_board,
    plain_note,
    past_of,
    past_tests,
    past_url,
    request_body,
    when,
)
from neoaprs.versions import is_dial
from tests.support.storedb import store_at

NOW = utc(2026, 11, 14, 12, 0, 0)
CALL = "OH2GBA"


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


# ---- the rules of a row and the hostile boards ---------------------------------------------------


def test_a_good_board_is_read_in_the_order_of_the_start_and_the_id() -> None:
    found = parse_board(
        board(row("bbbbbbbbbbbb", start=9), row("aaaaaaaaaaaa", start=9), row("cccccccccccc", start=2)), NOW
    )
    assert found is not None and not found.closed
    assert [s.id for s in found.skeds] == ["cccccccccccc", "aaaaaaaaaaaa", "bbbbbbbbbbbb"]
    first = found.skeds[0]
    assert (first.call, first.start, first.end, first.dial, first.note) == (
        "OH2XYZ",
        NOW + timedelta(hours=2),
        NOW + timedelta(hours=4),
        "7.0541 MHz USB",
        "Mercury, 10 W",
    )


def hostile_rows() -> dict[str, Any]:
    """Made-up rows, each wrong in one way (the server checks the same and more, but nothing it says
    is believed)."""
    bad: dict[str, Any] = {}
    for name, ident in {
        "short id": "7f3a9c21d4e",
        "long id": "7f3a9c21d4e00",
        "upper id": "7F3A9C21D4E0",
        "not hex": "7f3a9c21d4eg",
        "path id": "../../etc/pa",
        "empty id": "",
        "number id": 123456789012,
        "null id": None,
        "newline id": "7f3a9c21d4e\n",
    }.items():
        bad[name] = {**GOOD, "id": ident}
    for name, call in {
        "lower call": "oh2xyz",
        "placeholder": "N0CALL",
        "nocall": "NOCALL",
        "ssid 0": "OH2XYZ-0",
        "ssid 16": "OH2XYZ-16",
        "markup": "<script>",
        "one letter": "A",
        "slash": "OH2XYZ/P",
        "newline": "OH2XYZ\n",
        "non ascii": "ÖH2XYZ",
        "number": 2,
        "null": None,
        "empty": "",
        "no digit": "ABCDEF",
        "no letter": "123456",
        "seven": "OH2XYZ12",
        "spaces": " OH2XYZ ",
    }.items():
        bad[f"call {name}"] = {**GOOD, "call": call}
    for key in ("from", "to"):
        for name, value in {
            "no Z": "2026-11-14T18:00:00",
            "offset": "2026-11-14T18:00:00+00:00",
            "feb 30": "2026-02-30T18:00:00Z",
            "hour 25": "2026-11-14T25:00:00Z",
            "number": 1783000000,
            "null": None,
            "newline": "2026-11-14T18:00:00Z\n",
            "words": "tomorrow",
        }.items():
            bad[f"{key} {name}"] = {**GOOD, key: value}
    bad["to before from"] = {**GOOD, "from": at(8), "to": at(6)}
    bad["to is from"] = {**GOOD, "from": at(6), "to": at(6)}
    bad["over 24 hours"] = {**GOOD, "from": at(2), "to": at(26.01)}
    bad["ended"] = {**GOOD, "from": at(-3), "to": at(-1)}
    bad["ends now"] = {**GOOD, "from": at(-3), "to": at(0)}
    bad["begins in 2 months"] = {**GOOD, "from": at(24 * 60), "to": at(24 * 60 + 2)}
    for name, dial in {
        "fm": "7.0541 MHz FM",
        "no mode": "7.0541 MHz",
        "newline": "7.0541 MHz USB\n",
        "huge": "1234.5 MHz USB",
        "markup": "<b>7.0541 MHz USB</b>",
        "number": 7.0541,
        "null": None,
    }.items():
        bad[f"dial {name}"] = {**GOOD, "dial": dial}
    for name, note in {
        "null": None,
        "number": 5,
        "list": ["x"],
        "81 characters": "x" * 81,
        "newline": "line one\nline two",
        "tab": "a\tb",
        "nul": "a\x00b",
        "escape": "\x1b[31mred",
        "bidi override": "gnp.exe‮gpj",
        "bidi isolate": "a⁦b",
        "zero width": "a​b",
        "no break space": "a b",
        "line separator": "a b",
        "bom": "﻿a",
        "private use": "ab",
        "lone surrogate": "a\ud800b",
        "unassigned": "a\U000e0001b",
    }.items():
        bad[f"note {name}"] = {**GOOD, "note": note}
    bad["no id"] = {k: v for k, v in GOOD.items() if k != "id"}
    bad["no call"] = {k: v for k, v in GOOD.items() if k != "call"}
    bad["no from"] = {k: v for k, v in GOOD.items() if k != "from"}
    bad["no dial"] = {k: v for k, v in GOOD.items() if k != "dial"}
    for name, entry in {"text": "oh2xyz", "list": [GOOD], "null": None, "number": 7, "true": True}.items():
        bad[f"entry {name}"] = entry
    return bad


@pytest.mark.parametrize("name", sorted(hostile_rows()))
def test_a_hostile_row_is_dropped_alone_and_the_rest_of_the_board_stands(name: str) -> None:
    other = row("aaaaaaaaaaaa", call="OH2ABC", start=3)
    found = parse_board(board(hostile_rows()[name], other), NOW)
    assert found is not None and [s.id for s in found.skeds] == ["aaaaaaaaaaaa"], name


def test_a_board_that_is_not_one_is_none_and_the_last_board_stands() -> None:
    for body in (
        b"",
        b"<html>",
        b"[]",
        b'"skeds"',
        b"null",
        b"{}",
        b'{"v": 1}',
        b'{"v": 2, "skeds": []}',
        b'{"v": "1", "skeds": []}',
        b'{"v": true, "skeds": []}',
        b'{"v": 1, "skeds": {"a": 1}}',
        b'{"v": 1, "skeds": "x"}',
        b'{"v": 1, "skeds": [], "closed": "yes"}',
        b'{"v": 1, "skeds": [], "closed": 1}',
        b'{"v": 1, "skeds": [], "closed": null}',
        b"\xff\xfe",
        b"[" * 100000 + b"]" * 100000,
        b"{" * 5000,
    ):
        assert parse_board(body, NOW) is None, body[:30]
    assert parse_board(b'{"v": 1, "skeds": []}', NOW) == Board(False, ()), (
        "`closed` is false when the board does not say"
    )
    assert parse_board(b'{"v": 1, "skeds": [], "closed": true}', NOW) == Board(True, ()), "a board the moderator closed"


def test_a_row_may_carry_more_than_it_needs_and_the_note_may_be_markup_which_the_page_shows_as_text() -> None:
    found = parse_board(
        board({**GOOD, "token": "x" * 32, "hash": "y", "extra": [1], "note": "<script>alert(1)</script> & more"}), NOW
    )
    assert found is not None and found.skeds[0].note == "<script>alert(1)</script> & more"
    assert not hasattr(found.skeds[0], "token"), "only what a sked is is kept"


def test_a_board_holds_at_most_a_hundred_rows_ten_of_one_call_and_an_id_once() -> None:
    many = [row(f"{i:012x}", call=f"OH{i % 40:02d}A", start=1 + i / 100) for i in range(300)]
    found = parse_board(board(*many), NOW)
    assert (
        found is not None
        and len(found.skeds) == MAX_ROWS == 100
        and all(sum(s.call == c for s in found.skeds) <= 10 for c in {s.call for s in found.skeds})
    )
    flood = [row(f"{i:012x}", call="OH2GBA", start=1 + i / 100) for i in range(30)] + [
        row("ffffffffffff", call="OH9ABC")
    ]
    found = parse_board(board(*flood), NOW)
    assert (
        found is not None
        and [s.call for s in found.skeds].count("OH2GBA") == 10
        and "ffffffffffff" in {s.id for s in found.skeds}
    ), "a call that floods the board leaves room for the others"
    ssids = [row(f"{i:012x}", call=f"OH2GBA-{i}", start=1 + i / 100) for i in range(15)]
    found = parse_board(board(*ssids), NOW)
    assert found is not None and len(found.skeds) == 10, "the SSID makes no other call"
    twice = parse_board(board(row("aaaaaaaaaaaa", call="OH2ABC"), row("aaaaaaaaaaaa", call="OH2DEF")), NOW)
    assert twice is not None and [s.call for s in twice.skeds] == ["OH2ABC"]
    huge = parse_board(board(*([5] * 5000), row("aaaaaaaaaaaa", call="OH2ABC")), NOW)
    assert huge is not None and huge.skeds == (), "only the first thousand entries are looked at"


def test_a_row_is_judged_by_the_readers_own_clock() -> None:
    body = board(row("aaaaaaaaaaaa", start=-1, end=1), row("bbbbbbbbbbbb", start=2, end=3))
    assert [s.id for s in (parse_board(body, NOW) or Board(False, ())).skeds] == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]
    assert [s.id for s in (parse_board(body, NOW + timedelta(hours=1)) or Board(False, ())).skeds] == [
        "bbbbbbbbbbbb"
    ], "ended by the clock: dropped though the file still has it"
    assert parse_board(board(row(start=24 * 30 + 12, end=24 * 30 + 14)), NOW) is not None, (
        "a month ahead is believed: the clocks may differ a little"
    )


def test_the_notes_form_the_calls_form_and_the_dials_form() -> None:
    assert (
        plain_note("")
        and plain_note("Mercury, 10 W")
        and plain_note("café 7 MHz $+")
        and not plain_note("café 7 MHz ✓")
        and not plain_note("5° up")
        and plain_note("x" * 80)
        and not plain_note("x" * 81)
        and not plain_note("a\nb")
        and not plain_note(None)
    )
    assert (
        clean_note("  Mercury,\t10 W \n today ") == "Mercury, 10 W today"
        and clean_note("a‮b​c") == "abc"
        and clean_note("5° up € x") == "5 up x"
        and len(clean_note("x" * 200)) == 80
        and clean_note("\x00\x01") == ""
    )
    assert [
        our_call(c) for c in ("oh2gba", " OH2GBA-0 ", "OH2GBA-7", "OH2GBA-16", "N0CALL", "", "AB", "OH2GBA/P", "ÖH2GBA")
    ] == ["OH2GBA", "OH2GBA", "OH2GBA-7", "", "", "", "", "", ""]
    assert is_dial("7.0541 MHz USB") and not is_dial("7.0541 MHz USB\n") and not is_dial("7.0541 MHz CW")
    assert (
        when("2026-11-14T18:00:00Z") == datetime(2026, 11, 14, 18, 0, tzinfo=UTC)
        and when("2026-11-14T18:00:00Z\n") is None
        and when("2026-02-30T00:00:00Z") is None
        and when(5) is None
    )
    assert TIME.match("2026-11-14T18:00:00Z") and not TIME.match("\u0662\u0660\u0662\u0666-11-14T18:00:00Z")


def test_the_last_board_is_kept_as_the_server_writes_it_and_a_row_edited_by_hand_is_as_good_as_none() -> None:
    found = parse_board(board(GOOD), NOW)
    assert found is not None
    kept = kept_board(board_text(found, NOW), NOW)
    assert kept == (found, NOW)
    for text in ("", "garbage", "[]", '{"v": 1}', '{"v": 1, "skeds": [], "fetched": 5}'):
        again = kept_board(text, NOW)
        assert again is None or again == (Board(False, ()), None), text
    assert (
        kept_ids(json.dumps(["aaaaaaaaaaaa", "bad", 5, "BBBBBBBBBBBB"])) == ["aaaaaaaaaaaa"]
        and kept_ids("garbage") == []
        and kept_ids(None) == []
        and kept_ids('{"a": 1}') == []
    )


def test_the_request_is_json_of_the_servers_own_form_and_the_address_is_on_the_same_server() -> None:
    body = json.loads(
        request_body("add", "a" * 32, {"call": CALL, "from": at(1), "to": at(2), "dial": "7.0541 MHz USB", "note": "ä"})
    )
    assert body == {
        "action": "add",
        "token": "a" * 32,
        "past": True,
        "call": CALL,
        "from": at(1),
        "to": at(2),
        "dial": "7.0541 MHz USB",
        "note": "ä",
    }
    assert (
        endpoint_url(SKEDS_URL) == "https://neo.oh2gba.eu/api/v1/skeds.php"
        and endpoint_url("http://127.0.0.1:8123/skeds.json") == "http://127.0.0.1:8123/api/v1/skeds.php"
    )
    assert (
        past_url(SKEDS_URL) == "https://neo.oh2gba.eu/skeds-past.json"
        and past_url("http://127.0.0.1:8123/skeds.json") == "http://127.0.0.1:8123/skeds-past.json"
    )


def test_the_token_is_a_secret_by_its_name_for_the_log_the_bundle_and_the_listing() -> None:
    token = "ab" * 16  # (made up: the form of a token, 32 hex characters)
    assert (
        SKED_TOKEN == "update/sked_token"
        and hides(SKED_TOKEN, token)
        and shown_value(SKED_TOKEN, token) == "(set, 32 characters)"
    )
    rows = {SKED_TOKEN: token, "station/call": "OH2GBA"}
    assert (
        token not in settings_json(rows)
        and "(set, 32 characters)" in settings_json(rows)
        and secrets_of(rows) == [token]
    ), "the support bundle: out of the settings and out of every file"


def test_neoaprs_db_list_does_not_print_the_token(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    import sqlite3

    from neoaprs.cli.dbcmd import main
    from neoaprs.store import DB_NAME

    assert main(["--data", str(tmp_path), "set", "station/call", "oh2gba"]) == 0
    connection = sqlite3.connect(tmp_path / DB_NAME)
    connection.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (SKED_TOKEN, "ab" * 16))
    connection.commit()
    connection.close()
    capsys.readouterr()
    assert main(["--data", str(tmp_path), "list"]) == 0
    out = capsys.readouterr().out
    assert "0123456789abcdef0123456789abcdef" not in out and any(
        line.startswith(SKED_TOKEN) and "(set, 32 characters)" in line and line.endswith("not a setting")
        for line in out.splitlines()
    )


async def test_the_token_is_made_when_it_is_first_needed_kept_and_the_same_after_a_restart(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    assert await store.setting(SKED_TOKEN) is None
    token = await InstallToken(store)()
    assert TOKEN.fullmatch(token) and await store.setting(SKED_TOKEN) == token
    assert await InstallToken(store)() == token, "the same after a restart"
    for bad in ("", "short", "G" * 32, token.upper(), token + "0"):
        await store.put_settings({SKED_TOKEN: bad})
        made = await InstallToken(store)()
        assert made != bad and TOKEN.fullmatch(made), "a row that is not a token is made again"


def past_board(*rows: Any) -> bytes:
    return json.dumps({"v": 1, "written": at(0), "past": list(rows)}).encode()


def test_the_past_tests_are_rows_of_the_boards_form_that_ended_within_thirty_days_and_a_bad_one_is_dropped_alone() -> (
    None
):
    found = past_of(
        json.loads(
            past_board(
                row("aaaaaaaaaaaa", start=-3, end=-1),
                row("bbbbbbbbbbbb", start=-24 * 30 - 2, end=-24 * 30 - 1),
                {**row("cccccccccccc", start=-3, end=-1), "call": "<b>"},
                row("dddddddddddd", start=-3, end=-1, call="OH2GBA"),
                row("eeeeeeeeeeee", start=-30, end=-1),
            )
        ),
        NOW,
    )
    assert found is not None and [s.id for s in found] == ["aaaaaaaaaaaa", "dddddddddddd"], (
        "past 30 days, a bad call and a test longer than a day are left out; one test, its rows by id"
    )
    for broken in ({"v": 2, "past": []}, {"v": True, "past": []}, {"v": 1}, {"v": 1, "past": {}}, [], "x"):
        assert past_of(broken, NOW) is None, broken
    assert past_of({"v": 1, "past": []}, NOW) == ()


def test_the_past_tests_are_listed_as_the_vectors_say() -> None:
    vectors = json.loads(
        (Path(__file__).parent.parent / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8")
    )
    for case in vectors["sked_past"]:
        rows = [
            Sked(i, c, NOW + timedelta(hours=a), NOW + timedelta(hours=b), d, "") for i, c, a, b, d in case["skeds"]
        ]
        assert [s.id for s in past_tests(rows, (), NOW)] == case["listed"], case
