"""Migration 48 (neoaprs/migrationsteps48.py): every packet kept so far says its path was not cut, and the file
comes out as a fresh one."""

from pathlib import Path

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

PACKET = (
    "2026-12-01T10:00:00.000000Z",
    "in",
    b"raw",
    "OH2GBA",
    "APZNEO",
    "WIDE1-1*",
    "status",
    "Hello",
    '{"type":"status","text":"Hello"}',
    None,
    "rf",
    2,
)


def test_a_packet_kept_before_says_its_path_was_not_cut_and_the_file_is_as_a_fresh_one(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 48")
    step_back(db, 47)
    db.execute("PRAGMA user_version = 47")
    db.execute(
        "INSERT INTO packet (heard_at, direction, raw, source, destination, path, kind, summary, decoded, error, via, radio) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        PACKET,
    )
    db.close()
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION
    assert [(r[0], r[1], r[2]) for r in migrated.history()][47] == (48, "_v48", GOLDEN[48])
    assert migrated.db.execute("SELECT source, path_cut FROM packet").fetchall() == [("OH2GBA", 0)]
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()
