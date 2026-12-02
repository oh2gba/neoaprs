"""Migration 43 (neoaprs/migrationsteps43.py): an object of ours can be paused. The database of 0.33.0
(at version 42) keeps its object, not paused, comes out as a fresh file is, and the column takes 0 or 1
only.
"""

import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.ownlog import OwnLog
from tests.support.clock import FixedClock
from tests.support.migrated import opened
from tests.support.storedb import store_at
from tests.test_migrations import GOLDEN, raw, shape
from tests.test_release_databases import MANIFEST, unpacked

TAG = "v0.33.0"


def test_the_database_of_0_33_0_is_of_version_42_and_keeps_its_object_with_the_rest_as_a_fresh_file(
    tmp_path: Path,
) -> None:
    path = unpacked(TAG, tmp_path / "old")
    before = raw(path)
    assert before.execute("PRAGMA user_version").fetchone() == (42,)
    rows = before.execute("SELECT * FROM own_object ORDER BY name").fetchall()
    before.close()
    assert rows
    migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][42] == (
        43,
        "_v43",
        GOLDEN[43],
    )
    assert shape(migrated.db) == shape(fresh.db)
    # the path (the tenth column) goes in migration 45
    assert migrated.db.execute("SELECT * FROM own_object ORDER BY name").fetchall() == [
        (*row[:9], *row[10:], 0) for row in rows
    ]
    migrated.close()
    fresh.close()


async def test_the_object_of_0_33_0_is_read_as_live(tmp_path: Path) -> None:
    store = await store_at(unpacked(TAG, tmp_path), FixedClock())
    assert store.db is not None
    [obj] = [o for o in await OwnLog(store.db).objects() if o.name == MANIFEST[TAG]["own_object"]["name"]]
    assert obj.alive and not obj.paused


def test_the_column_takes_0_or_1(tmp_path: Path) -> None:
    path = unpacked(TAG, tmp_path)
    opened(path, FixedClock()).close()
    db = raw(path)
    update = "UPDATE own_object SET paused = ?"
    for bad in (2, -1, None):
        with pytest.raises(sqlite3.IntegrityError, match="own_object_paused|NOT NULL"):
            db.execute(update, (bad,))
    for good in (1, 0):
        db.execute(update, (good,))
    db.close()
