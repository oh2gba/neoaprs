"""The keying port parked at speed 0 before a modem start (neoaprs/keyingport.py), on pseudo-terminals:
speed 0 opens a tty with RTS and DTR low on Linux, and a modem that sets no speed keeps it.
"""

import ctypes
import importlib
import ctypes.util
import logging
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from neoaprs import keyingport
from neoaprs.keyingport import park
from neoaprs.mercury import Keying
from tests.support.ptyline import posix_only

linux_only = pytest.mark.skipif(sys.platform != "linux", reason="the park runs on Linux only")
pytestmark = posix_only

termios: Any = importlib.import_module("termios") if sys.platform != "win32" else None


@pytest.fixture(autouse=True)
def _nothing_told(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(keyingport, "_told", set())


FLAGS = os.O_RDWR | getattr(os, "O_NOCTTY", 0) | getattr(os, "O_NONBLOCK", 0)


def at_9600(path: str) -> list[Any]:
    """Give the port 9600 baud, as the kernel's default or another program leaves it."""
    fd = os.open(path, FLAGS)
    try:
        attributes = termios.tcgetattr(fd)
        attributes[4] = attributes[5] = termios.B9600
        termios.tcsetattr(fd, termios.TCSANOW, attributes)
        return termios.tcgetattr(fd)
    finally:
        os.close(fd)


def attributes_of(path: str) -> list[Any]:
    fd = os.open(path, FLAGS)
    try:
        return termios.tcgetattr(fd)
    finally:
        os.close(fd)


@linux_only
def test_the_park_leaves_the_output_speed_at_0_and_every_other_bit_as_it_was_and_a_second_park_sets_nothing(
    ptys: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _, path = ptys()
    before = at_9600(path)
    sets: list[list[Any]] = []
    real = termios.tcsetattr
    monkeypatch.setattr(termios, "tcsetattr", lambda fd, when, attrs: sets.append(attrs) or real(fd, when, attrs))
    caplog.set_level(logging.INFO, "neoaprs.keyingport")
    assert park(path)
    after = attributes_of(path)
    assert after[5] == termios.B0, "the output speed is 0"
    cbaud = termios.CBAUD | getattr(termios, "CIBAUD", 0)
    assert after[0:2] == before[0:2] and after[3] == before[3] and after[6] == before[6], "no flag is changed"
    assert after[2] & ~cbaud == before[2] & ~cbaud, "no control bit but the speed is changed"
    assert len(sets) == 1
    assert park(path) and len(sets) == 1, "a port already at speed 0 is only opened"
    said = [r.getMessage() for r in caplog.records if r.name == "neoaprs.keyingport"]
    assert len(said) == 1 and f"the keying port {path}" in said[0] and "parked at speed 0" in said[0], said


@linux_only
def test_a_keying_port_that_is_not_there_is_logged_once_and_the_start_goes_on(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.keyingport")
    gone = str(tmp_path / "ftdx101-data")
    assert not park(gone) and not park(gone)
    said = [r.getMessage() for r in caplog.records if r.name == "neoaprs.keyingport"]
    assert said == [f"the keying port {gone} could not be opened to park it: No such file or directory"]


def test_only_rts_and_dtr_keying_parks_a_port_and_only_on_linux(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    assert keyingport.wanted(Keying("rts", "/dev/ttyUSB1")) and keyingport.wanted(Keying("dtr", "/dev/ttyUSB1"))
    assert not any(keyingport.wanted(k) for k in (Keying("vox"), Keying("cm108"), Keying("rts", "")))
    for system in ("win32", "darwin"):
        monkeypatch.setattr(sys, "platform", system)
        assert not keyingport.wanted(Keying("rts", "/dev/ttyUSB1")) and not park("/dev/ttyUSB1")


def test_the_driver_of_a_port_is_read_from_sysfs_through_its_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    device = tmp_path / "sys" / "class" / "tty" / "ttyUSB3" / "device"
    device.mkdir(parents=True)
    (device / "driver").symlink_to(tmp_path / "sys" / "bus" / "usb-serial" / "drivers" / "cp210x")
    monkeypatch.setenv("NEOAPRS_SYS_ROOT", str(tmp_path / "sys"))
    assert keyingport.driver_of("/dev/ttyUSB3") == "cp210x"
    assert keyingport.driver_of("/dev/ttyUSB4") == ""


def _cfmakeraw() -> Any:
    libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
    return libc.cfmakeraw


class Termios(ctypes.Structure):
    # glibc's struct termios on Linux: four tcflag_t, c_line, NCCS (32) cc_t, two speed_t
    _fields_ = [
        ("c_iflag", ctypes.c_uint),
        ("c_oflag", ctypes.c_uint),
        ("c_cflag", ctypes.c_uint),
        ("c_lflag", ctypes.c_uint),
        ("c_line", ctypes.c_ubyte),
        ("c_cc", ctypes.c_ubyte * 32),
        ("c_ispeed", ctypes.c_uint),
        ("c_ospeed", ctypes.c_uint),
    ]


@linux_only
@pytest.mark.parametrize("speed", ["B0", "B9600"])
def test_cfmakeraw_as_mercury_calls_it_before_its_tcsetattr_keeps_the_speed_bits(speed: str) -> None:
    """So Mercury's own tcsetattr on a parked port is speed 0 to speed 0, and raises no line."""
    mode = Termios()
    mode.c_cflag = getattr(termios, speed) | termios.CS7 | termios.PARENB | termios.HUPCL | termios.CLOCAL
    mode.c_iflag = termios.ICRNL | termios.IXON
    _cfmakeraw()(ctypes.byref(mode))
    assert mode.c_cflag & termios.CBAUD == getattr(termios, speed)
    assert mode.c_cflag & termios.CSIZE == termios.CS8 and not mode.c_cflag & termios.PARENB
    assert mode.c_cflag & (termios.HUPCL | termios.CLOCAL) == termios.HUPCL | termios.CLOCAL


@linux_only
def test_a_parked_port_keeps_speed_0_through_a_round_trip_as_mercury_makes_it(ptys: Any) -> None:
    """tcgetattr, cfmakeraw, CRTSCTS off, tcsetattr: serial_ptt_open of the pinned Mercury."""
    _, path = ptys()
    at_9600(path)
    assert park(path)
    libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
    fd = os.open(path, FLAGS)
    try:
        mode = Termios()
        assert libc.tcgetattr(fd, ctypes.byref(mode)) == 0
        libc.cfmakeraw(ctypes.byref(mode))
        mode.c_cflag &= ~termios.CRTSCTS
        assert libc.tcsetattr(fd, termios.TCSANOW, ctypes.byref(mode)) == 0
    finally:
        os.close(fd)
    assert attributes_of(path)[5] == termios.B0


@linux_only
@pytest.mark.parametrize("ours", [False, True])
def test_a_port_another_program_holds_is_not_parked_and_the_log_names_it_once(
    ptys: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, ours: bool
) -> None:
    """A CAT program on the keying port would lose its link at every modem start; a modem we started does not count."""
    from neoaprs import cardbusy, serialholders

    _, path = ptys()
    at_9600(path)
    monkeypatch.setattr(serialholders, "holders", lambda device: [4242] if device == path else [])
    monkeypatch.setattr(serialholders, "_process_name", lambda pid: "rigctld")
    monkeypatch.setattr(cardbusy, "ours", lambda pid: ours)
    caplog.set_level(logging.INFO, "neoaprs.keyingport")
    assert park(path) is ours and park(path) is ours
    assert (attributes_of(path)[5] == termios.B0) is ours
    said = [r.getMessage() for r in caplog.records if r.name == "neoaprs.keyingport"]
    if not ours:
        assert said == [f"the keying port {path} is not parked: held by rigctld (pid 4242)"]
