"""The support bundle (neoaprs/cli/supportbundle.py, supportgather.py, supportmake.py,
supportsummary.py, supportreadme.py): the zip's content, log budgets, no secret in any member, a
failing part becomes a note.
"""

import asyncio
import json
import os
import re
import sqlite3
import time
import zipfile
from pathlib import Path

import pytest

from neoaprs import VERSION
from neoaprs.childenv import windows_program
from neoaprs.clock import utc
from neoaprs.cli import supportbundle, supportgather
from neoaprs.cli.redaction import AddressTags, HardwareTags
from neoaprs.cli.supportbundle import (
    Member,
    bundle_name,
    log_members,
    rotated_logs,
    scrubbed,
    secret_pattern,
    write_zip,
)
from neoaprs.cli.supportmake import desktop_dir, make_bundle, show_command, show_file
from neoaprs.cli.supportreadme import MAIL
from neoaprs.cli.supportsummary import problem_groups
from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.radiosql import insert_radio, put_radio_settings, radio_rows, radio_settings, remove_radio
from neoaprs.store import DB_NAME
from neoaprs.storesql import read_settings
from tests.support.clock import FixedClock
from tests.support.migrated import opened
from tests.support.supportdata import KEY, fake_folder, zip_members

NOW = utc(2026, 10, 26, 12, 0, 0)


def made(tmp_path: Path, data: Path | None = None, **options: object) -> tuple[Path, dict[str, str]]:
    data = data or fake_folder(tmp_path)
    result = make_bundle(data, tmp_path / "out", now=FixedClock(NOW), journal=lambda: None, **options)  # type: ignore[arg-type]
    return result.path, zip_members(result.path)


# ---- what is in it


def test_a_bundle_of_a_data_folder_has_the_files_a_reader_opens_in_order_and_is_deflated(tmp_path: Path) -> None:
    path, members = made(tmp_path)
    assert path.name == "neoaprs-support-OH2GBA-20261026-120000Z.zip"
    assert list(members)[:2] == ["README.txt", "summary.txt"]
    assert set(members) == {
        "README.txt",
        "summary.txt",
        "settings.json",
        "doctor.txt",
        "database.txt",
        "packets.txt",
        "logs/neoaprs.log",
        "logs/neoaprs-app.log",
    }, "no state.json without the daemon, no journal without journalctl"
    with zipfile.ZipFile(path) as bundle:
        assert {i.compress_type for i in bundle.infolist()} == {zipfile.ZIP_DEFLATED}
        assert bundle.testzip() is None
    assert not list((tmp_path / "out").glob("*.part")), "no half-written file is left"


def test_the_readme_says_what_to_do_what_is_in_it_and_what_was_left_out(tmp_path: Path) -> None:
    readme = made(tmp_path)[1]["README.txt"]
    assert (
        f"Send it to {MAIL} with a few words: what you did, what you expected, what happened instead, and roughly when (the time finds it in the log)."
        in readme
    )
    for name in (
        "summary.txt",
        "settings.json",
        "doctor.txt",
        "database.txt",
        "packets.txt",
        "logs/neoaprs.log",
        "logs/neoaprs-app.log",
    ):
        assert name in readme
    assert "state.json" not in readme.split("What was left out")[0], "only the files that are there are listed"
    for left_out in ("access key", "certificates", "messages", "database file itself", "base map", "serial numbers"):
        assert left_out in readme.split("What was left out")[1].lower()
    assert "public" in readme and "texts of messages" in readme


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_summarys_beacon_is_each_radios_interval_in_force_the_hf_radio_raised_to_its_floor(tmp_path: Path) -> None:
    data = fake_folder(
        tmp_path,
        settings={
            "station/call": "OH2GBA",
            "beacon/interval_min": "20",
            "hf/enabled": "true",
            "hf/profile": "dummy-hf",
        },
        radios=True,
    )
    assert "on, every 20 min on Packet, 30 min on Mercury" in made(tmp_path, data)[1]["summary.txt"], (
        "the 20 minutes set stay on FM and are 30 on the Mercury radio, as each beacon goes (plan rule 3.1)"
    )
    (tmp_path / "alone").mkdir()
    alone = fake_folder(
        tmp_path / "alone",
        settings={
            "station/call": "OH2GBA",
            "beacon/interval_min": "20",
            "fm/enabled": "false",
            "hf/enabled": "true",
            "hf/profile": "dummy-hf",
        },
        radios=True,
    )
    assert "on, every 30 min" in made(tmp_path / "alone", alone)[1]["summary.txt"], (
        "the Mercury radio alone: one interval, raised"
    )


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_summary_says_on_which_radios_each_thing_goes_one_line_each_objects_and_bulletins_from_the_running_daemon(
    tmp_path: Path,
) -> None:
    data = fake_folder(
        tmp_path,
        settings={
            "station/call": "OH2GBA",
            "beacon/interval_min": "20",
            "hf/enabled": "true",
            "hf/profile": "dummy-hf",
        },
        radios=True,
    )
    s = opened(data / DB_NAME)
    try:
        put_radio_settings(s.db, 2, {"status": "true", "ask": "true"})
        put_radio_settings(s.db, 1, {"status": "false", "ask": "true", "local_info": "true"})
        s.db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('email/radio', '2')")
    finally:
        s.close()
    live = {
        "daemon": {"uptime_sec": 60},
        "radios": [],
        "send_on": {"objects": {"NET": [1, 2], "GONE": [7]}, "bulletins": {"BLN1": [2]}},
    }
    summary = made(tmp_path, data, running=True, live=live, by="the running daemon")[1]["summary.txt"]
    assert [" ".join(line.split()) for line in section(summary, "Send on").splitlines()] == [
        "Beacon: Packet, Mercury",
        "Status: Mercury",
        "Ask around: Packet, Mercury",
        "Local info: Packet",
        "E-mail: Mercury",
        "Object NET: Packet, Mercury",
        "Object GONE: none",
        "Bulletin BLN1: Mercury",
    ], "a thing ticked nowhere (an object on a radio the station no longer has) says none"
    (tmp_path / "again").mkdir()
    without = made(tmp_path / "again", fake_folder(tmp_path / "again"))[1]["summary.txt"]
    assert "Objects, bulletins: not known: the daemon was not asked" in section(without, "Send on"), (
        "a bundle made without the daemon says it does not have them"
    )
    assert section(without, "Send on").startswith("  Beacon:"), "one radio: everything on it"


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        ({}, ["Show Internet stations: off", "Send what I hear: off", "Show Internet packets heard by radio: on"]),
        (
            {"igate/enabled": "true"},
            [
                "Show Internet stations: on",
                "Send what I hear: off",
                "Show Internet packets heard by radio: on",
                "Server: rotate.aprs2.net:14580",
                "State: listening",
            ],
        ),
        (
            {"igate/gate": "true"},
            [
                "Show Internet stations: off",
                "Send what I hear: on, the passcode of the call",
                "Show Internet packets heard by radio: on",
                "Server: rotate.aprs2.net:14580",
                "State: connected, 12 packets gated since the start",
            ],
        ),
        (
            {"igate/enabled": "true", "igate/gate": "true", "igate/password": "31415", "igate/show_gated": "false"},
            [
                "Show Internet stations: on",
                "Send what I hear: on, the passcode set by hand",
                "Show Internet packets heard by radio: off",
                "Server: rotate.aprs2.net:14580",
                "State: connected, 12 packets gated since the start",
            ],
        ),
    ],
)
def test_the_summary_says_which_of_the_three_internet_ticks_is_on_and_the_state_of_the_login(
    tmp_path: Path, rows: dict[str, str], said: list[str]
) -> None:
    data = fake_folder(tmp_path, settings={"station/call": "OH2GBA", **rows})
    state = "listening" if rows.get("igate/gate") != "true" else "connected"
    live = {"daemon": {"uptime_sec": 60}, "radios": [], "igate": {"state": state, "reason": "", "gated": 12}}
    summary = made(tmp_path, data, running=True, live=live, by="the running daemon")[1]["summary.txt"]
    assert [" ".join(line.split()) for line in section(summary, "Internet (APRS-IS)").splitlines()] == said
    assert "31415" not in summary


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_summary_answers_what_version_what_system_what_is_wrong_on_one_screen(tmp_path: Path) -> None:
    summary = made(tmp_path)[1]["summary.txt"]
    assert "NeoAPRS:" in summary and VERSION in summary
    for label in (
        "System:",
        "Python:",
        "Data folder:",
        "Made:",
        "Daemon:",
        "Call:",
        "Position:",
        "Beacon:",
        "Type:",
        "On:",
        "Port:",
        "Speed:",
        "State:",
        "GPS state:",
        "Listens:",
        "File:",
    ):
        assert label in summary, label
    assert "OH2GBA" in summary and "Fixed" in summary and "on, every 60 min" in summary and "kenwood-tnc2" in summary
    assert "Radio 1: Packet" in summary and "Radio 2" not in summary, (
        "the radios the station has, by the name the log gives each: one that never set up Mercury has radio 1 alone"
    )
    assert "2026-10-26 12:00:00Z (UTC)" in summary and "local " in summary
    assert "not running" in summary, "nothing holds the data folder"
    assert f"schema version {SCHEMA_VERSION}" in summary
    assert "the daemon was not asked" in summary, "a bundle made without the daemon says which facts it does not have"
    assert "5× 2026-10-21 12:00:35Z WARNING  line 35 of the log" in summary, (
        "the lines of one kind are one group, with the count and the last time"
    )
    assert "Left out of this list: 0 web server request lines" in summary
    assert len(summary.splitlines()) < 90


