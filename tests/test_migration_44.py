"""Migration 44 (neoaprs/migrationsteps44.py): Wide is Packet's alone. A stored `wide` becomes `fillin` on a
Mercury, LoRa or Packet on HF radio (the 300-baud sound card, a TNC ticked On HF); every other row is left
as it is, and the file comes out as a fresh one.
"""

from pathlib import Path

from neoaprs.configradios import radios_from_rows
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.services.passoffer import digipeat_mode
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.support.seamshapes import frozen_air
from tests.test_migrations import GOLDEN, raw, shape

RADIOS = [
    (1, "fm", "kiss"),
    (2, "hf", "mercury"),
    (3, "fm", "direwolf-300"),
    (4, "fm", "kiss"),
    (5, "lora", "lora-tcp"),
    (6, "hf", "dummy-hf"),
    (7, "fm", "direwolf"),
    (8, "fm", "kenwood-tnc2"),
]
# radio, key, the stored word of version 43
STORED = [
    (1, "digipeat", "wide"),
    (2, "digipeat", "wide"),
    (3, "digipeat", " WIDE "),
    (4, "digipeat", "wide"),
    (4, "on_hf", "true"),
    (5, "digipeat", "wide"),
    (6, "digipeat", "off"),
    (7, "digipeat", "fillin"),
    (8, "digipeat", "wide"),
    (8, "on_hf", "false"),
]
EXPECTED = [
    (1, "wide", 1),
    (2, "fillin", 2),
    (3, "fillin", 2),
    (4, "fillin", 2),
    (5, "fillin", 2),
    (6, "off", 1),
    (7, "fillin", 1),
    (8, "wide", 1),
]


def version_43(path: Path) -> None:
    """A database at version 43 with eight radios, each with a `digipeat` row of its own."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 44")
    step_back(db, 43)
    db.execute("PRAGMA user_version = 43")
    db.execute("DELETE FROM radio_setting")
    db.execute("DELETE FROM radio")
    db.executemany(
        "INSERT INTO radio (id, kind, type, name, enabled, position) VALUES (?, ?, ?, '', 1, ?)",
        [(id, kind, type, id) for id, kind, type in RADIOS],
    )
    db.executemany("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, ?, ?)", STORED)
    db.close()


def test_wide_on_a_slow_radio_is_fill_in_and_the_file_is_as_a_fresh_one(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_43(path)
    migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][43] == (
        44,
        "_v44",
        GOLDEN[44],
    )
    assert shape(migrated.db) == shape(fresh.db)
    rows = migrated.db.execute(
        "SELECT radio_id, value, rev FROM radio_setting WHERE key = 'digipeat' ORDER BY radio_id"
    ).fetchall()
    assert rows == EXPECTED, "Packet at 1200 baud keeps Wide (1, and 8 whose On HF is not ticked)"
    migrated.close()
    fresh.close()


def test_the_radios_repeat_as_before_after_the_migration(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_43(path)
    migrated = opened(path, FixedClock())
    specs = radios_from_rows(
        migrated.db.execute("SELECT id, kind, type, name, enabled, position, removed_at FROM radio").fetchall(),
        migrated.db.execute("SELECT radio_id, key, value FROM radio_setting").fetchall(),
    )
    migrated.close()
    modes = [digipeat_mode(frozen_air(spec)) for spec in sorted(specs, key=lambda spec: spec.id)]
    assert modes == ["wide", "fillin", "fillin", "fillin", "fillin", "off", "fillin", "wide"]
