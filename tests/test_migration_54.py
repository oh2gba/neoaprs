"""Migration 54 (neoaprs/migrationsteps54.py): AISStream closes on 31 Dec 2026, so a station of 0.42.2 that
had its ships from it gets them from Open Waters, and the stored AISStream key is deleted."""

from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

KEY = "0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c"  # made up


def version_53(path: Path, settings: dict[str, str]) -> None:
    """A database of 0.42.2 (version 53) with these settings rows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 54")
    step_back(db, 53)
    db.execute("PRAGMA user_version = 53")
    db.executemany("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", settings.items())
    db.close()


def migrated_rows(path: Path) -> dict[str, str]:
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION
    assert [(r[0], r[1], r[2]) for r in migrated.history()][53] == (54, "_v54", GOLDEN[54])
    rows = {str(k): str(v) for k, v in migrated.db.execute("SELECT key, value FROM settings")}
    fresh = opened(path.parent / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()
    return rows


@pytest.mark.parametrize(
    ("settings", "after"),
    [
        ({"map/ships": "aisstream", "map/ships_key": KEY}, {"map/ships": "openwaters"}),
        ({"map/ships": "aisstream"}, {"map/ships": "openwaters"}),
        ({"map/ships": "fintraffic", "map/ships_key": KEY}, {"map/ships": "fintraffic"}),
        (
            {"map/ships": "receiver", "map/ships_host": "192.168.1.5"},
            {"map/ships": "receiver", "map/ships_host": "192.168.1.5"},
        ),
        ({"map/ships_key": ""}, {}),
        ({}, {}),
    ],
)
def test_ships_from_aisstream_come_from_open_waters_and_the_key_goes(
    tmp_path: Path, settings: dict[str, str], after: dict[str, str]
) -> None:
    path = tmp_path / DB_NAME
    version_53(path, settings)
    rows = migrated_rows(path)
    assert {k: v for k, v in rows.items() if k.startswith("map/ships")} == after
    assert KEY not in rows.values()