def radio(id: int, tnc: dict[str, object], **more: object) -> dict[str, object]:
    """A radio of state.json as neoaprs/web/supportstate.py writes it: its id, its line (`tnc`) and
    what else a test gives."""
    return {"id": id, "tnc": tnc, **more}


def section(summary: str, title: str) -> str:
    """The lines of one section of summary.txt (under its title, up to the empty line)."""
    return summary.split(f"\n{title}\n", 1)[1].split("\n\n", 1)[0]


def test_a_daemon_that_holds_the_folder_is_said_so_and_its_state_is_in_the_bundle(tmp_path: Path) -> None:
    line = {"state": "waiting", "problem": "no radio found", "path": "", "baud": 9600}
    live = {
        "daemon": {"uptime_sec": 3 * 3600 + 120, "started_at": "2026-10-26T09:00:00Z"},
        "tnc": line,
        "radios": [radio(1, line)],
        "gps": {"state": "no_fix", "problem": "the receiver has no position fix yet"},
        "beacon": {"last_sent": None, "next_due": "2026-10-26T13:00:00Z", "problem": "TNC not connected"},
        "web": {"address": "127.0.0.1", "port": 7303},
    }
    _, members = made(tmp_path, running=True, live=live, by="the running daemon")
    summary = members["summary.txt"]
    assert "running, up 3 h 2 min (since 2026-10-26T09:00:00Z)" in summary
    assert "waiting" in section(summary, "Radio 1: Packet") and "no radio found" in section(
        summary, "Radio 1: Packet"
    ), "the radio's state is under the radio"
    assert "no_fix" in summary and "TNC not connected" in summary and "this computer, port 7303" in summary
    assert json.loads(members["state.json"])["radios"][0]["tnc"]["state"] == "waiting"
    assert "state.json" in members["README.txt"]


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_hf_radio_and_every_sound_card_mercury_lists_are_in_the_summary_by_name(tmp_path: Path) -> None:
    from tests.support.supportdata import SETTINGS

    data = fake_folder(
        tmp_path,
        settings={
            **SETTINGS,
            "hf/enabled": "true",
            "hf/profile": "mercury",
            "mercury/sound_card": "{0.0.0.00000000}.{ca03}",
            "mercury/keying": "rts:COM7",
        },
    )
    cards = [
        {
            "name": "USB Audio CODEC",
            "id": "{0.0.1.00000000}.{2301}|{0.0.0.00000000}.{ca03}",
            "records": True,
            "plays": True,
            "default": False,
        },
        {"name": "Line (Webcam)", "id": "{0.0.1.00000000}.{dddd}", "records": True, "plays": False, "default": True},
    ]
    live = {
        "daemon": {"uptime_sec": 60, "started_at": "2026-10-26T11:59:00Z"},
        "radios": [radio(2, {"state": "waiting", "problem": "the sound card could not be opened"}, sound_cards=cards)],
    }
    summary = made(tmp_path, data, running=True, live=live, by="the running daemon")[1]["summary.txt"]
    hf = section(summary, "Radio 2: Mercury")
    assert "{0.0.0.00000000}.{ca03}" in hf and "rts:COM7" in hf and "the sound card could not be opened" in hf
    assert "'USB Audio CODEC': records and plays; {0.0.1.00000000}.{2301}|{0.0.0.00000000}.{ca03}" in hf
    assert "'Line (Webcam)': records, the system default; {0.0.1.00000000}.{dddd}" in hf
    assert "the daemon did not run this radio" in section(summary, "Radio 1: Packet"), (
        "a radio of the settings that the daemon's state lacks says so"
    )
    (tmp_path / "off").mkdir()
    off = made(
        tmp_path / "off",
        fake_folder(tmp_path / "off", settings={**SETTINGS, "hf/enabled": "false", "hf/profile": "mercury"}),
    )[1]["summary.txt"]
    assert re.search(r"On:\s+no", section(off, "Radio 2: Mercury")) and "State" not in section(
        off, "Radio 2: Mercury"
    ), "a Mercury radio that is off is there, off"


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_virtual_mixers_combinations_are_folded_the_chosen_card_first_and_a_deaf_mercury_is_told(
    tmp_path: Path,
) -> None:
    """A Windows station with Voicemeeter: 64 combinations of its ends, then the real cards."""
    from tests.support.supportdata import SETTINGS

    chosen = "{0.0.1.00000000}.{37ef7499}|{0.0.0.00000000}.{708d9480}"
    data = fake_folder(tmp_path, settings={**SETTINGS, "hf/enabled": "true", "hf/profile": "mercury"})
    mixer = [
        {
            "name": f"VB-Audio Voicemeeter VAIO (Voicemeeter Out {out}, Voicemeeter In {n})",
            "id": f"{{0.0.1.00000000}}.{{{out}}}|{{0.0.0.00000000}}.{{{n}}}",
            "records": True,
            "plays": True,
            "default": False,
        }
        for out in ("A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3")
        for n in range(8)
    ]
    cards = [
        *mixer,
        {
            "name": "High Definition Audio Device",
            "id": "{0.0.1.00000000}.{d6ea}",
            "records": True,
            "plays": True,
            "default": True,
        },
        {"name": "USB Audio CODEC ", "id": chosen, "records": True, "plays": True, "default": False},
        {
            "name": "Micrófono (Logi C525 HD WebCam)",
            "id": "{0.0.1.00000000}.{b97f}",
            "records": True,
            "plays": False,
            "default": False,
        },
    ]
    mercury = {
        "frames_in": 0,
        "last_frame": None,
        "snr": None,
        "capture_stalls": 2,
        "last_stall_at": "2026-11-26T06:26:48Z",
        "restarts_for_stalls": 1,
        "last_restart_at": "2026-11-26T06:26:48Z",
        "device_lines": [
            "[INF] [audio-play] I/O playback ({0.0.0.00000000}.{708d9480} 'Altavoces (USB Audio CODEC )') int32 / 48000Hz / 2ch / 40ms buffer",
            "[INF] [radio-io] PTT method: serial RTS (device COM10)",
        ],
    }
    live = {
        "daemon": {"uptime_sec": 60, "started_at": "2026-10-26T11:59:00Z"},
        "radios": [
            radio(
                2,
                {"state": "connected", "problem": "", "modem": {"sound_card": chosen}},
                sound_cards=cards,
                mercury=mercury,
            )
        ],
        "layers": [
            {"layer": "aircraft", "source": "none", "state": None, "since": None, "heard_at": None},
            {
                "layer": "ships",
                "source": "receiver",
                "state": "no_ais",
                "since": "2026-11-25T21:45:10Z",
                "heard_at": None,
            },
        ],
    }
    summary = made(tmp_path, data, running=True, live=live, by="the running daemon")[1]["summary.txt"]
    hf = section(summary, "Radio 2: Mercury").splitlines()
    listed = [
        line.split(":", 1)[1].strip()
        for line in hf
        if line.strip().startswith(("Sound card listed", "Sound cards listed"))
    ]
    assert listed[0].startswith("'High Definition Audio Device': records and plays, the system default;")
    assert listed[1] == f"'USB Audio CODEC ': records and plays, the chosen one; {chosen}"
    assert listed[2:] == [
        "'VB-Audio Voicemeeter VAIO': 64 of its combinations (state.json lists them)",
        "'Micrófono (Logi C525 HD WebCam)': records; {0.0.1.00000000}.{b97f}",
    ]
    text = "\n".join(hf)
    assert re.search(r"Frames heard:\s+0, the last never", text)
    assert re.search(r"Hears nothing:\s+2 times, the last 2026-11-26T06:26:48Z", text)
    assert re.search(r"Restarted for it:\s+1 times, the last 2026-11-26T06:26:48Z", text)
    assert re.search(r"PSK Reporter:\s+off$", text, re.MULTILINE)
    assert "PTT method: serial RTS (device COM10)" in text and "'Altavoces (USB Audio CODEC )')" in text
    layers = section(summary, "Map layers")
    assert re.search(r"Ships:\s+receiver, no_ais since 2026-11-25T21:45:10Z, last data never", layers)
    assert re.search(r"Aircraft:\s+none$", layers, re.MULTILINE)


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_connected_radio_has_no_problem_and_its_old_error_stands_on_a_line_of_its_own(tmp_path: Path) -> None:
    from tests.support.supportdata import SETTINGS

    data = fake_folder(tmp_path, settings={**SETTINGS, "hf/enabled": "true", "hf/profile": "mercury"})
    live = {
        "daemon": {"uptime_sec": 60, "started_at": "2026-10-26T11:59:00Z"},
        "radios": [
            radio(
                1, {"state": "connected", "problem": "", "last_error": "connection refused", "path": "", "baud": 9600}
            ),
            radio(
                2,
                {"state": "connected", "problem": "", "last_error": "the sound card could not be opened"},
                sound_cards=[],
            ),
        ],
    }
    lines = made(tmp_path, data, running=True, live=live, by="the running daemon")[1]["summary.txt"].splitlines()
    problems = [line.split(":", 1)[1].strip() for line in lines if line.strip().startswith("Problem:")]
    latest = [line for line in lines if line.strip().startswith("Latest error:")]
    assert problems == ["none", "none"], "the line says the problem there is now"
    assert (
        len(latest) == 2
        and "connection refused" in latest[0]
        and "the sound card could not be opened" in latest[1]
        and all("the latest one" in line for line in latest)
    )


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_radio_with_a_problem_now_shows_it_and_one_that_never_failed_has_no_latest_error_line(tmp_path: Path) -> None:
    live = {
        "daemon": {"uptime_sec": 60, "started_at": "2026-10-26T11:59:00Z"},
        "radios": [
            radio(
                1,
                {
                    "state": "waiting",
                    "problem": "no radio found",
                    "last_error": "no radio found",
                    "path": "",
                    "baud": 9600,
                },
            )
        ],
    }
    waiting = made(tmp_path, running=True, live=live, by="the running daemon")[1]["summary.txt"]
    assert re.search(r"Problem:\s+no radio found", waiting)
    (tmp_path / "quiet").mkdir()
    quiet = {
        "daemon": live["daemon"],
        "radios": [radio(1, {"state": "connected", "problem": "", "last_error": "", "path": "", "baud": 9600})],
    }
    text = made(tmp_path / "quiet", fake_folder(tmp_path / "quiet"), running=True, live=quiet, by="the running daemon")[
        1
    ]["summary.txt"]
    assert "Latest error" not in text and re.search(r"Problem:\s+none", text)


