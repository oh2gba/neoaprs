"""The keying port parked at speed 0 before a modem or rigctld opens it, on Linux (docs/mercury.md).

Linux raises DTR and RTS when a tty opens at a speed other than B0 and keeps a port's termios
between opens, so a port left at B0 opens with both lines low and the radio is not keyed.
"""

import logging
import os
import sys
from pathlib import Path

from . import cardbusy, nodevices, serialholders
from .mercury import Keying
from .source import os_error_text

log = logging.getLogger("neoaprs.keyingport")

LINE_KINDS = ("rts", "dtr")
_told: set[str] = set()  # the ports whose park the log has said, once each


def wanted(keying: Keying) -> bool:
    """Return whether the keying's port is parked before a start: RTS or DTR keying, on Linux."""
    return sys.platform == "linux" and keying.kind in LINE_KINDS and bool(keying.device)


def driver_of(device: str) -> str:
    """Return the kernel driver of a tty (cp210x, ftdi_sio, cdc_acm), "" when sysfs does not say."""
    sys_root = Path(os.environ.get("NEOAPRS_SYS_ROOT") or "/sys")
    link = sys_root / "class" / "tty" / Path(os.path.realpath(device)).name / "device" / "driver"
    try:
        return Path(os.readlink(link)).name
    except OSError:
        return ""


def park(device: str) -> bool:
    """Leave the port at output speed B0, every other bit as it was; return whether it is at B0. Blocks.

    A port another program holds (a CAT program on the same port) is left as it is."""
    if not _on_linux() or nodevices.refused("the keying port is not parked"):
        return False
    if held := serialholders.named([pid for pid in serialholders.holders(device) if not cardbusy.ours(pid)]):
        _say(f"{device} held", logging.INFO, "the keying port %s is not parked: %s", device, held)
        return False
    return _park(device)


def _on_linux() -> bool:
    return sys.platform == "linux"


if sys.platform == "linux":
    import termios

    def _park(device: str) -> bool:
        try:
            fd = os.open(device, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        except OSError as e:
            _say(
                device, logging.INFO, "the keying port %s could not be opened to park it: %s", device, os_error_text(e)
            )
            return False
        try:
            attributes = termios.tcgetattr(fd)
            speed = attributes[5]
            if speed != termios.B0:
                # glibc reads an input speed of B0 as "the same as the output": the input speed is kept
                attributes[5] = termios.B0
                termios.tcsetattr(fd, termios.TCSANOW, attributes)
            parked = termios.tcgetattr(fd)[5] == termios.B0
        except termios.error as e:
            _say(device, logging.INFO, "the keying port %s could not be parked: %s", device, e)
            return False
        finally:
            os.close(fd)
        if not parked:
            _say(device, logging.INFO, "the keying port %s keeps its speed: its driver takes no speed 0", device)
            return False
        _say(
            device,
            logging.INFO,
            "the keying port %s (driver %s) is parked at speed 0 before each start%s: it opens with RTS and DTR low",
            device,
            driver_of(device) or "not known",
            "" if speed == termios.B0 else f" (it was at speed code {speed})",
        )
        return True

else:

    def _park(device: str) -> bool:
        return False


def _say(key: str, level: int, text: str, *args: object) -> None:
    if key not in _told:
        _told.add(key)
        log.log(level, text, *args)
