"""The USB interface behind a serial port on Linux, read from sysfs: its number and its device's ids.

A chip with two ports, such as the CP2105, has one interface per port, so the number tells them apart.
Nothing is opened; NEOAPRS_SYS_ROOT names another sysfs (CONVENTIONS.md).
"""

import os
from dataclasses import dataclass
from pathlib import Path

SYS = Path("/sys")
# how far above a tty's device its interface may be: a USB serial chip's port is a folder under the
# interface, an ACM port is the interface itself
_UP = 2


@dataclass(frozen=True)
class UsbPort:
    vid: int
    pid: int
    interface: int
    device: Path  # the USB device's folder in sysfs, the same for each port of one chip


def sys_root() -> Path:
    return Path(os.environ.get("NEOAPRS_SYS_ROOT") or SYS)


def tty_name(port: str) -> str:
    """Return the tty a device path names, through any udev link (`/dev/serial/by-id/...` gives `ttyUSB0`)."""
    return Path(os.path.realpath(port)).name


def _hex(path: Path) -> int | None:
    try:
        return int(path.read_text(encoding="ascii", errors="replace").strip(), 16)
    except (OSError, ValueError):
        return None


def usb_port(name: str, root: Path | None = None) -> UsbPort | None:
    """Return the USB interface of the tty `name` (`ttyUSB0`), or None when it is not on the USB."""
    try:
        here = ((root or sys_root()) / "class" / "tty" / name / "device").resolve(strict=True)
    except OSError:
        return None
    for folder in (here, *here.parents[:_UP]):
        number = _hex(folder / "bInterfaceNumber")
        if number is None:
            continue
        vid, pid = _hex(folder.parent / "idVendor"), _hex(folder.parent / "idProduct")
        return None if vid is None or pid is None else UsbPort(vid, pid, number, folder.parent)
    return None


def ttys_on(device: Path, interface: int, root: Path | None = None) -> list[str]:
    """Return the names of the ttys on this interface of this USB device."""
    root = root or sys_root()
    try:
        names = sorted(p.name for p in (root / "class" / "tty").iterdir())
    except OSError:
        return []
    return [
        name
        for name in names
        if (found := usb_port(name, root)) is not None and found.device == device and found.interface == interface
    ]