# ---- the radios as rows of the database


def stored_radio(data: Path, kind: str, type: str, name: str, enabled: bool, position: int, **own: str) -> int:
    """A radio added to the data folder's database as the Store adds one (radiosql.py), with its own
    settings; its id."""
    db = sqlite3.connect(data / DB_NAME, isolation_level=None)
    try:
        made = insert_radio(db, kind, type, name, enabled, position)
        put_radio_settings(db, made, own)
    finally:
        db.close()
    return made


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_bundle_of_stored_radios_has_a_section_for_each_by_its_name_with_its_own_settings_and_a_removed_one_none(
    tmp_path: Path,
) -> None:
    from tests.support.supportdata import SETTINGS

    data = fake_folder(
        tmp_path,
        settings={**SETTINGS, "serial/port": "/dev/ttyUSB0", "hf/enabled": "false", "mercury/keying": "vox"},
        radios=True,
    )
    third = stored_radio(data, "fm", "kiss-tcp", "Base", True, 3, tcp_host="10.0.0.9", tcp_port="8100")
    gone = stored_radio(data, "fm", "kiss", "Old", True, 4)
    db = sqlite3.connect(data / DB_NAME, isolation_level=None)
    remove_radio(db, gone, "2026-10-26T11:00:00.000000Z")
    db.close()
    live = {
        "daemon": {"uptime_sec": 60, "started_at": "2026-10-26T11:59:00Z"},
        "radios": [
            radio(1, {"state": "connected", "problem": "", "path": "/dev/ttyUSB0", "baud": 9600}),
            radio(third, {"state": "waiting", "problem": "the server does not answer"}),
        ],
    }
    _, members = made(tmp_path, data, running=True, live=live, by="the running daemon")
    summary = members["summary.txt"]
    titles = [line for line in summary.splitlines() if line.startswith("Radio ")]
    assert titles == ["Radio 1: Packet", "Radio 2: Mercury", f"Radio {third}: Base"], (
        "each radio that is not removed, by position, by the name the log gives it"
    )
    assert (
        "kenwood-tnc2" in section(summary, "Radio 1: Packet")
        and "/dev/ttyUSB0" in section(summary, "Radio 1: Packet")
        and "connected" in section(summary, "Radio 1: Packet")
    )
    assert re.search(r"On:\s+no", section(summary, "Radio 2: Mercury")) and "vox" in section(
        summary, "Radio 2: Mercury"
    ), "its own settings, from its rows"
    assert re.search(
        r"device \d+:8100", section(summary, f"Radio {third}: Base")
    ) and "the server does not answer" in section(summary, f"Radio {third}: Base")
    settings = json.loads(members["settings.json"])
    assert [(r["id"], r["log_name"], r["enabled"], r["removed_at"] is not None) for r in settings["radios"]] == [
        (1, "Packet", True, False),
        (2, "Mercury", False, False),
        (third, "Base", True, False),
        (gone, "Old", True, True),
    ]
    assert (
        settings["radios"][0]["values"]["port"] == "/dev/ttyUSB0"
        and settings["radios"][0]["stored"]["port"] == "/dev/ttyUSB0"
        and "baud" not in settings["radios"][0]["stored"]
    )
    assert settings["radios"][1]["values"]["keying"] == "vox" and settings["radios"][1]["stored"] == {"keying": "vox"}
    told = (
        set(settings["values"])
        | set(settings["defaults_are_used_for"])
        | set(settings["stored_text_differs"])
        | set(settings["other_rows"])
    )
    assert (
        not {"tnc/profile", "fm/enabled", "serial/port", "serial/baud", "hf/enabled", "hf/profile", "mercury/keying"}
        & told
    ), "no key of before: a radio's own settings are its radio's"


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_database_made_of_a_bundle_of_stored_radios_gets_the_same_radios_from_the_migrations(tmp_path: Path) -> None:
    """tests/support/bundledb.py makes a database as version 30 kept it from a bundle's
    settings.json: the flat keys that settings.json says stored are what migration 31 makes radios 1
    and 2 of again."""
    from tests.support.bundledb import bundle_database
    from tests.support.supportdata import SETTINGS

    data = fake_folder(
        tmp_path,
        settings={
            **SETTINGS,
            "serial/port": "/dev/ttyUSB0",
            "serial/baud": "4800",
            "beacon/path": "WIDE2-1",
            "digi/enabled": "true",
            "hf/enabled": "true",
            "mercury/sound_card": "plughw:1,0",
            "mercury/tx_gain_db": "-3",
            "beacon/last_sent_at": "2026-10-21T11:00:00.000000Z",
        },
        radios=True,
    )
    path, _ = made(tmp_path, data)
    assert bundle_database(tmp_path / "again" / DB_NAME, path) == ["web/key"]
    s = opened(tmp_path / "again" / DB_NAME)
    try:
        again = [(r[0], r[1], r[2], r[4]) for r in radio_rows(s.db)], radio_settings(s.db), read_settings(s.db)
    finally:
        s.close()
    s = opened(data / DB_NAME)
    try:
        before = [(r[0], r[1], r[2], r[4]) for r in radio_rows(s.db)], radio_settings(s.db), read_settings(s.db)
    finally:
        s.close()
    assert again[0] == before[0] == [(1, "fm", "kenwood-tnc2", 1), (2, "hf", "mercury", 1)]
    assert again[1] == before[1], "every radio's own setting, as it was stored"
    assert {k: v for k, v in again[2].items() if k != "web/key"} == {
        k: v for k, v in before[2].items() if k != "web/key"
    }, "and the station's rows, the radios' state rows among them"


