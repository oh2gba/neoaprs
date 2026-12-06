"""What a Dummy radio made up is forgotten (neoaprs/pretend.py, pretendsql.py): of a radio that was a real one
before it became a Dummy, its real past stays; a message of ours to a made-up station sent on another radio stays;
a database that cannot be read leaves the forgetting at a line in the log; the made-up stations' bulletins go."""

import logging
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from neoaprs.bulletin import BulletinRecord
from neoaprs.bulletinlog import BulletinLog
from neoaprs.dberror import SqlError
from neoaprs.pretend import forget_made_up
from neoaprs.pretendsql import delete_made_up, heard_for_real, made_up_messages
from neoaprs.services.bulletins import Bulletins
from neoaprs.signal import Signal
from neoaprs.station import Station
from tests.support.clock import FixedClock
from tests.support.migrated import opened

AT = "2026-12-06T10:00:00.000000Z"
PACKET = (
    "INSERT INTO packet (heard_at, direction, raw, source, destination, path, kind, summary, decoded, via, radio)"
    " VALUES (?, 'in', x'00', ?, 'APRS', '', 'status', 's', '{}', ?, ?)"
)
MESSAGE = (
    "INSERT INTO message (id, at, direction, from_call, to_call, text, msg_id, state, attempts, route, radio)"
    " VALUES (?, ?, ?, ?, ?, 'hi', '1', ?, ?, '', ?)"
)


def database(tmp_path: Path) -> sqlite3.Connection:
    db = opened(tmp_path / "neoaprs.sqlite", FixedClock()).db
    db.execute("INSERT INTO radio (id, kind, type, enabled, position) VALUES (1, 'fm', 'kiss-serial', 1, 1)")
    db.execute("INSERT INTO radio (id, kind, type, enabled, position) VALUES (2, 'fm', 'dummy', 1, 2)")
    return db


def ids(db: sqlite3.Connection, query: str) -> list[int]:
    return [int(row[0]) for row in db.execute(query)]


def test_a_radio_that_was_real_before_keeps_its_real_past_and_loses_what_it_made_up(tmp_path: Path) -> None:
    db = database(tmp_path)
    db.execute(PACKET, (AT, "OH2REAL", "rf", 2))
    db.execute(PACKET, (AT, "Q1KUO", "dummy", 2))
    db.execute(MESSAGE, (1, AT, "in", "OH2REAL", "OH2GBA", "received", 0, 2))
    db.execute(MESSAGE, (2, AT, "in", "Q1KUO", "OH2GBA", "received", 0, 2))
    assert heard_for_real(db, 2)
    numbers = made_up_messages(db, 2, ["Q1KUO"], real=True)
    assert numbers == [2]
    delete_made_up(db, 2, ["Q1KUO"], numbers, real=True)
    assert ids(db, "SELECT id FROM message") == [1]
    assert [r[0] for r in db.execute("SELECT source FROM packet")] == ["OH2REAL"]


def test_a_message_of_ours_to_a_made_up_station_sent_on_another_radio_stays(tmp_path: Path) -> None:
    db = database(tmp_path)
    db.execute(PACKET, (AT, "Q1KUO", "dummy", 2))
    db.execute(MESSAGE, (1, AT, "out", "OH2GBA", "Q1KUO", "sending", 1, None))
    db.execute("INSERT INTO message_attempt (message_id, attempt, sent_at, path, radio) VALUES (1, 1, ?, '', 1)", (AT,))
    db.execute(MESSAGE, (2, AT, "out", "OH2GBA", "Q1KUO", "sending", 1, None))
    db.execute("INSERT INTO message_attempt (message_id, attempt, sent_at, path, radio) VALUES (2, 1, ?, '', 2)", (AT,))
    db.execute(MESSAGE, (3, AT, "out", "OH2GBA", "Q1KUO", "sending", 0, None))
    assert not heard_for_real(db, 2)
    assert made_up_messages(db, 2, ["Q1KUO"]) == [2, 3]


@pytest.mark.expects_errors
async def test_a_database_that_cannot_be_read_leaves_a_line_in_the_log(caplog: pytest.LogCaptureFixture) -> None:
    async def read(call: Any) -> Any:
        raise SqlError("disk I/O error")

    parts: Any = SimpleNamespace(
        stationbook=SimpleNamespace(stations=lambda: []),
        store=SimpleNamespace(db=SimpleNamespace(is_open=True, read=read)),
        packetlog=SimpleNamespace(forget_counts=lambda: None),
        aloha=SimpleNamespace(refresh=lambda: None),
        radio_forgotten=Signal("radio_forgotten"),
    )
    with caplog.at_level(logging.INFO, "neoaprs.pretend"):
        await forget_made_up(parts, 2)
    assert "could not be removed from the database" in caplog.text


async def test_the_bulletins_of_the_stations_only_the_dummy_heard_leave_the_board() -> None:
    now = FixedClock()()
    club, real = Station("Q2CLB", first_heard=now, last_heard=now), Station("OH2XYZ", first_heard=now, last_heard=now)
    club.heard_by, real.heard_by, real.heard_rf = {2: None}, {1: None}, 1  # type: ignore[dict-item]
    bulletins = Bulletins(BulletinLog())
    for sender in ("Q2CLB", "OH2XYZ"):
        bulletins._put(BulletinRecord(sender, "BLN1", "", "bulletin", "Net on Thursday", now, now))
    forgotten: list[str] = []
    parts: Any = SimpleNamespace(
        stationbook=SimpleNamespace(stations=lambda: [club, real], forget=forgotten.append),
        store=SimpleNamespace(db=None),
        bulletins=bulletins,
    )
    await forget_made_up(parts, 2)
    assert forgotten == ["Q2CLB"]
    assert [b.sender for b in bulletins.records()] == ["OH2XYZ"]
