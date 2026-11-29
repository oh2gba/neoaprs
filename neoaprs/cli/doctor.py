"""`neoaprs doctor [--data DIR]`: a checklist of what NeoAPRS needs.

Each line is marked ok, warn or fail, with the fix under every line that is not ok. It covers:
the Python, the data folder, the database and its version, the call, each radio (its type and how
it is reached, or that it is off; whether the rig program it is keyed through answers), the serial ports the system lists (on Linux also the group that
owns them, brltty and ModemManager, which grab USB serial adapters, and Firefox as a Flatpak on
KDE, whose web pop-ups can go missing), for the AppImage whether its window and tray icon can show
and the package that gives each, a running daemon and its page, the names the secure connection's certificate leaves out, the base map and whether
the service is set up. Nothing is changed, written or sent: the database is opened read-only and
the ports are listed, not opened. The exit code is 1 when something failed, otherwise 0 (a warning
is not a failure)."""

import argparse
import asyncio
import os
import platform
import socket
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from neoaprs import PROGRAM, VERSION
from neoaprs.backupfolder import way_back
from neoaprs.callsign import call_problem
from neoaprs.config import Config
from neoaprs.configradios import radios_from_rows
from neoaprs.db import READ_WAIT_MS, Db
from neoaprs.dberror import DbClosed, SqlError, StoreError
from neoaprs.instancelock import is_file
from neoaprs.mercury import Keying, keying_of
from neoaprs.migrations import SCHEMA_VERSION, schema_version
from neoaprs.paths import default_data_dir
from neoaprs.radiospec import RadioSpec, log_name
from neoaprs.radiotypes import kind_field
from neoaprs.rigptt import RigRefused, ptt_for
from neoaprs.serialboards import board_kind
from neoaprs.serialholders import held_by
from neoaprs.bthenum import plain
from neoaprs.serialprobe import PortInfo, available_ports, bluetooth_address, by_name
from neoaprs.stopfile import migrating
from neoaprs.store import DB_NAME, Store
from neoaprs.web.addresses import lan_addresses
from neoaprs.web.headers import ENV_ALLOWED_HOSTS, host_name
from neoaprs.web.secureside import FOLDER as TLS_FOLDER

from .logfile import LOG_NAME
from . import installkind, servicecmd
from .daemonstate import describe
from .doctorkeying import check_keying_ports
from .doctorservice import service_finding
from .hostcheck import brltty_installed, firefox_flatpak, modemmanager_installed, serial_group_check
from .radiosettings import RADIO_ROWS_FROM, in_force, radio_tables, reached

if TYPE_CHECKING:
    from neoaprs.desktop.shellchoice import Choice

MIN_PYTHON = (3, 13)
MAP_FILES = ("basemap.pmtiles", "basemap-world.pmtiles")


@dataclass(frozen=True)
class Finding:
    status: str  # "ok", "warn" or "fail"
    text: str
    fix: str = ""


def check_python() -> Finding:
    have = ".".join(str(n) for n in sys.version_info[:3])
    if sys.version_info[:2] >= MIN_PYTHON:
        return Finding("ok", f"Python {have} ({sys.executable})")
    return Finding(
        "fail",
        f"Python {have} is too old: NeoAPRS needs {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer",
        "install NeoAPRS from the AppImage or the .deb of the release, which bring their own Python",
    )


def check_data_folder(data: Path) -> Finding:
    try:
        there = data.exists()
    except OSError as e:
        return Finding(
            "fail",
            f"data folder {data} cannot be looked into: {e.strerror or e}",
            "give it back to your user (chown, chmod), or give another folder with --data",
        )
    if not there:
        return Finding("ok", f"data folder {data} does not exist yet; the daemon makes it when it first starts")
    if not data.is_dir():
        return Finding("fail", f"{data} is not a folder", "give another folder with --data, or move the file away")
    try:
        with tempfile.TemporaryFile(dir=data):
            pass
    except OSError as e:
        return Finding(
            "fail",
            f"data folder {data} cannot be written to ({e})",
            "give a folder of your own with --data, or fix its permissions",
        )
    return Finding("ok", f"data folder {data} (writable)")


@dataclass(frozen=True)
class Database:
    version: int
    rows: dict[str, str]
    radios: tuple[RadioSpec, ...] = ()
    # Why the radios could not be read; they are then none, never the defaults of the flat keys.
    radios_problem: str = ""


