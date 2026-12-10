"""Tests for `neoaprs doctor` on a temporary data folder: each check's status and fix, the exit
code, radio names, and the computer-related checks. Ports and autostart are stand-ins; nothing is
opened."""

import http.server
import os
import socketserver
import sqlite3
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from neoaprs import VERSION
from neoaprs.cli import dbcmd, doctor, doctorrig, doctorservice, hostcheck, servicecmd
from neoaprs.config import Config
from neoaprs.desktop.shell import Choice
from neoaprs.cli.daemonstate import describe, is_running, page_answers, page_url, tail
from neoaprs.instancelock import InstanceLock
from neoaprs.migrations import MIGRATIONS, SCHEMA_VERSION
from neoaprs.migrationsteps31 import _v31
from neoaprs.cli.radiosettings import is_mercury, reached
from neoaprs.radiospec import RadioSpec
from neoaprs.radiosql import insert_radio, put_radio_settings
from neoaprs.serialprobe import PortInfo
from neoaprs.stopfile import MIGRATING_FRESH_SEC, MIGRATING_NAME
from tests.support.httpthread import serve
from tests.support.migrated import opened
from tests.support.migrated31 import at_thirty
from tests.support.ptyline import posix_only
from tests.test_doctor_keying import station  # noqa: F401  (the fixture)

# the system's own backend, before the fixture puts the stand-in in its place
SYSTEM_BACKEND = servicecmd.backend_for


class Service:
    """The start at sign-in as the doctor asks for it (servicecmd.backend_for(...).installed_state(plan)):
    what a test says it is, and the plans it was asked about."""

    def __init__(self, set_up: bool, what: str) -> None:
        self.answer = servicecmd.ServiceState(set_up, what)
        self.asked: list[servicecmd.Plan] = []

    def installed_state(self, plan: servicecmd.Plan) -> servicecmd.ServiceState:
        self.asked.append(plan)
        return self.answer


@pytest.fixture(autouse=True)
def this_computer(monkeypatch: pytest.MonkeyPatch) -> Service:
    """A computer with one TNC cable, in the group of its serial devices, with neither brltty nor
    ModemManager, and no start at sign-in set up (whatever the computer of the test has)."""
    monkeypatch.setattr(
        doctor,
        "available_ports",
        lambda: [PortInfo("/dev/ttyUSB0", "FT232R USB UART", "USB VID:PID=0403:6001", 0x0403, 0x6001)],
    )
    monkeypatch.setattr(doctor, "serial_group_check", lambda: hostcheck.GroupCheck("ok", "dialout", ""))
    monkeypatch.setattr(doctor, "brltty_grabs", lambda: [])
    monkeypatch.setattr(doctor, "modemmanager_installed", lambda: False)
    monkeypatch.setattr(doctor, "firefox_flatpak", lambda: None)
    service = Service(False, "no user unit")
    monkeypatch.setattr(doctor.servicecmd, "backend_for", lambda system: service)
    return service


def run(data: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = doctor.main(["--data", str(data)])
    return code, capsys.readouterr().out


def lines_of(text: str, status: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith(status)]


def set_up(data: Path, *radios: str, **settings: str) -> None:
    """The data folder of a station set up on the command line: these radios added (`db radios
    add`), then these settings set."""
    for radio_type in radios:
        assert dbcmd.main(["--data", str(data), "radios", "add", radio_type]) == 0
    for key, value in settings.items():
        assert dbcmd.main(["--data", str(data), "set", key.replace("_", "/", 1), value]) == 0


def test_a_fresh_computer_has_warnings_with_their_fixes_and_no_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path / "data", capsys)
    assert code == 0, out
    assert out.startswith(f"NeoAPRS {VERSION} on ")
    assert not lines_of(out, "FAIL")
    assert any("Python 3." in line for line in lines_of(out, "ok"))
    assert any("does not exist yet" in line for line in lines_of(out, "ok"))
    assert any("no database yet" in line for line in lines_of(out, "ok"))
    text = out
    assert "no call is set" in text and "fix: set your call on the page (My station tab, Call)" in text
    assert "/dev/ttyUSB0  FT232R USB UART  VID:PID 0403:6001" in text
    assert "no base map yet" in text and "fix: make it on the page" in text
    assert "the service is not set up (no user unit)" in text and "fix: neoaprs service install" in text
    assert "no daemon is running" in text
    assert "radio " not in text, "a computer with no database has no radio to name yet"
    assert out.rstrip().splitlines()[-1].endswith("to look at")


def test_a_data_folder_with_a_database_a_call_and_a_map_is_all_ok(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], this_computer: Service
) -> None:
    data = tmp_path / "data"
    set_up(data, "kiss", station_call="OH2GBA")
    (data / "basemap.pmtiles").write_bytes(b"x" * 3_000_000)
    (data / "basemap-world.pmtiles").write_bytes(b"x" * 1_000_000)
    this_computer.answer = servicecmd.ServiceState(
        True, "the user unit /x/neoaprs.service", True, True, "/x/python", str(data.resolve()), "/x/python"
    )
    code, out = run(data, capsys)
    assert code == 0, out
    assert f"database neoaprs.sqlite, version {SCHEMA_VERSION}" in out and "call OH2GBA" in out
    assert "data folder" in out and "(writable)" in out
    assert (
        "base map: basemap.pmtiles 3 MB, basemap-world.pmtiles 1 MB" in out
        and "ok    service set up, enabled, running: starts /x/python" in out
    )
    assert not lines_of(out, "warn") and out.rstrip().splitlines()[-1] == "all is well"
    assert [plan.data for plan in this_computer.asked] == [data.resolve()], (
        "the service of this data folder was asked for, of the stand-in"
    )


def test_a_call_that_cannot_transmit_is_a_warning_with_the_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    # (a placeholder call is stored as it is and does not transmit)
    set_up(data, station_call="N0CALL")
    code, out = run(data, capsys)
    assert code == 0 and "the call N0CALL cannot transmit" in out


