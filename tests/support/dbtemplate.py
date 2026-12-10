"""A new database file as a copy: the migrations run once per worker into a template, and a test that opens a
file that is not there yet gets the template's bytes, its `schema_history.applied` stamped by the test's clock.
The tests of the chain of steps (FROM_ZERO) still migrate from zero; tests/test_dbtemplate.py holds a copy to a
fresh build with `differences`.

A copy and a fresh build are the same database without being the same bytes on every SQLite: the header's file
change counter and version-valid-for number (offsets 24 and 92) count the writes, the SQLite version number
(offset 96) is the last writer's, and a row the stamp rewrote may be put elsewhere in its page or on another page,
leaving the old bytes as free space that nothing reads. `differences` compares what is read instead."""

import os
import sqlite3
import tempfile
from pathlib import Path

import pytest

from neoaprs import dbopen, migrations
from neoaprs.clock import Clock, to_unix, utcnow
from neoaprs.dbfile import DEFAULT_BUSY_MS

# Test files and folders that migrate from zero: the chain of steps, its faults and the databases of the releases.
# The tests of one step (test_migration_<n>.py and the like) build the newest file and step it back, which the
# template does as well; the step under test still runs when they open it again.
FROM_ZERO = ("test_migrations.py", "test_make_release_db", "test_release_databases", "test_properties_releases")
FROM_ZERO_FOLDERS = ("safety",)

REAL_OPEN = migrations.open_database
_SHIPPED = (migrations._step, migrations._record_step, migrations.source_hash, *migrations.MIGRATIONS)
_made: dict[str, bytes] = {}


def _shipped() -> bool:
    """Whether the migrations are those of the tree: a test that changed one has them run."""
    now = (migrations._step, migrations._record_step, migrations.source_hash, *migrations.MIGRATIONS)
    return now == _SHIPPED and migrations.SCHEMA_VERSION == len(migrations.MIGRATIONS)


def _built(shape: str) -> bytes:
    if shape not in _made:
        folder = Path(tempfile.mkdtemp(prefix="neoaprs-dbtemplate-"))
        try:
            path = folder / "template.sqlite"
            (_newest if shape == "newest" else _old)(path)
            _made[shape] = path.read_bytes()
        finally:
            for each in sorted(folder.rglob("*"), reverse=True):
                each.rmdir() if each.is_dir() else each.unlink()
            folder.rmdir()
    return _made[shape]


def _newest(path: Path) -> None:
    db, why = REAL_OPEN(path)
    assert db is not None, why
    db.close()


def _old(path: Path) -> None:
    from tests.support.migrated import step_back

    _newest(path)
    db = sqlite3.connect(str(path), isolation_level=None)
    db.execute("DELETE FROM schema_history WHERE version > 30")
    step_back(db, 30)
    db.execute("PRAGMA user_version = 30")
    db.close()


def is_new(path: Path) -> bool:
    """Whether opening `path` would make a new database: nothing of it there, its folder there."""
    siblings = [path.with_name(path.name + end) for end in ("", "-wal", "-journal", ".tmp")]
    return path.parent.is_dir() and not any(os.path.lexists(each) for each in siblings)


def lay(path: Path, clock: Clock, shape: str = "newest", mode: int = 0o666) -> bool:
    """Put the template of `shape` at `path` (which must be new), stamped by `clock`; False when there is none."""
    if not _shipped():
        return False
    data = _built(shape)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), mode)
    except FileExistsError:
        return False
    with os.fdopen(fd, "wb") as out:
        out.write(data)
    db = sqlite3.connect(str(path), isolation_level=None)
    try:
        db.execute("UPDATE schema_history SET applied = ?", (to_unix(clock()),))
    finally:
        db.close()
    return True


# The settings of the file a reader depends on; the page count and the free pages are where SQLite put the rows.
PRAGMAS = ("user_version", "application_id", "journal_mode", "page_size", "auto_vacuum", "encoding")


def _contents(path: Path) -> dict[str, object]:
    """What a reader of the file gets: the schema's text, every table's rows by rowid, the settings of the file."""
    db = sqlite3.connect(str(path), isolation_level=None)
    try:
        found: dict[str, object] = {pragma: db.execute(f"PRAGMA {pragma}").fetchone()[0] for pragma in PRAGMAS}
        found["integrity"] = db.execute("PRAGMA integrity_check").fetchall()
        found["schema"] = db.execute("SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY 1, 2").fetchall()
        for (table,) in db.execute("SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY name").fetchall():
            try:
                rows = db.execute(f'SELECT rowid, * FROM "{table}" ORDER BY rowid').fetchall()
            except sqlite3.OperationalError:  # WITHOUT ROWID
                rows = sorted(db.execute(f'SELECT * FROM "{table}"').fetchall(), key=repr)
            found[f"table {table}"] = rows
        return found
    finally:
        db.close()


def differences(a: Path, b: Path) -> list[str]:
    """What a reader would find different between the databases `a` and `b`, by name; empty when they are the same."""
    one, other = _contents(a), _contents(b)
    return [name for name in sorted(one.keys() | other.keys()) if one.get(name) != other.get(name)]


def open_from_template(
    path: str | Path, busy_ms: int = DEFAULT_BUSY_MS, clock: Clock = utcnow
) -> tuple[sqlite3.Connection | None, str]:
    """`open_database`, with a new file laid from the template first; the real opening runs on it."""
    if str(path) != ":memory:" and is_new(Path(path)):
        lay(Path(path), clock)
    return REAL_OPEN(path, busy_ms, clock)


def from_zero(request: pytest.FixtureRequest) -> bool:
    path = request.path
    return (
        "migrations_from_zero" in request.fixturenames
        or path.name.startswith(FROM_ZERO)
        or any(folder in path.parent.parts for folder in FROM_ZERO_FOLDERS)
    )


@pytest.fixture(autouse=True)
def migrated_from_a_template(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """A new database a test opens is the template's copy, unless the test migrates from zero (`from_zero`)."""
    if not from_zero(request):
        monkeypatch.setattr(dbopen, "open_database", open_from_template)
        monkeypatch.setattr("tests.support.migrated.open_database", open_from_template)


@pytest.fixture
def migrations_from_zero() -> None:
    """The test's new databases are made by every migration step, not copied from the template."""
