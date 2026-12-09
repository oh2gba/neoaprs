"""Migrations 19 and 20 (neoaprs/migrationsteps12to21.py): the `beacon/mobile` and `smart/*` rows
are deleted once with a log line each, and a stored `beacon/moving_as` is renamed to
`beacon/travel`.
"""

import logging
from pathlib import Path

import pytest

from neoaprs.config import DEFAULTS, Config
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.migrationlog import MIGRATION_LOG
from neoaprs.smartbeacon import PRESETS
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw

GONE = {
    "beacon/mobile": "true",
    "smart/fast_kmh": "90",
    "smart/fast_sec": "45",
    "smart/slow_kmh": "5",
    "smart/slow_sec": "900",
    "smart/turn_min_deg": "25",
    "smart/turn_min_sec": "20",
    "smart/turn_slope": "200",
}
KEPT = {
    "station/call": "OH2GBA",
    "gps/source": "gpsd",
    "gps/host": "10.0.0.7:2947",
    "gps/baud": "9600",
    "beacon/interval_min": "45",
    "beacon/path": "WIDE2-2",
    "beacon/last_sent_at": "2026-10-23T10:00:00Z",
}
# KEPT as the newest version keeps it: the settings rows, with the last send under radio 1's name,
# and the path as radio 1's own setting (migration 31)
KEPT_SETTINGS = {
    ("radio/1/beacon_last_sent_at" if key == "beacon/last_sent_at" else key): (value, 1)
    for key, value in KEPT.items()
    if key != "beacon/path"
}
KEPT_RADIO = [(1, "path", KEPT["beacon/path"], 1)]


def version_eighteen(path: Path, clock: FixedClock, stored: dict[str, str]) -> None:
    """A database as version 18 left it, with these settings."""
    opened(path, clock).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 19")
    step_back(db, 18)
    db.execute("PRAGMA user_version = 18")
    for key, value in stored.items():
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, value))
    db.close()


def migrate(folder: Path, stored: dict[str, str]) -> tuple[dict[str, tuple[str, int]], list[tuple[int, str, str, int]]]:
    """The settings rows (key to value and revision) and the radios' own settings (radio, key,
    value, revision) of a database of version 18 with these settings, migrated to the newest
    version."""
    clock = FixedClock()
    folder.mkdir(parents=True, exist_ok=True)
    old = folder / DB_NAME
    version_eighteen(old, clock, stored)
    migrated = opened(old, clock)
    assert migrated.version() == SCHEMA_VERSION >= 20
    assert [(r[0], r[1], r[2]) for r in migrated.history()][18:] == [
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
    found = {str(k): (str(v), int(rev)) for k, v, rev in migrated.db.execute("SELECT key, value, rev FROM settings")}
    radios = [
        (int(r), str(k), str(v), int(rev))
        for r, k, v, rev in migrated.db.execute(
            "SELECT radio_id, key, value, rev FROM radio_setting ORDER BY radio_id, key"
        )
    ]
    migrated.close()
    return found, radios


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_the_rows_of_the_removed_settings_are_deleted_and_every_other_is_as_it_was(tmp_path: Path) -> None:
    found, radios = migrate(tmp_path, {**GONE, **KEPT})
    assert found == KEPT_SETTINGS and radios == KEPT_RADIO


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_a_moving_station_of_the_old_settings_travels_by_car_when_the_gps_is_set(tmp_path: Path) -> None:
    found, _ = migrate(tmp_path, {**GONE, **KEPT})
    config = Config.from_data({key: value for key, (value, _) in found.items()})
    assert config.mobile and config.beacon_travel == "car" and config.smart == PRESETS["car"]


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_one_info_line_for_each_row_removed_with_its_old_value(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        migrate(tmp_path, {**GONE, **KEPT})
    lines = [r.getMessage() for r in caplog.records if " removed (was " in r.getMessage() and r.levelno == logging.INFO]
    assert [line.split(" removed")[0] for line in lines] == sorted(GONE)
    assert lines[0].startswith("beacon/mobile removed (was true)") and lines[3].startswith(
        "smart/slow_kmh removed (was 5)"
    )


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_a_database_with_none_of_these_rows_is_as_it_was_and_says_nothing(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        assert migrate(tmp_path, KEPT) == (KEPT_SETTINGS, KEPT_RADIO)
    assert not [r for r in caplog.records if " removed (was " in r.getMessage()]


def test_a_removed_setting_that_is_stored_by_hand_is_ignored_and_cannot_be_set() -> None:
    assert Config.from_data(GONE) == DEFAULTS
    for key in GONE:
        with pytest.raises(ValueError, match=f"{key}: no such setting"):
            Config.check(key, "7")


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_a_stored_moving_as_row_is_renamed_to_travel_with_its_value_and_its_revision_and_says_so(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        found, radios = migrate(tmp_path, {**KEPT, "beacon/moving_as": "boat"})
    assert found == {**KEPT_SETTINGS, "beacon/travel": ("boat", 1)} and radios == KEPT_RADIO
    assert [r.getMessage() for r in caplog.records if "beacon/moving_as" in r.getMessage()] == [
        "beacon/moving_as renamed to beacon/travel (value boat)"
    ]
    assert Config.from_data({key: value for key, (value, _) in found.items()}).smart == PRESETS["boat"]


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_a_database_with_both_rows_keeps_the_travel_row_and_loses_the_other(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        found, _ = migrate(tmp_path, {**KEPT, "beacon/moving_as": "foot", "beacon/travel": "bicycle"})
    assert found["beacon/travel"] == ("bicycle", 1) and "beacon/moving_as" not in found
    assert [r.getMessage() for r in caplog.records if "beacon/moving_as" in r.getMessage()] == [
        "beacon/moving_as removed (was foot): beacon/travel is set"
    ]


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_a_database_without_a_moving_as_row_gets_no_travel_row_and_no_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        found, _ = migrate(tmp_path, KEPT)
    assert "beacon/travel" not in found and not [r for r in caplog.records if "beacon/moving_as" in r.getMessage()]