def test_a_folder_that_is_a_file_and_a_database_that_is_not_one_fail_and_the_exit_code_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "file").write_text("x")
    code, out = run(tmp_path / "file", capsys)
    assert code == 1 and "is not a folder" in out and "fix: give another folder with --data" in out
    data = tmp_path / "data"
    data.mkdir()
    (data / "neoaprs.sqlite").write_bytes(b"this is not a database" * 100)
    code, out = run(data, capsys)
    assert (
        code == 1
        and "cannot be read" in out
        and "fix: if it is damaged" in out
        and out.rstrip().splitlines()[-1].startswith("1 to fix")
    )


def test_a_database_of_a_newer_neoaprs_fails_and_one_of_an_older_version_is_a_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    set_up(data, station_call="OH2GBA")
    conn = sqlite3.connect(data / "neoaprs.sqlite")
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 4}")
    conn.close()
    code, out = run(data, capsys)
    assert (
        code == 1
        and f"database version {SCHEMA_VERSION + 4}: made by a newer NeoAPRS" in out
        and "update NeoAPRS" in out
    )
    assert "there is no copy in the backup folder" in out
    kept = data / "backup" / "premigrate-v1-to-v2-20261101-120000.sqlite"
    kept.parent.mkdir()
    conn = sqlite3.connect(kept)
    conn.execute("CREATE TABLE t (x)")
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    conn.close()
    code, out = run(data, capsys)
    assert kept.name in out and "2026-11-01 12:00 UTC" in out and "neoaprs db restore" in out
    conn = sqlite3.connect(data / "neoaprs.sqlite")
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION - 1}")
    conn.close()
    code, out = run(data, capsys)
    assert (
        code == 0
        and f"database version {SCHEMA_VERSION - 1}, this NeoAPRS uses {SCHEMA_VERSION}" in out
        and "migrates the file" in out
    )


def test_a_database_of_an_older_version_while_the_daemon_brings_it_up_to_date_is_ok(tmp_path: Path) -> None:
    data = tmp_path / "data"
    set_up(data, station_call="OH2GBA")
    conn = sqlite3.connect(data / "neoaprs.sqlite")
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION - 1}")
    conn.close()
    note = data / MIGRATING_NAME
    note.write_text("")
    finding = doctor.check_database(data)[0]
    assert (finding.status, finding.text) == (
        "ok",
        f"database version {SCHEMA_VERSION - 1}: the daemon is bringing it up to date to version {SCHEMA_VERSION}",
    )
    # The note of a migration that a kill ended: the warning as without one.
    old = time.time() - 10 * MIGRATING_FRESH_SEC
    os.utime(note, (old, old))
    finding = doctor.check_database(data)[0]
    assert (
        finding.status == "warn"
        and f"database version {SCHEMA_VERSION - 1}, this NeoAPRS uses {SCHEMA_VERSION}" in finding.text
    )
    note.unlink()
    assert doctor.check_database(data)[0].status == "warn"


def test_the_doctor_changes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = tmp_path / "data"
    set_up(data, station_call="OH2GBA")
    before = sorted((p.name, p.stat().st_size) for p in data.iterdir() if p.name != "neoaprs.lock")
    run(data, capsys)
    run(tmp_path / "nowhere", capsys)
    assert (
        sorted((p.name, p.stat().st_size) for p in data.iterdir() if p.name != "neoaprs.lock") == before
        and not (tmp_path / "nowhere").exists()
    )


def test_no_port_and_the_things_that_grab_one_are_said_with_the_way_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctor, "available_ports", lambda: [])
    monkeypatch.setattr(doctor, "brltty_grabs", lambda: ["1a86:7523"])
    monkeypatch.setattr(doctor, "modemmanager_installed", lambda: True)
    monkeypatch.setattr(
        doctor,
        "serial_group_check",
        lambda: hostcheck.GroupCheck(
            "missing", "dialout", "sudo usermod -aG dialout jane   (then log out and in again)"
        ),
    )
    code, out = run(tmp_path / "data", capsys)
    assert code == 0
    assert (
        "no serial port is listed by the system" in out
        and "a radio of the type Sound card, or your own Direwolf, needs no serial port" in out
    )
    assert "not in the group dialout" in out and "fix: sudo usermod -aG dialout jane" in out
    assert "brltty takes the USB serial adapter 1a86:7523" in out
    assert "fix: if you use no braille display: sudo apt remove brltty" in out
    assert "ModemManager is installed" in out and "sudo systemctl disable --now ModemManager" in out


# ---- a daemon that holds the data folder ----


