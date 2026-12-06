"""The digipeater: a packet heard on a radio is sent again, once, if its path asks for us (Fill-in:
WIDE1-1 and our call; Wide: WIDEn-N too) and the filters let it (repeatfilter.py).

A fast radio's Fill-in waits FILL_IN_WAIT_SEC and drops what another station repeated meanwhile; a
slow radio's repeat waits a random pause and shares the gateways' budget (passrows.py).
"""

import logging
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from neoaprs import ax25
from neoaprs.clock import Clock, utcnow
from neoaprs.crossrule import first_unused, slow_channel, spliced
from neoaprs.digilog import DigiLog
from neoaprs.interlock import Interlock
from neoaprs.mercury import FRAME_SEC
from neoaprs.packet import DuplicateKey, Packet, Undecoded, duplicate_key
from neoaprs.pairsetting import own_calls
from neoaprs.policy import DIGI_DUPLICATE_SEC, FILL_IN_WAIT_SEC
from neoaprs.radiotype import FM_ID, RadioId
from neoaprs.radiotypes.common import FILL_IN
from neoaprs.recent import Recent
from neoaprs.services.common import ConfigSource
from neoaprs.services.passlimits import BURST_MAX, BURST_WINDOW_SEC, REPEAT_SLOTS, Burst
from neoaprs.services.passoffer import calls_of, digipeat_mode, own_call, repeats, rows_in_force
from neoaprs.services.passrows import Passer
from neoaprs.services.radioset import AirRadio, RadioPick
from neoaprs.services.repeatfilter import (
    UNCOUNTED,
    Filters,
    Held,
    duplicate,
    from_internet,
    held,
    ours_already,
    repeated_since,
)
from neoaprs.services.repeatlog import RepeatTeller
from neoaprs.services.repeatpath import Repeat, repeat_path
from neoaprs.signal import Signal
from neoaprs.tasks import TaskSet, every

__all__ = ["BURST_MAX", "BURST_WINDOW_SEC", "DigiRow", "Digipeater", "digi_rows", "repeats"]

log = logging.getLogger("neoaprs.digipeater")

TICK_SEC = 1.0


@dataclass(frozen=True)
class DigiRow:
    """One row: what is heard on radio `heard` is sent again on radio `sent`."""

    heard: RadioId
    sent: RadioId


def digi_rows(radios: Iterable[AirRadio]) -> tuple[DigiRow, ...]:
    """Return a "heard on A, sent on A" row for each of these radios that repeats."""
    return tuple(DigiRow(radio.id, radio.id) for radio in radios if repeats(radio))


@dataclass(frozen=True)
class _Wait:
    """A Fill-in's repeat on a fast radio, waiting until `due` for another station to do it."""

    radio: RadioId
    heard: ax25.Frame
    rep: Repeat
    raw: bytes
    packet: Packet
    key: DuplicateKey
    due: datetime