async def read_database(path: Path) -> Database:
    """Read the schema version, the settings and the radios of the database without changing it.

    The radios are empty in a file older than the radio rows or made by a newer NeoAPRS.
    """
    db = Db.at(path, READ_WAIT_MS)
    await db.start()
    try:
        store = Store()
        store.use(db, path)
        version = await db.read(schema_version)
        rows = await store.settings()
        if not RADIO_ROWS_FROM <= version <= SCHEMA_VERSION:
            return Database(version, rows)
        try:
            return Database(version, rows, radios_from_rows(*await db.read(radio_tables)))
        except SqlError as e:
            return Database(version, rows, radios_problem=str(e))
    finally:
        await db.close()


def check_database(data: Path) -> tuple[Finding, Config | None, str, bool]:
    """Return the database line, the settings in force (None if unreadable), why the radios could
    not be read ("" if they could), and whether the file predates the radio rows."""
    path = data / DB_NAME
    if not is_file(path):
        return Finding("ok", "no database yet; the daemon makes it when it first starts"), None, "", False
    try:
        found = asyncio.run(read_database(path))
    except (StoreError, SqlError, DbClosed, OSError) as e:
        return (
            Finding(
                "fail",
                f"{path} cannot be read: {e}",
                "if it is damaged, restore a copy from the backup folder next to it, or move it away (the settings and the packets are in it)",
            ),
            None,
            "",
            False,
        )
    version, config, unread = found.version, in_force(found.rows, found.radios), found.radios_problem
    older = version < RADIO_ROWS_FROM
    if version > SCHEMA_VERSION:
        return (
            Finding(
                "fail",
                f"database version {version}: made by a newer NeoAPRS than this one (it knows {SCHEMA_VERSION})",
                f"update NeoAPRS, or {way_back(data, SCHEMA_VERSION)}; the file has not been touched",
            ),
            config,
            "",
            older,
        )
    if version < SCHEMA_VERSION and migrating(data):
        return (
            Finding(
                "ok", f"database version {version}: the daemon is bringing it up to date to version {SCHEMA_VERSION}"
            ),
            config,
            "",
            older,
        )
    if version < SCHEMA_VERSION:
        return (
            Finding(
                "warn",
                f"database version {version}, this NeoAPRS uses {SCHEMA_VERSION}",
                "start the daemon once: it migrates the file and keeps a copy of the old one in backup/",
            ),
            config,
            "",
            older,
        )
    return (
        Finding("ok", f"database {path.name}, version {version} ({path.stat().st_size / 1e6:.1f} MB)"),
        config,
        unread,
        older,
    )


def check_call(config: Config | None) -> Finding:
    call = config.station_call if config is not None else ""
    if not call:
        return Finding(
            "warn",
            "no call is set: NeoAPRS only listens and transmits nothing",
            "set your call on the page (My station tab, Call)",
        )
    problem = call_problem(call)
    if problem:
        return Finding(
            "warn",
            f"the call {call} cannot transmit: {problem}",
            "set your own call on the page (My station tab, Call)",
        )
    return Finding("ok", f"call {call}")


def check_radios(
    config: Config | None, path: Path | None = None, unread: str = "", older: bool = False
) -> list[Finding]:
    """Return a line for each radio: its type and how it is reached, or that it is off.

    Return nothing without a database or if `older`; if `unread`, return that one failure.
    """
    if unread:
        return [
            Finding(
                "fail",
                f"the radios in {path} cannot be read: {unread}",
                "restore a copy from the backup folder next to it (neoaprs db restore)",
            )
        ]
    if config is None or older:
        return []
    if not config.live_radios:
        none = "this station has no radio yet" if not config.radios else "every radio of this station is removed"
        return [
            Finding(
                "warn",
                f"{none}: nothing is heard and nothing is sent",
                "add one: the setup guide, the page (Settings tab, Radio), or neoaprs db radios add TYPE",
            )
        ]
    found = []
    for spec in config.live_radios:
        how = ", ".join(f"{label.lower()} {words}" for label, words in reached(spec)) if spec.enabled else "off"
        found.append(Finding("ok", f"radio {log_name(spec, config.radios)} ({spec.type}): {how}"))
    if not config.enabled_radios:
        found.append(
            Finding(
                "warn",
                "no radio is on: nothing is heard and nothing is sent",
                "tick a radio on the page (Settings tab, Radio)",
            )
        )
    return found


