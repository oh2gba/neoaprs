"""Migration 38 (neoaprs/migrationsteps38.py): the HF dial the version page named, `update/hf_dial`, is
deleted; every other row, the kept list of frequencies among them, is left as it was.
"""

import logging
import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.migrationsteps38 import _v38
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw

LIST = '{"frequencies": [{"band": "40 m", "dial": "7.0541 MHz USB"}, {"band": "20 m", "dial": "14.1070 MHz USB"}]}'
# the rows of an installation of 0.28.0 that the version page and the project's list have answered
STATION = {
    "station/call": "OH2GBA",
    "station/lat": "60.17",
    "station/lon": "24.94",
    "update/install_id": "0f1e2d3c4b5a69788796a5b4c3d2e1f0",
    "update/frequencies": LIST,
    "update/not_counted": "true",
}


def version_37(path: Path, rows: dict[str, str]) -> None:
    """A database at version 37 with these settings rows stored and no other."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 38")
    step_back(db, 37)
    db.execute("PRAGMA user_version = 37")
    db.execute("DELETE FROM settings")
    db.executemany("INSERT INTO settings (key, value, rev) VALUES (?, ?, 1)", rows.items())
    db.close()


def stored(path: Path) -> dict[str, tuple[str, int]]:
    db = sqlite3.connect(path)
    try:
        return {str(k): (str(v), int(r)) for k, v, r in db.execute("SELECT key, value, rev FROM settings")}
    finally:
        db.close()


@pytest.mark.parametrize("dial", ["7.0541 MHz USB", "7.0443 MHz USB", ""])
def test_the_dial_of_the_version_page_is_deleted_and_every_other_row_stays_as_it_was(
    tmp_path: Path, dial: str, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_37(path, {**STATION, "update/hf_dial": dial})
    with caplog.at_level(logging.INFO):
        s = opened(path, FixedClock())
    assert s.version() == SCHEMA_VERSION and (38, "_v38", GOLDEN[38]) in [(r[0], r[1], r[2]) for r in s.history()]
    s.close()
    assert stored(path) == {key: (value, 1) for key, value in STATION.items()}
    assert "the HF dial kept from the version page is dropped" in caplog.text


def test_a_database_without_the_row_is_left_alone_and_says_nothing(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_37(path, STATION)
    with caplog.at_level(logging.INFO):
        opened(path, FixedClock()).close()
    assert stored(path) == {key: (value, 1) for key, value in STATION.items()}
    assert "HF dial" not in caplog.text


def test_a_second_start_changes_nothing_and_the_step_says_what_it_did_in_one_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_37(path, {**STATION, "update/hf_dial": "7.0541 MHz USB"})
    opened(path, FixedClock()).close()
    opened(path, FixedClock()).close()
    assert "update/hf_dial" not in stored(path)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, rev INTEGER NOT NULL)")
    db.executemany(
        "INSERT INTO settings VALUES (?, ?, 1)", [("update/hf_dial", "7.0541 MHz USB"), ("station/call", "X")]
    )
    with caplog.at_level("INFO"):
        _v38(db)
    assert [r.getMessage() for r in caplog.records] == [
        "the HF dial kept from the version page is dropped: the suggested frequencies are the project's list, else the built-in one"
    ]
    assert db.execute("SELECT key FROM settings").fetchall() == [("station/call",)]
