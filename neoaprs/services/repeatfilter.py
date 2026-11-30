"""The filters a packet passes before the digipeater repeats it or a gateway passes it: what it is,
and the memory of what each station had sent on, per radio it goes on (in memory only, bounded).

The order and the numbers are in docs/design-notes.md; the radio's own limits are passlimits.py."""

import math
from collections import OrderedDict
from collections.abc import Collection, Hashable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from neoaprs import ax25
from neoaprs.bulletin import board_slot
from neoaprs.geo import distance_km
from neoaprs.message import is_query, is_telemetry_definition
from neoaprs.packet import ItemReport, Message, ObjectReport, Other, Packet, Position, Status, Undecoded
from neoaprs.aprstelemetry import Telemetry
from neoaprs.policy import (
    REPEAT_BUCKET,
    REPEAT_BUCKET_EVERY_SEC,
    REPEAT_FOLLOW_SEC,
    REPEAT_KIND_SEC,
    REPEAT_MESSAGE_BUCKET,
    REPEAT_MESSAGE_BUCKET_EVERY_SEC,
    REPEAT_MOVED_M,
    REPEAT_POSITION_SEC,
    REPEAT_POSITION_SLOW_SEC,
    REPEAT_STILL_SEC,
)
from neoaprs.radiotype import RadioId
from neoaprs.recent import Recent
from neoaprs.route import INTERNET_MARKERS, is_q_construct
from neoaprs.services.passlimits import source_name

# the stations remembered per radio; the one sent on longest ago goes first
STATIONS_KEPT = 500

HeldCode = Literal[
    "internet",
    "duplicate",
    "position_soon",
    "position_still",
    "kind_soon",
    "station_full",
    "unreadable",
    "query",
    "for_us",
    "burst",
    "budget",
    "repeats",
    "share",
    "floor",
    "too_long",
    "busy",
    "displaced",
    "heard_again",
]
What = Literal[
    "position",
    "weather",
    "status",
    "telemetry",
    "object",
    "item",
    "message",
    "ack",
    "reject",
    "bulletin",
    "query",
    "other",
    "unreadable",
]
# never held by the time rules: under the duplicate rule, the bucket and the radio's limits only
EXEMPT: frozenset[What] = frozenset({"message", "ack", "reject", "bulletin", "query"})
MESSAGES: frozenset[What] = frozenset({"message", "ack", "reject", "bulletin"})
TIMED_KINDS: frozenset[What] = frozenset({"weather", "status", "telemetry", "object", "item", "other"})
# the reasons not counted as held: another station's copy did the job, or the station answers itself
UNCOUNTED: frozenset[str] = frozenset({"duplicate", "heard_again", "for_us", "query"})

Param = int | str


@dataclass(frozen=True)
class Held:
    """Why a packet that asked for us is left unsent: a code and the values of its sentence."""

    code: HeldCode
    params: tuple[tuple[str, Param], ...] = ()

    def values(self) -> dict[str, Param]:
        return dict(self.params)


def held(code: HeldCode, **params: Param) -> Held:
    return Held(code, tuple(params.items()))


def what_of(packet: Packet) -> tuple[What, str]:
    """Return what the packet is to the filters, and the name a timed kind is kept by."""
    d = packet.decoded
    if packet.inner_info.startswith(b"?"):
        return "query", ""
    match d:
        case Message():
            return _message_kind(d)
        case Position():
            return ("weather" if d.weather is not None else "position"), ""
        case ObjectReport() | ItemReport():
            return ("object" if isinstance(d, ObjectReport) else "item"), d.name.strip()
        case Status():
            return "status", ""
        case Telemetry():
            return "telemetry", ""
        case Other():
            return _other_kind(d)
        case Undecoded():
            return "unreadable", ""


def _other_kind(d: Other) -> tuple[What, str]:
    """A packet that did not decode fully is under the rule of its kind; the others are kept by the decoder's
    word for them, and one it has no word for under the word ""."""
    if d.weather is not None or d.kind == "weather":
        return "weather", ""
    if d.kind == "telemetry":
        return "telemetry", ""
    return "other", "" if d.kind == "unknown" else d.kind


