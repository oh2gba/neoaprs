"""Migration 47 (neoaprs/migrationsteps47.py): where Send what I hear is on and no way was chosen for e-mail, the
choice is the Internet, as the Internet carried the e-mail until now. A radio that is chosen stays, and so does
everything else; the file comes out as a fresh one."""

import logging
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape


def version_46(path: Path, stored: dict[str, str]) -> None:
    """A database at version 46 with these settings."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 47")
    step_back(db, 46)
    db.execute("PRAGMA user_version = 46")
    db.execute("DELETE FROM settings WHERE key IN ('email/radio', 'igate/gate')")
    db.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", sorted(stored.items()))
    db.close()


def migrate(path: Path) -> dict[str, str]:
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][46] == (
        47,
        "_v47",
        GOLDEN[47],
    )
    found = {str(k): str(v) for k, v in migrated.db.execute("SELECT key, value FROM settings") if str(k) != "schema"}
    fresh = opened(path.parent / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()
    return found


@pytest.mark.parametrize("stored", [{"igate/gate": "true"}, {"igate/gate": "true", "email/radio": ""}])
def test_with_send_what_i_hear_on_and_no_choice_the_internet_is_chosen(
    tmp_path: Path, stored: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_46(path, stored)
    with caplog.at_level(logging.INFO):
        found = migrate(path)
    assert found["email/radio"] == "0" and found["igate/gate"] == "true"
    assert "e-mail goes over the Internet" in caplog.text


@pytest.mark.parametrize(
    "stored",
    [
        {"igate/gate": "true", "email/radio": "2"},
        {"igate/gate": "false"},
        {"igate/gate": "false", "email/radio": ""},
        {},
    ],
)
def test_a_radio_chosen_stays_and_without_send_what_i_hear_nothing_is_chosen(
    tmp_path: Path, stored: dict[str, str]
) -> None:
    path = tmp_path / DB_NAME
    version_46(path, stored)
    found = migrate(path)
    assert {k: v for k, v in found.items() if k in ("email/radio", "igate/gate")} == stored