async def test_the_daemon_tells_every_radio_it_runs_with_its_line_and_its_beacon(tmp_path: Path) -> None:
    from neoaprs.tncwatchdog import PassCount
    from neoaprs.web.supportstate import live_state
    from tests.support.env import Env

    e = Env(tmp_path, web=True)
    await e.start()
    assert e.server is not None
    e.tnc.stats.passed[2] = PassCount(sent=1, held=2)
    state = await live_state(e.server)
    radios = {r["id"]: r for r in state["radios"]}
    assert set(radios) == {r.id for r in e.ctl.radios.all()} and 1 in radios
    fm = radios[1]
    assert (
        (fm["kind"], fm["name"], fm["enabled"]) == ("fm", "Packet", True)
        and fm["tnc"]["state"] == "connected"
        and fm["tnc"]["path"] == e.link
    ), "radio 1's line"
    assert set(fm["beacon"]) == {"last_sent", "last_reason", "next_due", "problem"}
    assert fm["tnc"]["stats"]["passed"] == [{"heard_on": 2, "sent": 1, "sent_at": None, "held": 2, "too_long": 0}], (
        "what the pairs passed onto it, as the wire's list"
    )
    # In a thread, as the daemon makes one
    members = (
        await asyncio.to_thread(made, tmp_path / "bundle", e.dir, running=True, live=state, by="the running daemon")
    )[1]
    assert (
        re.search(r"State:\s+connected", section(members["summary.txt"], "Radio 1: Packet")) and "doctor.txt" in members
    )


def test_radios_that_cannot_be_read_are_one_section_that_says_so_and_no_made_up_radio(tmp_path: Path) -> None:
    from tests.support.supportdata import SETTINGS

    data = fake_folder(
        tmp_path, settings={**SETTINGS, "serial/port": "/dev/ttyUSB0", "hf/enabled": "true"}, radios=True
    )
    db = sqlite3.connect(data / DB_NAME, isolation_level=None)
    db.execute("ALTER TABLE radio_setting RENAME TO radio_setting_gone")
    db.close()
    _, members = made(tmp_path, data)
    summary = members["summary.txt"]
    assert not [line for line in summary.splitlines() if line.startswith("Radio ")], (
        "not the defaults of the flat keys, as if they were the station's radios"
    )
    assert (
        "Could not be read: the radios could not be read: no such table: radio_setting (settings.json says it too)"
        in section(summary, "Radios")
    )
    assert "OH2GBA" in section(summary, "Station"), "the rest of the summary is made as before"
    assert (
        json.loads(members["settings.json"])["radios_problem"]
        == "the radios could not be read: no such table: radio_setting"
    )
    assert (
        "FAIL  the radios in " in members["doctor.txt"]
        and "cannot be read: no such table: radio_setting" in members["doctor.txt"]
    )


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_removed_radios_own_rows_are_told_with_it(tmp_path: Path) -> None:
    from tests.support.supportdata import SETTINGS

    data = fake_folder(
        tmp_path,
        settings={
            **SETTINGS,
            "hf/enabled": "true",
            "mercury/keying": "rts:/dev/ttyUSB1",
            "mercury/sound_card": "plughw:1,0",
        },
        radios=True,
    )
    db = sqlite3.connect(data / DB_NAME, isolation_level=None)
    remove_radio(db, 2, "2026-10-26T11:00:00.000000Z")
    db.close()
    settings = json.loads(made(tmp_path, data)[1]["settings.json"])
    assert settings["radios"][1]["removed_at"] is not None and not {
        "mercury/keying",
        "mercury/sound_card",
        "hf/enabled",
    } & set(settings["values"]), "not as a setting of the station's"
    assert settings["radios"][1]["stored"] == {"keying": "rts:/dev/ttyUSB1", "sound_card": "plughw:1,0"}, (
        "the removed radio's own rows are told with it"
    )


def test_the_page_and_its_errors_are_members_when_given(tmp_path: Path) -> None:
    _, members = made(tmp_path, page={"build": "index-abc.js", "browser": "Firefox"}, page_errors=[{"message": "boom"}])
    assert json.loads(members["page.json"]) == {"build": "index-abc.js", "browser": "Firefox"}
    assert json.loads(members["page-errors.json"]) == [{"message": "boom"}]
    assert members["README.txt"].count("page.json") >= 1


def test_the_packets_are_listed_with_what_the_parser_made_of_them_and_the_undecoded_apart(tmp_path: Path) -> None:
    text = made(tmp_path)[1]["packets.txt"]
    heard, undecoded = text.split("could not be decoded")
    assert "2026-10-21 12:00:00.000Z  in " in heard and "-> position:" in heard
    assert "NOT DECODED: too short 1" in undecoded and "NOT DECODED: too short 0" in undecoded
    assert undecoded.index("too short 0") < undecoded.index("too short 1"), "the newest last"


def test_the_packets_of_a_database_at_another_version_are_listed_without_the_columns_added_since(
    tmp_path: Path,
) -> None:
    data = fake_folder(tmp_path)
    db = sqlite3.connect(data / DB_NAME)
    db.execute("ALTER TABLE packet DROP COLUMN snr")
    db.execute("ALTER TABLE packet DROP COLUMN rssi")
    db.execute(f"PRAGMA user_version = {SCHEMA_VERSION - 1}")
    db.commit()
    db.close()
    members = made(tmp_path, data)[1]
    assert not [name for name in members if name.startswith("packets") and name.endswith(".error.txt")]
    assert "-> position:" in members["packets.txt"] and "NOT DECODED: too short 1" in members["packets.txt"]


def test_the_database_report_has_the_version_the_migrations_the_rows_and_the_check(tmp_path: Path) -> None:
    text = made(tmp_path)[1]["database.txt"]
    assert f"Schema version: {SCHEMA_VERSION} (this NeoAPRS expects {SCHEMA_VERSION})" in text
    assert text.count("source hash matches") == SCHEMA_VERSION
    assert re.search(r"^\s+packet\s+6$", text, re.M) and re.search(r"^\s+settings\s+8$", text, re.M), (
        "(the nine rows of version 30, the type of the TNC among them, are eight once it is radio 1's)"
    )
    assert "quick_check" in text and "\n  ok\n" in text
    assert "write-ahead log" in text and "journal mode wal" in text


