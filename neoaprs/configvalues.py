"""Parsers of the settings that are more than a number, word or text.

Each maps the text of a value to the value, raising CodedError. The table of settings is in
config.py."""

import ipaddress
import re
from urllib.parse import urlsplit

from .coded import CodedError
from .configstatus import hostport
from .configtypes import text_of
from .mercury import keying_of
from .message import path_choice
from .route import DIRECT_ONLY
from .tncprofile import hf_profile_of, profile_of

MAX_SERIAL_PATTERN = 500
DIAL_MIN_MHZ = 0.1  # the lowest dial the page offers to type
MAX_MAP_SOURCE = 500
MAX_PASSCODE = 32767  # an APRS-IS passcode has 15 bits
SYMBOL_TABLES = "/\\" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
PORT_SCHEMES = ("socket", "tcp", "bt", "ble")
# In the order of the spec's directivity digit: 0 omni, 1 NE ... 7 NW, 8 N.
ANTENNA_DIRECTIONS = ("omni", "NE", "E", "SE", "S", "SW", "W", "NW", "N")


def device_globs(text: str) -> str:
    """Return absolute device globs separated by single spaces."""
    parts = text.split()
    if not parts or any(not part.startswith("/") for part in parts):
        raise CodedError(
            f"{text!r} is not one or more device patterns separated by spaces; each starts with / and may end in * to match any ending",
            "setting.not_globs",
            value=text,
        )
    return text_of(MAX_SERIAL_PATTERN)(" ".join(parts))


def port_scheme(address: str) -> str:
    """Return the address if it is a device path or a socket, tcp, bt or ble URL, else raise.

    Other pyserial schemes (`spy://` writes a file) must never be reached."""
    scheme, found, _ = address.lower().partition("://")
    if found and scheme not in PORT_SCHEMES:
        raise CodedError(f"{address!r} is not an address or a name", "setting.not_host", value=address)
    return address


def port_address(text: str) -> str:
    return port_scheme(text_of(255)(text))


def digipeater_path(text: str) -> str:
    """Return comma-separated digipeater calls; empty is the Default path, DIRECT none."""
    calls = path_choice(text)
    return "" if calls is None else DIRECT_ONLY if not calls else ",".join(calls)


def antenna_direction(text: str) -> str:
    """Return "omni" or a compass point (N NE E SE S SW W NW) as kept."""
    word = text.strip()
    if word.lower() == "omni":
        return "omni"
    if word.upper() in ANTENNA_DIRECTIONS:
        return word.upper()
    raise CodedError(f"{text!r} is not omni or one of N NE E SE S SW W NW", "setting.not_direction", value=text)


def symbol_table(text: str) -> str:
    if len(text) != 1 or text not in SYMBOL_TABLES:
        raise CodedError(
            f"{text!r} is not / or \\ or an overlay character A-Z, 0-9", "setting.not_symbol_table", value=text
        )
    return text


def symbol_code(text: str) -> str:
    if len(text) != 1 or not "!" <= text <= "~":
        raise CodedError(f"{text!r} is not one printable ASCII character", "setting.not_symbol_code", value=text)
    return text


def host_name(text: str) -> str:
    value = text.strip()
    if not value or any(c.isspace() for c in value) or not value.isprintable():
        raise CodedError(f"{text!r} is not an address or a name", "setting.not_host", value=text)
    return value


# Underscores allowed: local names have them.
DNS_LABEL = re.compile(r"[A-Za-z0-9_](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?")
MAX_DNS_NAME = 253
MAX_HOSTS = 500


def is_host(text: str) -> bool:
    name = text[1:-1] if text.startswith("[") and text.endswith("]") else text
    try:
        ipaddress.ip_address(name)
        return "%" not in name
    except ValueError:
        pass
    return len(text) <= MAX_DNS_NAME and all(DNS_LABEL.fullmatch(label) for label in text.split("."))


def host_list(text: str) -> str:
    value = text.strip()
    if len(value) > MAX_HOSTS:
        raise CodedError(f"{text!r} is not a list of addresses or names", "setting.not_host", value=text)
    names = [name.strip() for name in value.split(",")] if value else []
    for name in names:
        if not is_host(name):
            raise CodedError(f"{name!r} is not an address or a name", "setting.not_host", value=text)
    return value


def map_source(text: str) -> str:
    """Return map/source: empty, an http(s) address or a PMTiles file path."""
    value = text.strip()
    if len(value) > MAX_MAP_SOURCE or not value.isprintable() or value.startswith("-"):
        raise CodedError(
            f"{text!r} is not a web address or the path of a PMTiles file", "setting.not_map_source", value=text
        )
    if "://" in value and (_scheme(value) not in ("http", "https") or " " in value):
        raise CodedError(f"{text!r} is not an http or https address", "setting.not_web_address", value=text)
    return value


def _scheme(address: str) -> str:
    try:
        return urlsplit(address).scheme
    except ValueError:  # an IPv6 address without its closing ]
        return ""  # pragma: no mutate


def tnc_profile(text: str) -> str:
    return profile_of(text).key


def hf_profile(text: str) -> str:
    return hf_profile_of(text).key


def mercury_keying(text: str) -> str:
    """Return how the radio is keyed (`vox`, `cm108`, `rts:PORT`, `dtr:PORT`, or by its control: `rig`, `rig:rts`,
    `rig:dtr`); empty: the daemon's own choice."""
    if not text.strip():
        return ""
    keying = keying_of(text)
    if keying.rig:
        raise CodedError(
            f"{text!r} is not a way of keying the radio: vox, cm108, rts:PORT, dtr:PORT, rig, rig:rts or rig:dtr",
            "setting.not_keying",
            value=text,
        )
    return keying.text


def aprsis_server(text: str) -> str:
    try:
        return hostport(text)
    except CodedError:
        raise CodedError(
            f"{text!r} is not host:port",
            "setting.not_server",
            value=text,
        ) from None


FILTER_MAX = 500


def aprsis_filter(text: str) -> str:
    """Return the APRS-IS filter as one line of printable ASCII, at most FILTER_MAX long.

    What the filter language does not hold is the page's to warn about; here only what the login line cannot
    carry is taken out: line breaks become spaces, other characters outside printable ASCII are dropped.
    """
    plain = "".join(c if c.isascii() and c.isprintable() else " " if c in "\r\n\t" else "" for c in text)
    return " ".join(plain.split())[:FILTER_MAX]


def passcode(text: str) -> str:
    """Return the APRS-IS passcode as digits, or "" for none; refuse -1 (read-only login)."""
    value = text.strip()
    if value == "-1":
        raise CodedError(
            "-1 is the passcode for reading only; an iGate needs the passcode of its call",
            "setting.passcode_read_only",
            value=text,
        )
    if value and not (value.isascii() and value.isdigit() and int(value) <= MAX_PASSCODE):
        raise CodedError(
            f"the passcode of your call is a number from 0 to {MAX_PASSCODE}", "setting.not_passcode", max=MAX_PASSCODE
        )
    return str(int(value)) if value else ""
