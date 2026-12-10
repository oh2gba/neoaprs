"""The template database of tests/support/dbtemplate.py: a copy is the database the migrations build, its
`schema_history.applied` stamped by the test's clock; a test that changes the migrations gets them run. The two are
compared as a reader finds them (`differences`), since their bytes may differ where nothing is read."""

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


def test_a_copy_is_a_fresh_build_with_the_history_stamped_by_the_tests_clock(tmp_path: Path) -> None:
    clock = FixedClock(utc(2031, 5, 6, 7, 8, 9))
    closed(dbtemplate.REAL_OPEN(tmp_path / "fresh.sqlite", clock=clock)[0])
    closed(dbtemplate.open_from_template(tmp_path / "copy.sqlite", clock=clock)[0])
    assert dbtemplate.differences(tmp_path / "copy.sqlite", tmp_path / "fresh.sqlite") == []
    db = sqlite3.connect(tmp_path / "copy.sqlite")
    assert {row[0] for row in db.execute("SELECT applied FROM schema_history")} == {to_unix(clock())}
    db.close()


def test_the_old_shape_of_both_helpers_is_the_steps_back_from_a_fresh_build(tmp_path: Path) -> None:
    clock = FixedClock(utc(2031, 5, 6, 7, 8, 9))
    closed(dbtemplate.REAL_OPEN(tmp_path / "fresh.sqlite", clock=clock)[0])
    db = sqlite3.connect(tmp_path / "fresh.sqlite", isolation_level=None)
    db.execute("DELETE FROM schema_history WHERE version > 30")
    step_back(db, 30)
    db.execute("PRAGMA user_version = 30")
    db.close()
    old_database(tmp_path / "copy.sqlite", clock).close()
    at_thirty(tmp_path / "thirty.sqlite", clock).close()
    assert dbtemplate.differences(tmp_path / "copy.sqlite", tmp_path / "fresh.sqlite") == []
    assert dbtemplate.differences(tmp_path / "thirty.sqlite", tmp_path / "fresh.sqlite") == []


def a_database(path: Path) -> None:
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("PRAGMA journal_mode = WAL")
    db.execute("PRAGMA user_version = 7")
    db.execute("CREATE TABLE note (id INTEGER PRIMARY KEY, text TEXT NOT NULL)")
    db.execute("CREATE TABLE pair (a TEXT, b TEXT, PRIMARY KEY (a, b)) WITHOUT ROWID")
    db.executemany("INSERT INTO note (text) VALUES (?)", [(f"note {n}",) for n in range(200)])
    db.executemany("INSERT INTO pair VALUES (?, ?)", [("x", "1"), ("y", "2")])
    db.close()


def written(path: Path, *statements: str) -> None:
    db = sqlite3.connect(path, isolation_level=None)
    for statement in statements:
        db.execute(statement)
    db.close()


def test_the_same_database_in_other_bytes_is_the_same_as_another_sqlite_may_write_it(tmp_path: Path) -> None:
    a_database(tmp_path / "a.sqlite")
    (tmp_path / "b.sqlite").write_bytes((tmp_path / "a.sqlite").read_bytes())
    # a row rewritten elsewhere in its page with the old bytes left as free space, pages taken and freed
    written(
        tmp_path / "b.sqlite",
        "UPDATE note SET text = text || ' and more words than it had' WHERE id = 5",
        "UPDATE note SET text = 'note 4' WHERE id = 5",
        "CREATE TABLE gone (blob BLOB)",
        "INSERT INTO gone VALUES (zeroblob(100000))",
        "DROP TABLE gone",
    )
    # the header as another SQLite leaves it: another count of writes, another version number
    data = bytearray((tmp_path / "b.sqlite").read_bytes())
    data[24:28] = data[92:96] = (1000).to_bytes(4, "big")
    data[96:100] = (3099001).to_bytes(4, "big")
    (tmp_path / "b.sqlite").write_bytes(bytes(data))
    assert (tmp_path / "b.sqlite").read_bytes() != (tmp_path / "a.sqlite").read_bytes()
    assert dbtemplate.differences(tmp_path / "a.sqlite", tmp_path / "b.sqlite") == []


@pytest.mark.parametrize(
    ("statements", "found"),
    [
        (("UPDATE note SET text = 'other' WHERE id = 5",), ["table note"]),
        (("DELETE FROM note WHERE id = 200", "INSERT INTO note (id, text) VALUES (201, 'note 199')"), ["table note"]),
        (("INSERT INTO pair VALUES ('z', '3')",), ["table pair"]),
        (("CREATE INDEX note_text ON note (text)",), ["schema"]),
        (("PRAGMA user_version = 8",), ["user_version"]),
        (("PRAGMA journal_mode = DELETE",), ["journal_mode"]),
        (("PRAGMA application_id = 5",), ["application_id"]),
    ],
)
def test_a_row_the_schema_or_a_setting_of_the_file_that_differs_is_named(
    tmp_path: Path, statements: tuple[str, ...], found: list[str]
) -> None:
    a_database(tmp_path / "a.sqlite")
    a_database(tmp_path / "b.sqlite")
    written(tmp_path / "b.sqlite", *statements)
    assert dbtemplate.differences(tmp_path / "a.sqlite", tmp_path / "b.sqlite") == found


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