def _rig_keying(spec: RadioSpec) -> Keying | None:
    """Return the radio's keying when a rig program keys it, else None."""
    if kind_field(spec.kind, "keying") is None or not (text := str(spec.settings.get("keying", ""))):
        return None
    try:
        keying = keying_of(text)
    except ValueError:
        return None
    return keying if keying.rig else None


async def _answers(keying: Keying) -> str:
    """Return why the rig program does not answer, "" when it does."""
    try:
        await ptt_for(keying.kind, *keying.address).probe()
    except RigRefused as e:
        return str(e)
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    return ""


def check_rig_programs(config: Config | None) -> list[Finding]:
    """Return a line for each radio on that is keyed through flrig or rigctld: whether that program answers."""
    found = []
    for spec in config.enabled_radios if config is not None else ():
        if (keying := _rig_keying(spec)) is None:
            continue
        host, port = keying.address
        what = f"radio {log_name(spec, config.radios if config else ())} keyed through {keying.kind} at {host}:{port}"
        why = asyncio.run(_answers(keying))
        found.append(
            Finding("ok", f"{what}: it answers")
            if not why
            else Finding(
                "warn",
                f"{what}: it does not answer ({why})",
                f"start {keying.kind} (it is not started by NeoAPRS), or correct the address in the radio's Keying",
            )
        )
    return found


def _bluetooth_words(port: PortInfo, named: dict[str, str]) -> str:
    """Say which of a Windows Bluetooth device's two ports this is, and whether the device is offered by name."""
    address = bluetooth_address(port)
    if address is None:
        return ""
    if address == "000000000000":
        return "  (the computer's incoming Bluetooth port: it reaches no device, and NeoAPRS does not offer it)"
    if address in named:
        return (
            f"  (Bluetooth: the port that reaches the device {address}; NeoAPRS offers the device itself,"
            f" Bluetooth: {named[address] or address}, and connects to it directly)"
        )
    return f"  (Bluetooth: the port that reaches the device {address})"


def check_ports() -> Finding:
    ports = available_ports()
    if not ports:
        return Finding(
            "warn",
            "no serial port is listed by the system",
            "plug in the TNC's USB cable (a radio of the type Sound card, or your own Direwolf, needs no serial port)",
        )
    named = {plain(d.address): d.name for d in by_name(ports)} if sys.platform == "win32" else {}
    lines = []
    for p in ports:
        ids = f"{p.vid:04x}:{p.pid:04x}" if p.vid is not None and p.pid is not None else "-"
        board = board_kind(p.vid, p.pid)
        holder = held_by(p.device)
        lines.append(
            f"    {p.device}  {p.description or '-'}  VID:PID {ids}"
            + (f"  ({board}: the search leaves it alone; name the port to use it)" if board else "")
            + _bluetooth_words(p, named)
            + (f"  {holder}" if holder else "")
        )
    return Finding(
        "ok", f"{len(ports)} serial port{'s' if len(ports) != 1 else ''} listed by the system:\n" + "\n".join(lines)
    )


def check_group() -> Finding | None:
    check = serial_group_check()
    if check.status == "ok":
        return Finding("ok", f"you are in the group {check.group}, which owns the serial devices")
    if check.status in ("missing", "relogin"):
        return Finding(
            "warn", f"you cannot open serial devices yet: not in the group {check.group} in this session", check.fix
        )
    return None


def check_grabbers() -> list[Finding]:
    found = []
    if brltty_installed():
        found.append(
            Finding(
                "warn",
                "brltty is installed: it takes USB serial adapters (CH340, CP210x, FTDI) for a braille display, and the port vanishes as the adapter is plugged in",
                "remove it: sudo apt remove brltty   (or the same with your package manager)",
            )
        )
    if modemmanager_installed():
        found.append(
            Finding(
                "warn",
                "ModemManager is installed: it opens new USB serial ports to see whether they are modems, which can disturb the first connection to a TNC",
                "stop it: sudo systemctl disable --now ModemManager   (or sudo apt remove modemmanager)",
            )
        )
    return found


