"""Digipeating between the two radios of a pair, and the repeats of a slow radio.

A packet heard on one radio of a pair goes out once on the other when its path names the pair's
call. The target radio's limits apply and the ack of a passed message goes back once. A slow
radio's own repeats share its budget and its one waiting place with the pairs."""

import logging
from collections import Counter
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Literal

from neoaprs import ax25
from neoaprs.callsign import parse_call
from neoaprs.clock import Clock, utcnow
from neoaprs.config import Config
from neoaprs.crossrule import (
    back_path,
    came_by,
    cross,
    first_unused,
    message_id,
    not_to_pass,
    retraced,
    slow_channel,
    spliced,
)
from neoaprs.digilog import DigiLog
from neoaprs.interlock import Interlock
from neoaprs.packet import DuplicateKey, Message, Packet, duplicate_key
from neoaprs.pairsetting import PairSpec, may_pair, own_calls
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiospec import RadioError
from neoaprs.radiotype import RadioId
from neoaprs.recent import Recent
from neoaprs.route import INTERNET_MARKERS
from neoaprs.services.common import ConfigSource
from neoaprs.services.passback import Passed, PassedMessages, Turns, Ways, turn_of
from neoaprs.services.passlimits import SLOW_HANDOVER_SEC, Burst, SlowBudget, pass_kind
from neoaprs.station import BandSince
from neoaprs.services.radioset import AirRadio, RadioPick
from neoaprs.signal import Signal
from neoaprs.tnc2line import text_of
from neoaprs.tncwatchdog import PassCount

log = logging.getLogger("neoaprs.digipeater")

# Reasons a slow radio takes no frame that a waiting frame sits out.
WAITS_FOR = frozenset({"radio.transmitting", "radio.channel_busy"})
HELD_WORDS = {
    "budget": "the radio sent again the most frames it sends again in 5 minutes",
    "repeats": "the radio repeated the most frames it repeats in 5 minutes",
    "share": "the station's share of messages or acks in 5 minutes went out",
    "floor": "a packet of the station that is no message went out within the radio's floor",
    "burst": "the most frames the radio sends again in a burst went out",
    "busy": "the radio was keyed or busy for too long, or another frame waits for it",
    "displaced": "a pair's frame took its place",
}

Ready = Literal["now", "wait", "no"]


@dataclass(frozen=True)
class PairRow:
    """One direction of a pair: a packet heard on `heard` naming `call` goes out on `sent`."""

    heard: RadioId
    sent: RadioId
    call: tuple[str, int]


@dataclass(frozen=True)
class _Offer:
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
    kind: Literal["repeat", "pass"] = "pass"
    at: datetime | None = None
    due: datetime | None = None


def repeats(radio: AirRadio) -> bool:
    """Whether the radio's type may digipeat and its `digipeat` setting is on."""
    if not radio.allowed.digipeat:
        return False
    try:
        return bool(radio.choice("digipeat"))
    except RadioError:
        return False


def _passes(pair: PairSpec, config: Config, on: Collection[RadioId], own_ssid: int, ssids: Counter[int | None]) -> bool:
    """Return whether the enabled pair passes now: it has a distinct SSID and both radios are on."""
    low, high = config.radio(pair.low), config.radio(pair.high)
    if pair.ssid in (None, own_ssid) or ssids[pair.ssid] > 1 or pair.low not in on or pair.high not in on:
        return False
    return low is not None and high is not None and may_pair(low, high)


def rows_in_force(config: Config, senders: Sequence[AirRadio]) -> tuple[PairRow, ...]:
    """Return both directions of each passing pair (contract 1.1), ordered by (low, high)."""
    try:
        base, own_ssid = parse_call(config.station_call)
    except ValueError:
        return ()
    on = {radio.id for radio in senders}
    enabled = sorted((pair for pair in config.pairs if pair.enabled), key=lambda pair: (pair.low, pair.high))
    ssids = Counter(pair.ssid for pair in enabled)
    rows: list[PairRow] = []
    for pair in enabled:
        if pair.ssid is not None and _passes(pair, config, on, own_ssid, ssids):
            rows += [PairRow(pair.low, pair.high, (base, pair.ssid)), PairRow(pair.high, pair.low, (base, pair.ssid))]
    return tuple(rows)


def _key(packet: Packet) -> DuplicateKey:
    return duplicate_key(packet.source, packet.destination, packet.info)


def log_repeat(source: object, destination: object, was: str, path: str) -> None:
    log.info("digipeated %s>%s: the path %s is sent as %s", source, destination, was, path)


