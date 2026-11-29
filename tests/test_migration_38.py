"""Migration 38 (neoaprs/migrationsteps38.py): when each radio last heard a station direct. A file
of version 37 with what its radios heard of the stations keeps every row as it was, with no time of
a direct hearing, comes out as a fresh file is, and the column takes a time of the stamps' form only.
"""

import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.packetlog import PacketLog, station_row
from neoaprs.packetcodec import parse_stamp
from neoaprs.packetsql import upsert_station
from neoaprs.radiospec import RadioHeard
from neoaprs.station import Station
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.support.storedb import store_at
from tests.test_migrations import GOLDEN, raw, shape

STAMP = "2026-11-29T11:03:27.123456Z"
EARLIER = "2026-11-29T11:03:18.000000Z"
# call, radio, heard, last_at, last_path: as version 37 kept them
HEARD = [
    ("OH2CUB", 1, 1, STAMP, "OH2RCH-3*"),
    ("OH2CUB", 2, 3, EARLIER, ""),
    ("OH2RDG", 1, 40, STAMP, "OH2RCH-2*,WIDE2-1"),
    ("OH2OLD", 3, 1, None, ""),
]


def version_37(path: Path) -> None:
    """A database at version 37 with these stations and what their radios heard."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 38")
    step_back(db, 37)
    db.execute("PRAGMA user_version = 37")
    for call in sorted({row[0] for row in HEARD}):
        at = parse_stamp(STAMP)
        upsert_station(db, station_row(Station(call, first_heard=at, last_heard=at, packets=4, heard_rf=4)))
    db.executemany(
        "INSERT INTO station_radio (call, radio_id, heard, last_at, last_path) VALUES (?, ?, ?, ?, ?)", HEARD
    )
    db.close()


def test_every_row_is_kept_with_no_direct_time_and_the_file_is_as_a_fresh_one(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_37(path)
    migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][37] == (
        38,
        "_v38",
        GOLDEN[38],
    )
    assert shape(migrated.db) == shape(fresh.db)
    assert migrated.db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert migrated.db.execute(
        "SELECT call, radio_id, heard, last_at, last_path, direct_at FROM station_radio ORDER BY call, radio_id"
    ).fetchall() == sorted((*row, None) for row in HEARD)
    migrated.close()
    fresh.close()


async def test_the_station_cache_reads_the_old_rows_as_never_heard_direct(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_37(path)
    clock = FixedClock()
    store = await store_at(path, clock)
    assert store.db is not None
    cub = {s.call: s for s in await PacketLog(store.db, clock).stations()}["OH2CUB"]
    assert cub.heard_by == {
        1: RadioHeard(1, parse_stamp(STAMP), ("OH2RCH-3*",)),
        2: RadioHeard(3, parse_stamp(EARLIER), ()),
    }


def test_the_column_takes_a_time_of_the_stamps_form_or_none(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_37(path)
    opened(path, FixedClock()).close()
    db = raw(path)
    update = "UPDATE station_radio SET direct_at = ? WHERE call = 'OH2RDG'"
    for bad in ("yesterday", "2026-11-29 11:03:27", "2026-11-29T11:03:27Z", ""):
        with pytest.raises(sqlite3.IntegrityError, match="station_radio_direct_at_form"):
            db.execute(update, (bad,))
    db.execute(update, (STAMP,))
    db.execute(update, (None,))
    db.close()
