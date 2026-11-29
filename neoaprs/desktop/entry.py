"""The AppImage's menu entry and icon in the user's folders, which also give its window its icon.

A GTK window on Wayland takes its icon from the desktop entry named as the program (`neoaprs`), so the
AppImage writes `neoaprs.desktop` and the icon at each start, pointing at the file that runs now. An
entry of ours whose AppImage is gone is removed at the next start of NeoAPRS in any form; another
program's `neoaprs.desktop` is never touched."""

import logging
import os
import re
import shutil
import threading
from collections.abc import Callable, Mapping
from pathlib import Path

from neoaprs.cli import servicecmd

from .autostart import desktop_exec
from .shell import PROGRAM

log = logging.getLogger("neoaprs.desktop")

OURS = "X-NeoAPRS-AppImage=true"
ICON_SIZE = "256x256"
UNNAMEABLE = re.compile(r"[\x00-\x1f\x7f]")
STRING_ESCAPES = {"s": " ", "n": "\n", "t": "\t", "r": "\r", "\\": "\\"}


def data_home(environ: Mapping[str, str] = os.environ) -> Path:
    given = environ.get("XDG_DATA_HOME", "")
    return Path(given) if given.startswith("/") else Path.home() / ".local" / "share"


def entry_file(base: Path) -> Path:
    return base / "applications" / f"{PROGRAM}.desktop"


def icon_file(base: Path) -> Path:
    return base / "icons" / "hicolor" / ICON_SIZE / "apps" / f"{PROGRAM}.png"


def entry_text(appimage: str) -> str:
    """Return the entry; TryExec hides it in the menu as soon as the file is moved or deleted."""
    return "\n".join(
        (
            "[Desktop Entry]",
            "Type=Application",
            "Name=NeoAPRS",
            "GenericName=APRS client",
            "Comment=APRS client with a map, messages and a tray icon",
            f"TryExec={string_value(appimage)}",
            f"Exec={desktop_exec([appimage])}",
            f"Icon={PROGRAM}",
            f"StartupWMClass={PROGRAM}",
            "Terminal=false",
            "Categories=HamRadio;Network;",
            "Keywords=APRS;ham;radio;packet;",
            OURS,
            "",
        )
    )


def string_value(text: str) -> str:
    """Return `text` escaped as a value of type string (Desktop Entry spec, "Possible value types")."""
    escaped = text.replace("\\", "\\\\")
    # A key file reader drops the spaces at the end of a line.
    return escaped[:-1] + "\\s" if escaped.endswith(" ") else escaped


def read_string(value: str) -> str:
    return re.sub(r"\\(.)", lambda m: STRING_ESCAPES.get(m[1], m[0]), value)


def nameable(appimage: str) -> bool:
    """Whether an entry can name the file: its values are UTF-8 and hold no control character."""
    try:
        appimage.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return UNNAMEABLE.search(appimage) is None


def _ours(path: Path) -> str | None:
    """Return our entry's text, or None if there is none or it is another program's."""
    if path.is_symlink():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return text if OURS in text.splitlines() else None


def _image_of(text: str) -> str:
    value = next((line[len("TryExec=") :] for line in text.splitlines() if line.startswith("TryExec=")), "")
    return read_string(value)


def keep(appimage: str | None, icon: Path | None, base: Path, exists: Callable[[str], bool] = os.path.isfile) -> str:
    """Write the entry and icon for `appimage`, or remove a stale entry of ours; return what was done."""
    entry = entry_file(base)
    current = _ours(entry)
    if appimage is None:
        if current is None or exists(_image_of(current)):
            return ""
        entry.unlink(missing_ok=True)
        icon_file(base).unlink(missing_ok=True)
        return f"the menu entry of an AppImage that is gone ({_image_of(current)}) was removed"
    if (entry.exists() or entry.is_symlink()) and current is None:
        return f"{entry} is another program's: left as it is"
    if not nameable(appimage):
        return f"a menu entry cannot name the file {appimage!r}: none was written"
    wanted = entry_text(appimage)
    done = ""
    if current != wanted:
        entry.parent.mkdir(parents=True, exist_ok=True)
        part = entry.with_name(entry.name + ".part")
        part.write_text(wanted, encoding="utf-8")
        part.replace(entry)
        done = f"the menu entry {entry} points at {appimage}"
    target = icon_file(base)
    if icon is not None and icon.is_file() and (not target.is_file() or target.read_bytes() != icon.read_bytes()):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(icon, target)
        done = done or f"the icon {target} was written"
    return done


def keep_here(environ: Mapping[str, str] = os.environ) -> None:
    """At the app's start on Linux: the entry of the AppImage that runs, never an error for the operator."""
    try:
        appimage = servicecmd.appimage_file()
        appdir = environ.get("APPDIR")
        icon = Path(appdir) / f"{PROGRAM}.png" if appimage and appdir else None
        said = keep(appimage, icon, data_home(environ))
    except Exception as e:  # the app starts whatever goes wrong here
        log.warning("the menu entry could not be written: %s", e)
        return
    if said:
        log.info("%s", said)


def keep_beside(environ: Mapping[str, str] = os.environ) -> threading.Thread:
    """Keep the entry in a thread of its own, so that a slow home folder does not hold up the start."""
    thread = threading.Thread(target=keep_here, args=(environ,), name="menu-entry", daemon=True)
    thread.start()
    return thread