@pytest.fixture
def page() -> Iterator[int]:
    """A page that answers on a free port of the loopback (a thread: the doctor asks over HTTP)."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<title>NeoAPRS</title>")

        def log_message(self, *args: object) -> None:
            return None

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = serve(server)
    yield int(server.server_address[1])
    server.shutdown()
    server.server_close()
    thread.join(5)


def log_of(data: Path, *lines: str) -> None:
    data.mkdir(exist_ok=True)
    (data / "neoaprs.log").write_text("\n".join(lines) + "\n")


def test_a_daemon_that_holds_the_lock_is_found_with_its_page(
    tmp_path: Path, page: int, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    log_of(
        data,
        "2026-10-22 12:00:00Z  INFO  NeoAPRS 0.1.0 starting, data in /x",
        f"2026-10-22 12:00:01Z  INFO  web page at http://127.0.0.1:{page}/",
    )
    assert not is_running(data)
    lock = InstanceLock(data)
    lock.acquire()
    try:
        assert (
            is_running(data)
            and page_url(data) == f"http://127.0.0.1:{page}/"
            and page_answers(f"http://127.0.0.1:{page}/")
        )
        assert describe(data) == (True, f"a daemon is running; its page http://127.0.0.1:{page}/ answers")
        code, out = run(data, capsys)
        assert code == 0 and f"its page http://127.0.0.1:{page}/ answers" in out
    finally:
        lock.release()
    assert not is_running(data), "the lock was taken for a moment to find out, and let go"


def test_a_page_that_does_not_answer_and_a_run_without_a_page_are_warnings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    log_of(data, "x starting, data in /x", "y web page at http://127.0.0.1:9/")
    lock = InstanceLock(data)
    lock.acquire()
    try:
        code, out = run(data, capsys)
        assert code == 0 and "http://127.0.0.1:9/ does not answer" in out and "fix: open the log" in out
        log_of(
            data,
            "x starting, data in /x",
            "y web page at http://127.0.0.1:9/",
            "z starting, data in /x",
            "the web server cannot listen on 127.0.0.1:7303: in use; NeoAPRS goes on without the page",
        )
        assert page_url(data) is None, "the page of an earlier run is not this run's"
        assert "log does not say where its page is" in describe(data)[1]
    finally:
        lock.release()


def test_the_end_of_a_log_is_its_last_lines(tmp_path: Path) -> None:
    path = tmp_path / "log"
    path.write_text("\n".join(str(n) for n in range(3000)) + "\n")
    assert tail(path, 3) == ["2997", "2998", "2999"] and tail(tmp_path / "missing") == []
    big = tmp_path / "big"
    big.write_text("\n".join("x" * 100 for _ in range(10_000)) + "\nlast\n")
    assert tail(big, 2)[-1] == "last" and len(tail(big, 100_000)) < 10_001


# ---- the group of the serial devices, brltty and ModemManager ----


def test_the_group_decision_tells_a_missing_group_from_a_session_that_began_before_it() -> None:
    assert hostcheck.decide(["dialout"], {"dialout", "users"}, {"dialout"}, "jane") == hostcheck.GroupCheck(
        "ok", "dialout", ""
    )
    missing = hostcheck.decide(["dialout"], {"users"}, set(), "jane")
    assert missing.status == "missing" and missing.fix == "sudo usermod -aG dialout jane   (then log out and in again)"
    relogin = hostcheck.decide(["uucp"], {"users"}, {"uucp"}, "jane")
    assert relogin.status == "relogin" and "log out and in again" in relogin.fix and "usermod" not in relogin.fix
    assert hostcheck.decide([], {"users"}, set(), "jane").status == "unknown"
    assert hostcheck.decide(["uucp", "dialout"], {"dialout"}, set(), "jane").status == "ok"


@pytest.mark.skipif(sys.platform != "linux", reason="the groups of serial devices are a Linux matter")
def test_the_group_check_reads_the_owner_of_the_devices_it_is_given(tmp_path: Path) -> None:
    device = tmp_path / "ttyUSB0"
    device.write_text("")
    import grp
    import os

    mine = grp.getgrgid(os.getgid()).gr_name  # type: ignore[attr-defined, unused-ignore]
    if mine == "root":
        pytest.skip("root owns the files it makes: no group to be in")
    check = hostcheck.serial_group_check([str(device)], "someone")
    assert (check.status, check.group) == ("ok", mine), (
        "the group of the file is the test user's own, which this session has"
    )


def test_brltty_and_modemmanager_are_found_by_their_programs_or_their_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(hostcheck.sys, "platform", "linux")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setattr(hostcheck, "BRLTTY_FILES", (str(tmp_path / "85-brltty.rules"),))
    monkeypatch.setattr(hostcheck, "MODEMMANAGER_FILES", (str(tmp_path / "ModemManager.service"),))
    assert not hostcheck.brltty_installed() and not hostcheck.modemmanager_installed()
    (tmp_path / "85-brltty.rules").write_text("")
    assert hostcheck.brltty_installed() and not hostcheck.modemmanager_installed()
    program = tmp_path / "bin"
    program.mkdir()
    (program / "ModemManager").write_text("#!/bin/sh\n")
    (program / "ModemManager").chmod(0o755)
    monkeypatch.setenv("PATH", str(program))
    assert hostcheck.modemmanager_installed()
    monkeypatch.setattr(hostcheck.sys, "platform", "win32")
    assert not hostcheck.brltty_installed() and not hostcheck.modemmanager_installed()


RULES = """# Device: 1A86:7523
# Generic (BM)
ENV{PRODUCT}=="1a86/7523/*", ENV{BRLTTY_BRAILLE_DRIVER}="bm", GOTO="brltty_usb_run"
# Device: 0403:6001
# FTDI
SUBSYSTEMS=="usb", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", ENV{BRLTTY_BRAILLE_DRIVER}="at"
# ENV{PRODUCT}=="10c4/ea60/*" is a comment
"""


def usb(root: Path, *devices: tuple[str, str]) -> None:
    for vendor, product in devices:
        device = root / f"1-{vendor}{product}"
        device.mkdir(parents=True)
        (device / "idVendor").write_text(vendor + "\n")
        (device / "idProduct").write_text(product + "\n")


@pytest.mark.skipif(
    sys.platform != "linux", reason="brltty and its udev rules are Linux's; a rule is masked by a link to /dev/null"
)
def test_brltty_is_told_only_when_its_rules_take_a_usb_adapter_plugged_in_now_and_a_masked_rule_takes_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rules, local, devices = tmp_path / "85-brltty.rules", tmp_path / "etc", tmp_path / "usb"
    rules.write_text(RULES)
    local.mkdir()
    usb(devices, ("10c4", "ea60"), ("1d6b", "0002"))
    monkeypatch.setattr(hostcheck, "brltty_installed", lambda: True)
    monkeypatch.setattr(hostcheck, "BRLTTY_RULES", (str(rules),))
    monkeypatch.setattr(hostcheck, "LOCAL_RULES", str(local))
    monkeypatch.setattr(hostcheck, "USB_DEVICES", str(devices))
    assert hostcheck.brltty_claimed((str(rules),), str(local)) == {(0x1A86, 0x7523), (0x0403, 0x6001)}
    assert hostcheck.brltty_grabs() == [], "a CP210x that brltty's rules do not name, and a hub"
    usb(devices, ("0403", "6001"))
    assert hostcheck.brltty_grabs() == ["0403:6001"]
    (local / rules.name).symlink_to(os.devnull)
    assert hostcheck.brltty_grabs() == [], "the rule masked in /etc/udev/rules.d"
    (local / rules.name).unlink()
    monkeypatch.setattr(hostcheck, "brltty_installed", lambda: False)
    assert hostcheck.brltty_grabs() == []


# ---- Firefox as a Flatpak on KDE ----


NO_OVERRIDES = ""
BOTH_OVERRIDES = "[Session Bus Policy]\norg.freedesktop.Notifications=talk\n\n[Environment]\nNOTIFY_IGNORE_PORTAL=1\n"


def fake_flatpak(
    installed: bool = True,
    user: str = NO_OVERRIDES,
    system: str = NO_OVERRIDES,
    permissions: str = "[Session Bus Policy]\norg.freedesktop.portal.Desktop=talk\n",
) -> tuple[list[list[str]], hostcheck.FlatpakRun]:
    """A `flatpak` that answers from the text it is given and records what it was asked."""
    asked: list[list[str]] = []

    def run(args: list[str]) -> tuple[int, str]:
        asked.append(args)
        if args[0] == "info" and len(args) == 2:
            return (0, "Firefox") if installed else (1, "")
        if args[:3] == ["override", "--user", "--show"]:
            return 0, user
        if args[:3] == ["override", "--system", "--show"]:
            return 0, system
        if args[:2] == ["info", "--show-permissions"]:
            return 0, permissions
        raise AssertionError(f"a command that may change something: {args}")

    return asked, run


@pytest.fixture
def on_linux(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hostcheck.sys, "platform", "linux")


def test_firefox_as_a_flatpak_on_kde_without_the_overrides_is_missing_both_commands(on_linux: None) -> None:
    asked, run = fake_flatpak()
    check = hostcheck.firefox_flatpak(run, "KDE", True)
    assert check is not None and check.status == "missing"
    lines = check.fix.splitlines()
    assert lines[0] == "flatpak override --user --talk-name=org.freedesktop.Notifications org.mozilla.firefox"
    assert lines[1].strip() == "flatpak override --user --env=NOTIFY_IGNORE_PORTAL=1 org.mozilla.firefox"
    assert lines[2].strip() == "then restart Firefox"
    assert asked == [
        ["info", "org.mozilla.firefox"],
        ["override", "--user", "--show", "org.mozilla.firefox"],
        ["override", "--system", "--show", "org.mozilla.firefox"],
        ["info", "--show-permissions", "org.mozilla.firefox"],
    ]


def test_one_override_that_is_there_is_not_asked_for_again(on_linux: None) -> None:
    check = hostcheck.firefox_flatpak(fake_flatpak(user="[Environment]\nNOTIFY_IGNORE_PORTAL=1\n")[1], "KDE", True)
    assert (
        check is not None
        and check.status == "missing"
        and "NOTIFY_IGNORE_PORTAL" not in check.fix
        and "--talk-name=org.freedesktop.Notifications" in check.fix
    )
    check = hostcheck.firefox_flatpak(
        fake_flatpak(user="[Session Bus Policy]\norg.freedesktop.Notifications=talk\n")[1], "KDE", True
    )
    assert check is not None and "--env=NOTIFY_IGNORE_PORTAL=1" in check.fix and "--talk-name" not in check.fix


def test_the_overrides_are_found_wherever_they_are_set(on_linux: None) -> None:
    runs = (
        fake_flatpak(user=BOTH_OVERRIDES)[1],
        fake_flatpak(system=BOTH_OVERRIDES)[1],
        fake_flatpak(
            user="[Environment]\nNOTIFY_IGNORE_PORTAL=1\n",
            permissions="[Session Bus Policy]\norg.freedesktop.Notifications=talk\n",
        )[1],
    )
    for run in runs:
        assert hostcheck.firefox_flatpak(run, "KDE", True) == hostcheck.FlatpakFirefox("ok", "")


def test_it_does_not_apply_without_kde_a_flatpak_command_or_a_flatpak_firefox(
    monkeypatch: pytest.MonkeyPatch, on_linux: None
) -> None:
    run = fake_flatpak()[1]
    assert hostcheck.firefox_flatpak(run, "GNOME", True) is None
    assert hostcheck.firefox_flatpak(run, "", True) is None
    assert hostcheck.firefox_flatpak(run, "KDE", False) is None
    assert hostcheck.firefox_flatpak(fake_flatpak(installed=False)[1], "KDE", True) is None
    assert hostcheck.firefox_flatpak(run, "ubuntu:KDE", True) is not None
    monkeypatch.setattr(hostcheck.sys, "platform", "win32")
    assert hostcheck.firefox_flatpak(run, "KDE", True) is None


def test_the_desktop_comes_from_the_environment_and_flatpak_from_the_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, on_linux: None
) -> None:
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert hostcheck.firefox_flatpak(fake_flatpak()[1]) is None


def test_the_flatpak_runner_survives_a_missing_program(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert hostcheck.run_flatpak(["info", "org.mozilla.firefox"]) == (1, "")


def test_the_doctor_warns_with_the_commands_for_firefox_as_a_flatpak(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    fix = "flatpak override --user --talk-name=org.freedesktop.Notifications org.mozilla.firefox\n      then restart Firefox"
    monkeypatch.setattr(doctor, "firefox_flatpak", lambda: hostcheck.FlatpakFirefox("missing", fix))
    code, out = run(tmp_path / "data", capsys)
    assert code == 0
    assert "warn  Firefox is a Flatpak: on KDE its web notifications can go missing" in out
    assert "fix: flatpak override --user --talk-name=org.freedesktop.Notifications org.mozilla.firefox" in out
    monkeypatch.setattr(doctor, "firefox_flatpak", lambda: hostcheck.FlatpakFirefox("ok", ""))
    assert (
        "ok    Firefox is a Flatpak: its web notifications go to the desktop's notification service"
        in run(tmp_path / "data", capsys)[1]
    )


# ---- the radios, each by the name the log gives it


def radios_of(data: Path, **flat: str) -> Path:
    """A data folder whose database had these flat settings at version 30 and was migrated: its
    radios are rows (migration 31)."""
    data.mkdir(parents=True, exist_ok=True)
    old = at_thirty(data / "neoaprs.sqlite")
    old.executemany(
        "INSERT INTO settings (key, value) VALUES (?, ?)",
        [(key.replace("_", "/", 1), value) for key, value in flat.items()],
    )
    old.close()
    opened(data / "neoaprs.sqlite").close()
    return data


def test_each_radio_is_a_line_by_its_name_with_its_type_and_how_it_is_reached_or_that_it_is_off(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = radios_of(
        tmp_path / "data",
        station_call="OH2GBA",
        tnc_profile="kenwood-tnc2",
        serial_port="/dev/ttyUSB0",
        hf_enabled="true",
        mercury_sound_card="plughw:1,0",
        mercury_keying="rts:/dev/ttyUSB1",
    )
    conn = sqlite3.connect(data / "neoaprs.sqlite", isolation_level=None)
    base = insert_radio(conn, "fm", "kiss-tcp", "Base", True, 3)
    put_radio_settings(conn, base, {"tcp_host": "10.0.0.9", "tcp_port": "8100"})
    insert_radio(conn, "fm", "dummy", "", False, 4)
    conn.close()
    code, out = run(data, capsys)
    assert code == 0, out
    assert [line for line in lines_of(out, "ok") if line.startswith("ok    radio ")] == [
        "ok    radio Packet (kenwood-tnc2): port /dev/ttyUSB0, speed 9600 baud",
        "ok    radio Mercury (mercury): sound card plughw:1,0, keying rts:/dev/ttyUSB1",
        "ok    radio Base (kiss-tcp): port 10.0.0.9:8100",
        "ok    radio Packet 3 (dummy): off",
    ], "by position; the third of its kind is FM 3, the named one counted"
    assert "no radio is on" not in out


def test_a_station_with_no_radio_on_is_a_warning_with_the_way_to_tick_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = radios_of(tmp_path / "data", station_call="OH2GBA", fm_enabled="false", hf_enabled="true")
    conn = sqlite3.connect(data / "neoaprs.sqlite", isolation_level=None)
    conn.execute("UPDATE radio SET enabled = 0")
    conn.close()
    code, out = run(data, capsys)
    assert code == 0 and "radio Packet (kiss): off" in out and "radio Mercury (mercury): off" in out
    assert (
        "warn  no radio is on: nothing is heard and nothing is sent" in out
        and "fix: tick a radio on the page (Settings tab, Radio)" in out
    )


def test_a_database_without_radios_is_told_it_has_none_yet_and_an_older_file_is_read_without_its_radios(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    set_up(data, station_call="OH2GBA")  # (a new installation's file: no radio yet)
    code, out = run(data, capsys)
    assert (
        code == 0
        and "warn  this station has no radio yet: nothing is heard and nothing is sent" in out
        and "fix: add one: the setup guide, the page (Settings tab, Radio), or neoaprs db radios add TYPE" in out
    )
    assert "radio Packet" not in out and "no radio is on" not in out
    set_up(data, "kiss")
    set_up(data, **{"radio/1/port": "COM3"})
    code, out = run(data, capsys)
    assert code == 0 and "radio Packet (kiss): port COM3, speed 9600 baud" in out and "no radio yet" not in out
    conn = sqlite3.connect(data / "neoaprs.sqlite", isolation_level=None)
    conn.execute("UPDATE radio SET removed_at = '2026-11-14T10:00:00.000000Z', enabled = 0")
    conn.close()
    code, out = run(data, capsys)
    assert (
        code == 0
        and "warn  every radio of this station is removed: nothing is heard and nothing is sent" in out
        and "no radio yet" not in out
    ), "its radios are removed, not never added"
    conn = sqlite3.connect(data / "neoaprs.sqlite", isolation_level=None)
    conn.execute("UPDATE radio SET removed_at = NULL, enabled = 1")
    conn.close()
    older = radios_of(tmp_path / "older", station_call="OH2GBA", tnc_profile="kantronics")
    conn = sqlite3.connect(older / "neoaprs.sqlite")
    conn.execute(f"PRAGMA user_version = {doctor.RADIO_ROWS_FROM - 1}")
    conn.execute("DROP TABLE radio_setting")
    conn.execute("DROP TABLE radio")
    conn.close()
    code, out = run(older, capsys)
    err = capsys.readouterr().err
    assert (
        code == 0
        and "migrates the file" in out
        and "radio Packet" not in out
        and "no radio yet" not in out
        and err == ""
    ), (
        "the radios of a file older than their rows are not asked for: the migration makes them, and nothing is said of tables it lacks"
    )


def test_the_version_from_which_the_radios_are_rows_is_the_one_of_migration_31() -> None:
    assert doctor.RADIO_ROWS_FROM == MIGRATIONS.index(_v31) + 1


def test_radios_that_cannot_be_read_are_a_failure_with_the_way_back_and_no_made_up_radio_is_ok(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = radios_of(
        tmp_path / "data",
        station_call="OH2GBA",
        tnc_profile="kenwood-tnc2",
        serial_port="/dev/ttyUSB0",
        hf_enabled="true",
    )
    conn = sqlite3.connect(data / "neoaprs.sqlite")
    conn.execute("ALTER TABLE radio_setting RENAME TO radio_setting_gone")
    conn.close()
    code, out = run(data, capsys)
    assert code == 1, out
    assert (
        f"FAIL  the radios in {data / 'neoaprs.sqlite'} cannot be read: no such table: radio_setting" in out
        and "fix: restore a copy from the backup folder next to it (neoaprs db restore)" in out
    )
    assert not [line for line in out.splitlines() if line.startswith(("ok    radio ", "warn  no radio"))], (
        "the defaults of the flat keys are not this station's radios"
    )
    assert "ok    call OH2GBA" in out and "ok    database " in out, "the settings and the file are read as they are"


def test_a_bluetooth_port_of_windows_says_whether_it_reaches_the_device_or_is_the_incoming_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from neoaprs.serialprobe import PortInfo

    ports = [
        PortInfo(
            "COM7",
            "Serie estándar sobre el vínculo Bluetooth (COM7)",
            "BTHENUM\\{00001101-0000-1000-8000-00805F9B34FB}_LOCALMFG&000B\\8&C3F3ED0&0&000CBF18376C_C00000000",
            None,
            None,
        ),
        PortInfo(
            "COM8",
            "Serie estándar sobre el vínculo Bluetooth (COM8)",
            "BTHENUM\\{00001101-0000-1000-8000-00805F9B34FB}_LOCALMFG&0000\\8&C3F3ED0&0&000000000000_00000000",
            None,
            None,
        ),
    ]
    monkeypatch.setattr(doctor, "available_ports", lambda: ports)
    monkeypatch.setattr(doctor, "held_by", lambda path: "held by putty (pid 42)" if path == "COM7" else "")
    lines = doctor.check_ports().text.splitlines()
    assert lines[1].endswith("(Bluetooth: the port that reaches the device 000CBF18376C)  held by putty (pid 42)")
    assert lines[2].endswith(
        "(the computer's incoming Bluetooth port: it reaches no device, and NeoAPRS does not offer it)"
    )


def test_an_installer_install_is_told_to_tick_start_at_sign_in_not_to_install_a_daemon_only_service(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`neoaprs service install` writes a daemon-only entry over the app's own one, with no tray."""
    finding = doctor.check_service(tmp_path, "windows-installer")
    assert finding.fix == doctor.APP_START_FIX and "Start at sign-in" in finding.fix
    assert doctor.check_service(tmp_path, "wheel").fix == "neoaprs service install"
    monkeypatch.setenv("NEOAPRS_INSTALL_KIND", "windows-installer")
    assert doctor.check_service(tmp_path).fix == doctor.APP_START_FIX, "found from the install itself"


