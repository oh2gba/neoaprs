"""The template database of tests/support/dbtemplate.py: a copy is byte for byte what the migrations build, apart
from `schema_history.applied`, which the test's clock stamps; a test that changes the migrations gets them run."""

import sqlite3
from pathlib import Path

import pytest

from neoaprs import dbopen, migrations
from neoaprs.clock import to_unix, utc
from tests.support import dbtemplate
from tests.support.clock import FixedClock
from tests.support.migrated import step_back
from tests.support.migrated31 import at_thirty
from tests.support.migrated32 import old_database


def closed(db: sqlite3.Connection | None) -> None:
    assert db is not None
    db.close()


def test_a_copy_is_byte_for_byte_a_fresh_build_with_the_history_stamped_by_the_tests_clock(tmp_path: Path) -> None:
    clock = FixedClock(utc(2031, 5, 6, 7, 8, 9))
    closed(dbtemplate.REAL_OPEN(tmp_path / "fresh.sqlite", clock=clock)[0])
    closed(dbtemplate.open_from_template(tmp_path / "copy.sqlite", clock=clock)[0])
    assert (tmp_path / "copy.sqlite").read_bytes() == (tmp_path / "fresh.sqlite").read_bytes()
    db = sqlite3.connect(tmp_path / "copy.sqlite")
    assert {row[0] for row in db.execute("SELECT applied FROM schema_history")} == {to_unix(clock())}
    db.close()


def test_the_old_shape_of_both_helpers_is_byte_for_byte_the_steps_back_from_a_fresh_build(tmp_path: Path) -> None:
    clock = FixedClock(utc(2031, 5, 6, 7, 8, 9))
    closed(dbtemplate.REAL_OPEN(tmp_path / "fresh.sqlite", clock=clock)[0])
    db = sqlite3.connect(tmp_path / "fresh.sqlite", isolation_level=None)
    db.execute("DELETE FROM schema_history WHERE version > 30")
    step_back(db, 30)
    db.execute("PRAGMA user_version = 30")
    db.close()
    old_database(tmp_path / "copy.sqlite", clock).close()
    at_thirty(tmp_path / "thirty.sqlite", clock).close()
    assert (tmp_path / "copy.sqlite").read_bytes() == (tmp_path / "fresh.sqlite").read_bytes()
    assert (tmp_path / "thirty.sqlite").read_bytes() == (tmp_path / "fresh.sqlite").read_bytes()


def test_a_file_that_is_there_or_whose_restore_was_cut_off_is_not_laid(tmp_path: Path) -> None:
    (tmp_path / "there.sqlite").write_bytes(b"")
    (tmp_path / "cut.sqlite.tmp").write_bytes(b"")
    assert not dbtemplate.is_new(tmp_path / "there.sqlite")
    assert not dbtemplate.is_new(tmp_path / "cut.sqlite")
    assert not dbtemplate.is_new(tmp_path / "no-folder" / "new.sqlite")
    assert dbtemplate.is_new(tmp_path / "new.sqlite")


def test_with_the_migrations_changed_by_a_test_they_run_and_nothing_is_laid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[int] = []
    steps = [*migrations.MIGRATIONS]
    monkeypatch.setattr(migrations, "MIGRATIONS", [*steps[:-1], lambda db: ran.append(1) or steps[-1](db)])
    assert not dbtemplate.lay(tmp_path / "new.sqlite", FixedClock())
    closed(dbtemplate.open_from_template(tmp_path / "new.sqlite")[0])
    assert ran == [1]


def test_a_test_of_the_migrations_opens_with_the_real_steps(migrations_from_zero: None) -> None:
    assert dbopen.open_database is dbtemplate.REAL_OPEN
