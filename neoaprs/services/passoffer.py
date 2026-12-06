"""A frame the gateway or a slow radio's digipeater would send, and the rows of the gateway in force."""

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from neoaprs import ax25
from neoaprs.callsign import format_call, parse_call
from neoaprs.config import Config
from neoaprs.packet import DuplicateKey, Packet, duplicate_key
from neoaprs.pairsetting import gateway, may_pair
from neoaprs.radiospec import RadioError
from neoaprs.radiotype import RadioId
from neoaprs.radiotypes.common import DIGIPEAT_OFF, WIDE, digipeat_in_force
from neoaprs.services.radioset import AirRadio


@dataclass(frozen=True)
class PairRow:
    """One direction of a pair: a packet heard on `heard` naming `call` goes out on `sent`."""

    heard: RadioId
    sent: RadioId
    call: tuple[str, int]


@dataclass(frozen=True)
class Offer:
    """A frame a row would send, with its source packet, duplicate key, original path, the used hops
    it came by, and whether it goes by the way back (None: there was none to choose). A repeat's row
    is its radio to itself; it was offered `at` and waits until `due`."""

    row: PairRow
    frame: ax25.Frame
    raw: bytes
    packet: Packet
    key: DuplicateKey
    was: str
    came: tuple[str, ...] = ()
    retraced: bool | None = None
    # again: the ack of a message given again; retry: the gateway's own retry of a message it passed
    kind: Literal["repeat", "pass", "again", "retry"] = "pass"
    at: datetime | None = None
    due: datetime | None = None
    answered_by: str = WIDE  # a repeat's: the choice that answers its hop at the least
    trapped: int | None = None
    answers: str | None = None  # an ack's or rej's: the text of the passed message it answers

    @property
    def gateway(self) -> str:
        """The gateway's call for a pass, empty for a repeat."""
        return "" if self.kind == "repeat" else format_call(*self.row.call)


def digipeat_mode(radio: AirRadio) -> str:
    """Return what the radio's digipeater repeats (`off`, `fillin`, `wide`); `off` for a type that may not,
    `fillin` for a Wide stored on a radio that offers on and off only."""
    if not radio.allowed.digipeat:
        return DIGIPEAT_OFF
    try:
        mode = radio.choice("digipeat")
    except RadioError:
        return DIGIPEAT_OFF
    return digipeat_in_force(radio.allowed, mode if isinstance(mode, str) else DIGIPEAT_OFF)


def repeats(radio: AirRadio) -> bool:
    """Whether the radio's type may digipeat and its `digipeat` setting is not Disabled."""
    return digipeat_mode(radio) != DIGIPEAT_OFF


def rows_in_force(config: Config, senders: Sequence[AirRadio]) -> tuple[PairRow, ...]:
    """Return both directions of the gateway while both its radios send, else ()."""
    call, pair = own_call(config.station_call), gateway(config.pairs)
    if call is None or pair is None or not {pair.low, pair.high} <= {radio.id for radio in senders}:
        return ()
    low, high = config.radio(pair.low), config.radio(pair.high)
    if low is None or high is None or not may_pair(low, high):
        return ()
    return PairRow(pair.low, pair.high, call), PairRow(pair.high, pair.low, call)


def offer_key(packet: Packet) -> DuplicateKey:
    return duplicate_key(packet.source, packet.destination, packet.info)


def own_call(call: str) -> tuple[str, int] | None:
    """Return the call as (call, SSID), or None if it does not parse."""
    try:
        return parse_call(call)
    except ValueError:
        return None


def calls_of(calls: Collection[str]) -> set[tuple[str, int]]:
    """Return the calls as (call, SSID), skipping those that do not parse."""
    return {parsed for call in calls if (parsed := own_call(call)) is not None}
