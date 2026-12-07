"""Migration 52 (neoaprs/migrationsteps52.py): the station's antenna of 0.41.0 becomes every radio's own, so
each radio's beacon carries the PHG it carried before, and the file comes out as a fresh one."""

import logging
from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs.config import Config
from neoaprs.configradios import antenna_of, radios_from_rows
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from neoaprs.services.beaconframe import BeaconFrames
from tests.support.clock import FixedClock
from tests.support.env import ON_AIR
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

RADIOS = [(1, "fm", "kiss"), (2, "hf", "mercury"), (3, "lora", "lora-tcp"), (4, "fm", "tnc-text"), (5, "fm", "kiss")]
OLD = {
    "beacon/power_w": "25",
    "beacon/antenna_height_m": "12",
    "beacon/antenna_gain_db": "6",
    "beacon/antenna_direction": "NE",
}


def version_51(path: Path, settings: dict[str, str], own: list[tuple[int, str, str]] | None = None) -> None:
    """A database at version 51 with three radios that can send, one that only receives, one removed, and the
    station's antenna rows of 0.41.0."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 52")
    step_back(db, 51)
    db.execute("PRAGMA user_version = 51")
    db.execute("DELETE FROM radio_setting")
    db.execute("DELETE FROM radio")
    db.executemany(
        "INSERT INTO radio (id, kind, type, name, enabled, position) VALUES (?, ?, ?, '', 1, ?)",
        [(id, kind, type, id) for id, kind, type in RADIOS],
    )
    db.execute("UPDATE radio SET removed_at = '2026-12-01T10:00:00.000000Z', enabled = 0 WHERE id = 5")
    db.executemany("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, ?, ?)", own or [])
    db.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", settings.items())
    db.close()


def _radios(path: Path) -> tuple[list[tuple[int, str, str]], list[str], tuple[object, ...]]:
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION
    assert [(r[0], r[1], r[2]) for r in migrated.history()][51] == (52, "_v52", GOLDEN[52])
    rows = migrated.db.execute(
        "SELECT radio_id, key, value FROM radio_setting WHERE key GLOB '*antenna*' OR key = 'power_w' ORDER BY 1, 2"
    ).fetchall()
    left = [r[0] for r in migrated.db.execute("SELECT key FROM settings WHERE key GLOB 'beacon/*antenna*'")]
    left += [r[0] for r in migrated.db.execute("SELECT key FROM settings WHERE key = 'beacon/power_w'")]
    specs = radios_from_rows(
        migrated.db.execute("SELECT id, kind, type, name, enabled, position, removed_at FROM radio").fetchall(),
        migrated.db.execute("SELECT radio_id, key, value FROM radio_setting").fetchall(),
    )
    fresh = opened(path.parent / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()
    return rows, left, tuple(antenna_of(spec) for spec in specs)


def test_the_station_antenna_becomes_the_own_of_every_radio_there_of_any_type_and_its_rows_go(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_51(path, OLD)
    with caplog.at_level(logging.INFO, logger="neoaprs.migrationsteps52"):
        rows, left, antennas = _radios(path)
    assert "the antenna of the station is now that of 4 radio(s)" in caplog.messages
    assert left == []
    assert rows == [
        (id, key, value)
        for id in (1, 2, 3, 4)
        for key, value in sorted(
            {"power_w": "25", "antenna_height_m": "12", "antenna_gain_db": "6", "antenna_direction": "NE"}.items()
        )
    ]
    assert antennas == ((25, 12, 6, "NE"),) * 4 + (None,), "each radio's beacon carries the PHG the station's carried"


def test_no_power_stays_no_phg_and_a_radio_keeps_a_row_of_its_own(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_51(path, {"beacon/antenna_height_m": "30"}, [(2, "power_w", "100")])
    rows, left, antennas = _radios(path)
    assert left == []
    assert rows == [
        (1, "antenna_height_m", "30"),
        (2, "antenna_height_m", "30"),
        (2, "power_w", "100"),
        (3, "antenna_height_m", "30"),
        (4, "antenna_height_m", "30"),
    ]
    assert antennas == (None, (100, 30, 0, "omni"), None, None, None)


def test_nothing_stored_writes_nothing(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_51(path, {})
    rows, left, antennas = _radios(path)
    assert rows == [] and left == [] and antennas == (None,) * 5


def test_a_value_the_settings_did_not_take_is_left_out_as_before(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_51(path, {"beacon/power_w": "lots", "beacon/antenna_gain_db": "99"})
    antennas = _radios(path)[2]
    assert antennas == (None,) * 5
    assert Config.from_data({"beacon/power_w": "5"}).comment_limit == 43, "the station's key of before is no setting"


def test_a_receive_only_igate_keeps_the_phg_of_its_position(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_51(path, {"beacon/power_w": "25", "beacon/antenna_height_m": "12"})
    migrated = opened(path, FixedClock())
    specs = radios_from_rows(
        migrated.db.execute("SELECT id, kind, type, name, enabled, position, removed_at FROM radio WHERE id = 4"),
        migrated.db.execute("SELECT radio_id, key, value FROM radio_setting"),
    )
    migrated.close()
    config = replace(ON_AIR, radios=specs)
    assert b"PHG" in BeaconFrames(lambda: config, None, FixedClock()).position_info()
