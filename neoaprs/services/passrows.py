"""The station's gateway between two radios (the pair of the settings that is on), and the repeats of a slow radio.

A packet heard on one radio of the gateway goes out once on the other when the station's call is among the
unused hops of its path. The filters (repeatfilter.py) apply, and the target radio's limits to all but a
message or an ack; the ack of a passed message goes back once and is given again for a further copy of the
message. A slow radio's own repeats share its budget and its one waiting place with the gateway."""

import logging
import random
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Literal

from neoaprs import ax25
from neoaprs.clock import Clock, utcnow
from neoaprs.digilog import DigiLog
from neoaprs.crossrule import (
    came_by,
    cross,
    first_unused,
    pass_at,
    not_to_pass,
    slow_channel,
    spliced,
)
from neoaprs.interlock import Interlock
from neoaprs.message import same_call
from neoaprs.mercury import BUSY_FLOOR_SEC, BUSY_HOLD_MAX_SEC, FRAME_SEC
from neoaprs.packet import DuplicateKey, Message, Packet, Undecoded
from neoaprs.pairsetting import own_calls
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiotype import RadioId
from neoaprs.radiotypes.common import FILL_IN, WIDE
from neoaprs.recent import Recent
from neoaprs.services.common import ConfigSource
from neoaprs.services.passmessages import Relay
from neoaprs.services.passoffer import Offer, PairRow, calls_of, digipeat_mode, offer_key, rows_in_force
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
# The latest the addressee's ack can end on a slow radio after our frame began: its channel may read busy from
# the detector's lag on and hold the ack the whole BUSY_HOLD_MAX_SEC, the ack draws up to half a frame, then keys.
ACK_LATEST_SEC = (BUSY_FLOOR_SEC - FRAME_SEC) + BUSY_HOLD_MAX_SEC + FRAME_SEC / 2 + FRAME_SEC
# The gateway sends a message it passed once more when no answer came within this and a random part: after
# ACK_LATEST_SEC, or its retry keys together with that ack and neither is heard.
GATEWAY_RETRY_SEC = 20.0
GATEWAY_RETRY_RANDOM_SEC = 4.0
# The ack given again and the gateway's retry: sent again on purpose, so never a duplicate.
AGAIN = ("again", "retry")
# They are a duplicate only of the same frame sent this lately.
AGAIN_DUPLICATE_SEC = 10.0