def _message_kind(m: Message) -> tuple[What, str]:
    if m.ack_id is not None:
        return "ack", ""
    if m.rej_id is not None:
        return "reject", ""
    if board_slot(m.addressee) is not None:
        return "bulletin", ""
    if is_telemetry_definition(m.text):
        return "telemetry", m.text.partition(".")[0]
    return ("query" if is_query(m.text) else "message"), ""


def from_internet(frame: ax25.Frame) -> bool:
    """Return whether the frame's path says it came from the internet (TCPIP, TCPXX, a q-construct)."""
    return any(hop.call in INTERNET_MARKERS or is_q_construct(hop.call) for hop in frame.path)


def ours_already(frame: ax25.Frame, ours: Collection[tuple[str, int]]) -> bool:
    """Return whether the frame is ours or already went through us (one of our calls used)."""
    return (frame.source.call, frame.source.ssid) in ours or any(
        hop.repeated and (hop.call, hop.ssid) in ours for hop in frame.path
    )


def _used(raw: bytes) -> tuple[tuple[str, int], ...] | None:
    try:
        frame = ax25.decode(raw)
    except ax25.Ax25Error:
        return None
    return tuple((hop.call, hop.ssid) for hop in frame.path if hop.repeated)


def repeated_since(held: Packet, copy: Packet) -> bool:
    """Return whether `copy` is another station's repeat of the packet held: the same packet whose
    path shows used hops the held one did not have (the source's own retry shows none)."""
    if copy is held:
        return False
    before, after = _used(held.raw), _used(copy.raw)
    return before is not None and after is not None and len(after) > 0 and after != before


def duplicate[K: Hashable](table: Recent[K], key: K, now: datetime) -> Held | None:
    """Return `duplicate` with the seconds since the same packet was noted in the table, else None."""
    age = table.age(key, now)
    return None if age is None else held("duplicate", sec=int(age))


def _minutes(age_sec: float) -> int:
    return math.floor(age_sec / 60)


@dataclass
class _Bucket:
    tokens: float
    at: datetime | None = None

    def level(self, most: int, every_sec: float, now: datetime) -> float:
        if self.at is None:
            return self.tokens
        if self.at > now:
            return float(most)
        return min(float(most), self.tokens + max(0.0, (now - self.at).total_seconds()) / every_sec)

    def take(self, most: int, every_sec: float, now: datetime) -> None:
        self.tokens, self.at = self.level(most, every_sec, now) - 1, now


@dataclass
class _Station:
    """What one station had sent on one radio: its last position, each timed kind's last time, its
    two buckets, and when a message or a query to it went through (for what follows)."""

    position: tuple[float, float, datetime] | None = None
    kinds: dict[tuple[str, str], datetime] = field(default_factory=dict)
    bucket: _Bucket = field(default_factory=lambda: _Bucket(REPEAT_BUCKET))
    messages: _Bucket = field(default_factory=lambda: _Bucket(REPEAT_MESSAGE_BUCKET))
    messaged_at: datetime | None = None
    asked_at: datetime | None = None
    passed_at: datetime | None = None  # when one of those last let a packet through


def _fresh(at: datetime | None, now: datetime) -> bool:
    return at is not None and 0 <= (now - at).total_seconds() < REPEAT_FOLLOW_SEC


def _age(at: datetime | None, now: datetime) -> float | None:
    """Return the seconds since `at`; None for none, and for a time after now (the clock went back)."""
    if at is None or at > now:
        return None
    return (now - at).total_seconds()