def check_firefox_flatpak() -> Finding | None:
    check = firefox_flatpak()
    if check is None:
        return None
    if check.status == "ok":
        return Finding("ok", "Firefox is a Flatpak: its web notifications go to the desktop's notification service")
    return Finding(
        "warn",
        "Firefox is a Flatpak: on KDE its web notifications can go missing (the desktop portal accepts them and shows none)",
        check.fix,
    )


def window_choice() -> "Choice":
    """What the app would choose here: the same probe, with the AppImage's carried pieces in place."""
    from neoaprs.desktop import shellchoice

    return shellchoice.choose("linux")


def desktop_shows_tray() -> bool:
    from neoaprs.desktop import shellchoice

    return shellchoice.tray_host("linux")


# what the tray takes from the system as the window does (pystray's backends are GTK's)
TRAY_SHARES = ("gi", "GObject introspection", "GTK 3")


def check_window(
    kind: str,
    program: str = "",
    choose: Callable[[], "Choice"] = window_choice,
    host: Callable[[], bool] = desktop_shows_tray,
) -> list[Finding]:
    """The AppImage's window and tray icon as the app would find them, with the package that gives each."""
    if kind != "appimage":
        return []
    from neoaprs.desktop.appstate import LOG_NAME
    from neoaprs.desktop.gtkenv import TRAY_HOST_PACKAGE

    choice = choose()
    if not choice.display:
        return [
            Finding(
                "warn",
                "no display here: the app shows no window and no tray icon here, only the page's address",
                "run doctor in a terminal of the desktop to see whether the window opens there",
            )
        ]
    found: list[Finding] = []
    install = f"install {choice.fix}" if choice.fix else "; ".join(choice.why)
    if choice.window:
        found.append(Finding("ok", "the desktop window: GTK and the system's WebKitGTK load"))
    else:
        found.append(Finding("warn", f"the desktop window cannot open: it needs {choice.lacks}", install))
    shows = choice.tray and host()
    if not choice.tray and choice.lacks in TRAY_SHARES:
        found.append(Finding("warn", f"the tray icon cannot be made: it needs {choice.lacks}", install))
    elif not choice.tray:
        found.append(
            Finding(
                "warn",
                "the tray icon cannot be made: its own library does not load",
                f"the app's log, {LOG_NAME}, says why",
            )
        )
    elif shows:
        found.append(Finding("ok", "the tray icon: this desktop shows it"))
    else:
        quits = "; until then closing the window quits NeoAPRS" if choice.window else ""
        found.append(
            Finding(
                "warn",
                "this desktop shows no tray icons",
                f"on GNOME install {TRAY_HOST_PACKAGE} and turn it on in Extensions{quits}",
            )
        )
    if not choice.window and not shows:
        found.append(
            Finding(
                "warn",
                "neither a window nor a tray icon: each start of NeoAPRS opens the page in the browser",
                f"`{program or 'neoaprs'} app --quit` ends it",
            )
        )
    return found


def check_daemon(data: Path) -> Finding:
    running, line = describe(data)
    if running and "does not" in line:
        return Finding(
            "warn", line, "open the log (neoaprs service logs) to see why; the setting web/port moves the page"
        )
    return Finding("ok", line)


def check_map(data: Path) -> Finding:
    sizes = {name: (data / name).stat().st_size for name in MAP_FILES if is_file(data / name)}
    if not sizes:
        return Finding(
            "warn",
            "no base map yet: the page shows no map",
            "make it on the page (Settings tab, Map, Download) or with `neoaprs map`",
        )
    text = ", ".join(f"{name} {size / 1e6:.0f} MB" for name, size in sizes.items())
    if MAP_FILES[0] not in sizes:
        return Finding(
            "warn",
            f"only the world map: {text}",
            "make the map of your area on the page (Settings tab, Map, Download) or with `neoaprs map`",
        )
    return Finding("ok", f"base map: {text}")


# The installer's app starts at sign-in by its own entry (the tray's Start at sign-in), which a
# daemon-only service would replace.
APP_START_FIX = "tick Start at sign-in in the menu of NeoAPRS's icon in the notification area"