def _unlimited(offer: Offer) -> bool:
    """A message or ack passed or sent again by the gateway is never refused by a limit."""
    return offer.kind != "repeat" and pass_kind(offer.packet) in ("message", "ack")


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
        draws: random.Random | None = None,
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
        self._waiting: dict[RadioId, Offer] = {}
        self._budgets: dict[RadioId, tuple[int, SlowBudget]] = {}
        self.relay = Relay(radios, config, self._since, self._offer, draws or random.Random())  # noqa: S311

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
        table = self.table(packet.radio_id)
        fresh = not table.lately(offer_key(packet), now)
        table.note(offer_key(packet), now)
        if packet.direction == "out":
            self._handed[packet.radio_id] = now
            self.relay.left_door(packet.radio_id, packet.info, now)
            return
        self._heard_again(packet.radio_id, packet)
        resend = self.relay.heard(packet, fresh)
        try:
            heard = ax25.decode(packet.raw)
        except ax25.Ax25Error:
            return
        if not self._request(packet.radio_id, heard, packet.raw, packet, now, fresh=fresh, resend=resend):
            self.relay.back(packet.radio_id, heard, packet, now)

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
        offer = Offer(
            row,
            frame,
            raw,
            packet,
            offer_key(packet),
            heard.path_text,
            kind="repeat",
            at=now,
            due=due,
            answered_by=least,
        )
        self._offer(replace(offer, trapped=trapped), now)

    def _crossed(self, radio: RadioId, key: DuplicateKey, repeated_by_us: bool) -> None:
        """Drop our waiting repeat of a packet that named the gateway further on: it has crossed."""
        waiting = self._waiting.get(radio)
        if not repeated_by_us and waiting is not None and waiting.kind == "repeat" and waiting.key == key:
            del self._waiting[radio]

    def _heard_again(self, radio: RadioId, packet: Packet) -> None:
        """Drop a waiting repeat when another station's copy of its packet is heard after the offer."""
        waiting = self._waiting.get(radio)
        if (
            waiting is None
            or waiting.kind != "repeat"
            or waiting.key != offer_key(packet)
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
        for retry in self.relay.due(now):
            self._offer(retry, now)
        for radio in list(self._waiting):
            if (offer := self._waiting.get(radio)) is not None:
                self._try(radio, offer, now)

    def unsent(self, radio: RadioId, frame: ax25.Frame) -> None:
        """A frame left the radio's door unsent (stale or refused): a retry of it is timed from now."""
        self.relay.left_door(radio, frame.info, self._clock())

    def drop_waiting(self) -> None:
        """Drop waiting frames and the gateway's retries without counting them."""
        self._waiting.clear()
        self.relay.drop()

    def _request(
        self,
        heard_on: RadioId,
        frame: ax25.Frame,
        raw: bytes,
        packet: Packet,
        now: datetime,
        repeated_by_us: bool = False,
        fresh: bool = True,
        resend: bool = False,
    ) -> bool:
        """Offer the frame to the row whose call is a hop still unused; return if one did."""
        config = self._config()
        own = own_calls(config.station_call)
        for row in rows_in_force(config, self._radios.senders()):
            if row.heard != heard_on or pass_at(frame, row.call) is None:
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
                if self.relay.again(row, packet, fresh, now):
                    return True
                out, way = self.relay.way_back(row, out, packet, own, now)
                raw = spliced(raw, frame, out)
                self._crossed(heard_on, offer_key(packet), repeated_by_us)
                offer = Offer(row, out, raw, packet, offer_key(packet), frame.path_text, came_by(frame), way)
                # The sender's copy of a message still waiting for its retry goes as that retry.
                self._offer(replace(offer, kind="retry") if resend else offer, now)
                return True
        return False

    def _offer(self, offer: Offer, now: datetime) -> None:
        """Check an offer, then send, wait or hold it; a repeat always waits its pause."""
        row, packet = offer.row, offer.packet
        target = self._radios.get(row.sent)
        if target is None or not self._admits(target, offer, now) or not self._place(target, offer, now):
            return
        ready = self._ready(target, now)
        if ready == "now" and (offer.kind == "repeat" or (offer.due is not None and now < offer.due)):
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

    def _admits(self, target: AirRadio, offer: Offer, now: datetime) -> bool:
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

    def _refusal(self, target: AirRadio, offer: Offer, now: datetime) -> Held | None:
        """Return why the packet is never passed or repeated onto the target, or is a duplicate there."""
        config = self._config()
        packet = offer.packet
        if from_internet(offer.frame):
            return held("internet")
        ours = own_calls(config.station_call)
        if not_to_pass(packet, ours, slow_channel(target.limits)):
            decoded = packet.decoded
            for_us = isinstance(decoded, Message) and any(same_call(decoded.addressee, call) for call in ours)
            return held("internet" if packet.third_party is not None else "for_us" if for_us else "query")
        if isinstance(packet.decoded, Undecoded):
            return held("unreadable")
        return self._duplicate(target.id, offer, now)

    def _place(self, target: AirRadio, offer: Offer, now: datetime) -> bool:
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

    def _try(self, radio: RadioId, offer: Offer, now: datetime) -> None:
        """Handle the waiting frame at a tick: drop it uncounted, hold it, or send it."""
        target, packet = self._radios.get(radio), offer.packet
        if offer.at is not None and now < offer.at:
            del self._waiting[radio]
            log.debug("a packet of %s waiting for %s is dropped: the clock went back", packet.source, self._name(radio))
            return
        if target is not None and offer.kind == "pass" and self.table(target.id).lately(offer.key, now):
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
        since = offer.at if offer.kind in AGAIN and offer.at is not None else packet.heard_at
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

    def _still(self, target: AirRadio, offer: Offer, now: datetime) -> bool:
        """Return whether a waiting offer is still wanted: its radio still repeats, or its pair still
        passes and the radio has not heard the packet since."""
        if offer.kind == "repeat":
            mode = digipeat_mode(target)
            return mode == WIDE or (mode == FILL_IN and offer.answered_by == FILL_IN)
        if offer.row not in rows_in_force(self._config(), self._radios.senders()):
            return False
        return offer.kind in AGAIN or not self.table(target.id).lately(offer.key, now)

    def _duplicate(self, radio: RadioId, offer: Offer, now: datetime) -> Held | None:
        """Return `duplicate` when the radio heard, sent, holds or awaits the packet lately, else None."""
        waiting = self._waiting.get(radio)
        ages = [self.table(radio).age(offer.key, now), self._held_table(radio).age(offer.key, now)]
        if waiting is not None and waiting.key == offer.key and waiting.at is not None:
            ages.append((now - waiting.at).total_seconds())
        elif waiting is not None and waiting.key == offer.key:
            ages.append(0.0)
        within = AGAIN_DUPLICATE_SEC if offer.kind in AGAIN else DIGI_DUPLICATE_SEC
        found = [age for age in ages if age is not None and age < within]
        return held("duplicate", sec=int(min(found))) if found else None

    def _budget(self, target: AirRadio) -> SlowBudget:
        """Return the slow radio's budget, recreated when its floor changes."""
        floor = target.limits.beacon_min_min
        kept = self._budgets.get(target.id)
        if kept is None or kept[0] != floor:
            kept = self._budgets[target.id] = (floor, SlowBudget(floor))
        return kept[1]

    def _limit(self, target: AirRadio, offer: Offer, now: datetime) -> HoldReason | Literal["burst"] | None:
        """Return the limit holding the frame (budget, repeats, share, floor, burst), or None."""
        packet = offer.packet
        if _unlimited(offer):
            return None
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

    def _go(self, target: AirRadio, offer: Offer, now: datetime) -> None:
        """Send the frame; if taken, update tables, limits and counts and offer it to its rows."""
        packet = offer.packet
        if not target.send_frame(offer.frame, offer.raw, packet.path_cut):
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
        if _unlimited(offer):
            pass
        elif slow_channel(target.limits):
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
                retry_sec = self.relay.draw(GATEWAY_RETRY_SEC, GATEWAY_RETRY_RANDOM_SEC)
                self.relay.remember(offer, now, retry_sec, target.limits.waits)
        self._counted.emit(target.id)
        self.sent_on(target, offer.frame, offer.raw, packet)

    def _turned(self, row: PairRow, frame: ax25.Frame, packet: Packet, now: datetime, why: Held) -> None:
        """Tell a packet that asked for a gateway and is left unsent before it is offered."""
        if (target := self._radios.get(row.sent)) is not None:
            self._hold(Offer(row, frame, packet.raw, packet, offer_key(packet), frame.path_text), target, now, why)

    def _hold(self, offer: Offer, target: AirRadio, now: datetime, why: Held) -> None:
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
