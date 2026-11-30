"""The doctor's check of a radio keyed by RTS or DTR on a CP2105 (neoaprs/cli/doctorkeying.py and
neoaprs/usbinterface.py): the Enhanced COM Port, the CAT port of a Yaesu, is a warning that names the
Standard COM Port. Linux on a made-up sysfs with a udev link, Windows on the ports a station's doctor
listed; nothing of this computer is read and no port is opened.
"""

import sys
from pathlib import Path

import pytest

from neoaprs.cli import doctor, doctorkeying
from neoaprs.config import DEFAULTS, Config
from neoaprs.radiospec import FM_ID, HF_ID
from neoaprs.serialprobe import PortInfo
from neoaprs.usbinterface import UsbPort, tty_name, ttys_on, usb_port
from tests.support.ptyline import posix_only
from tests.support.radioconfig import with_radio

PCI = "devices/pci0000:00/0000:00:08.1/0000:0b:00.3/usb3"
CP2105 = ("10c4", "ea70")

# The ports a Windows station listed (EA8EE's support file of 28 Nov 2026, the serial numbers made up):
# the radio was keyed by RTS on COM10, the Enhanced COM Port
WINDOWS_PORTS = [
    PortInfo("COM1", "Puerto de comunicaciones (COM1)", "ACPI\\PNP0501\\1", None, None),
    PortInfo("COM3", "USB Serial Port (COM3)", "USB VID:PID=0403:6015 SER=TEST6015", 0x0403, 0x6015),
    PortInfo(
        "COM10",
        "Silicon Labs Dual CP2105 USB to UART Bridge: Enhanced COM Port (COM10)",
        "USB VID:PID=10C4:EA70 SER=TEST2105",
        0x10C4,
        0xEA70,
    ),
    PortInfo(
        "COM11",
        "Silicon Labs Dual CP2105 USB to UART Bridge: Standard COM Port (COM11)",
        "USB VID:PID=10C4:EA70 SER=TEST2105 LOCATION=1-1.6.1:x.1",
        0x10C4,
        0xEA70,
    ),
]


def _usb_device(root: Path, place: str, ids: tuple[str, str]) -> Path:
    device = root / PCI / place
    device.mkdir(parents=True, exist_ok=True)
    (device / "idVendor").write_text(f"{ids[0]}\n", encoding="ascii")
    (device / "idProduct").write_text(f"{ids[1]}\n", encoding="ascii")
    return device


def _tty(root: Path, device: Path, interface: int, name: str, usb_serial: bool = True) -> None:
    # A USB serial chip's port is a folder under its interface; an ACM port is the interface
    folder = device / f"{device.name}:1.{interface}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bInterfaceNumber").write_text(f"{interface:02x}\n", encoding="ascii")
    port = folder / name if usb_serial else folder
    port.mkdir(exist_ok=True)
    tty = root / "class" / "tty" / name
    tty.mkdir(parents=True)
    (tty / "device").symlink_to(port)


