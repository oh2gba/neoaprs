"""Migration 40 (neoaprs/migrationsteps40.py): a radio's control. `psk_dial` becomes `dial` in hertz; a keying by
the operator's flrig or rigctld becomes that program as the radio's control with the keying `rig`; `status/rigctld`
becomes the control of the first radio that is on and can have one, or goes and the status loses no text it had.
Each row both ways: what moves, and what stays or is dropped."""

import logging
import sqlite3
from pathlib import Path

import pytest

from neoaprs.config import Config
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.migrationsteps40 import _v40
from neoaprs.radiotypes import kind_field
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw

# (id, kind, type, enabled, position, removed)
Radio = tuple[int, str, str, int, int, bool]
TWO: list[Radio] = [(1, "fm", "kiss", 1, 1, False), (2, "hf", "mercury", 1, 2, False)]


def version_at(
    path: Path, radios: list[Radio], own: dict[tuple[int, str], str], rows: dict[str, str], version: int = 39
) -> None:
    """A database at `version` with these radios, their own rows and these station rows."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version > ?", (version,))
    step_back(db, version)
    db.execute(f"PRAGMA user_version = {version}")
    db.execute("DELETE FROM radio_setting")
    db.execute("DELETE FROM radio")
    for id, kind, type, enabled, position, removed in radios:
        db.execute(
            "INSERT INTO radio (id, kind, type, enabled, position, removed_at) VALUES (?, ?, ?, ?, ?, ?)",
            (id, kind, type, enabled, position, "2026-11-01T00:00:00.000000Z" if removed else None),
        )
    db.executemany(
        "INSERT INTO radio_setting (radio_id, key, value) VALUES (?, ?, ?)", [(*k, v) for k, v in own.items()]
    )
    db.executemany(
        "DELETE FROM settings WHERE key = ?", [(key,) for key in ("status/rigctld", "status/source", "station/status")]
    )
    db.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", rows.items())
    db.close()


def migrated(
    path: Path,
    radios: list[Radio],
    own: dict[tuple[int, str], str],
    rows: dict[str, str] | None = None,
    version: int = 39,
) -> tuple[dict[tuple[int, str], str], dict[str, str]]:
    version_at(path, radios, own, rows or {}, version)
    s = opened(path, FixedClock())
    assert s.version() == SCHEMA_VERSION and (40, "_v40", GOLDEN[40]) in [(r[0], r[1], r[2]) for r in s.history()]
    s.close()
    db = sqlite3.connect(path)
    try:
        settings = {
            (int(r), str(k)): str(v) for r, k, v in db.execute("SELECT radio_id, key, value FROM radio_setting")
        }
        station = {
            str(k): str(v)
            for k, v in db.execute(
                "SELECT key, value FROM settings WHERE key LIKE 'status/%' OR key = 'station/status'"
            )
        }
    finally:
        db.close()
    return settings, station


@pytest.mark.parametrize(
    ("dial", "now"),
    [
        ("28.1800 MHz USB", "28180000"),
        (" 7.0541 MHz USB ", "7054100"),
        ("14.10703 MHz USB", "14107030"),
        ("0.1000 MHz USB", "100000"),
        ("", None),
        ("USB", None),
        ("28.18 kHz USB", None),
        ("0 MHz USB", None),
        ("inf MHz USB", None),
    ],
)
def test_the_psk_reporter_dial_becomes_the_dial_in_hertz_and_one_that_is_no_frequency_goes(
    tmp_path: Path, dial: str, now: str | None, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.migrationsteps40")
    own, _ = migrated(tmp_path / DB_NAME, TWO, {(2, "psk_dial"): dial, (2, "psk_report"): "true"})
    assert own == {(2, "psk_report"): "true", **({(2, "dial"): now} if now else {})}
    assert ("is no frequency and is dropped" in caplog.text) == (now is None and bool(dial.strip()))


@pytest.mark.parametrize(
    ("keying", "rig"),
    [
        ("flrig", "flrig"),
        (" RIGCTLD ", "rigctld"),
        ("rigctld:192.168.1.5:4533", "rigctld:192.168.1.5:4533"),
        ("flrig:[::1]:12345", "flrig:[::1]:12345"),
    ],
)
def test_a_keying_by_the_operators_program_becomes_the_radios_control_keying_by_it(
    tmp_path: Path, keying: str, rig: str
) -> None:
    radios: list[Radio] = [*TWO, (3, "fm", "direwolf", 1, 3, False)]
    own, _ = migrated(tmp_path / DB_NAME, radios, {(2, "keying"): keying, (3, "keying"): keying})
    assert own == {(2, "rig"): rig, (2, "keying"): "rig", (3, "rig"): rig, (3, "keying"): "rig"}
    field = kind_field("hf", "rig")
    assert field is not None and field.parse(rig) == rig, "the new field reads what was written"


@pytest.mark.parametrize("keying", ["vox", "cm108", "rts:/dev/ttyUSB0", "dtr:COM3", "", "rigctld:no place:1"])
def test_any_other_keying_stays_as_it_was(tmp_path: Path, keying: str) -> None:
    own, _ = migrated(tmp_path / DB_NAME, TWO, {(2, "keying"): keying})
    assert own == {(2, "keying"): keying}


def test_status_rigctld_becomes_the_control_of_the_first_radio_that_is_on_and_can_have_one(tmp_path: Path) -> None:
    radios: list[Radio] = [
        (1, "fm", "kiss", 1, 1, False),  # a KISS TNC has no control
        (4, "hf", "mercury", 0, 2, False),  # off
        (5, "hf", "mercury", 1, 3, True),  # removed
        (3, "fm", "direwolf", 1, 4, False),
        (2, "hf", "mercury", 1, 5, False),
    ]
    own, station = migrated(
        tmp_path / DB_NAME, radios, {}, {"status/rigctld": "10.0.0.2:4532", "station/status": "QRV"}
    )
    assert own == {(3, "rig"): "rigctld:10.0.0.2:4532"}
    assert station == {"status/source": "rig", "station/status": "QRV"}, (
        "a status that took its frequency from status/rigctld takes it from the radio now"
    )


def test_status_rigctld_on_this_computer_is_rigctld_without_an_address_and_a_chosen_source_stays(
    tmp_path: Path,
) -> None:
    own, station = migrated(tmp_path / DB_NAME, TWO, {}, {"status/rigctld": "127.0.0.1:4532", "status/source": "text"})
    assert own == {(2, "rig"): "rigctld"} and station == {"status/source": "text"}


def test_a_radio_that_has_that_rigctld_already_keeps_it_and_the_status_takes_it_from_there(tmp_path: Path) -> None:
    radios: list[Radio] = [*TWO, (3, "fm", "direwolf", 1, 3, False)]
    own, station = migrated(
        tmp_path / DB_NAME,
        radios,
        {(3, "keying"): "rigctld"},
        {"status/rigctld": "127.0.0.1:4532", "status/source": "rig"},
    )
    assert own == {(3, "rig"): "rigctld", (3, "keying"): "rig"}, "radio 2 gets nothing: radio 3 is on that rigctld"
    assert station == {"status/source": "rig"}


def test_another_rigctld_goes_to_the_next_radio_without_a_control(tmp_path: Path) -> None:
    radios: list[Radio] = [(2, "hf", "mercury", 1, 1, False), (3, "fm", "direwolf", 1, 2, False)]
    own, _ = migrated(tmp_path / DB_NAME, radios, {(2, "keying"): "flrig"}, {"status/rigctld": "127.0.0.1:4532"})
    assert own == {(2, "rig"): "flrig", (2, "keying"): "rig", (3, "rig"): "rigctld"}


@pytest.mark.parametrize(
    ("rows", "source"),
    [
        ({"status/rigctld": "10.0.0.2:4532", "station/status": "QRV 145.500"}, "text"),
        ({"status/rigctld": "10.0.0.2:4532", "status/source": "rig", "station/status": "QRV"}, "text"),
        ({"status/rigctld": "10.0.0.2:4532", "status/source": "rig"}, "off"),
        ({"status/rigctld": "10.0.0.2:4532"}, "off"),
        ({"status/rigctld": "10.0.0.2:4532", "status/source": "off", "station/status": "QRV"}, "off"),
    ],
)
def test_status_rigctld_that_no_radio_can_take_is_dropped_and_the_status_keeps_its_text_or_has_none(
    tmp_path: Path, rows: dict[str, str], source: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.migrationsteps40")
    radios: list[Radio] = [(1, "fm", "kiss", 1, 1, False), (2, "hf", "mercury", 1, 2, False)]
    own, station = migrated(tmp_path / DB_NAME, radios, {(2, "rig"): "flrig"}, rows)
    assert own == {(2, "rig"): "flrig"} and "status/rigctld" not in station
    assert station["status/source"] == source and "is dropped: no radio that is on can take it" in caplog.text
    config = Config.from_data(station)
    assert config.status_choice == source


@pytest.mark.parametrize(
    ("own", "rows", "after"),
    [
        ({}, {"status/rigctld": " "}, ({}, {})),
        ({}, {"status/rigctld": "no place"}, ({}, {"status/source": "off"})),
        (
            {(1, "port"): "/dev/ttyUSB0"},
            {"station/status": "QRV"},
            ({(1, "port"): "/dev/ttyUSB0"}, {"station/status": "QRV"}),
        ),
    ],
    ids=["empty", "unreadable", "without-it"],
)
def test_an_empty_or_unreadable_status_rigctld_goes_and_a_database_without_any_of_it_is_left_alone(
    tmp_path: Path,
    own: dict[tuple[int, str], str],
    rows: dict[str, str],
    after: tuple[dict[tuple[int, str], str], dict[str, str]],
) -> None:
    assert migrated(tmp_path / DB_NAME, TWO, own, rows) == after


def test_the_migrated_settings_are_read_as_the_new_fields_read_them(tmp_path: Path) -> None:
    from neoaprs.radiotypes import type_of

    own, _ = migrated(
        tmp_path / DB_NAME, TWO, {(2, "psk_dial"): "28.1800 MHz USB", (2, "keying"): "rigctld:10.0.0.2:4533"}
    )
    fields = {f.key: f for f in type_of("mercury").fields}
    assert fields["dial"].parse(own[(2, "dial")]) == 28_180_000
    assert fields["rig"].parse(own[(2, "rig")]) == "rigctld:10.0.0.2:4533" and fields["keying"].parse("rig") == "rig"


def test_the_step_is_frozen_by_its_text() -> None:
    import hashlib
    import inspect

    assert hashlib.sha256(inspect.getsource(_v40).encode("utf-8")).hexdigest() == GOLDEN[40]


@pytest.mark.parametrize("digipeat", ["off", "fillin", "wide"])
def test_a_radio_whose_digipeater_is_a_choice_keeps_it_and_gets_its_control(tmp_path: Path, digipeat: str) -> None:
    own, _ = migrated(
        tmp_path / DB_NAME, TWO, {(2, "digipeat"): digipeat, (2, "keying"): "flrig", (2, "psk_dial"): "7.0541 MHz USB"}
    )
    after = "fillin" if digipeat == "wide" else digipeat  # Mercury's Wide is Fill-in from 44 on
    assert own == {(2, "digipeat"): after, (2, "rig"): "flrig", (2, "keying"): "rig", (2, "dial"): "7054100"}


def test_a_station_of_version_38_goes_through_39_and_40(tmp_path: Path) -> None:
    radios: list[Radio] = [*TWO, (3, "hf", "direwolf", 1, 3, False)]
    own, station = migrated(
        tmp_path / DB_NAME,
        radios,
        {
            (1, "digipeat"): "true",
            (2, "digipeat"): "false",
            (2, "keying"): "rigctld:10.0.0.2:4533",
            (2, "psk_dial"): "28.1800 MHz USB",
            (3, "digipeat"): "yes",
        },
        {"status/rigctld": "127.0.0.1:4532", "station/status": "QRV"},
        version=38,
    )
    assert own == {
        (1, "digipeat"): "fillin",
        (2, "digipeat"): "off",
        (2, "rig"): "rigctld:10.0.0.2:4533",
        (2, "keying"): "rig",
        (2, "dial"): "28180000",
        (3, "digipeat"): "fillin",
        (3, "rig"): "rigctld",
    }
    assert station == {"status/source": "rig", "station/status": "QRV"}


@pytest.mark.parametrize("named", ["localhost:4532", "[::1]:4532", "127.0.0.1:4532"])
@pytest.mark.parametrize("keyed", ["rigctld", "rigctld:localhost:4532", "rigctld:[::1]:4532"])
def test_a_status_rigctld_on_another_name_of_this_computer_is_the_control_a_radio_keys_through(
    tmp_path: Path, named: str, keyed: str
) -> None:
    radios: list[Radio] = [(2, "hf", "mercury", 1, 1, False), (3, "fm", "direwolf", 1, 2, False)]
    own, station = migrated(tmp_path / DB_NAME, radios, {(2, "keying"): keyed}, {"status/rigctld": named})
    assert (3, "rig") not in own, "one control, not two radios on one rig"
    assert own[(2, "keying")] == "rig" and station == {"status/source": "rig"}
