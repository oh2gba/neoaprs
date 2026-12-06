"""Migration 49 (neoaprs/migrationsteps49.py): a station that was Radio only is so on every radio, the other settings
of the station stay, and the file comes out as a fresh one."""

from pathlib import Path

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, STAMP, raw, shape

PREF = "INSERT INTO station_pref (call, rf_only, alert_on_air, alert_within_km, alert_direct, updated_at) VALUES (?, ?, ?, ?, ?, ?)"


def _version_48(path: Path) -> None:
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 49")
    step_back(db, 48)
    db.execute("PRAGMA user_version = 48")
    db.execute("INSERT INTO radio (id, kind, type, enabled, position) VALUES (3, 'fm', 'kiss', 1, 3)")
    db.execute("INSERT INTO radio (id, kind, type, enabled, position) VALUES (5, 'hf', 'mercury', 1, 5)")
    db.execute(
        "INSERT INTO radio (id, kind, type, enabled, position, removed_at) VALUES (4, 'fm', 'kiss', 1, 4, ?)", (STAMP,)
    )
    db.execute(PREF, ("OH2RFO", 1, 0, None, 0, STAMP))
    db.execute(PREF, ("OH2BOTH", 1, 1, 25, 0, STAMP))
    db.execute(PREF, ("OH2ALR", 0, 1, None, 1, STAMP))
    db.close()


def test_a_station_ticked_radio_only_is_so_on_each_radio_and_nothing_else_is_lost(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    _version_48(path)
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION
    assert [(r[0], r[1], r[2]) for r in migrated.history()][48] == (49, "_v49", GOLDEN[49])
    live = [int(r[0]) for r in migrated.db.execute("SELECT id FROM radio WHERE removed_at IS NULL ORDER BY id")]
    assert len(live) >= 2
    ticks = migrated.db.execute("SELECT call, radio_id FROM station_rf_only ORDER BY call, radio_id").fetchall()
    assert ticks == sorted((call, id) for call in ("OH2BOTH", "OH2RFO") for id in live)
    assert migrated.db.execute(
        "SELECT call, alert_on_air, alert_within_km, alert_direct FROM station_pref ORDER BY call"
    ).fetchall() == [("OH2ALR", 1, None, 1), ("OH2BOTH", 1, 25, 0), ("OH2RFO", 0, None, 0)]
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()


def test_the_step_back_takes_the_table_away_and_leaves_the_old_column(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("INSERT INTO station_rf_only (call, radio_id) VALUES ('OH2RFO', 1)")
    step_back(db, 48)
    assert "station_rf_only" not in {str(r[0]) for r in db.execute("SELECT name FROM sqlite_master")}
    assert "rf_only" in {str(r[1]) for r in db.execute("PRAGMA table_info(station_pref)")}
    db.close()