def check_service(data: Path, kind: str | None = None) -> Finding:
    plan = servicecmd.make_plan(argparse.Namespace(data=str(data), clone=None, linger=False))
    state = servicecmd.backend_for(sys.platform).installed_state(plan)
    if state.set_up:
        return Finding(*service_finding(state, data))
    kind = kind if kind is not None else installkind.detect_here(data).kind
    return Finding(
        "warn",
        f"the service is not set up ({state.what}): NeoAPRS runs only while you run it",
        APP_START_FIX if kind == "windows-installer" else "neoaprs service install",
    )


PROXY_FIX = "neoaprs db set web/proxy true"
# what the daemon logs once when it refuses a reverse proxy on its computer (web/access.py)
PROXY_REFUSED = "a page behind a reverse proxy needs " + PROXY_FIX


def check_proxy(data: Path, config: Config | None) -> Finding | None:
    """Warn when the daemon refused a reverse proxy on this computer while web/proxy is off."""
    if config is None or config.web_proxy:
        return None
    try:
        with (data / LOG_NAME).open(encoding="utf-8", errors="replace") as log_file:
            refused = any(PROXY_REFUSED in line for line in log_file)
    except OSError:
        return None
    if not refused:
        return None
    return Finding("warn", "the page refused a reverse proxy on this computer: web/proxy is off", PROXY_FIX)


def check_certificate(data: Path, config: Config | None) -> Finding | None:
    """Warn when the secure connection's authority cannot sign for a name or address the page answers to."""
    ca_file = data / TLS_FOLDER / "ca.crt"
    if config is None or not config.web_https or not is_file(ca_file):
        return None
    try:
        from cryptography import x509

        from neoaprs.web.tls import RENEW_WAY, not_covered, wanted_names

        ca = x509.load_pem_x509_certificate(ca_file.read_bytes())
    except (ImportError, OSError, ValueError):
        return None
    given = os.environ.get(ENV_ALLOWED_HOSTS, "") if installkind.detect_here(data).kind == "container" else ""
    allowed = f"{config.web_allowed_hosts} {given}".replace(",", " ").split()
    left = not_covered(ca, wanted_names(socket.gethostname().lower(), lan_addresses(), map(host_name, allowed)))
    if not left:
        return None
    return Finding(
        "warn",
        f"the certificate of the secure connection leaves out {', '.join(left)}: its authority was made for other names",
        RENEW_WAY,
    )


def check_appimage_window() -> list[Finding]:
    file = servicecmd.appimage_file()
    return check_window("appimage", Path(file).name) if file else []


def diagnose(data: Path, window: bool = True) -> list[Finding]:
    """All the checks; `window=False` leaves out the window's, which load the display's libraries and change the
    process's environment (for a run inside the daemon)."""
    database, config, unread, older = check_database(data)
    findings = [
        check_python(),
        check_data_folder(data),
        database,
        check_call(config),
        *check_radios(config, data / DB_NAME, unread, older),
        *(check_rig_programs(config) if not unread and not older else []),
        *(Finding(*f) for f in (check_keying_ports(config) if not unread and not older else [])),
        check_ports(),
        check_group(),
        *check_grabbers(),
        check_firefox_flatpak(),
        *(check_appimage_window() if window and sys.platform.startswith("linux") else []),
        check_daemon(data),
        check_proxy(data, config),
        check_certificate(data, config),
        check_map(data),
        check_service(data),
    ]
    return [f for f in findings if f is not None]


def format_findings(findings: list[Finding]) -> list[str]:
    """Return the lines to print: one per finding, with the fix under each that is not ok."""
    lines = []
    for f in findings:
        lines.append(f"{f.status.upper() if f.status == 'fail' else f.status:<5} {f.text}")
        if f.fix:
            lines.append(f"      fix: {f.fix}")
    return lines


def show(findings: list[Finding]) -> None:
    for line in format_findings(findings):
        print(line)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="neoaprs doctor", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--data", default=str(default_data_dir()), help="the data folder to look at; default %(default)s"
    )
    args = parser.parse_args(argv)
    print(f"{PROGRAM} {VERSION} on {platform.system()} {platform.release()} ({platform.machine()})")
    findings = diagnose(Path(args.data).expanduser().resolve())
    show(findings)
    failed = sum(f.status == "fail" for f in findings)
    warned = sum(f.status == "warn" for f in findings)
    print(f"{failed} to fix, {warned} to look at" if failed or warned else "all is well")
    return 1 if failed else 0