def test_a_big_database_is_not_checked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(supportgather, "QUICK_CHECK_MAX_BYTES", 1000)
    assert "skipped: the file is" in made(tmp_path)[1]["database.txt"]


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_migration_whose_source_changed_is_said_so(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)
    from tests.support.migrated import opened

    s = opened(data / DB_NAME)
    s.db.execute("UPDATE schema_history SET sha256 = 'ff' WHERE version = 3")
    s.close()
    text = made(tmp_path, data)[1]["database.txt"]
    assert "SOURCE HASH DIFFERS" in text and text.count("source hash matches") == SCHEMA_VERSION - 1


def test_the_doctor_is_in_the_bundle_and_its_findings_are_in_the_summary(tmp_path: Path) -> None:
    members = made(tmp_path)[1]
    assert "Python 3." in members["doctor.txt"] and members["doctor.txt"].rstrip().splitlines()[-1].endswith(
        ("look at", "all is well")
    )
    assert "Checks (doctor.txt has the fixes)" in members["summary.txt"] and "Result:" in members["summary.txt"]


# ---- the settings and the secret


def test_the_settings_are_all_there_and_the_key_is_only_said_to_be_set(tmp_path: Path) -> None:
    settings = json.loads(made(tmp_path)[1]["settings.json"])
    assert settings["values"]["web/key"] == f"(set, {len(KEY)} characters)"
    assert settings["values"]["station/call"] == "OH2GBA" and settings["values"]["beacon/interval_min"] == "60"
    assert (
        settings["radios"][0]["type"] == "kenwood-tnc2"
        and "tnc/profile" not in settings["values"]
        and "web/key" not in settings["defaults_are_used_for"]
    )
    assert settings["other_rows"]["ui/theme"] == "dark" and "radio/1/beacon_last_sent_at" in settings["other_rows"]
    assert "station/comment" in settings["defaults_are_used_for"]


def test_a_setting_that_has_a_secret_word_in_its_name_is_redacted_and_an_empty_one_is_said_empty(
    tmp_path: Path,
) -> None:
    data = fake_folder(
        tmp_path,
        settings={"web/key": "", "x/api_token": "abcdef123456", "x/Password": "hunter22", "station/call": "OH2GBA"},
    )
    settings = json.loads(made(tmp_path, data)[1]["settings.json"])
    assert settings["values"]["web/key"] == "(empty)"
    assert (
        settings["other_rows"]["x/api_token"] == "(set, 12 characters)"
        and settings["other_rows"]["x/Password"] == "(set, 8 characters)"
    )


def test_the_word_key_in_the_name_of_a_setting_is_a_secret_only_as_a_word_of_its_own(tmp_path: Path) -> None:
    data = fake_folder(
        tmp_path,
        settings={"mercury/keying": "rts:/dev/ttyUSB0", "web/key": "k7m2-x9pq-4hrt", "igate/password": "31415"},
    )
    settings = json.loads(made(tmp_path, data)[1]["settings.json"])
    assert settings["radios"][1]["values"]["keying"] == "rts:/dev/ttyUSB0", "how the radio is keyed is no secret"
    assert (
        settings["values"]["web/key"] == "(set, 14 characters)"
        and settings["values"]["igate/password"] == "(set, 5 characters)"
    )


def test_the_access_key_is_in_no_member_of_the_zip_whatever_put_it_there(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)
    log = data / "neoaprs.log"
    log.write_text(
        log.read_text(encoding="utf-8")
        + f"2026-10-21 12:30:00Z  WARNING  somebody typed {KEY} and again {KEY.replace('-', '').upper()} and {KEY.upper()}\n",
        encoding="utf-8",
    )
    path, members = made(
        tmp_path, data, page={"note": f"my key is {KEY}"}, page_errors=[{"message": f"key {KEY}"}], live={"x": KEY}
    )
    assert "(secret removed)" in members["logs/neoaprs.log"]
    with zipfile.ZipFile(path) as bundle:
        raw = b"".join(bundle.read(name) for name in bundle.namelist())
    plain = KEY.replace("-", "")
    for text in list(members.values()) + [raw.decode("latin-1")]:
        assert KEY not in text and KEY.upper() not in text and plain not in text.lower()


def test_no_member_of_the_zip_names_an_address_each_is_one_tag_across_the_bundle_and_this_computer_is_said_so(
    tmp_path: Path,
) -> None:
    data = fake_folder(tmp_path)
    log = data / "neoaprs.log"
    log.write_text(
        log.read_text(encoding="utf-8")
        + "2026-10-21 12:30:00Z  WARNING  a wrong access key from 192.168.1.20\n"
        + "2026-10-21 12:30:01Z  INFO  page connected from 127.0.0.1, then from fe80::1c2b:3aff:fe4d:5e6f%eth0\n"
        + "2026-10-21 12:30:02Z  INFO  page connected from ::ffff:192.168.1.20 at 12:30:02.5, MAC 00:11:22:33:44:55\n",
        encoding="utf-8",
        newline="\n",  # the log's own line ends, which the bundle keeps
    )
    page_errors = [{"message": "failed to fetch http://192.168.1.20:8080/assets/x.js", "stack": "at [2001:db8::7]:80"}]
    path, members = made(tmp_path, data, page_errors=page_errors, live={"peer": "10.1.2.3"})
    shown = members["logs/neoaprs.log"]
    lan = re.search(r"a wrong access key from (device \d+)\n", shown)
    link = re.search(r"page connected from this computer, then from (device \d+)\n", shown)
    assert lan and link and lan[1] != link[1]
    assert f"page connected from {lan[1]} at 12:30:02.5, MAC <mac 1>\n" in shown, "the same address, one tag"
    errors = json.loads(members["page-errors.json"])
    assert errors[0]["message"] == f"failed to fetch http://{lan[1]}:8080/assets/x.js"
    assert re.fullmatch(r"at \[device \d+\]:80", errors[0]["stack"]) and lan[1] not in errors[0]["stack"]
    assert re.fullmatch(r"device \d+", json.loads(members["state.json"])["peer"])
    with zipfile.ZipFile(path) as bundle:
        raw = b"".join(bundle.read(name) for name in bundle.namelist()).decode("utf-8")
    for address in ("192.168.1.20", "127.0.0.1", "fe80::", "2001:db8::7", "10.1.2.3"):
        assert address not in raw, address


@pytest.mark.parametrize(
    "line",
    [
        "sent OH2GAX-2>APZNEO,OH2RDG,OH2RCH-2,OH2GBA-15::HG7WHD   :Hello! test via John HF GW, de Otso{CT}",
        "OH2GBA>APZNEO,OH2RCH-2,WIDE2-2::OH2GAX-2 :Path test E{TE}",
        "OH2DPN>APJYC1,OH2RDK-7,WIDE2*::BLN0TBN  :TBN Members: Monitor this for updates..",
        "OH7JHF-1>APRS,WIDE1*:}OH2DPN>APJYC1,TCPIP,OH7JHF-1*::BLN0TBN  :TBN Members",
        "OH2DPN>APJYC1,WIDE3-2,OH2RCH-3,OH2RCH-3::OH2GBA   :ackCQ}EI",
        "sent OH2GAX-2>APZNEO,OH2GBA,F1AB::OH2GAX-2 :hi",
        "HG7WHD>APZNEO,DD1A::OH2GBA   :ack12",
    ],
)
def test_a_packets_message_addressee_is_not_taken_for_an_address(line: str) -> None:
    tags = AddressTags()
    assert tags.sub(line) == line
    assert tags.sub(f"{line} from fe80::1 and 2001:db8::") == f"{line} from device 1 and device 2"


