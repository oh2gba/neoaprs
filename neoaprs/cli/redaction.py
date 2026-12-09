"""What the log and the support bundle show of a setting's value, and of a network address.

A secret is shown only as `(set, N characters)`. So are the free-text settings that may hold one
(configtypes.FREE_TEXT_SECRETS), unless they have their default, and the installation id, with which a Neo chat could
be claimed. The bundle names no address: each is a tag of its own within the bundle (`device 1`), this computer's
`this computer`."""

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