class Digipeater:
    def __init__(
        self,
        radios: RadioPick,
        config: ConfigSource,
        clock: Clock = utcnow,
        draws: random.Random | None = None,
        fill_in_wait_sec: float = FILL_IN_WAIT_SEC,
        band: Callable[[RadioId], str | None] = lambda radio: None,
    ) -> None:
        self._radios = radios
        self._config = config
        self._interlock = Interlock(config)
        self.clock = clock
        # The pause of a slow radio's repeat; seeded for each draw (`pause_sec`).
        self.draws = draws if draws is not None else random.Random()  # noqa: S311 (not for security)
        self._seen: dict[RadioId, Recent[DuplicateKey]] = {}
        self._waits: list[_Wait] = []
        self.fill_in_wait = timedelta(seconds=fill_in_wait_sec)
        self.burst = Burst(BURST_MAX, BURST_WINDOW_SEC)
        self.counted: Signal[[RadioId]] = Signal("digipeater.counted")
        self.digi_log = DigiLog()
        self.filters = Filters()
        self.teller = RepeatTeller(self.digi_log, self._name)
        self.passer = Passer(
            radios,
            config,
            self._interlock,
            self.burst,
            self.counted,
            lambda: self.clock(),
            self.teller,
            self.filters,
            band,
            random.Random(),  # noqa: S311 (not for security; apart from the seeded pause)
        )
        self.tasks = TaskSet(log, "digipeater")  # pragma: no mutate

    async def start(self) -> None:
        """Start the timer for frames waiting on a radio."""
        self.tasks.spawn(every(TICK_SEC, self.tick, "the digipeater's wait"), "digipeater-wait")

    async def stop(self) -> None:
        """Stop the timer and drop waiting frames without counting them."""
        await self.tasks.cancel_all()
        self._waits.clear()
        self.passer.drop_waiting()

    def tick(self) -> None:
        """Send the Fill-in repeats whose wait is over, then the Passer's waiting frames."""
        now = self.clock()
        # A wait that began after now is dropped: the clock went back.
        due = [wait for wait in self._waits if wait.due <= now or wait.due - self.fill_in_wait > now]
        self._waits = [wait for wait in self._waits if wait not in due]
        for wait in due:
            if wait.due > now:
                continue
            radio = self._radios.get(wait.radio)
            if radio is None or digipeat_mode(radio) != FILL_IN or self._interlock.refused("digipeat") is not None:
                continue
            self._send(radio, wait.heard, wait.rep, wait.raw, wait.packet, now, again=True)
        self.passer.tick()

    def seen_on(self, radio: RadioId) -> Recent[DuplicateKey]:
        """The outgoing fast radio's table of packets heard or sent lately (a slow one's is the Passer's)."""
        return self._seen.setdefault(radio, Recent(DIGI_DUPLICATE_SEC))

    def rows(self) -> tuple[DigiRow, ...]:
        """The rows in force for the enabled radios."""
        return digi_rows(self._radios.enabled())

    def waiting(self) -> int:
        """Return how many Fill-in repeats wait on fast radios."""
        return len(self._waits)

    def on_packet(self, packet: Packet) -> None:
        """Note a packet for each row's duplicate check and repeat it if it asks for us."""
        if not packet.on_air:
            return
        came = FM_ID if packet.radio_id is None else packet.radio_id
        if packet.direction == "in":
            self._heard_again(came, packet)
        for row in self.rows():
            if row.heard == came and (radio := self._radios.get(row.sent)) is not None:
                self._row(radio, packet)
        self.passer.on_packet(packet)

    def _heard_again(self, radio: RadioId, packet: Packet) -> None:
        """Drop the Fill-in repeats of this packet that another station repeated while they waited."""
        key = duplicate_key(packet.source, packet.destination, packet.info)
        for wait in [w for w in self._waits if w.radio == radio and w.key == key and repeated_since(w.packet, packet)]:
            self._waits.remove(wait)
            self._filtered(radio, wait.heard, wait.packet, held("heard_again"), packet.heard_at)

    def _row(self, radio: AirRadio, packet: Packet) -> None:
        """Run the packet through one row, `radio` being its outgoing radio."""
        config = self._config()
        now = self.clock()
        slow = slow_channel(radio.limits)
        key = duplicate_key(packet.source, packet.destination, packet.info)
        twin = None if slow else duplicate(self.seen_on(radio.id), key, now)
        if not slow:
            self.seen_on(radio.id).note(key, now)
        if packet.direction != "in":
            return
        ours = own_call(config.station_call)
        if ours is None:
            self._interlock.refused("digipeat")
            return
        try:
            heard = ax25.decode(packet.raw)
        except ax25.Ax25Error:
            return
        mode = digipeat_mode(radio)
        own = calls_of(own_calls(config.station_call)) | {ours}
        if (
            ours_already(heard, own)
            or self._across(radio.id, heard, ours)
            or (rep := repeat_path(heard, ours, mode)) is None
        ):
            return
        if self._interlock.refused("digipeat"):
            return
        raw = spliced(packet.raw, heard, rep.frame)
        if slow:
            pause = self.pause_sec(ours, key, packet.heard_at)
            self.passer.offer_repeat(radio, heard, rep.frame, raw, packet, now, pause, rep.trapped)
            return
        if (why := self._stop(radio, heard, packet, twin, now)) is not None:
            self._filtered(radio.id, heard, packet, why, now)
        elif mode == FILL_IN and self.fill_in_wait > timedelta(0):
            self._waits.append(_Wait(radio.id, heard, rep, raw, packet, key, now + self.fill_in_wait))
        else:
            self._send(radio, heard, rep, raw, packet, now)

    def _across(self, radio: RadioId, heard: ax25.Frame, ours: tuple[str, int]) -> bool:
        """Whether the frame asks the gateway to cross: our call is its first unused hop, heard on a radio of it."""
        at = first_unused(heard)
        if at is None or (heard.path[at].call, heard.path[at].ssid) != ours:
            return False
        return any(row.heard == radio for row in rows_in_force(self._config(), self._radios.senders()))

    def _stop(
        self, radio: AirRadio, heard: ax25.Frame, packet: Packet, twin: Held | None, now: datetime
    ) -> Held | None:
        """Return what holds a packet on a fast radio before its radio's own limits, in the filters' order."""
        if from_internet(heard):
            return held("internet")
        if isinstance(packet.decoded, Undecoded):
            return held("unreadable")
        return twin or self.filters.check(radio.id, False, packet, now)

    def pause_sec(self, ours: tuple[str, int], key: DuplicateKey, heard_at: datetime) -> float:
        """Return the pause before a slow radio's repeat: 1 to REPEAT_SLOTS whole frame-times.

        Seeded by our call and the packet as heard, so that stations draw apart and a retry draws anew."""
        self.draws.seed(f"{ours[0]}-{ours[1]} {heard_at.isoformat()} {key!r}")
        return self.draws.randint(1, REPEAT_SLOTS) * FRAME_SEC

    def _send(
        self,
        radio: AirRadio,
        heard: ax25.Frame,
        rep: Repeat,
        raw: bytes,
        packet: Packet,
        now: datetime,
        again: bool = False,
    ) -> None:
        """Send a repeat on a fast radio unless it is unusable or its burst is full; `again` checks
        the filters again after a wait."""
        if not radio.usable:
            log.debug("not digipeating %s: %s", heard.tnc2(), radio.why_unusable())  # pragma: no mutate
            return
        why = self.filters.check(radio.id, False, packet, now) if again else None
        if why is None and self.burst.full(radio.id, now):
            why = held("burst")
        if why is not None:
            self._filtered(radio.id, heard, packet, why, now)
            return
        if not radio.send_frame(rep.frame, raw, packet.path_cut):
            log.warning("the digipeated frame of %s was not sent: the TNC would not take it", heard.source)
            return
        self.burst.take(radio.id, now)
        self.filters.sent(radio.id, packet, now)
        radio.stats.digipeated += 1
        radio.stats.digipeated_at = now
        self.teller.repeated(now, radio.id, packet, heard.path_text, rep.frame.path_text, rep.trapped)
        self.passer.sent_on(radio, rep.frame, raw, packet)

    def _filtered(self, radio: RadioId, heard: ax25.Frame, packet: Packet, why: Held, now: datetime) -> None:
        """Tell a packet a fast radio's digipeater left unsent, and count it held unless another did it."""
        found = self._radios.get(radio)
        if found is not None and why.code not in UNCOUNTED:
            found.stats.digipeat_held += 1
        self.teller.filtered(now, radio, radio, "", packet, heard.path_text, why)

    def _name(self, radio: RadioId) -> str:
        found = self._radios.get(radio)
        return found.name if found is not None else f"radio {radio}"
