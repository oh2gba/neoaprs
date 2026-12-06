"""Migration 51 (neoaprs/migrationsteps51.py): the station keeps the people who may mail it, a name once in any
letters, and the file comes out as a fresh one."""

import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

PERSON = "INSERT INTO email_person (name, address, since, added) VALUES (?, ?, ?, ?)"


def test_the_table_is_made_empty_and_takes_a_name_once_in_any_letters(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 51")
    step_back(db, 50)
    db.execute("PRAGMA user_version = 50")
    db.close()
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION
    assert [(r[0], r[1], r[2]) for r in migrated.history()][50] == (51, "_v51", GOLDEN[51])
    assert migrated.db.execute("SELECT COUNT(*) FROM email_person").fetchone()[0] == 0
    migrated.db.execute(PERSON, ("john", "john@example.org", 7, 0))
    with pytest.raises(sqlite3.IntegrityError):
        migrated.db.execute(PERSON, ("JOHN", "other@example.org", 0, 1))
    with pytest.raises(sqlite3.IntegrityError):
        migrated.db.execute(PERSON, ("", "x@example.org", 0, 0))
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()


def test_the_step_back_takes_the_table_away(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    opened(path, FixedClock()).close()
    db = raw(path)
    step_back(db, 50)
    assert "email_person" not in {str(r[0]) for r in db.execute("SELECT name FROM sqlite_master")}
    db.close()
