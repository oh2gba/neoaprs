"""What the log and the support bundle show of a setting's value, and of a network address.

A secret is shown only as `(set, N characters)`. So are the free-text settings that may hold one
(configtypes.FREE_TEXT_SECRETS), unless they have their default, and the installation id, with which a Neo chat could
be claimed. The bundle names no address: each is a tag of its own within the bundle (`device 1`), this computer's
`this computer`; nor the serial number of a USB adapter or the address of a Bluetooth device (`<serial 1>`, `<mac 1>`).
"""

import ipaddress
import re

from neoaprs.config import DEFAULTS, INSTALL_ID
from neoaprs.configtypes import FREE_TEXT_SECRETS as FREE_TEXT_SECRETS, is_secret, redacted


def hides(key: str, value: str) -> bool:
    """Return whether the log and the bundle must not show the value."""
    return is_secret(key) or key == INSTALL_ID or (key in FREE_TEXT_SECRETS and value != DEFAULTS.to_data()[key])


def shown_value(key: str, value: str) -> str:
    """Return the value as it may be shown: unchanged, or `(set, 14 characters)` / `(empty)`."""
    if is_secret(key) or not hides(key, value):
        return redacted(key, value)
    return f"(set, {len(value)} characters)" if value else "(empty)"


_OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
_IPV4 = re.compile(rf"(?<![\w.]){_OCTET}(?:\.{_OCTET}){{3}}(?![\w]|\.\d)")
# two colons at least; what is not an address (a time of day, a MAC) fails ipaddress and stays;
# after `-` or `*`, or followed by a letter, it is a packet's `::` before a message's addressee
# (`WIDE2-2::OH2GAX-2`, `F1AB::OH2GAX-2`)
_IPV6 = re.compile(r"(?<![\w:.%*-])(?=[0-9A-Fa-f.]*:[0-9A-Fa-f.]*:)[0-9A-Fa-f:.]+(?:%[\w-]+)?(?![\w:])")
THIS_COMPUTER = "this computer"


class AddressTags:
    """Replaces every IPv4 and IPv6 address in texts by a tag that stays the same for one address
    across all the texts given to one instance."""

    def __init__(self) -> None:
        self._tags: dict[str, str] = {}

    def tag(self, address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> str | None:
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
            address = address.ipv4_mapped
        if address.is_unspecified:
            return None
        if address.is_loopback:
            return THIS_COMPUTER
        return self._tags.setdefault(str(address), f"device {len(self._tags) + 1}")

    def _v4(self, match: re.Match[str]) -> str:
        return self.tag(ipaddress.IPv4Address(match.group())) or match.group()

    def _v6(self, match: re.Match[str]) -> str:
        text = match.group()
        core = text.rstrip(".")
        rest = text[len(core) :]
        try:
            address = ipaddress.IPv6Address(core.split("%", 1)[0])
        except ValueError:
            return text
        tagged = self.tag(address)
        return text if tagged is None else tagged + rest

    def sub(self, text: str) -> str:
        return _IPV4.sub(self._v4, _IPV6.sub(self._v6, text))


_HEX2 = "[0-9A-Fa-f]{2}"
_SLASHES = r"\\{1,2}"  # one backslash, or two in JSON
_ID = "[0-9A-Za-z]{1,64}"
# each pattern's group 2 is the number of one device, group 1 what stays before it
_SERIALS = (
    re.compile(rf"(\bSER=)({_ID})(?![\w])"),  # pyserial's hwid
    re.compile(rf"(\bID_(?:USB_)?SERIAL_SHORT=|\bSerialNumber: )({_ID})(?![\w])"),  # udev, the kernel
    re.compile(
        rf"(\b(?:USB|FTDIBUS){_SLASHES}VID_[0-9A-Fa-f]{{4}}[&+]PID_[0-9A-Fa-f]{{4}}(?:{_SLASHES}|\+))({_ID})(?![\w&])"
    ),
    re.compile(rf"(\b(?:cu|tty)\.usbserial-)({_ID})(?![\w])"),  # macOS
)
_MACS = (
    re.compile(rf"()(?<![0-9A-Za-z:.-])({_HEX2}([:-]){_HEX2}(?:\3{_HEX2}){{4}})(?![0-9A-Za-z:-])"),
    re.compile(rf"(\bdev_)({_HEX2}(?:_{_HEX2}){{5}})(?![0-9A-Za-z])"),  # BlueZ
    # a Windows Bluetooth COM port: `BTHENUM\{...}_VID&..._PID&...\7&1A2B3C4D&0&AABBCCDDEEFF_C00000000`
    re.compile(
        rf"(\bBTHENUM{_SLASHES}[^\\\s\"]{{1,120}}{_SLASHES}[0-9A-Fa-f]{{1,8}}&[0-9A-Fa-f]{{1,8}}&[0-9A-Fa-f]{{1,8}}&)([0-9A-Fa-f]{{12}})(?=_)"
    ),
)
# /dev/serial/by-id/usb-Vendor_Model_SERIAL-if00-port0: the last word is the serial number when it has a digit
_BY_ID = re.compile(rf"(_)({_ID})(?=-if\d\d)")
NO_DEVICE = "000000000000"


class HardwareTags:
    """Replaces the serial number of a USB adapter and the address of a Bluetooth or network device by a tag
    (`<serial 1>`, `<mac 1>`) that stays the same for one number across all the texts given to one instance;
    the maker's and the model's ids stay."""

    def __init__(self) -> None:
        self._serials: dict[str, str] = {}
        self._macs: dict[str, str] = {}

    def _serial(self, match: re.Match[str]) -> str:
        number = match.group(2)
        return match.group(1) + self._serials.setdefault(number.upper(), f"<serial {len(self._serials) + 1}>")

    def _by_id(self, match: re.Match[str]) -> str:
        return self._serial(match) if any(c.isdigit() for c in match.group(2)) else match.group()

    def _mac(self, match: re.Match[str]) -> str:
        address = "".join(c for c in match.group(2) if c not in ":-_").upper()
        if address == NO_DEVICE:
            return match.group()
        return match.group(1) + self._macs.setdefault(address, f"<mac {len(self._macs) + 1}>")

    def sub(self, text: str) -> str:
        for mac in _MACS:
            text = mac.sub(self._mac, text)
        for serial in _SERIALS:
            text = serial.sub(self._serial, text)
        return _BY_ID.sub(self._by_id, text)
