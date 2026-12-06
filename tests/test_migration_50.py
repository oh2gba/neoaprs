"""Migration 50 (neoaprs/migrationsteps50.py): the alert command of old was the one thing that told; now the pop-up
and the command each have a tick. What the operator had stays: the default command becomes the pop-up ticked and the
command empty and unticked, a command of their own stays ticked with the pop-up unticked, an empty command leaves
both unticked, and a Notify me that was off silences the chats with it."""

import logging
from pathlib import Path

import pytest

from neoaprs.config import Config
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.migrationsteps50 import _DEFAULT_LINUX50, _DEFAULT_WINDOWS50
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

OWN = 'curl -s -d "$NEOAPRS_TEXT" https://ntfy.sh/x'
KEYS = ("messages/alert", "messages/chat_alert", "messages/alert_command", "messages/alert_popup")


def version_49(path: Path, stored: dict[str, str]) -> None:
    """A database at version 49 with these settings."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 50")
    step_back(db, 49)
    db.execute("PRAGMA user_version = 49")
    db.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", sorted(stored.items()))
    db.close()


def migrate(path: Path) -> Config:
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][49] == (
        50,
        "_v50",
        GOLDEN[50],
    )
    found = {str(k): str(v) for k, v in migrated.db.execute("SELECT key, value FROM settings") if str(k) != "schema"}
    fresh = opened(path.parent / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()
    return Config.from_data(found)


@pytest.mark.parametrize(
    "stored", [{}, {"messages/alert_command": _DEFAULT_LINUX50}, {"messages/alert_command": _DEFAULT_WINDOWS50}]
)
def test_the_default_command_becomes_the_popup_ticked_and_the_command_empty_and_unticked(
    tmp_path: Path, stored: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_49(path, stored)
    with caplog.at_level(logging.INFO):
        config = migrate(path)
    assert (config.messages_alert_popup, config.messages_alert_command_on, config.messages_alert_command) == (
        True,
        False,
        "",
    )
    assert (config.messages_alert, config.messages_chat_alert) == (True, True)
    assert "the default command is now the pop-up" in caplog.text


def test_a_command_of_the_operators_own_stays_ticked_with_the_popup_unticked(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_49(path, {"messages/alert_command": f"  {OWN} "})
    config = migrate(path)
    assert (config.messages_alert_popup, config.messages_alert_command_on, config.messages_alert_command) == (
        False,
        True,
        OWN,
    )


def test_an_empty_command_which_ran_nothing_leaves_both_unticked(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_49(path, {"messages/alert_command": ""})
    config = migrate(path)
    assert (config.messages_alert_popup, config.messages_alert_command_on, config.messages_alert_command) == (
        False,
        False,
        "",
    )


@pytest.mark.parametrize("chat", [None, "true", "false"])
def test_notify_me_off_silences_the_chats_too_as_it_did(tmp_path: Path, chat: str | None) -> None:
    path = tmp_path / DB_NAME
    version_49(path, {"messages/alert": "false", **({} if chat is None else {"messages/chat_alert": chat})})
    config = migrate(path)
    assert (config.messages_alert, config.messages_chat_alert) == (False, False)


def test_a_chat_that_was_off_with_notify_me_on_stays_off_and_everything_else_stays(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    version_49(path, {"messages/chat_alert": "false", "station/call": "OH2GBA"})
    config = migrate(path)
    assert (config.messages_alert, config.messages_chat_alert, config.station_call) == (True, False, "OH2GBA")
