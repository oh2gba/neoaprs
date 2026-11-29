"""Migration 39 (neoaprs/migrationsteps39.py): a radio's digipeater becomes a choice. A stored true is
Fill-in, what the tick read as off is Disabled, a radio without a row keeps none, and a choice already
stored is left as it is.
"""

from pathlib import Path

from neoaprs.configradios import radios_from_rows
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

RADIOS = [
    (1, "fm", "kenwood-tnc2", 1),
    (2, "hf", "mercury", 2),
    (3, "fm", "direwolf", 3),
    (4, "fm", "kiss", 4),
    (5, "hf", "dummy-hf", 5),
    (6, "fm", "dummy", 6),
    (7, "lora", "lora-tcp", 7),
]
# radio, the stored digipeat word of version 38
STORED = [(1, "true"), (2, "TRUE"), (3, "false"), (4, " yes "), (5, "perhaps"), (6, "fillin")]
EXPECTED = [(1, "fillin", 2), (2, "fillin", 2), (3, "off", 2), (4, "fillin", 2), (5, "off", 2), (6, "fillin", 1)]


def version_38(path: Path) -> None:
    """A database at version 38 with seven radios, six with a `digipeat` row of their own."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 39")
    step_back(db, 38)
    db.execute("PRAGMA user_version = 38")
    db.execute("DELETE FROM radio_setting")
    db.execute("DELETE FROM radio")
    db.executemany("INSERT INTO radio (id, kind, type, name, enabled, position) VALUES (?, ?, ?, '', 1, ?)", RADIOS)
    db.executemany("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, 'digipeat', ?)", STORED)
    db.execute("INSERT INTO radio_setting (radio_id, key, value) VALUES (1, 'beacon', 'true')")
    db.close()


def test_true_is_fill_in_off_is_disabled_and_the_file_is_as_a_fresh_one(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_38(path)
    migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][38] == (
        39,
        "_v39",
        GOLDEN[39],
    )
    assert shape(migrated.db) == shape(fresh.db)
    rows = migrated.db.execute(
        "SELECT radio_id, value, rev FROM radio_setting WHERE key = 'digipeat' ORDER BY radio_id"
    ).fetchall()
    assert rows == EXPECTED, "a radio without a row (7) gets none: it is Disabled by default"
    assert migrated.db.execute("SELECT value FROM radio_setting WHERE key = 'beacon'").fetchall() == [("true",)]
    migrated.close()
    fresh.close()


def test_the_radios_read_the_choice_after_the_migration(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_38(path)
    migrated = opened(path, FixedClock())
    specs = radios_from_rows(
        migrated.db.execute("SELECT id, kind, type, name, enabled, position, removed_at FROM radio").fetchall(),
        migrated.db.execute("SELECT radio_id, key, value FROM radio_setting").fetchall(),
    )
    radios = {spec.id: spec for spec in specs}
    assert [radios[n].value("digipeat") for n in (1, 2, 3, 4, 5, 6)] == [
        "fillin",
        "fillin",
        "off",
        "fillin",
        "off",
        "fillin",
    ]
    assert radios[1].value("digipeat") == "fillin" and not radios[7].settings.get("digipeat")
    migrated.close()
