"""Migration 41 (neoaprs/migrationsteps41.py): the HF dial the version page named, `update/hf_dial`, is
deleted; every other row, the kept list of frequencies among them, is left as it was.
"""

import logging
import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.migrationsteps41 import _v41
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw
from tests.test_migrationsteps40 import Radio, version_at

LIST = '{"frequencies": [{"band": "40 m", "dial": "7.0541 MHz USB"}, {"band": "20 m", "dial": "14.1070 MHz USB"}]}'
# the rows of an installation of 0.31.1 that the version page and the project's list have answered
STATION = {
    "station/call": "OH2GBA",
    "station/lat": "60.17",
    "station/lon": "24.94",
    "update/install_id": "0f1e2d3c4b5a69788796a5b4c3d2e1f0",
    "update/frequencies": LIST,
    "update/not_counted": "true",
}


def version_40(path: Path, rows: dict[str, str]) -> None:
    """A database at version 40 with these settings rows stored and no other."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 41")
    step_back(db, 40)
    db.execute("PRAGMA user_version = 40")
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
    version_40(path, {**STATION, "update/hf_dial": dial})
    with caplog.at_level(logging.INFO):
        s = opened(path, FixedClock())
    assert s.version() == SCHEMA_VERSION and (41, "_v41", GOLDEN[41]) in [(r[0], r[1], r[2]) for r in s.history()]
    s.close()
    assert stored(path) == {key: (value, 1) for key, value in STATION.items()}
    assert "the HF dial kept from the version page is dropped" in caplog.text


def test_a_database_without_the_row_is_left_alone_and_says_nothing(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_40(path, STATION)
    with caplog.at_level(logging.INFO):
        opened(path, FixedClock()).close()
    assert stored(path) == {key: (value, 1) for key, value in STATION.items()}
    assert "HF dial" not in caplog.text


def test_a_second_start_changes_nothing_and_the_step_says_what_it_did_in_one_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / DB_NAME
    version_40(path, {**STATION, "update/hf_dial": "7.0541 MHz USB"})
    opened(path, FixedClock()).close()
    opened(path, FixedClock()).close()
    assert "update/hf_dial" not in stored(path)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, rev INTEGER NOT NULL)")
    db.executemany(
        "INSERT INTO settings VALUES (?, ?, 1)", [("update/hf_dial", "7.0541 MHz USB"), ("station/call", "X")]
    )
    with caplog.at_level("INFO"):
        _v41(db)
    assert [r.getMessage() for r in caplog.records] == [
        "the HF dial kept from the version page is dropped: the suggested frequencies are the project's list, else the built-in one"
    ]
    assert db.execute("SELECT key FROM settings").fetchall() == [("station/call",)]


def test_a_station_of_version_39_goes_through_40_and_41(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    radios: list[Radio] = [(1, "fm", "kiss", 1, 1, False), (2, "hf", "mercury", 1, 2, False)]
    own = {(2, "digipeat"): "wide", (2, "keying"): "flrig", (2, "psk_dial"): "7.0541 MHz USB"}
    rows = {**STATION, "update/hf_dial": "7.0443 MHz USB", "status/rigctld": "10.0.0.2:4533", "station/status": "QRV"}
    version_at(path, radios, own, rows, version=39)
    s = opened(path, FixedClock())
    assert s.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in s.history()][38:] == [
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
    s.close()
    db = sqlite3.connect(path)
    try:
        settings = {
            (int(r), str(k)): str(v) for r, k, v in db.execute("SELECT radio_id, key, value FROM radio_setting")
        }
    finally:
        db.close()
    assert settings == {(2, "digipeat"): "fillin", (2, "rig"): "flrig", (2, "keying"): "rig", (2, "dial"): "7054100"}, (
        "Mercury's Wide is Fill-in from 44 on"
    )
    kept = {key: value for key, (value, _) in stored(path).items()}
    assert "update/hf_dial" not in kept and "status/rigctld" not in kept
    assert {key: kept[key] for key in STATION} == STATION, "the kept list of frequencies stays"
    assert kept["status/source"] == "text" and kept["station/status"] == "QRV"
