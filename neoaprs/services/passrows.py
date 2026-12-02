"""The station's gateway between two radios (the pair of the settings that is on), and the repeats of a slow radio.

A packet heard on one radio of the gateway goes out once on the other when the first unused hop of its
path is the station's call. The filters (repeatfilter.py) and the target radio's limits apply; the ack
of a passed message goes back once and is given again for a further copy of the message. A slow radio's
own repeats share its budget and its one waiting place with the gateway."""

import logging
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Literal

from neoaprs import ax25
from neoaprs.callsign import format_call, parse_call
from neoaprs.clock import Clock, utcnow
from neoaprs.config import Config
from neoaprs.digilog import DigiLog
from neoaprs.crossrule import (
    back_path,
    came_by,
    cross,
    first_unused,
    message_id,
    not_to_pass,
    rest_of,
    retraced,
    slow_channel,
    with_rest,
    spliced,
)
from neoaprs.interlock import Interlock
from neoaprs.packet import DuplicateKey, Message, Packet, Undecoded, duplicate_key
from neoaprs.pairsetting import gateway, may_pair, own_calls
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiospec import RadioError
from neoaprs.radiotype import RadioId
from neoaprs.radiotypes.common import DIGIPEAT_OFF, FILL_IN, WIDE, digipeat_in_force
from neoaprs.recent import Recent
from neoaprs.route import INTERNET_MARKERS
from neoaprs.services.common import ConfigSource
from neoaprs.services.passback import Answer, Answers, Passed, PassedMessages, Turns, Ways, turn_of
from neoaprs.services.passlimits import SLOW_HANDOVER_SEC, Burst, HoldReason, SlowBudget, pass_kind
from neoaprs.station import BandSince
from neoaprs.services.radioset import AirRadio, RadioPick
from neoaprs.services.repeatfilter import UNCOUNTED, Filters, Held, from_internet, held, ours_already, repeated_since
from neoaprs.services.repeatlog import RepeatTeller
from neoaprs.services.repeatpath import repeat_path
from neoaprs.signal import Signal
from neoaprs.tnc2line import text_of
from neoaprs.tncwatchdog import PassCount

log = logging.getLogger("neoaprs.digipeater")

# Reasons a slow radio takes no frame that a waiting frame sits out.
WAITS_FOR = frozenset({"radio.transmitting", "radio.channel_busy"})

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
    kind: Literal["repeat", "pass", "again"] = "pass"  # again: the ack of a message given again
    at: datetime | None = None
    due: datetime | None = None
    answered_by: str = WIDE  # a repeat's: the choice that answers its hop at the least
    trapped: int | None = None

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


