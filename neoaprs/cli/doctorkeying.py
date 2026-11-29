"""The doctor's check of a radio keyed by RTS or DTR on a CP2105: the line is on the right one of its two ports.

The CP2105's Enhanced COM Port is the CAT port of Yaesu and other radios, which ignore the line there;
the keying is usually on its Standard COM Port. Linux tells the ports apart by the USB interface,
Windows by the driver's description; macOS is not checked. No port is opened.
"""

import re
import sys
from dataclasses import dataclass

from neoaprs.config import Config
from neoaprs.mercury import PTT_WITH_DEVICE, Keying, keying_of
from neoaprs.radiospec import RadioSpec, log_name
from neoaprs.radiotypes import BY_KEY
from neoaprs.serialprobe import PortInfo, _adapter_of, available_ports
from neoaprs.usbinterface import tty_name, ttys_on, usb_port

CP2105 = (0x10C4, 0xEA70)
ENHANCED, STANDARD = 0, 1
ENHANCED_WORDS, STANDARD_WORDS = "Enhanced COM Port", "Standard COM Port"


@dataclass(frozen=True)
class Enhanced:
    """A keying port found to be a CP2105's Enhanced COM Port, and its Standard COM Port ("" if not found)."""

    standard: str


def _line_keying(spec: RadioSpec) -> Keying | None:
    """Return the radio's keying when it is a serial line, else None; a type that does not key is passed by."""
    rtype = BY_KEY.get(spec.type)
    if rtype is None or not any(f.key == "keying" for f in rtype.fields):
        return None
    try:
        keying = keying_of(str(spec.settings.get("keying", "")))
    except ValueError:
        return None
    return keying if keying.kind in PTT_WITH_DEVICE and keying.device else None


def enhanced_on_linux(device: str) -> Enhanced | None:
    found = usb_port(tty_name(device))
    if found is None or (found.vid, found.pid) != CP2105 or found.interface != ENHANCED:
        return None
    standard = ttys_on(found.device, STANDARD)
    return Enhanced(f"/dev/{standard[0]}" if standard else "")


def _is_cp2105(port: PortInfo, words: str) -> bool:
    return (port.vid, port.pid) == CP2105 and re.search(rf"\b{words}\b", port.description, re.IGNORECASE) is not None


def _com_key(name: str) -> str:
    return name.strip().removeprefix("\\\\.\\").upper()


def enhanced_on_windows(device: str, ports: list[PortInfo]) -> Enhanced | None:
    port = next((p for p in ports if _com_key(p.device) == _com_key(device)), None)
    if port is None or not _is_cp2105(port, ENHANCED_WORDS):
        return None
    adapter = _adapter_of(port)
    standard = [p.device for p in ports if _adapter_of(p) == adapter and _is_cp2105(p, STANDARD_WORDS)]
    return Enhanced(standard[0] if len(standard) == 1 else "")


def check_keying_ports(
    config: Config | None, system: str | None = None, ports: list[PortInfo] | None = None
) -> list[tuple[str, str, str]]:
    """Return a warning (status, text, fix) for each radio on that keys by RTS or DTR on a CP2105's Enhanced COM Port."""
    system = system or sys.platform
    if config is None or not (system.startswith("linux") or system == "win32"):
        return []
    found = []
    for spec in config.enabled_radios:
        if (keying := _line_keying(spec)) is None:
            continue
        if system == "win32":
            ports = available_ports() if ports is None else ports
            enhanced = enhanced_on_windows(keying.device, ports)
        else:
            enhanced = enhanced_on_linux(keying.device)
        if enhanced is None:
            continue
        there = f"its {STANDARD_WORDS}, {enhanced.standard}" if enhanced.standard else f"its {STANDARD_WORDS}"
        found.append(
            (
                "warn",
                f"radio {log_name(spec, config.radios)} keys by {keying.kind.upper()} on {keying.device}, the {ENHANCED_WORDS}"
                f" of a CP2105 (the CAT port of Yaesu and other radios): keying is usually on {there}",
                f"choose {enhanced.standard or f'its {STANDARD_WORDS}'} as the radio's keying port",
            )
        )
    return found