@pytest.mark.parametrize(
    ("shown", "hidden"),
    [
        (
            "USB VID:PID=10C4:EA70 SER=0123ABCD LOCATION=1-2:1.0",
            "USB VID:PID=10C4:EA70 SER=<serial 1> LOCATION=1-2:1.0",
        ),
        (
            "/dev/serial/by-id/usb-Silicon_Labs_CP2105_Dual_USB_to_UART_Bridge_Controller_0123ABCD-if00-port0",
            "/dev/serial/by-id/usb-Silicon_Labs_CP2105_Dual_USB_to_UART_Bridge_Controller_<serial 1>-if00-port0",
        ),
        ("usb-FTDI_FT232R_USB_UART_A50285BI-if00-port0", "usb-FTDI_FT232R_USB_UART_<serial 1>-if00-port0"),
        ("usb-Prolific_Technology_Inc._USB-Serial_Controller-if00-port0", None),
        ("usb-1a86_USB2.0-Serial-if00-port0", None),
        (r'"hwid": "USB\\VID_10C4&PID_EA70\\0123ABCD"', r'"hwid": "USB\\VID_10C4&PID_EA70\\<serial 1>"'),
        (r"USB\VID_10C4&PID_EA70\0123ABCD", r"USB\VID_10C4&PID_EA70\<serial 1>"),
        (r"USB\VID_10C4&PID_EA70&MI_00\6&2A3B4C5D&0&0000", None),
        (r"FTDIBUS\VID_0403+PID_6001+A50285BIA\0000", r"FTDIBUS\VID_0403+PID_6001+<serial 1>\0000"),
        (
            "/dev/cu.usbserial-0123ABCD and /dev/tty.usbserial-0123ABCD",
            "/dev/cu.usbserial-<serial 1> and /dev/tty.usbserial-<serial 1>",
        ),
        ("/dev/cu.usbmodem14201", None),
        ("usb 1-2: SerialNumber: 0123ABCD", "usb 1-2: SerialNumber: <serial 1>"),
        ("ID_SERIAL_SHORT=0123ABCD", "ID_SERIAL_SHORT=<serial 1>"),
        (
            r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_VID&0001009E_PID&4082\7&1A2B3C4D&0&E458BCC0B53D_C00000000",
            r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_VID&0001009E_PID&4082\7&1A2B3C4D&0&<mac 1>_C00000000",
        ),
        (r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_LOCALMFG&0000\7&2AF6E8B&0&000000000000_00000000", None),
        ("bt://E4:58:BC:C0:B5:3D and ble://e4-58-bc-c0-b5-3d", "bt://<mac 1> and ble://<mac 1>"),
        ("/org/bluez/hci0/dev_E4_58_BC_C0_B5_3D", "/org/bluez/hci0/dev_<mac 1>"),
        ("at 12:30:02 and 2026-10-21, fe80::1c2b:3aff:fe4d:5e6f", None),
        ("OH2GBA-15>APZNEO,WIDE2-2::OH2GAX-2 :ack12", None),
    ],
)
def test_a_serial_number_or_a_device_address_is_a_tag_and_the_maker_and_model_stay(
    shown: str, hidden: str | None
) -> None:
    assert HardwareTags().sub(shown) == (shown if hidden is None else hidden)


def test_one_adapter_or_device_is_one_tag_in_every_shape_across_texts() -> None:
    tags = HardwareTags()
    assert tags.sub("SER=0123ABCD; usb-Silicon_Labs_CP2105_0123abcd-if01-port0") == (
        "SER=<serial 1>; usb-Silicon_Labs_CP2105_<serial 1>-if01-port0"
    ), "the two ports of one adapter are told to be one"
    assert tags.sub("SER=A50285BI") == "SER=<serial 2>"
    assert tags.sub(r"\7&1&0&E458BCC0B53D_C0 BTHENUM\{x}_y\7&1&0&E458BCC0B53D_C0 bt://E4:58:BC:C0:B5:3D") == (
        r"\7&1&0&E458BCC0B53D_C0 BTHENUM\{x}_y\7&1&0&<mac 1>_C0 bt://<mac 1>"
    )


@pytest.mark.slow("scrubs a log of 20 MB, the size a log file may reach")
def test_a_long_text_of_ids_takes_no_longer_than_its_length() -> None:
    line = (
        "2026-10-21 12:30:00Z  INFO  /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A50285BI-if00-port0 SER=0123ABCD "
        + r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_VID&1_PID&2\7&1A&0&E458BCC0B53D_C0 bt://E4:58:BC:C0:B5:3D"
        + "\n"
    )
    log = line * (20_000_000 // len(line))
    began = time.perf_counter()
    shown = HardwareTags().sub(log)
    assert time.perf_counter() - began < 15.0 and "A50285BI" not in shown and "E458BCC0B53D" not in shown
    for piece in ("_1", "SER=", "AA:", "AA-", "dev_", "BTHENUM\\", "USB\\VID_10C4&PID_EA70\\", "cu.usbserial-"):
        began = time.perf_counter()
        HardwareTags().sub(piece * 200_000)
        assert time.perf_counter() - began < 2.0, piece


def test_the_bundle_names_no_serial_number_or_device_address_and_the_log_on_disk_keeps_them(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)
    log = data / "neoaprs.log"
    line = "2026-10-21 12:30:00Z  INFO  Packet radio on /dev/serial/by-id/usb-Silicon_Labs_CP2105_0123ABCD-if00-port0\n"
    log.write_text(log.read_text(encoding="utf-8") + line, encoding="utf-8", newline="\n")
    ports = [{"device": "/dev/ttyUSB0", "hwid": "USB VID:PID=10C4:EA70 SER=0123ABCD LOCATION=1-2:1.0"}]
    path, members = made(tmp_path, data, live={"ports": ports, "bt": "bt://E4:58:BC:C0:B5:3D"})
    state = json.loads(members["state.json"])
    assert state["ports"][0]["hwid"] == "USB VID:PID=10C4:EA70 SER=<serial 1> LOCATION=1-2:1.0"
    assert state["bt"] == "bt://<mac 1>"
    assert "usb-Silicon_Labs_CP2105_<serial 1>-if00-port0" in members["logs/neoaprs.log"]
    with zipfile.ZipFile(path) as bundle:
        raw = b"".join(bundle.read(name) for name in bundle.namelist()).decode("utf-8")
    assert "0123ABCD" not in raw and "E4:58:BC:C0:B5:3D" not in raw
    assert line in log.read_text(encoding="utf-8"), "the operator's own log keeps the real names"


def test_a_short_value_is_not_hunted_for_in_the_text() -> None:
    assert secret_pattern(["abc"]) is None
    pattern = secret_pattern(["k7m2-x9pq-4hrt"])
    assert scrubbed("a K7M2X9PQ4HRT b", pattern) == "a (secret removed) b" and scrubbed("nothing", None) == "nothing"


# ---- the logs


def test_the_name_of_the_file_has_the_call_or_nocall_and_the_time() -> None:
    assert bundle_name("oh2gba-9", NOW) == "neoaprs-support-OH2GBA-9-20261026-120000Z.zip"
    assert bundle_name("", NOW) == "neoaprs-support-nocall-20261026-120000Z.zip"
    assert bundle_name("../x y", NOW) == "neoaprs-support-XY-20261026-120000Z.zip"


def test_the_rotated_logs_are_found_newest_first_and_the_app_log_is_not_one_of_them(tmp_path: Path) -> None:
    for name in (
        "neoaprs.log",
        "neoaprs.log.1",
        "neoaprs.log.10",
        "neoaprs.log.2",
        "neoaprs-app.log",
        "neoaprs.log.bak",
    ):
        (tmp_path / name).write_text(name)
    assert [p.name for p in rotated_logs(tmp_path, "neoaprs.log")] == [
        "neoaprs.log",
        "neoaprs.log.1",
        "neoaprs.log.2",
        "neoaprs.log.10",
    ]
    assert [p.name for p in rotated_logs(tmp_path, "neoaprs-app.log")] == ["neoaprs-app.log"]


def test_a_log_over_the_budget_keeps_its_newest_lines_cut_at_a_line_start_with_a_first_line_that_says_so(
    tmp_path: Path,
) -> None:
    lines = [f"line {n:04d} of the log\n" for n in range(1000)]
    big = tmp_path / "neoaprs.log"
    big.write_text("".join(lines), encoding="utf-8")
    member = log_members([big], budget=2000)[0]
    first, *kept = member.text.splitlines()
    assert (
        member.name == "logs/neoaprs.log"
        and "left out" in first
        and "the first" in first
        and "bytes of neoaprs.log" in first
    )
    assert (
        kept
        and kept[-1] == "line 0999 of the log"
        and all(line.startswith("line ") and line.endswith(" of the log") for line in kept)
    ), "cut at a line start"
    assert len("".join(kept)) <= 2000 and kept == [line.rstrip("\n") for line in lines[-len(kept) :]]


def test_rotated_logs_share_one_budget_the_newest_first_and_an_older_one_that_does_not_fit_is_one_line(
    tmp_path: Path,
) -> None:
    files = []
    for name in ("neoaprs.log", "neoaprs.log.1", "neoaprs.log.2"):
        path = tmp_path / name
        path.write_text("".join(f"{name} line {i:03d}\n" for i in range(100)), encoding="utf-8")
        files.append(path)
    members = {m.name: m.text for m in log_members(files, budget=1500)}
    total = sum(len(t.encode()) for t in members.values() if not t.startswith("["))
    assert total <= 1500
    assert (
        members["logs/neoaprs.log"].startswith("neoaprs.log line 000")
        or "left out" in members["logs/neoaprs.log"].splitlines()[0]
    )
    assert (
        "the whole file of neoaprs.log.2 left out" in members["logs/neoaprs.log.2"]
        and len(members["logs/neoaprs.log.2"].splitlines()) == 1
    )


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_budget_of_a_bundle_is_the_one_of_the_module_and_the_newest_log_comes_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(supportbundle, "LOG_BUDGET_BYTES", 3000)
    data = fake_folder(tmp_path, log_lines=400)
    (data / "neoaprs.log.1").write_text(
        "".join(f"2026-10-20 10:00:00Z  INFO  older {n}\n" for n in range(300)), encoding="utf-8"
    )
    _, members = made(tmp_path, data)
    logs = [n for n in members if n.startswith("logs/")]
    assert logs == ["logs/neoaprs.log", "logs/neoaprs.log.1", "logs/neoaprs-app.log"]
    assert sum(len(members[n].encode()) for n in logs) < 3000 + 600, (
        "the notes of what was left out are all that may go over"
    )
    assert "left out" in members["logs/neoaprs.log"].splitlines()[0]


def test_a_log_that_cannot_be_read_is_a_member_that_says_so(tmp_path: Path) -> None:
    gone = tmp_path / "neoaprs.log"
    assert log_members([gone])[0].text.startswith("[neoaprs.log could not be read")


def log(*records: tuple[str, str, str]) -> list[str]:
    return [f"2026-10-21 {when}Z  {level}  {text}" for when, level, text in records]


def test_the_warnings_and_errors_are_grouped_by_their_message_without_numbers_times_addresses_and_durations_and_the_errors_come_first() -> (
    None
):
    found = problem_groups(
        log(
            ("12:00:01", "INFO", "fine"),
            ("12:00:02", "WARNING", "rigctld at 127.0.0.1:4532: rigctld answered RPRT -20: no status"),
            ("12:00:03", "ERROR", "it failed after 12.5 s"),
            ("12:00:04", "WARNING", "rigctld at 192.168.1.20:4533: rigctld answered RPRT -20: no status"),
            ("12:00:05", "WARNING", "/data/x.sqlite: migration 17 (_v17) is not the code that was applied"),
            ("12:00:06", "ERROR", "it failed after 3.1 s"),
            ("12:00:07", "WARNING", "/data/x.sqlite: migration 18 (_v18) is not the code that was applied"),
            ("12:00:08", "WARNING", "a lone warning"),
            ("12:00:09", "CRITICAL", "it failed after 3.1 s"),
            ("12:00:10", "DEBUG", "it failed after 3.1 s"),
        )
    )
    assert found.lines == [
        "1× 2026-10-21 12:00:09Z CRITICAL it failed after 3.1 s",
        "2× 2026-10-21 12:00:06Z ERROR    it failed after 3.1 s",
        "1× 2026-10-21 12:00:08Z WARNING  a lone warning",
        "2× 2026-10-21 12:00:07Z WARNING  /data/x.sqlite: migration 18 (_v18) is not the code that was applied",
        "2× 2026-10-21 12:00:04Z WARNING  rigctld at 192.168.1.20:4533: rigctld answered RPRT -20: no status",
    ], "a group is shown as last seen; the errors are first, then the newest"
    assert found.left_out == 0 and found.more == 0


def test_a_group_is_shown_with_the_exception_line_of_its_last_traceback() -> None:
    lines = log(("12:00:00", "ERROR", "it failed"), ("12:00:01", "ERROR", "it failed"))
    lines[0:1] = [lines[0], "Traceback (most recent call last):", '  File "x.py", line 1, in f', "ValueError: first"]
    lines += [
        "Traceback (most recent call last):",
        '  File "x.py", line 1, in f',
        "ValueError: bad value",
        *log(("12:00:02", "INFO", "fine again")),
    ]
    assert problem_groups(lines).lines == ["2× 2026-10-21 12:00:01Z ERROR    it failed", "    ValueError: bad value"]
    assert problem_groups(log(("12:00:00", "INFO", "fine"))).lines == []


def test_the_requests_for_optional_files_that_are_not_there_are_counted_and_left_out_of_the_list_but_other_requests_are_not() -> (
    None
):
    noise = [
        (
            "12:00:01",
            "WARNING",
            "403 HEAD /basemap.pmtiles (127.0.0.1): basemap.pmtiles is not in root static directory",
        ),
        ("12:00:01", "WARNING", "403 HEAD /basemap.pmtiles (127.0.0.1) 0.78ms"),
        ("12:00:02", "WARNING", "403 HEAD /basemap-world.pmtiles (127.0.0.1) 0.35ms"),
        ("12:00:03", "WARNING", "404 GET /basemap.pmtiles (127.0.0.1) 0.35ms"),
        ("12:00:04", "WARNING", "404 GET /favicon.ico (127.0.0.1) 0.42ms"),
        ("12:00:05", "WARNING", "404 GET /fonts/Noto%20Sans%20Regular/0-255.pbf (127.0.0.1) 1.20ms"),
    ]
    real = [
        ("12:00:06", "WARNING", "404 GET /api/qso/7 (127.0.0.1) 0.50ms"),
        ("12:00:07", "WARNING", "500 GET /basemap.pmtiles (127.0.0.1) 0.50ms"),
        ("12:00:08", "ERROR", "403 GET /favicon.ico denied"),
        ("12:00:08", "WARNING", "403 GET /favicon.ico (127.0.0.1) 0.50ms"),
        ("12:00:09", "WARNING", "rigctld at 127.0.0.1:4532: rigctld answered RPRT -20: no status"),
    ]
    found = problem_groups(log(*noise, *real))
    assert found.left_out == len(noise)
    assert [re.sub(r"^\S+ \S+ \S+ \S+\s+", "", line) for line in found.lines] == [
        "403 GET /favicon.ico denied",
        "rigctld at 127.0.0.1:4532: rigctld answered RPRT -20: no status",
        "403 GET /favicon.ico (127.0.0.1) 0.50ms",
        "500 GET /basemap.pmtiles (127.0.0.1) 0.50ms",
        "404 GET /api/qso/7 (127.0.0.1) 0.50ms",
    ]


def test_at_most_twenty_five_groups_are_listed_the_newest_first_and_the_others_are_counted() -> None:
    found = problem_groups(
        log(*(("12:00:00", "WARNING", f"kind {chr(97 + n // 6)}{chr(97 + n % 6)}") for n in range(30)))
    )
    assert len(found.lines) == 25 and found.more == 5
    assert found.lines[0].endswith("kind ef") and found.lines[-1].endswith("kind af"), "the 30th is first, the 6th last"


def test_the_summary_lists_the_groups_and_says_how_many_request_lines_it_left_out(tmp_path: Path) -> None:
    data = fake_folder(tmp_path, log_lines=2)
    junk = log(
        *(("12:05:00", "WARNING", f"403 HEAD /basemap.pmtiles (127.0.0.1) {n}.5ms") for n in range(7)),
        ("12:05:01", "WARNING", "404 GET /favicon.ico (127.0.0.1) 0.4ms"),
    )
    older = "".join(
        f"{line}\n" for line in log(("11:00:00", "ERROR", "old trouble 1"), ("11:00:05", "ERROR", "old trouble 2"))
    )
    (data / "neoaprs.log.1").write_text(older, encoding="utf-8")
    with (data / "neoaprs.log").open("a", encoding="utf-8") as f:
        f.write("".join(f"{line}\n" for line in junk))
    summary = made(tmp_path, data)[1]["summary.txt"]
    assert "2× 2026-10-21 11:00:05Z ERROR    old trouble 2" in summary, "the older log file is read too"
    assert "Left out of this list: 8 web server request lines" in summary
    assert "pmtiles" not in summary.split("The warnings and errors of the log")[1].split("Left out")[0]


# ---- a part that fails


def test_a_database_that_is_no_database_makes_error_files_and_the_bundle_still_comes(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)
    (data / DB_NAME).write_bytes(b"this is not a database at all, but a text of a few hundred bytes. " * 20)
    path, members = made(tmp_path, data)
    for part in ("database.txt", "packets.txt", "settings.json"):
        assert (
            part not in members
            and "Traceback" in members[part + ".error.txt"]
            and f"{part} could not be made" in members[part + ".error.txt"]
        )
    summary = members["summary.txt"]
    assert (
        "Could not be read" in summary
        and "could not be read" in summary
        and members["README.txt"].count(".error.txt") >= 3
    )
    assert "FAIL" in members["doctor.txt"]
    assert "logs/neoaprs.log" in members
    assert zipfile.ZipFile(path).testzip() is None


def test_a_data_folder_that_is_not_there_still_gives_a_bundle_that_says_so(tmp_path: Path) -> None:
    path, members = made(tmp_path, tmp_path / "nowhere")
    assert "There is no database file" in members["database.txt"] and "no database file yet" in members["summary.txt"]
    assert "nocall" in path.name and "(none set: nothing is transmitted)" in members["summary.txt"]
    assert not any(name.startswith("logs/") for name in members)


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_missing_app_log_is_just_not_there(tmp_path: Path) -> None:
    _, members = made(tmp_path, fake_folder(tmp_path, app_log=False))
    assert (
        "logs/neoaprs-app.log" not in members
        and "neoaprs-app.log" not in members["README.txt"].split("What was left out")[0]
    )


def test_a_gatherer_that_raises_is_an_error_file_and_the_rest_is_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(_data: Path, _window: bool) -> str:
        raise RuntimeError("the doctor fell over")

    monkeypatch.setattr(supportgather, "doctor_text", broken)
    _, members = made(tmp_path)
    assert "doctor.txt" not in members and "RuntimeError: the doctor fell over" in members["doctor.txt.error.txt"]
    assert "summary.txt" in members and "packets.txt" in members


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_journal_when_there_is_one_is_a_member_and_a_failure_of_it_is_text(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)
    result = make_bundle(
        data, tmp_path / "out", now=FixedClock(NOW), journal=lambda: "2026-10-26T12:00:00+02:00 host python[1]: hello\n"
    )
    assert zip_members(result.path)["logs/journal.txt"].endswith("hello\n")

    class Done:
        returncode, stdout, stderr = 1, "", "no journal files"

    note = supportgather.journal_text(run=lambda *a, **k: Done(), which=lambda name: "/bin/" + name)
    if os.name == "posix" and supportgather.platform.system() == "Linux":
        assert note is not None and "ended with 1: no journal files" in note
    assert supportgather.journal_text(run=lambda *a, **k: Done(), which=lambda name: None) is None


def test_journalctl_that_cannot_be_run_never_fails_the_bundle() -> None:
    def boom(*a: object, **k: object) -> object:
        raise supportgather.subprocess.TimeoutExpired("journalctl", 5)

    if supportgather.platform.system() == "Linux":
        text = supportgather.journal_text(run=boom, which=lambda name: "/bin/" + name)
        assert text is not None and "could not be run" in text and "TimeoutExpired" in text


# ---- read only


def test_the_data_folder_is_not_changed(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)

    def snapshot() -> dict[str, tuple[int, int, bytes]]:
        return {
            p.name: (p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes())
            for p in sorted(data.iterdir())
            if p.is_file()
        }

    before = snapshot()
    names = sorted(p.name for p in data.iterdir())
    made(tmp_path, data)
    assert sorted(p.name for p in data.iterdir()) == names, "no -wal or -shm made beside the database"
    assert {k: v for k, v in snapshot().items() if k != DB_NAME} == {k: v for k, v in before.items() if k != DB_NAME}
    assert snapshot()[DB_NAME][2] == before[DB_NAME][2], "the database file is byte for byte what it was"


def test_the_zip_is_written_whole_or_not_at_all(tmp_path: Path) -> None:
    target = tmp_path / "x.zip"
    with pytest.raises(AttributeError):
        write_zip(target, [Member("a.txt", "fine"), 5], NOW)  # type: ignore[list-item]
    assert not target.exists() and not list(tmp_path.glob("*.part"))


# ---- where the file goes


def test_the_desktop_folder_is_found_by_the_name_the_system_gave_it_else_the_home_folder(tmp_path: Path) -> None:
    assert desktop_dir(tmp_path, {}) == tmp_path
    (tmp_path / "Desktop").mkdir()
    assert desktop_dir(tmp_path, {}) == tmp_path / "Desktop"
    (tmp_path / "Työpöytä").mkdir()
    (tmp_path / ".config").mkdir()
    (tmp_path / ".config" / "user-dirs.dirs").write_text(
        'XDG_DOWNLOAD_DIR="$HOME/Lataukset"\nXDG_DESKTOP_DIR="$HOME/Työpöytä"\n', encoding="utf-8"
    )
    assert desktop_dir(tmp_path, {}) == tmp_path / "Työpöytä"


def test_a_desktop_inside_onedrive_is_found_on_windows(tmp_path: Path) -> None:
    (tmp_path / "OneDrive" / "Desktop").mkdir(parents=True)
    assert desktop_dir(tmp_path, {"OneDrive": str(tmp_path / "OneDrive")}) == tmp_path / "OneDrive" / "Desktop"


def test_the_file_manager_is_started_the_way_each_system_does(tmp_path: Path) -> None:
    file = tmp_path / "a.zip"
    assert show_command(file, "win32") == f'"{windows_program("explorer.exe", system32=False)}" /select,"{file}"'
    assert show_command(file, "darwin") == ["open", "-R", str(file)]
    assert show_command(file, "linux") == ["xdg-open", str(tmp_path)]


def test_the_file_manager_is_started_with_the_command_and_one_that_is_not_there_is_a_false(tmp_path: Path) -> None:
    started: list[object] = []
    file = tmp_path / "a.zip"
    assert show_file(file, "linux", lambda command, **options: started.append(command)) and started == [
        ["xdg-open", str(tmp_path)]
    ]

    def missing(command: object, **options: object) -> None:
        raise FileNotFoundError("xdg-open")

    assert not show_file(file, "linux", missing)


def test_the_name_of_the_file_has_the_call_the_caller_knows_when_the_settings_cannot_be_read(tmp_path: Path) -> None:
    data = fake_folder(tmp_path)
    (data / DB_NAME).write_bytes(b"not a database " * 100)
    path, _ = made(tmp_path, data, call="oh2xyz")
    assert path.name == "neoaprs-support-OH2XYZ-20261026-120000Z.zip"
