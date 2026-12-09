"""Migration 27 (neoaprs/migrationsteps22on.py): the default alert command of Linux and macOS
escapes & < > for the notifier. A stored command equal to the earlier default is deleted; the
operator's own is kept.
"""

import logging
from pathlib import Path

import pytest

from neoaprs.migrationsteps50 import (
    _DEFAULT_LINUX50 as LINUX_ALERT_COMMAND,
    _DEFAULT_WINDOWS50 as WINDOWS_ALERT_COMMAND,
)
from neoaprs.config import DEFAULTS, Config
from neoaprs.migrationlog import MIGRATION_LOG
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw

V22_LINUX_ALERT = (
    '(notify-send -- "$NEOAPRS_TITLE" "$NEOAPRS_TEXT" 2>/dev/null || kdialog --title "$NEOAPRS_TITLE" --passivepopup "$NEOAPRS_TEXT" 10); '
    # What every save of the settings stored from migration 22 on, on Linux and macOS
    "paplay /usr/share/sounds/freedesktop/stereo/message-new-instant.oga"
)


def version_twenty_six(path: Path, clock: FixedClock, stored: dict[str, str]) -> None:
    """A database as version 26 left it, with these settings."""
    opened(path, clock).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 27")
    step_back(db, 26)
    db.execute("PRAGMA user_version = 26")
    for key, value in stored.items():
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, value))
    db.close()


def migrate(folder: Path, stored: dict[str, str]) -> dict[str, str]:
    clock = FixedClock()
    old = folder / DB_NAME
    version_twenty_six(old, clock, stored)
    migrated = opened(old, clock)
    assert migrated.version() == SCHEMA_VERSION >= 27
    assert [(r[0], r[1], r[2]) for r in migrated.history()][26:] == [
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
    found = {str(k): str(v) for k, v in migrated.db.execute("SELECT key, value FROM settings")}
    migrated.close()
    return found


def test_the_default_of_migration_22_is_dropped_and_the_new_one_is_in_force(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        found = migrate(tmp_path, {"messages/alert_command": V22_LINUX_ALERT, "station/call": "OH2GBA"})
    assert found == {"station/call": "OH2GBA"}
    assert Config.from_data(found).messages_alert_command == DEFAULTS.messages_alert_command
    assert V22_LINUX_ALERT != LINUX_ALERT_COMMAND and "sed" in LINUX_ALERT_COMMAND
    assert "messages/alert_command was the old default" in caplog.text


def test_a_command_of_the_operators_own_is_kept_and_ticked(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    own = 'curl -s -d "$NEOAPRS_TEXT" https://ntfy.sh/x'
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        found = migrate(tmp_path, {"messages/alert_command": own})
    assert found == {
        "messages/alert_command": own,
        "messages/alert_command_on": "true",
        "messages/alert_popup": "false",
    }
    assert "old default" not in caplog.text


@pytest.mark.parametrize("default", [LINUX_ALERT_COMMAND, WINDOWS_ALERT_COMMAND, V22_LINUX_ALERT + " "])
def test_the_new_default_and_the_default_of_windows_are_taken_by_migration_48(tmp_path: Path, default: str) -> None:
    assert migrate(tmp_path, {"messages/alert_command": default}) == {}


def test_a_database_without_the_row_is_left_alone(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger=MIGRATION_LOG):
        found = migrate(tmp_path, {"station/call": "OH2GBA"})
    assert found == {"station/call": "OH2GBA"} and "alert_command" not in caplog.text
