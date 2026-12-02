"""Migration 45 (neoaprs/migrationsteps45.py): one gateway for the station, by its own call. The first pair
that is on (else the first) is kept, every other pair and every pair's SSID go, and a kept gateway that is on
has the beacon sent on both its radios; the file comes out as a fresh one.
"""

from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

RADIOS = [(1, "fm", "kiss"), (2, "hf", "mercury"), (3, "fm", "kiss"), (4, "lora", "lora-tcp")]


def version_44(path: Path, settings: list[tuple[str, str]], beacons: list[tuple[int, str]]) -> None:
    """A database at version 44 with four radios, these settings rows and these `beacon` rows."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 45")
    step_back(db, 44)
    db.execute("PRAGMA user_version = 44")
    db.execute("DELETE FROM radio_setting")
    db.execute("DELETE FROM radio")
    db.executemany(
        "INSERT INTO radio (id, kind, type, name, enabled, position) VALUES (?, ?, ?, '', 1, ?)",
        [(id, kind, type, id) for id, kind, type in RADIOS],
    )
    db.executemany("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, 'beacon', ?)", beacons)
    db.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", settings)
    db.close()


def migrated_rows(tmp_path: Path, settings: list[tuple[str, str]], beacons: list[tuple[int, str]]):  # type: ignore[no-untyped-def]
    path = tmp_path / DB_NAME
    version_44(path, settings, beacons)
    migrated = opened(path, FixedClock())
    pairs = migrated.db.execute("SELECT key, value FROM settings WHERE key GLOB 'pair/*' ORDER BY key").fetchall()
    beacon = migrated.db.execute(
        "SELECT radio_id, value, rev FROM radio_setting WHERE key = 'beacon' ORDER BY radio_id"
    ).fetchall()
    migrated.close()
    return pairs, beacon


def test_the_first_gateway_that_is_on_is_kept_and_the_file_is_as_a_fresh_one(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_44(
        path,
        [
            ("pair/1/2/enabled", "false"),
            ("pair/1/2/ssid", "14"),
            ("pair/1/3/enabled", "true"),
            ("pair/1/3/ssid", "15"),
            ("pair/2/3/enabled", "true"),
            ("pair/2/3/ssid", "13"),
        ],
        [(1, "false")],
    )
    migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][44] == (
        45,
        "_v45",
        GOLDEN[45],
    )
    assert shape(migrated.db) == shape(fresh.db)
    pairs = migrated.db.execute("SELECT key, value FROM settings WHERE key GLOB 'pair/*' ORDER BY key").fetchall()
    assert pairs == [("pair/1/3/enabled", "true")]
    beacon = migrated.db.execute(
        "SELECT radio_id, value, rev FROM radio_setting WHERE key = 'beacon' ORDER BY radio_id"
    ).fetchall()
    assert beacon == [(1, "true", 2), (3, "true", 1)], "the beacon goes out on both radios of the gateway"
    migrated.close()
    fresh.close()


@pytest.mark.parametrize(
    ("settings", "pairs"),
    [
        (
            [("pair/2/4/enabled", "false"), ("pair/1/3/enabled", "no"), ("pair/1/3/ssid", "")],
            [("pair/1/3/enabled", "no")],
        ),
        ([("pair/3/4/enabled", " TRUE "), ("pair/1/2/enabled", "false")], [("pair/3/4/enabled", " TRUE ")]),
        ([("pair/1/2/ssid", "12")], []),
        ([], []),
    ],
    ids=["none-on-the-first-kept", "on-wins-over-a-lower-off", "an-ssid-alone", "no-pair"],
)
def test_without_a_gateway_on_the_first_pair_is_kept_off_and_no_beacon_is_touched(
    tmp_path: Path, settings: list[tuple[str, str]], pairs: list[tuple[str, str]]
) -> None:
    found, beacon = migrated_rows(tmp_path, settings, [(3, "false")])
    assert found == pairs
    on = any(value.strip().lower() == "true" for _, value in pairs)
    assert beacon == ([(3, "true", 2), (4, "true", 1)] if on else [(3, "false", 1)])


def test_a_removed_radio_of_the_gateway_gets_no_beacon_row(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_44(path, [("pair/1/2/enabled", "true")], [])
    db = raw(path)
    db.execute("UPDATE radio SET removed_at = '2026-12-01T10:00:00.000000Z' WHERE id = 2")
    db.close()
    migrated = opened(path, FixedClock())
    beacon = migrated.db.execute("SELECT radio_id, value FROM radio_setting WHERE key = 'beacon'").fetchall()
    migrated.close()
    assert beacon == [(1, "true")]