def _rigctld_in_a_thread(answer: bytes = b"0\n") -> tuple[int, Callable[[], None]]:
    """A rigctld that answers `t` with `answer`, served from a thread (the doctor runs its own loop)."""

    class Answer(socketserver.StreamRequestHandler):
        def handle(self) -> None:
            for line in self.rfile:
                if line.strip() == b"t":
                    self.wfile.write(answer)

    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Answer)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def stop() -> None:
        server.shutdown()
        server.server_close()

    return server.server_address[1], stop


def test_a_radio_keyed_through_a_rig_program_says_whether_the_program_answers(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    port, stop = _rigctld_in_a_thread()
    try:
        data = radios_of(
            tmp_path / "data", station_call="OH2GBA", hf_enabled="true", mercury_keying=f"rigctld:127.0.0.1:{port}"
        )
        code, out = run(data, capsys)
    finally:
        stop()
    assert code == 0, out
    assert f"ok    radio Mercury controlled through rigctld at 127.0.0.1:{port}: it answers" in out
    code, out = run(data, capsys)
    assert (
        code == 0 and f"warn  radio Mercury controlled through rigctld at 127.0.0.1:{port}: it does not answer" in out
    )
    assert (
        "fix: start rigctld (it is not started by NeoAPRS), or correct the address in the radio's Radio control" in out
    )


def test_a_rig_program_whose_answer_is_over_every_limit_is_one_that_does_not_answer(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    port, stop = _rigctld_in_a_thread(b"1" * 70000)
    try:
        data = radios_of(
            tmp_path / "data", station_call="OH2GBA", hf_enabled="true", mercury_keying=f"rigctld:127.0.0.1:{port}"
        )
        code, out = run(data, capsys)
    finally:
        stop()
    assert (
        code == 0 and f"warn  radio Mercury controlled through rigctld at 127.0.0.1:{port}: it does not answer" in out
    )


def test_a_page_behind_a_reverse_proxy_that_was_refused_is_said_with_its_fix(tmp_path: Path) -> None:
    """The daemon refuses a proxy on its computer while web/proxy is off and says so once in its log."""
    (tmp_path / "neoaprs.log").write_text(
        "2026-11-28 20:00:00  WARNING  neoaprs.web: a request came through a proxy on this computer (X-Forwarded-For) "
        "and was refused: a page behind a reverse proxy needs neoaprs db set web/proxy true\n",
        encoding="utf-8",
    )
    found = doctor.check_proxy(tmp_path, Config.from_data({}))
    assert found is not None and found.status == "warn" and found.fix == "neoaprs db set web/proxy true"
    assert doctor.check_proxy(tmp_path, Config.from_data({"web/proxy": "true"})) is None
    assert doctor.check_proxy(tmp_path / "none", Config.from_data({})) is None


def test_a_name_the_certificate_authority_cannot_sign_for_is_a_warning_with_the_way_to_renew(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from neoaprs.web.tls import CertificateStore
    from tests.support.clock import FixedClock

    monkeypatch.setattr(doctor, "lan_addresses", lambda: ["192.168.1.20"])
    monkeypatch.setattr(doctor.socket, "gethostname", lambda: "raspberrypi")
    set_up(tmp_path, web_network="true")
    CertificateStore(tmp_path / "tls", FixedClock()).ensure("raspberrypi", ["192.168.1.20"])
    _, out = run(tmp_path, capsys)
    assert not [line for line in out.splitlines() if "leaves out" in line], "every name covered: no line"
    set_up(tmp_path, web_allowed_hosts="aprs.example.org")
    _, out = run(tmp_path, capsys)
    [line] = [line for line in lines_of(out, "warn") if "leaves out" in line]
    assert line.split("leaves out ", 1)[1].split(": ", 1)[0].split(", ") == ["aprs.example.org"], line
    fix = out.splitlines()[out.splitlines().index(line) + 1]
    assert "move the folder tls" in fix and "data folder" in fix, fix


PROGRAM = "NeoAPRS-0.29.0-x86_64.AppImage"
WEB_SHELL = "neoaprs.desktop.webshell"
NO_WEBKIT = Choice(
    WEB_SHELL,
    False,
    ("WebKitGTK: ValueError: no typelibs of WebKit2 4.1 with Soup 3.0, nor of WebKit2 4.0 with Soup 2.4",),
    lacks="WebKitGTK",
    fix="libwebkit2gtk-4.1-0 (Debian, Ubuntu) or webkit2gtk4.1 (Fedora)",
)
NO_GTK = Choice(
    None,
    False,
    ("GTK 3: ValueError: Namespace Gtk not available", "pystray: ValueError: Namespace Gtk not available"),
    tray=False,
    lacks="GTK 3",
    fix="gir1.2-gtk-3.0 (Debian, Ubuntu) or gtk3 (Fedora)",
)


def window_lines(choice: Choice, host: bool) -> list[str]:
    return doctor.format_findings(doctor.check_window("appimage", PROGRAM, lambda: choice, lambda: host))


def test_the_appimages_window_and_tray_are_tried_by_the_apps_own_choice(monkeypatch: pytest.MonkeyPatch) -> None:
    assert doctor.check_window("deb") == [] and doctor.check_window("windows-installer") == []
    asked: list[str | None] = []
    monkeypatch.setattr(
        "neoaprs.desktop.shellchoice.choose",
        lambda platform=None, **_: asked.append(platform) or Choice(WEB_SHELL, True),
    )
    found = doctor.check_window("appimage", PROGRAM, host=lambda: True)
    assert asked == ["linux"] and [f.status for f in found] == ["ok", "ok"], found


@pytest.mark.parametrize("choice, package", [(NO_WEBKIT, "libwebkit2gtk-4.1-0"), (NO_GTK, "gir1.2-gtk-3.0")])
def test_a_window_that_cannot_open_is_never_ok_and_names_what_gives_it(choice: Choice, package: str) -> None:
    lines = window_lines(choice, host=True)
    [window] = [line for line in lines if "desktop window" in line]
    assert window.startswith("warn") and choice.lacks in window, lines
    assert lines[lines.index(window) + 1].strip() == f"fix: install {choice.fix}", lines
    assert "Namespace" not in " ".join(lines) and "ValueError" not in " ".join(lines), "gi's words stay in the log"
    assert sum(package in line for line in lines) >= 1


def test_neither_a_window_nor_a_tray_icon_is_said_plainly_with_what_gives_each_and_how_to_end_it() -> None:
    lines = window_lines(NO_WEBKIT, host=False)
    text = "\n".join(lines)
    assert "libwebkit2gtk-4.1-0" in text and "gnome-shell-extension-appindicator" in text, text
    [neither] = [line for line in lines if "neither a window nor a tray icon" in line]
    assert neither.startswith("warn") and "browser" in neither, lines
    assert f"{PROGRAM} app --quit" in lines[lines.index(neither) + 1], lines
    assert not [line for line in lines if line.startswith("ok")]


def test_a_desktop_with_no_tray_host_keeps_the_window_and_says_closing_it_quits() -> None:
    lines = window_lines(Choice(WEB_SHELL, True), host=False)
    assert lines[0].startswith("ok") and "neither" not in "\n".join(lines)
    [tray] = [line for line in lines if "tray" in line and line.startswith("warn")]
    assert (
        "gnome-shell-extension-appindicator" in lines[lines.index(tray) + 1] and "quits" in lines[lines.index(tray) + 1]
    )


def test_a_tray_that_fails_with_the_window_for_want_of_webkit_is_given_its_own_cause() -> None:
    choice = Choice(
        None,
        False,
        (*NO_WEBKIT.why, "pystray: ValueError: Namespace AyatanaAppIndicator3 not available"),
        tray=False,
        lacks="WebKitGTK",
        fix=NO_WEBKIT.fix,
    )
    lines = window_lines(choice, host=True)
    [tray] = [line for line in lines if "tray icon cannot" in line]
    assert "WebKit" not in tray and "its own library does not load" in tray, lines
    assert "neoaprs-app.log" in lines[lines.index(tray) + 1] and "Namespace" not in "\n".join(lines), lines


def test_a_tray_that_fails_for_want_of_gtk_names_gtk_and_its_package() -> None:
    lines = window_lines(NO_GTK, host=True)
    [tray] = [line for line in lines if "tray icon cannot" in line]
    assert "it needs GTK 3" in tray and "gir1.2-gtk-3.0" in lines[lines.index(tray) + 1], lines


def test_a_tray_that_fails_beside_a_window_that_opens_never_prints_gis_words() -> None:
    choice = Choice(WEB_SHELL, True, ("pystray: ValueError: Namespace AyatanaAppIndicator3 not available",), tray=False)
    lines = window_lines(choice, host=True)
    assert lines[0].startswith("ok") and "Namespace" not in "\n".join(lines), lines


def test_with_no_display_the_doctor_says_so_and_not_that_the_window_opens() -> None:
    lines = window_lines(
        Choice(None, False, ("no display: neither DISPLAY nor WAYLAND_DISPLAY is set",), tray=False, display=False),
        host=False,
    )
    assert len(lines) == 2 and lines[0].startswith("warn") and "no display" in lines[0], lines


# ---- the service, as systemd says it: a unit written by `service install`, a stand-in systemctl


FAKE_SYSTEMCTL = """#!/bin/sh
echo "$*" >> "$FAKE_CALLS"
case "$*" in
    *is-enabled*) echo "$FAKE_ENABLED"; [ "$FAKE_ENABLED" = enabled ] ;;
    *is-active*) echo "$FAKE_ACTIVE"; [ "$FAKE_ACTIVE" = active ] ;;
    *) exit 1 ;;
esac
"""


class Systemd:
    """A HOME with its user units and a systemctl first on the PATH that says what the test sets."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        bin_dir, self.calls = tmp_path / "bin", tmp_path / "calls"
        bin_dir.mkdir()
        (bin_dir / "systemctl").write_text(FAKE_SYSTEMCTL, encoding="utf-8")
        (bin_dir / "systemctl").chmod(0o755)
        self.calls.touch()
        self.monkeypatch = monkeypatch
        monkeypatch.setattr(doctor.servicecmd, "backend_for", SYSTEM_BACKEND)
        monkeypatch.setattr(doctor.sys, "platform", "linux")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
        monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        monkeypatch.setenv("FAKE_CALLS", str(self.calls))
        monkeypatch.delenv("APPIMAGE", raising=False)
        self.data = tmp_path / "data"
        self.program = os.path.abspath(sys.executable)

    def unit(self, program: str, data: Path, enabled: str = "enabled", active: str = "active") -> None:
        from neoaprs.cli import servicesystemd

        path = servicesystemd.unit_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(servicesystemd.render(servicecmd.Plan(program, data)), encoding="utf-8")
        self.monkeypatch.setenv("FAKE_ENABLED", enabled)
        self.monkeypatch.setenv("FAKE_ACTIVE", active)

    def asked(self) -> list[str]:
        return self.calls.read_text(encoding="utf-8").splitlines()


@pytest.fixture
def systemd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Systemd:
    return Systemd(tmp_path, monkeypatch)


@posix_only
def test_a_unit_that_is_enabled_and_running_says_so_with_what_it_starts(systemd: Systemd) -> None:
    systemd.unit(systemd.program, systemd.data)
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "ok", f"service set up, enabled, running: starts {systemd.program}"
    )
    assert systemd.asked() == ["--user is-enabled neoaprs.service", "--user is-active neoaprs.service"], (
        "only asked, nothing changed"
    )


@posix_only
def test_a_disabled_unit_is_said_to_start_nothing_at_login_and_is_no_warning(systemd: Systemd) -> None:
    systemd.unit(systemd.program, systemd.data, enabled="disabled", active="inactive")
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "ok", f"service set up, not enabled: it does not start at login (starts {systemd.program})"
    )
    systemd.unit("/home/op/neoaprs/.venv/bin/python", systemd.data, enabled="disabled", active="inactive")
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "ok",
        "service set up, not enabled: it does not start at login (starts /home/op/neoaprs/.venv/bin/python,"
        f" not {systemd.program})",
    ), "the owner's own case: a disabled unit of the clone while the AppImage runs"


@posix_only
def test_a_unit_that_starts_another_neoaprs_is_a_warning_with_the_install_as_its_fix(systemd: Systemd) -> None:
    systemd.unit("/home/op/neoaprs/.venv/bin/python", systemd.data)
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "warn",
        f"service set up but it starts another NeoAPRS: /home/op/neoaprs/.venv/bin/python, not {systemd.program}",
        "neoaprs service install",
    )
    systemd.unit(systemd.program, systemd.data.parent / "old data")
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "warn",
        f"service set up but it starts another NeoAPRS: {systemd.program} on {systemd.data.parent / 'old data'},"
        f" not {systemd.program} on {systemd.data}",
        "neoaprs service install",
    ), "the same program on another data folder"


@posix_only
def test_a_unit_that_is_not_there_is_not_set_up_as_before_and_systemd_is_not_asked(systemd: Systemd) -> None:
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "warn",
        "the service is not set up (no user unit): NeoAPRS runs only while you run it",
        "neoaprs service install",
    )
    assert systemd.asked() == []


@posix_only
def test_with_no_unit_the_apps_own_start_at_sign_in_is_said_and_is_no_warning(systemd: Systemd) -> None:
    from neoaprs.desktop.autostart import autostart_for

    start = autostart_for(systemd.data, "linux")
    assert start is not None
    start.enable()
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "ok", "the service is not set up (no user unit): the app starts at sign-in"
    )
    assert systemd.asked() == []
    start.disable()
    assert doctor.check_service(systemd.data, "wheel").status == "warn", "the tick taken off: as before"
    start.enable()
    assert not doctorservice.app_starts("darwin") and not doctorservice.app_starts("win32")


@posix_only
def test_what_systemd_cannot_tell_is_unknown_never_fine(systemd: Systemd) -> None:
    systemd.unit(systemd.program, systemd.data, enabled="", active="")
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "ok", f"service set up, enabled: unknown: starts {systemd.program}"
    )
    systemd.unit(systemd.program, systemd.data, active="activating")
    assert doctor.check_service(systemd.data, "wheel").text == (
        f"service set up, enabled, not running: starts {systemd.program}"
    )


@posix_only
def test_a_systemctl_that_does_not_answer_in_time_is_unknown(systemd: Systemd, monkeypatch: pytest.MonkeyPatch) -> None:
    from neoaprs.cli import servicesystemd

    systemd.unit(systemd.program, systemd.data)
    limits: list[object] = []

    def hung(command: list[str], **kwargs: object) -> object:
        limits.append(kwargs.get("timeout"))
        raise subprocess.TimeoutExpired(command, 5)

    monkeypatch.setattr(servicesystemd.subprocess, "run", hung)
    assert doctor.check_service(systemd.data, "wheel") == doctor.Finding(
        "ok", f"service set up, enabled: unknown: starts {systemd.program}"
    )
    assert limits == [servicesystemd.QUERY_SEC] * 2 and 0 < servicesystemd.QUERY_SEC <= 10


@posix_only
def test_the_doctor_warns_of_keying_on_the_enhanced_port_of_a_cp2105(
    station: Path,  # noqa: F811
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = radios_of(tmp_path / "data", station_call="OH2GBA", hf_enabled="true", mercury_keying="rts:/dev/ttyUSB4")
    code, out = run(data, capsys)
    assert code == 0, out
    assert (
        "warn  radio Mercury keys by RTS on /dev/ttyUSB4, the Enhanced COM Port of a CP2105 (the CAT port of Yaesu"
        " and other radios): keying is usually on its Standard COM Port, /dev/ttyUSB5\n"
        "      fix: choose /dev/ttyUSB5 as the radio's keying port\n"
    ) in out


def test_a_mercury_of_ones_own_program_is_reached_at_its_address_and_one_neoaprs_starts_on_a_sound_card() -> None:
    own = RadioSpec(1, "hf", "mercury-own", "", True, 1, None, {"tcp_host": "192.0.2.5", "tcp_port": "8100"})
    started = RadioSpec(2, "hf", "mercury", "", True, 2, None, {})
    assert reached(own) == [("Port", "192.0.2.5:8100")] and not is_mercury(own)
    assert [label for label, _ in reached(started)] == ["Sound card", "Keying"] and is_mercury(started)


def test_a_radio_of_a_type_this_neoaprs_does_not_know_does_not_stop_the_check_of_the_radio_controls() -> None:
    unknown = RadioSpec(2, "fm", "nosuch", "", True, 1, None, {})
    assert doctorrig.check_rig_controls(Config.from_data({}, radios=(unknown,))) == []