def _key(packet: Packet) -> DuplicateKey:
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
        teller: RepeatTeller | None = None,
        filters: Filters | None = None,
        band: Callable[[RadioId], str | None] = lambda radio: None,
    ) -> None:
        self._radios = radios
        self._band, self._bands = band, BandSince()
        self._config = config
        self._interlock = interlock
        self._burst = burst
        self._counted = counted
        self._clock = clock
        self.teller = teller if teller is not None else RepeatTeller(DigiLog(), self._name)
        self.filters = filters if filters is not None else Filters()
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
        self._answers = Answers()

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
        trapped: int | None = None,
    ) -> None:
        """Offer our repeat of a packet heard on the slow radio; it goes there after `pause_sec` at the soonest."""
        if not packet.on_air:
            return
        at = first_unused(heard)
        used = frame.path[at if at is not None else 0]
        row = PairRow(radio.id, radio.id, (used.call, used.ssid))
        due = now + timedelta(seconds=pause_sec)
        least = FILL_IN if repeat_path(heard, row.call, FILL_IN) is not None else WIDE
        offer = _Offer(
            row, frame, raw, packet, _key(packet), heard.path_text, kind="repeat", at=now, due=due, answered_by=least
        )
        self._offer(replace(offer, trapped=trapped), now)

    def _heard_again(self, radio: RadioId, packet: Packet) -> None:
        """Drop a waiting repeat when another station's copy of its packet is heard after the offer."""
        waiting = self._waiting.get(radio)
        if (
            waiting is None
            or waiting.kind != "repeat"
            or waiting.key != _key(packet)
            or waiting.at is None
            or packet.heard_at <= waiting.at
            or not repeated_since(waiting.packet, packet)
        ):
            return
        del self._waiting[radio]
        found = self._radios.get(radio)
        if found is not None:
            self._hold(waiting, found, packet.heard_at, held("heard_again"))

    def _since(self, radio: RadioId) -> datetime | None:
        """Return since when the radio is on the band its dial is on now (None: as far back as is known)."""
        return self._bands.note(radio, self._band(radio), self._clock())

    def sent_on(self, radio: AirRadio, frame: ax25.Frame, raw: bytes, packet: Packet) -> None:
        """Offer a frame sent on the radio to its rows as if heard there."""
        # A packet from the internet was never on air, so nothing of it crosses.
        if packet.on_air:
            self._since(radio.id)
            self._request(radio.id, frame, raw, packet, self._clock(), repeated_by_us=True)

    def tick(self) -> None:
        """Send each waiting frame once its radio can take it, or drop or hold it."""
        now = self._clock()
        for radio in list(self._waiting):
            if (offer := self._waiting.get(radio)) is not None:
                self._try(radio, offer, now)

    def drop_waiting(self) -> None:
        """Drop waiting frames without counting them."""
        self._waiting.clear()

    def _request(
        self,
        heard_on: RadioId,
        frame: ax25.Frame,
        raw: bytes,
        packet: Packet,
        now: datetime,
        repeated_by_us: bool = False,
    ) -> bool:
        """Offer the frame to the row whose call is its first unused hop; return if one did."""
        config = self._config()
        own = own_calls(config.station_call)
        for row in rows_in_force(config, self._radios.senders()):
            at = first_unused(frame)
            if row.heard != heard_on or at is None or (frame.path[at].call, frame.path[at].ssid) != row.call:
                continue
            # Ours, or through this gateway already; a repeat by our digipeater may still cross.
            if (frame.source.call, frame.source.ssid) in calls_of(own) or (
                not repeated_by_us and ours_already(frame, {row.call})
            ):
                return False
            if from_internet(frame):
                self._turned(row, frame, packet, now, held("internet"))
                return True
            if (out := cross(frame, row.call, calls_of(own), repeated_by_us)) is not None:
                if self._again(row, packet, now):
                    return True
                out, way = self._way_back(row, out, packet, own, now)
                raw = spliced(raw, frame, out)
                self._offer(_Offer(row, out, raw, packet, _key(packet), frame.path_text, came_by(frame), way), now)
                return True
        return False

    def _again(self, row: PairRow, packet: Packet, now: datetime) -> bool:
        """Send the ack or rej that went back for this message again in place of passing a copy of it;
        return whether there was one."""
        decoded, msg_id = packet.decoded, message_id(packet)
        if msg_id is None or not isinstance(decoded, Message):
            return False
        answer = self._answers.of(packet.source, decoded.addressee, msg_id, row.heard, now, self._since)
        if answer is None:
            return False
        back = PairRow(row.sent, row.heard, row.call)
        self._offer(
            _Offer(back, answer.frame, answer.raw, answer.packet, _key(answer.packet), answer.was, kind="again"), now
        )
        return True

    def _way_back(
        self, row: PairRow, out: ax25.Frame, packet: Packet, own: Collection[str], now: datetime
    ) -> tuple[ax25.Frame, bool | None]:
        """Return the frame with the way back to its addressee, onto a radio that carries a path, if the
        addressee's packet crossed the other way lately; and whether it takes it (None: no way to choose).

        Every copy of a message, ack or rej goes the way its first copy went."""
        target, decoded = self._radios.get(row.sent), packet.decoded
        if target is None or not target.allowed.paths or not isinstance(decoded, Message):
            return out, None
        turn = turn_of(packet.source, decoded)
        if turn is not None and (rest := self._turns.rest(turn, now, self._since)) is not None:
            return with_rest(out, rest), True
        if (came := self._ways.way(decoded.addressee, row.sent, row.heard, now, self._since)) is None:
            return out, None
        back = retraced(out, came, own, decoded.addressee)
        return (out, False) if back is None else (back, True)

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
        if row is None or (heard.source.call, heard.source.ssid) in calls_of(own_calls(config.station_call)):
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
        own = own_calls(config.station_call)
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
            self._waiting[target.id] = offer if offer.at is not None else replace(offer, at=now)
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
        """Return whether the offer may go on the target, in the filters' order: not refused, readable,
        no duplicate, within the filters, short enough and within the limits; else it is held."""
        if self._interlock.refused("digipeat") is not None:
            return False
        why = self._refusal(target, offer, now) or self.filters.check(
            target.id, slow_channel(target.limits), offer.packet, now
        )
        if why is None and (over := target.limits.oversize(offer.raw, text_of(offer.frame))) is not None:
            why = held("too_long", bytes=over[0], most=over[1])
        if why is None and (reason := self._limit(target, offer, now)) is not None:
            why = held(reason)
        if why is not None:
            self._hold(offer, target, now, why)
        return why is None

    def _refusal(self, target: AirRadio, offer: _Offer, now: datetime) -> Held | None:
        """Return why the packet is never passed or repeated onto the target, or is a duplicate there."""
        config = self._config()
        packet = offer.packet
        if from_internet(offer.frame):
            return held("internet")
        if not_to_pass(packet, own_calls(config.station_call), target.allowed.paths):
            decoded = packet.decoded
            for_us = isinstance(decoded, Message) and not packet.info.startswith(b"?") and packet.third_party is None
            return held("internet" if packet.third_party is not None else "for_us" if for_us else "query")
        if isinstance(packet.decoded, Undecoded):
            return held("unreadable")
        return self._duplicate(target.id, offer, now)

    def _place(self, target: AirRadio, offer: _Offer, now: datetime) -> bool:
        """Return whether the target's waiting place is free for the offer. A pair's frame takes it
        from a waiting repeat, which is held; any other offer is held while something waits."""
        waiting = self._waiting.get(target.id)
        if waiting is None:
            return True
        if offer.kind == "repeat" or waiting.kind != "repeat":
            self._hold(offer, target, now, held("busy"))
            return False
        del self._waiting[target.id]
        self._hold(waiting, target, now, held("displaced"))
        return True

    def _try(self, radio: RadioId, offer: _Offer, now: datetime) -> None:
        """Handle the waiting frame at a tick: drop it uncounted, hold it, or send it."""
        target, packet = self._radios.get(radio), offer.packet
        if offer.at is not None and now < offer.at:
            del self._waiting[radio]
            log.debug("a packet of %s waiting for %s is dropped: the clock went back", packet.source, self._name(radio))
            return
        if target is not None and offer.kind != "repeat" and self.table(target.id).lately(offer.key, now):
            del self._waiting[radio]
            self._hold(offer, target, now, held("heard_again"))
            return
        if target is None or not self._still(target, offer, now) or self._interlock.refused("digipeat") is not None:
            del self._waiting[radio]
            log.debug(
                "a packet of %s waiting for %s is dropped: its pair, the radio or the station no longer passes it, or the radio heard it",
                packet.source,
                self._name(radio),
            )
            return
        # An ack given again is due from the copy that asked for it, not from when the ack was heard.
        since = offer.at if offer.kind == "again" and offer.at is not None else packet.heard_at
        if (now - since).total_seconds() > DIGI_DUPLICATE_SEC:
            del self._waiting[radio]
            self._hold(offer, target, now, held("busy"))
            return
        why = self.filters.check(target.id, slow_channel(target.limits), packet, now)
        if why is None and (reason := self._limit(target, offer, now)) is not None:
            why = held(reason)
        if why is not None:
            del self._waiting[radio]
            self._hold(offer, target, now, why)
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
            mode = digipeat_mode(target)
            return mode == WIDE or (mode == FILL_IN and offer.answered_by == FILL_IN)
        return offer.row in rows_in_force(self._config(), self._radios.senders()) and not self.table(target.id).lately(
            offer.key, now
        )

    def _duplicate(self, radio: RadioId, offer: _Offer, now: datetime) -> Held | None:
        """Return `duplicate` when the radio heard, sent, holds or awaits the packet lately, else None."""
        waiting = self._waiting.get(radio)
        ages = [self.table(radio).age(offer.key, now), self._held_table(radio).age(offer.key, now)]
        if waiting is not None and waiting.key == offer.key and waiting.at is not None:
            ages.append((now - waiting.at).total_seconds())
        elif waiting is not None and waiting.key == offer.key:
            ages.append(0.0)
        found = [age for age in ages if age is not None]
        return held("duplicate", sec=int(min(found))) if found else None

    def _budget(self, target: AirRadio) -> SlowBudget:
        """Return the slow radio's budget, recreated when its floor changes."""
        floor = target.limits.beacon_min_min
        kept = self._budgets.get(target.id)
        if kept is None or kept[0] != floor:
            kept = self._budgets[target.id] = (floor, SlowBudget(floor))
        return kept[1]

    def _limit(self, target: AirRadio, offer: _Offer, now: datetime) -> HoldReason | Literal["burst"] | None:
        """Return the limit holding the frame (budget, repeats, share, floor, burst), or None."""
        packet = offer.packet
        if slow_channel(target.limits):
            return self._budget(target).refusal(
                packet.source, pass_kind(packet), now, offer.kind == "repeat", offer.kind == "again"
            )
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
            self._budget(target).take(packet.source, pass_kind(packet), now, repeat, offer.kind == "again")
        else:
            self._burst.take(target.id, now)
        target.stats.digipeated += 1
        target.stats.digipeated_at = now
        self.filters.sent(target.id, packet, now)
        if repeat:
            self.teller.repeated(now, target.id, packet, offer.was, offer.frame.path_text, offer.trapped)
        else:
            count = target.stats.passed.setdefault(offer.row.heard, PassCount())
            count.sent += 1
            count.sent_at = now
            self.teller.passed(now, offer.row.heard, target.id, offer.gateway, packet, offer.was, offer.frame.path_text)
            if offer.kind == "pass":
                self._remember(offer, now)
        self._counted.emit(target.id)
        self.sent_on(target, offer.frame, offer.raw, packet)

    def _remember(self, offer: _Offer, now: datetime) -> None:
        """Keep the way the packet came, which way a message, ack or rej went, and a passed message for
        its ack; a passed ack or rej uses up the entry."""
        packet, decoded = offer.packet, offer.packet.decoded
        self._ways.note(packet.source, offer.row.heard, offer.row.sent, offer.came, now)
        if offer.retraced is not None and isinstance(decoded, Message) and (turn := turn_of(packet.source, decoded)):
            self._turns.note(turn, rest_of(offer.frame), offer.row.sent, now)
        if not isinstance(decoded, Message):
            return
        if (msg_id := message_id(packet)) is not None:
            self._passed.note(Passed(packet.source, decoded.addressee, msg_id, offer.row.heard, offer.row.sent, now))
        elif (answered := _answered(packet)) is not None:
            self._passed.answer(packet.source, decoded.addressee, answered, offer.row.heard, now, since=self._since)
            answer = Answer(offer.row.sent, offer.frame, offer.raw, packet, offer.was, now)
            self._answers.note(decoded.addressee, packet.source, answered, answer)

    def _turned(self, row: PairRow, frame: ax25.Frame, packet: Packet, now: datetime, why: Held) -> None:
        """Tell a packet that asked for a gateway and is left unsent before it is offered."""
        if (target := self._radios.get(row.sent)) is not None:
            self._hold(_Offer(row, frame, packet.raw, packet, _key(packet), frame.path_text), target, now, why)

    def _hold(self, offer: _Offer, target: AirRadio, now: datetime, why: Held) -> None:
        """Tell a frame left unsent and count it held, unless another station's copy did its job."""
        row = offer.row
        if why.code != "duplicate":
            self._held_table(target.id).note(offer.key, now)
        if why.code not in UNCOUNTED:
            if offer.kind == "repeat":
                target.stats.digipeat_held += 1
            elif why.code == "too_long":
                target.stats.passed.setdefault(row.heard, PassCount()).too_long += 1
            else:
                target.stats.passed.setdefault(row.heard, PassCount()).held += 1
            self._counted.emit(target.id)
        self.teller.filtered(now, row.heard, target.id, offer.gateway, offer.packet, offer.was, why)

    def _name(self, radio: RadioId) -> str:
        found = self._radios.get(radio)
        return found.name if found is not None else f"radio {radio}"
