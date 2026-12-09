"""Migration 17 (neoaprs/migrationsteps12to21.py): the stations' own timeouts
(`station_pref.hide_after_min`) are cleared once with a log line each; a row with nothing else is
deleted.
"""

import logging
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.migrationlog import MIGRATION_LOG
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.support.migrated32 import SAID
from tests.test_migrations import GOLDEN, STAMP, raw

#           call       path              hide_after_min  attempts  rf_only
ROWS = [
    ("OH2PATH", "WIDE2-1", None, None, 0),
    ("OH2BOTH", "OH2RCH-2", 45, None, 0),
    ("OH2TIME", None, 90, None, 0),
    ("OH2NEVR", None, 0, None, 0),
    ("OH2RFTM", None, 30, None, 1),
    ("OH2DIRT", "", 10080, None, 0),
    ("OH2ATTM", None, 5, 2, 0),
    ("OH2ATT", None, None, 3, 0),
    ("OH2RFON", None, None, None, 1),
]


def version_sixteen(path: Path, clock: FixedClock) -> None:
    """A database as version 16 left it, with these station preferences."""
    opened(path, clock).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 17")
    step_back(db, 16)
    db.execute("PRAGMA user_version = 16")
    for call, pref_path, minutes, attempts, rf_only in ROWS:
        db.execute(
            "INSERT INTO station_pref (call, path, hide_after_min, attempts, rf_only, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (call, pref_path, minutes, attempts, rf_only, STAMP),
        )
    db.close()


def migrate(folder: Path):  # type: ignore[no-untyped-def]
    clock = FixedClock()
    folder.mkdir(parents=True, exist_ok=True)
    old = folder / DB_NAME
    version_sixteen(old, clock)
    migrated = opened(old, clock)
    assert migrated.version() == SCHEMA_VERSION >= 17
    assert [(r[0], r[1], r[2]) for r in migrated.history()][16:] == [
        (17, "_v17", GOLDEN[17]),
        (18, "_v18", GOLDEN[18]),
        (19, "_v19", GOLDEN[19]),
        (20, "_v20", GOLDEN[20]),
        (21, "_v21", GOLDEN[21]),
        (22, "_v22", GOLDEN[22]),
        (23, "_v23", GOLDEN[23]),
        (24, "_v24", GOLDEN[24]),
        (25, "_v25", GOLDEN[25]),
        (26, "_v26", GOLDEN[26]),
        (27, "_v27", GOLDEN[27]),
        (28, "_v28", GOLDEN[28]),
        (29, "_v29", GOLDEN[29]),
        (30, "_v30", GOLDEN[30]),
        (31, "_v31", GOLDEN[31]),
        (32, "_v32", GOLDEN[32]),
        (33, "_v33", GOLDEN[33]),
        (34, "_v34", GOLDEN[34]),
        (35, "_v35", GOLDEN[35]),
        (36, "_v36", GOLDEN[36]),
        (37, "_v37", GOLDEN[37]),
        (38, "_v38", GOLDEN[38]),
        (39, "_v39", GOLDEN[39]),
        (40, "_v40", GOLDEN[40]),
        (41, "_v41", GOLDEN[41]),
        (42, "_v42", GOLDEN[42]),
        (43, "_v43", GOLDEN[43]),
        (44, "_v44", GOLDEN[44]),
        (45, "_v45", GOLDEN[45]),
        (46, "_v46", GOLDEN[46]),
        (47, "_v47", GOLDEN[47]),
        (48, "_v48", GOLDEN[48]),
        (49, "_v49", GOLDEN[49]),
        (50, "_v50", GOLDEN[50]),
        (51, "_v51", GOLDEN[51]),
        (52, "_v52", GOLDEN[52]),
        (53, "_v53", GOLDEN[53]),
        (54, "_v54", GOLDEN[54]),
    ]
    return migrated


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_every_own_timeout_is_cleared_and_a_row_that_held_only_that_is_gone(tmp_path: Path) -> None:
    migrated = migrate(tmp_path)
    rows = migrated.db.execute(
        f"SELECT call, path, hide_after_min, attempts, rf_only, updated_at FROM {SAID} ORDER BY call"
    ).fetchall()
    assert rows == [
        ("OH2ATT", None, None, 3, 0, STAMP),
        ("OH2ATTM", None, None, 2, 0, STAMP),
        ("OH2BOTH", "OH2RCH-2", None, None, 0, STAMP),
        ("OH2DIRT", "", None, None, 0, STAMP),
        ("OH2PATH", "WIDE2-1", None, None, 0, STAMP),
        ("OH2RFON", None, None, None, 1, STAMP),
        ("OH2RFTM", None, None, None, 1, STAMP),
    ]
    migrated.close()


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_a_cleared_timeout_is_not_read_and_the_preferences_that_say_something_are_the_path(
    tmp_path: Path,
) -> None:
    from neoaprs.messagesql import all_prefs

    migrated = migrate(tmp_path)
    assert all_prefs(migrated.db) == [
        ("OH2BOTH", "OH2RCH-2", 0, None, 0),
        ("OH2DIRT", "", 0, None, 0),
        ("OH2PATH", "WIDE2-1", 0, None, 0),
    ]
    migrated.close()


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_one_info_line_for_each_station_that_had_a_timeout(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        migrate(tmp_path).close()
    lines = [r.getMessage() for r in caplog.records if "own timeout" in r.getMessage() and r.levelno == logging.INFO]
    assert lines == [
        "OH2ATTM: the own timeout of 5 minutes removed, the time on the map of the Stations tab counts",
        "OH2BOTH: the own timeout of 45 minutes removed, the time on the map of the Stations tab counts",
        "OH2DIRT: the own timeout of 10080 minutes removed, the time on the map of the Stations tab counts",
        "OH2NEVR: the own timeout of never removed, the time on the map of the Stations tab counts",
        "OH2RFTM: the own timeout of 30 minutes removed, the time on the map of the Stations tab counts",
        "OH2TIME: the own timeout of 90 minutes removed, the time on the map of the Stations tab counts",
    ]


def test_a_database_without_timeouts_is_as_it_was_and_a_new_one_has_none(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    fresh = opened(tmp_path / DB_NAME)
    assert fresh.db.execute("SELECT COUNT(*) FROM station_pref").fetchone() == (0,)
    fresh.close()
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        again = opened(tmp_path / DB_NAME)
    assert again.version() == SCHEMA_VERSION and not [r for r in caplog.records if "own timeout" in r.getMessage()]
    again.close()