class Filters:
    """The time rules and the buckets (filters 4 to 7), per radio sent on and per source station."""

    def __init__(self, kept: int = STATIONS_KEPT) -> None:
        self._kept = kept
        self._radios: dict[RadioId, OrderedDict[str, _Station]] = {}

    def _station(self, radio: RadioId, call: str) -> _Station:
        stations = self._radios.setdefault(radio, OrderedDict())
        name = source_name(call)
        found = stations.get(name)
        if found is None:
            found = stations[name] = _Station()
            while len(stations) > self._kept:
                stations.popitem(last=False)
        stations.move_to_end(name)
        return found

    def _seen(self, radio: RadioId, call: str) -> _Station:
        """The station as remembered, or a new one that is not kept: a check records nothing."""
        stations = self._radios.get(radio)
        found = None if stations is None else stations.get(source_name(call))
        return _Station() if found is None else found

    def __len__(self) -> int:
        return sum(len(stations) for stations in self._radios.values())

    def check(self, radio: RadioId, slow: bool, packet: Packet, now: datetime) -> Held | None:
        """Return what holds the packet on the radio (`slow`: a slow radio), or None. Records nothing."""
        if not packet.on_air:
            return held("internet")
        what, name = what_of(packet)
        station = self._seen(radio, packet.source)
        found = None if what in EXEMPT else self._timed(station, what, name, packet, slow, now)
        if found is not None:
            return found
        if what in MESSAGES:
            ok = station.messages.level(REPEAT_MESSAGE_BUCKET, REPEAT_MESSAGE_BUCKET_EVERY_SEC, now) >= 1
        else:
            ok = station.bucket.level(REPEAT_BUCKET, REPEAT_BUCKET_EVERY_SEC, now) >= 1
        return None if ok else held("station_full", call=packet.source)

    def _timed(
        self, station: _Station, what: What, name: str, packet: Packet, slow: bool, now: datetime
    ) -> Held | None:
        every = REPEAT_POSITION_SLOW_SEC if slow else REPEAT_POSITION_SEC
        waived = _passes(station, what, now) and ((age := _age(station.passed_at, now)) is None or age >= every)
        if what == "position":
            return _position(station, packet, every, waived, now)
        if what not in TIMED_KINDS or _killed(packet) or waived:
            return None
        age = _age(station.kinds.get((what, name)), now)
        if age is None or age >= REPEAT_KIND_SEC:
            return None
        return held("kind_soon", kind=what, min=_minutes(age), every=REPEAT_KIND_SEC // 60)

    def sent(self, radio: RadioId, packet: Packet, now: datetime) -> None:
        """Record the packet as sent on the radio: its station's last position or kind, its bucket,
        and what a message or a query lets through after it."""
        if not packet.on_air:
            return
        what, name = what_of(packet)
        station = self._station(radio, packet.source)
        if what in MESSAGES:
            station.messages.take(REPEAT_MESSAGE_BUCKET, REPEAT_MESSAGE_BUCKET_EVERY_SEC, now)
        else:
            station.bucket.take(REPEAT_BUCKET, REPEAT_BUCKET_EVERY_SEC, now)
        decoded = packet.decoded
        if what not in EXEMPT:
            if _passes(station, what, now):
                station.passed_at = now
            station.asked_at = None
        if what == "position" and isinstance(decoded, Position):
            station.position = (decoded.lat, decoded.lon, now)
            station.messaged_at = None
        elif what in TIMED_KINDS:
            station.kinds = {
                k: at for k, at in station.kinds.items() if (age := _age(at, now)) is not None and age < REPEAT_KIND_SEC
            }
            station.kinds[(what, name)] = now
        elif what == "message":
            station.messaged_at = now
        elif (
            what == "query"
            and isinstance(decoded, Message)
            and source_name(decoded.addressee) != source_name(packet.source)
        ):
            self._station(radio, decoded.addressee).asked_at = now


def _passes(station: _Station, what: What, now: datetime) -> bool:
    """Whether a message of the station (for its next position) or a query to it (for its next packet) lately
    went through: that packet is not held by the fifteen minutes, once in the time between two positions."""
    return (what == "position" and _fresh(station.messaged_at, now)) or _fresh(station.asked_at, now)


def _killed(packet: Packet) -> bool:
    decoded = packet.decoded
    return isinstance(decoded, (ObjectReport, ItemReport)) and not decoded.alive


def _position(station: _Station, packet: Packet, every: int, waived: bool, now: datetime) -> Held | None:
    decoded = packet.decoded
    if station.position is None or not isinstance(decoded, Position):
        return None
    lat, lon, at = station.position
    if (age := _age(at, now)) is None:
        return None
    if age < every:
        return held("position_soon", min=_minutes(age), every=every // 60)
    if (
        not waived
        and age < REPEAT_STILL_SEC
        and distance_km(lat, lon, decoded.lat, decoded.lon) * 1000 < REPEAT_MOVED_M
    ):
        return held("position_still", min=_minutes(age), every=REPEAT_STILL_SEC // 60, m=REPEAT_MOVED_M)
    return None