@pytest.fixture
def station(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A radio's CP2105 (ttyUSB4 on interface 0, ttyUSB5 on interface 1) behind its hub, a second chip of
    two ports that is no CP2105, an ACM port, a console tty with no USB, and udev links to the CP2105's
    ports in a made-up /dev."""
    root = tmp_path / "sys"
    radio = _usb_device(root, "3-3/3-3.1/3-3.1.3/3-3.1.3.1", CP2105)
    _tty(root, radio, 0, "ttyUSB4")
    _tty(root, radio, 1, "ttyUSB5")
    other = _usb_device(root, "1-2/1-2.1", ("05d1", "2011"))
    _tty(root, other, 0, "ttyUSB0")
    _tty(root, other, 1, "ttyUSB1")
    _tty(root, _usb_device(root, "1-3", ("1209", "7388")), 0, "ttyACM0", usb_serial=False)
    (root / "class" / "tty" / "ttyS0").mkdir()
    dev = tmp_path / "dev"
    links = dev / "serial" / "by-id"
    links.mkdir(parents=True)
    for name in ("ttyUSB0", "ttyUSB1", "ttyUSB4", "ttyUSB5"):
        (dev / name).touch()
    (links / "usb-Silicon_Labs_CP2105_Dual_USB_to_UART_Bridge_Controller_TEST-if00-port0").symlink_to(dev / "ttyUSB4")
    (links / "usb-Silicon_Labs_CP2105_Dual_USB_to_UART_Bridge_Controller_TEST-if01-port0").symlink_to(dev / "ttyUSB5")
    monkeypatch.setenv("NEOAPRS_SYS_ROOT", str(root))
    return dev


def check(config: Config | None, system: str, ports: list[PortInfo] | None = None) -> list[doctor.Finding]:
    return [doctor.Finding(*f) for f in doctorkeying.check_keying_ports(config, system, ports)]


def mercury_keyed(keying: str, enabled: bool = True, type: str = "mercury") -> Config:
    return with_radio(DEFAULTS, HF_ID, type, enabled=enabled, keying=keying)


def sound_card_keyed(keying: str) -> Config:
    return with_radio(DEFAULTS, FM_ID, "direwolf", enabled=True, keying=keying)


@posix_only
def test_the_interface_and_the_ids_are_read_through_the_tty_and_a_udev_link_resolves(station: Path) -> None:
    root = Path(str(station.parent / "sys"))
    four = usb_port("ttyUSB4")
    assert four is not None and (four.vid, four.pid, four.interface) == (0x10C4, 0xEA70, 0)
    assert usb_port("ttyUSB5") == UsbPort(0x10C4, 0xEA70, 1, four.device), "the other port of the same chip"
    acm = usb_port("ttyACM0")
    assert acm is not None and acm.interface == 0 and acm.vid == 0x1209, "an ACM port is the interface itself"
    assert usb_port("ttyS0") is None and usb_port("ttyUSB9") is None, "no USB, or no such tty"
    assert ttys_on(four.device, 1, root) == ["ttyUSB5"] and ttys_on(four.device, 0) == ["ttyUSB4"]
    link = next((station / "serial" / "by-id").glob("*if00*"))
    assert tty_name(str(link)) == "ttyUSB4" and tty_name(str(station / "ttyUSB5")) == "ttyUSB5"


@posix_only
def test_on_linux_rts_on_the_enhanced_port_is_a_warning_that_names_the_standard_port(station: Path) -> None:
    (finding,) = check(mercury_keyed("rts:/dev/ttyUSB4"), "linux")
    assert finding == doctor.Finding(
        "warn",
        "radio Mercury keys by RTS on /dev/ttyUSB4, the Enhanced COM Port of a CP2105 (the CAT port of Yaesu and"
        " other radios): keying is usually on its Standard COM Port, /dev/ttyUSB5",
        "choose /dev/ttyUSB5 as the radio's keying port",
    )
    link = str(next((station / "serial" / "by-id").glob("*if00*")))
    (by_link,) = check(mercury_keyed(f"dtr:{link}"), "linux")
    assert by_link.text.startswith(f"radio Mercury keys by DTR on {link}, the Enhanced COM Port") and (
        by_link.fix == "choose /dev/ttyUSB5 as the radio's keying port"
    ), "a udev link is followed to its tty"
    (sound_card,) = check(sound_card_keyed("rts:/dev/ttyUSB4"), "linux")
    assert sound_card.text.startswith("radio Packet keys by RTS on /dev/ttyUSB4"), "a Sound card radio too"


@posix_only
def test_on_linux_the_standard_port_another_chip_and_other_keyings_are_not_a_finding(station: Path) -> None:
    for keying in ("rts:/dev/ttyUSB5", "rts:/dev/ttyUSB0", "rts:/dev/ttyACM0", "vox", "cm108", "rts:/dev/ttyUSB9"):
        assert check(mercury_keyed(keying), "linux") == [], keying
    assert check(mercury_keyed("rts:/dev/ttyUSB4", enabled=False), "linux") == [], "a radio that is off"
    assert check(mercury_keyed("rts:/dev/ttyUSB4", type="mercury-own"), "linux") == [], (
        "the operator's own Mercury keys by its own settings, not by this one"
    )
    assert check(None, "linux") == []


@posix_only
def test_a_cp2105_whose_standard_port_is_not_listed_is_still_a_warning(station: Path) -> None:
    for name in ("ttyUSB5",):
        (Path(str(station.parent / "sys")) / "class" / "tty" / name / "device").unlink()
    (finding,) = check(mercury_keyed("rts:/dev/ttyUSB4"), "linux")
    assert finding.text.endswith("keying is usually on its Standard COM Port") and (
        finding.fix == "choose its Standard COM Port as the radio's keying port"
    )


def test_on_windows_the_enhanced_port_is_told_by_its_description_and_its_standard_port_by_the_serial_number() -> None:
    (finding,) = check(mercury_keyed("rts:COM10"), "win32", WINDOWS_PORTS)
    assert finding == doctor.Finding(
        "warn",
        "radio Mercury keys by RTS on COM10, the Enhanced COM Port of a CP2105 (the CAT port of Yaesu and other"
        " radios): keying is usually on its Standard COM Port, COM11",
        "choose COM11 as the radio's keying port",
    )
    assert check(mercury_keyed("rts:com10"), "win32", WINDOWS_PORTS) != [], "COM names in any case"
    for keying in ("rts:COM11", "rts:COM3", "dtr:COM1", "rts:COM12"):
        assert check(mercury_keyed(keying), "win32", WINDOWS_PORTS) == [], keying
    second = PortInfo(
        "COM12", WINDOWS_PORTS[3].description.replace("COM11", "COM12"), "USB VID:PID=10C4:EA70 SER=X", 0x10C4, 0xEA70
    )
    (other_chip,) = check(mercury_keyed("rts:COM10"), "win32", [*WINDOWS_PORTS, second])
    assert other_chip.fix == "choose COM11 as the radio's keying port", "the Standard port of the same chip only"


@pytest.mark.skipif(
    sys.platform == "win32", reason="the made-up sysfs has folder names with ':', which Windows refuses"
)
def test_macos_is_not_checked(station: Path) -> None:
    assert check(mercury_keyed("rts:/dev/ttyUSB4"), "darwin") == []


def test_macos_is_not_checked_on_the_ports_a_windows_station_listed() -> None:
    assert check(mercury_keyed("rts:COM10"), "darwin", WINDOWS_PORTS) == []