def own_call(call: str) -> tuple[str, int] | None:
    """Return the call as (call, SSID), or None if it does not parse."""
    try:
        return parse_call(call)
    except ValueError:
        return None


def _calls(calls: Collection[str]) -> set[tuple[str, int]]:
    """Return the calls as (call, SSID), skipping those that do not parse."""
    return {parsed for call in calls if (parsed := own_call(call)) is not None}


def _answered(packet: Packet) -> str | None:
    """Return the message id an ack or rej answers; None for any other packet."""
    decoded = packet.decoded
    if not isinstance(decoded, Message):
        return None
    return decoded.ack_id if decoded.ack_id is not None else decoded.rej_id


class Passer:
    def __init__(
        self,
        radios: RadioPick,
        config: ConfigSource,
        interlock: Interlock,
        burst: Burst,
        counted: Signal[[RadioId]],
        clock: Clock = utcnow,
        digi_log: DigiLog | None = None,
        band: Callable[[RadioId], str | None] = lambda radio: None,
    ) -> None:
        self._radios = radios
        self._band, self._bands = band, BandSince()
        self._config = config
        self._interlock = interlock
        self._burst = burst
        self._counted = counted
        self._clock = clock
        self.digi_log = digi_log if digi_log is not None else DigiLog()
        # Per radio: packets heard and sent lately; packets its limits held lately.
        self._tables: dict[RadioId, Recent[DuplicateKey]] = {}
        self._kept: dict[RadioId, Recent[DuplicateKey]] = {}
        # Per radio: when the latest frame was handed to it.
        self._handed: dict[RadioId, datetime] = {}
        # Per slow radio: the one frame waiting for it; floor and budget.
        self._waiting: dict[RadioId, _Offer] = {}
        self._budgets: dict[RadioId, tuple[int, SlowBudget]] = {}
        self._passed = PassedMessages()
        self._ways = Ways()
        self._turns = Turns()
        # (heard, sent, reason) already logged at INFO.
        self._told: set[tuple[RadioId, RadioId, str]] = set()

    def table(self, radio: RadioId) -> Recent[DuplicateKey]:
        """Return the radio's table of packets heard and sent lately."""
        return self._tables.setdefault(radio, Recent(DIGI_DUPLICATE_SEC))

    def _held_table(self, radio: RadioId) -> Recent[DuplicateKey]:
        return self._kept.setdefault(radio, Recent(DIGI_DUPLICATE_SEC))

    def on_packet(self, packet: Packet) -> None:
        """Note an on-air packet in its radio's table; pass a heard one or send its ack back."""
        # A packet with no radio is no request.
        if not packet.on_air or packet.radio_id is None:
            return
        now = self._clock()
        self._since(packet.radio_id)
        self.table(packet.radio_id).note(_key(packet), now)
        if packet.direction == "out":
            self._handed[packet.radio_id] = now
            return
        self._heard_again(packet.radio_id, packet)
        try:
            heard = ax25.decode(packet.raw)
        except ax25.Ax25Error:
            return
        if not self._request(packet.radio_id, heard, packet.raw, packet, now):
            self._back(packet.radio_id, heard, packet, now)

    def offer_repeat(
        self,
        radio: AirRadio,
        heard: ax25.Frame,
        frame: ax25.Frame,
        raw: bytes,
        packet: Packet,
        now: datetime,
        pause_sec: float,
    ) -> None:
        """Offer our repeat of a packet heard on the slow radio; it goes there after `pause_sec` at the soonest."""
        if not packet.on_air:
            return
        at = first_unused(heard)
        used = frame.path[at if at is not None else 0]
        row = PairRow(radio.id, radio.id, (used.call, used.ssid))
        due = now + timedelta(seconds=pause_sec)
        self._offer(_Offer(row, frame, raw, packet, _key(packet), heard.path_text, kind="repeat", at=now, due=due), now)

    def _heard_again(self, radio: RadioId, packet: Packet) -> None:
        """Drop a waiting repeat when another station's copy of its packet is heard after the offer."""
        waiting = self._waiting.get(radio)
        if (
            waiting is None
            or waiting.kind != "repeat"
            or waiting.packet is packet
            or waiting.key != _key(packet)
            or waiting.at is None
            or packet.heard_at <= waiting.at
        ):
            return
        del self._waiting[radio]
        log.debug("a repeat of %s is dropped: another station's copy was heard", packet.source)

    def _since(self, radio: RadioId) -> datetime | None:
        """Return since when the radio is on the band its dial is on now (None: as far back as is known)."""
        return self._bands.note(radio, self._band(radio), self._clock())

    def sent_on(self, radio: AirRadio, frame: ax25.Frame, raw: bytes, packet: Packet) -> None:
        """Offer a frame sent on the radio to its rows as if heard there."""
        # A packet from the internet was never on air, so nothing of it crosses.
        if packet.on_air:
            self._since(radio.id)
            self._request(radio.id, frame, raw, packet, self._clock())

    def tick(self) -> None:
        """Send each waiting frame once its radio can take it, or drop or hold it."""
        now = self._clock()
        for radio in list(self._waiting):
            if (offer := self._waiting.get(radio)) is not None:
                self._try(radio, offer, now)

    def drop_waiting(self) -> None:
        """Drop waiting frames without counting them."""
        self._waiting.clear()

    def _request(self, heard_on: RadioId, frame: ax25.Frame, raw: bytes, packet: Packet, now: datetime) -> bool:
        """Offer the frame to the row whose call is its first unused hop; return if one did."""
        config = self._config()
        own = own_calls(config.station_call, config.pairs)
        for row in rows_in_force(config, self._radios.senders()):
            if row.heard == heard_on and (out := cross(frame, row.call, _calls(own))) is not None:
                out, way = self._way_back(row, out, packet, own, now)
                raw = spliced(raw, frame, out)
                self._offer(_Offer(row, out, raw, packet, _key(packet), frame.path_text, came_by(frame), way), now)
                return True
        return False

    def _way_back(
        self, row: PairRow, out: ax25.Frame, packet: Packet, own: Collection[str], now: datetime
    ) -> tuple[ax25.Frame, bool | None]:
        """Return the frame with the way back to its addressee, from a radio that carries no path to one
        that does, if the addressee's packet crossed the other way lately; and whether it takes it.

        A copy of a message, ack or rej whose last copy took the way back goes as it came, so a wrong
        or broken way costs one try."""
        heard, target, decoded = self._radios.get(row.heard), self._radios.get(row.sent), packet.decoded
        if heard is None or target is None:  # pragma: no mutate
            return out, None
        if heard.allowed.paths or not target.allowed.paths:
            return out, None
        if (
            not isinstance(decoded, Message)
            or (came := self._ways.way(decoded.addressee, row.sent, row.heard, now, self._since)) is None
            or (back := retraced(out, came, own, decoded.addressee)) is None
        ):
            return out, None
        turn = turn_of(packet.source, decoded)
        if turn is not None and self._turns.retraced(turn, now):
            return out, False
        return back, True

    def _back(self, heard_on: RadioId, heard: ax25.Frame, packet: Packet, now: datetime) -> None:
        """Send an ack or rej for a passed message back once to the radio it came from."""
        decoded, answered = packet.decoded, _answered(packet)
        if not isinstance(decoded, Message) or answered is None:
            return
        # Not taken yet: only a copy that goes uses the entry up.
        passed = self._passed.answer(
            packet.source, decoded.addressee, answered, heard_on, now, take=False, since=self._since
        )
        if passed is None:
            return
        config = self._config()
        row = next(
            (
                r
                for r in rows_in_force(config, self._radios.senders())
                if (r.heard, r.sent) == (heard_on, passed.heard_on)
            ),
            None,
        )
        if row is None or (heard.source.call, heard.source.ssid) in _calls(
            own_calls(config.station_call, config.pairs)
        ):
            return
        if any(
            hop.call in INTERNET_MARKERS or (hop.repeated and (hop.call, hop.ssid) == row.call) for hop in heard.path
        ):
            return
        path = back_path(heard.path, row.call)
        if len(path) > ax25.MAX_PATH:
            log.debug(
                "the ack of %s is not passed back: its path would have %d hops, AX.25 carries %d",
                heard.source,
                len(path),
                ax25.MAX_PATH,
            )
            return
        own = own_calls(config.station_call, config.pairs)
        out, way = self._way_back(row, replace(heard, path=path), packet, own, now)
        # With no path the source carried the end-of-address mark, which must not stay.
        raw = spliced(packet.raw, heard, out) if heard.path else ax25.encode(out)
        self._passed.forget(passed)
        self._offer(_Offer(row, out, raw, packet, _key(packet), heard.path_text, came_by(heard), way), now)

    def _offer(self, offer: _Offer, now: datetime) -> None:
        """Check an offer, then send, wait or hold it; a repeat always waits its pause."""
        row, packet = offer.row, offer.packet
        target = self._radios.get(row.sent)
        if target is None or not self._admits(target, offer, now) or not self._place(target, offer, now):
            return
        ready = self._ready(target, now)
        if ready == "now" and offer.kind == "repeat":
            ready = "wait"
        if ready == "now":
            self._go(target, offer, now)
        elif ready == "wait":
            self._waiting[target.id] = offer
            log.debug(
                "%s: a packet of %s from %s waits: %s",
                target.name,
                packet.source,
                self._name(row.heard),
                target.why_unusable() or "a frame was handed to it a moment ago, or it waits its pause",
            )
        else:
            log.debug(
                "%s: a packet of %s from %s is not passed: %s",
                target.name,
                packet.source,
                self._name(row.heard),
                target.why_unusable(),
            )

    def _admits(self, target: AirRadio, offer: _Offer, now: datetime) -> bool:
        """Return whether the offer may go on the target: not refused, no duplicate, short enough and
        within the limits; a frame too long or over a limit is held."""
        config = self._config()
        if (
            not_to_pass(offer.packet, own_calls(config.station_call, config.pairs), target.allowed.paths)
            or self._interlock.refused("digipeat") is not None
            or self._duplicate(target.id, offer.key, now)
        ):
            return False
        if (why := target.limits.too_long(offer.raw, text_of(offer.frame))) is not None:
            self._hold(offer, target, now, "too long", f"too long: {why}")
            return False
        if (reason := self._limit(target, offer, now)) is not None:
            self._hold(offer, target, now, reason)
            return False
        return True

    def _place(self, target: AirRadio, offer: _Offer, now: datetime) -> bool:
        """Return whether the target's waiting place is free for the offer. A pair's frame takes it
        from a waiting repeat, which is held; any other offer is held while something waits."""
        waiting = self._waiting.get(target.id)
        if waiting is None:
            return True
        if offer.kind == "repeat" or waiting.kind == "pass":
            self._hold(offer, target, now, "busy")
            return False
        del self._waiting[target.id]
        self._hold(waiting, target, now, "displaced")
        return True

    def _try(self, radio: RadioId, offer: _Offer, now: datetime) -> None:
        """Handle the waiting frame at a tick: drop it uncounted, hold it, or send it."""
        target, packet = self._radios.get(radio), offer.packet
        if target is None or not self._still(target, offer, now) or self._interlock.refused("digipeat") is not None:
            del self._waiting[radio]
            log.debug(
                "a packet of %s waiting for %s is dropped: its pair, the radio or the station no longer passes it, or the radio heard it",
                packet.source,
                self._name(radio),
            )
            return
        if (now - packet.heard_at).total_seconds() > DIGI_DUPLICATE_SEC:
            del self._waiting[radio]
            self._hold(offer, target, now, "busy")
            return
        if (reason := self._limit(target, offer, now)) is not None:
            del self._waiting[radio]
            self._hold(offer, target, now, reason)
            return
        ready = self._ready(target, now)
        if ready == "wait" or (offer.due is not None and now < offer.due):
            return
        del self._waiting[radio]
        if ready == "now":
            self._go(target, offer, now)
        else:
            log.debug(
                "%s: a packet of %s that waited is not passed: %s", target.name, packet.source, target.why_unusable()
            )

    def _still(self, target: AirRadio, offer: _Offer, now: datetime) -> bool:
        """Return whether a waiting offer is still wanted: its radio still repeats, or its pair still
        passes and the radio has not heard the packet since."""
        if offer.kind == "repeat":
            return repeats(target)
        return offer.row in rows_in_force(self._config(), self._radios.senders()) and not self.table(target.id).lately(
            offer.key, now
        )

    def _duplicate(self, radio: RadioId, key: DuplicateKey, now: datetime) -> bool:
        """Return whether the radio heard, sent, holds or awaits the packet lately."""
        waiting = self._waiting.get(radio)
        return (
            self.table(radio).lately(key, now)
            or self._held_table(radio).lately(key, now)
            or (waiting is not None and waiting.key == key)
        )

    def _budget(self, target: AirRadio) -> SlowBudget:
        """Return the slow radio's budget, recreated when its floor changes."""
        floor = target.limits.beacon_min_min
        kept = self._budgets.get(target.id)
        if kept is None or kept[0] != floor:
            kept = self._budgets[target.id] = (floor, SlowBudget(floor))
        return kept[1]

    def _limit(self, target: AirRadio, offer: _Offer, now: datetime) -> str | None:
        """Return the limit holding the frame (budget, repeats, share, floor, burst), or None."""
        packet = offer.packet
        if slow_channel(target.limits):
            return self._budget(target).refusal(packet.source, pass_kind(packet), now, offer.kind == "repeat")
        return "burst" if self._burst.full(target.id, now) else None

    def _ready(self, target: AirRadio, now: datetime) -> Ready:
        """Return "now", "wait" (slow radio keyed, busy or just handed a frame) or "no"."""
        slow = slow_channel(target.limits)
        if not target.usable:
            return "wait" if slow and getattr(target.why_unusable(), "code", "") in WAITS_FOR else "no"
        handed = self._handed.get(target.id)
        if slow and handed is not None and (now - handed).total_seconds() < SLOW_HANDOVER_SEC:
            return "wait"
        return "now"

    def _go(self, target: AirRadio, offer: _Offer, now: datetime) -> None:
        """Send the frame; if taken, update tables, limits and counts and offer it to its rows."""
        packet = offer.packet
        if not target.send_frame(offer.frame, offer.raw):
            log.debug(
                "%s: the frame of %s passed from %s was not taken",
                target.name,
                packet.source,
                self._name(offer.row.heard),
            )
            return
        self.table(target.id).note(offer.key, now)
        self._handed[target.id] = now
        repeat = offer.kind == "repeat"
        if slow_channel(target.limits):
            self._budget(target).take(packet.source, pass_kind(packet), now, repeat)
        else:
            self._burst.take(target.id, now)
        target.stats.digipeated += 1
        target.stats.digipeated_at = now
        if repeat:
            log_repeat(packet.source, packet.destination, offer.was, offer.frame.path_text)
        else:
            count = target.stats.passed.setdefault(offer.row.heard, PassCount())
            count.sent += 1
            count.sent_at = now
            log.info(
                "passed %s>%s from %s to %s: the path %s is sent as %s",
                packet.source,
                packet.destination,
                self._name(offer.row.heard),
                target.name,
                offer.was,
                offer.frame.path_text,
            )
            self._remember(offer, now)
        self._counted.emit(target.id)
        self.digi_log.add(
            now,
            "repeated" if repeat else "passed",
            offer.row.heard,
            target.id,
            packet.source,
            offer.was,
            offer.frame.path_text,
        )
        self.sent_on(target, offer.frame, offer.raw, packet)

    def _remember(self, offer: _Offer, now: datetime) -> None:
        """Keep the way the packet came, which way a message, ack or rej went, and a passed message for
        its ack; a passed ack or rej uses up the entry."""
        packet, decoded = offer.packet, offer.packet.decoded
        self._ways.note(packet.source, offer.row.heard, offer.row.sent, offer.came, now)
        if offer.retraced is not None and isinstance(decoded, Message) and (turn := turn_of(packet.source, decoded)):
            self._turns.note(turn, offer.retraced, now)
        if not isinstance(decoded, Message):
            return
        if (msg_id := message_id(packet)) is not None:
            self._passed.note(Passed(packet.source, decoded.addressee, msg_id, offer.row.heard, offer.row.sent, now))
        elif (answered := _answered(packet)) is not None:
            self._passed.answer(packet.source, decoded.addressee, answered, offer.row.heard, now, since=self._since)

    def _hold(self, offer: _Offer, target: AirRadio, now: datetime, reason: str, words: str = "") -> None:
        """Count a frame left unsent; log the first of each reason per direction at INFO."""
        row = offer.row
        self._held_table(target.id).note(offer.key, now)
        if offer.kind == "repeat":
            target.stats.digipeat_held += 1
        elif reason == "too long":
            target.stats.passed.setdefault(row.heard, PassCount()).too_long += 1
        else:
            target.stats.passed.setdefault(row.heard, PassCount()).held += 1
        self._counted.emit(target.id)
        told = (row.heard, row.sent, reason)
        level = logging.DEBUG if told in self._told else logging.INFO
        self._told.add(told)
        came = "" if offer.kind == "repeat" else f" from {self._name(row.heard)}"
        log.log(
            level,
            "%s: a packet of %s%s is not %s: %s",
            target.name,
            offer.packet.source,
            came,
            "repeated" if offer.kind == "repeat" else "passed",
            words or HELD_WORDS[reason],
        )

    def _name(self, radio: RadioId) -> str:
        found = self._radios.get(radio)
        return found.name if found is not None else f"radio {radio}"
