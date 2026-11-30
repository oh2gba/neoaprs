"""Migration 42 (neoaprs/migrationsteps42.py): a station's digipeater kind as it was heard to work. A file of
version 41 with stations keeps every row as it was, none of them a digipeater heard, comes out as a fresh file
is, and the column takes `fillin`, `wide` or null only.
"""

import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.packetcodec import parse_stamp
from neoaprs.packetlog import PacketLog, station_row
from neoaprs.packetsql import upsert_station
from neoaprs.station import Station
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.support.storedb import store_at
from tests.test_migrations import GOLDEN, raw, shape

AT = parse_stamp("2026-11-30T19:20:21.123456Z")
# as version 41 kept them: a digipeater with its symbol and an ordinary station
STATIONS = [
    Station("OH2RCH-2", first_heard=AT, last_heard=AT, symbol_table="S", symbol_code="#", packets=9, heard_rf=9),
    Station("OH2GBA-7", first_heard=AT, last_heard=AT, symbol_table="/", symbol_code=">", packets=2, heard_rf=2),
]


def version_41(path: Path) -> None:
    """A database at version 41 with these stations."""
    opened(path, FixedClock()).close()
    db = raw(path)
    for station in STATIONS:
        upsert_station(db, station_row(station))
    db.execute("DELETE FROM schema_history WHERE version >= 42")
    step_back(db, 41)
    db.execute("PRAGMA user_version = 41")
    db.close()


def test_every_station_is_kept_with_no_kind_heard_and_the_file_is_as_a_fresh_one(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_41(path)
    before = raw(path)
    rows = before.execute("SELECT * FROM station ORDER BY call").fetchall()
    before.close()
    migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][41] == (
        42,
        "_v42",
        GOLDEN[42],
    )
    assert shape(migrated.db) == shape(fresh.db)
    assert migrated.db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert migrated.db.execute("SELECT * FROM station ORDER BY call").fetchall() == [(*row, None, 0) for row in rows]
    migrated.close()
    fresh.close()


async def test_the_station_cache_reads_the_old_rows_and_the_beacon_still_says_the_kind(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_41(path)
    clock = FixedClock()
    store = await store_at(path, clock)
    assert store.db is not None
    found = {s.call: s for s in await PacketLog(store.db, clock).stations()}
    assert found["OH2RCH-2"].digi_heard is None and found["OH2RCH-2"].digi == "wide"
    assert found["OH2GBA-7"].digi is None


def test_the_column_takes_fillin_wide_or_none(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_41(path)
    opened(path, FixedClock()).close()
    db = raw(path)
    update = "UPDATE station SET digi_heard = ? WHERE call = 'OH2RCH-2'"
    for bad in ("Wide", "fill-in", "", "digi"):
        with pytest.raises(sqlite3.IntegrityError, match="station_digi_heard"):
            db.execute(update, (bad,))
    for good in ("fillin", "wide", None):
        db.execute(update, (good,))
    db.close()
