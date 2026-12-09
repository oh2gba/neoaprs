"""The test air: whole NeoAPRS stations on a Packet air with digipeaters, links that lose frames or go
one way, and an HF air, all on one clock.

A link says who hears whom, per direction, with a share of frames lost (seeded) or the numbers of
the frames lost; a digipeater rewrites the path as the real ones do. `AirWorld.run` moves the one
clock in steps and lets every station act on each step before the next.
"""

import asyncio
import json
import random
from collections.abc import Callable, Collection
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path

from neoaprs import airpack, ax25, kiss
from neoaprs.route import parse_alias
from tests.support.clock import FixedClock
from tests.support.env import Env, until
from tests.support.fakemercury import FakeMercury
from tests.support.mercuryworld import FmAir, FmStation, World
from tests.support.patience import PATIENCE_SEC

PACKET_STEP_SEC = 1.0


def hf_frames(payload: bytes) -> list[ax25.Frame]:
    """The frames of what a Mercury station sent: one plain frame, or the packets of a packed one."""
    return [p.frame for p in airpack.unpack(payload)] if airpack.is_packed(payload) else [ax25.decode(payload)]


# The steps a station's messaging ticker (and with it its digipeater's) is given after each move of the clock
TICKS_PER_STEP = 2
# How often that ticker runs: the clock stands still between steps, so this sets only how long a step takes
STEP_TICK_SEC = 0.005


@dataclass
class Carried:
    """One frame from one node to another, and what became of it there."""

    at: datetime
    sender: str
    receiver: str
    text: str
    outcome: str  # heard, lost, collision


@dataclass
class Link:
    loss: float = 0.0
    lose: frozenset[int] = frozenset()  # the numbers (from 1) of the frames on this link that are lost
    count: int = 0


@dataclass
class Digipeater:
    """A digipeater of the Packet air: answers its call, WIDE1-1 (`fill_in`) and WIDEn-N up to
    `wide_max`; inserts its call before an alias it uses (as aprx does); drops a copy of a frame it
    repeated within `dupe_sec`, or that it heard at all within it when `notes_all`."""

    call: str
    fill_in: bool = True
    wide_max: int = 2
    preempt: bool = False
    notes_all: bool = False
    dead: bool = False
    dupe_sec: float = 30.0
    seen: dict[tuple[str, str, bytes], datetime] = field(default_factory=dict)

    @property
    def address(self) -> ax25.Address:
        return ax25.Address.parse(self.call)

    def _mine(self, hop: ax25.Address) -> bool:
        me = self.address
        return (hop.call, hop.ssid) == (me.call, me.ssid)

    def process(self, frame: ax25.Frame, now: datetime) -> ax25.Frame | None:
        """Return the frame as this digipeater sends it on, or None."""
        if self.dead or self._mine(frame.source):
            return None
        key = (str(frame.source), str(frame.destination), frame.info)
        before = self.seen.get(key)
        fresh = before is None or (now - before).total_seconds() >= self.dupe_sec
        if self.notes_all and fresh:
            self.seen[key] = now
        path = list(frame.path)
        if any(hop.repeated and self._mine(hop) for hop in path):
            return None
        unused = [i for i, hop in enumerate(path) if not hop.repeated]
        if not unused:
            return None
        at = unused[0]
        if self.preempt:
            at = next((i for i in unused if self._mine(path[i])), at)
        out = self._use(path, at)
        if out is None or not fresh:
            return None
        self.seen[key] = now
        return replace(frame, path=tuple(out))

    def _use(self, path: list[ax25.Address], at: int) -> list[ax25.Address] | None:
        hop = path[at]
        used = [replace(h, repeated=True) for h in path[:at]]
        if self._mine(hop):
            return [*used, replace(hop, repeated=True), *path[at + 1 :]]
        alias = parse_alias(str(replace(hop, repeated=False)))
        if alias is None or alias.prefix != "WIDE" or alias.n is None or not hop.ssid:
            return None
        if not ((alias.n == 1 and self.fill_in) or alias.n <= self.wide_max):
            return None
        left = hop.ssid - 1
        rest = replace(hop, ssid=left, repeated=left == 0)
        me = replace(self.address, repeated=True)
        if len(path) < ax25.MAX_PATH:
            return [*used, me, rest, *path[at + 1 :]]
        return [*used, rest, *path[at + 1 :]]


class PacketRadio(FmStation):
    """A station's Packet radio on the test air."""

    def __init__(self, air: "PacketAir", name: str) -> None:
        super().__init__(air)
        self.name = name
        self.fed = 0  # frames the air gave it


class PacketAir(FmAir):
    """The Packet air of the test air: stations and digipeaters, joined by links.

    With `frame_sec` a frame takes that long on the shared clock and two that overlap at a receiver
    are both lost there; the repeat of a digipeater follows the end of the frame it heard."""

    def __init__(self, clock: FixedClock, seed: int = 1, frame_sec: float = 0.0) -> None:
        super().__init__()
        self.clock = clock
        self.rng = random.Random(seed)
        self.frame_sec = frame_sec
        self.radios: dict[str, PacketRadio] = {}
        self.digis: dict[str, Digipeater] = {}
        self.links: dict[tuple[str, str], Link] = {}
        self.log: list[Carried] = []
        self._pending: list[tuple[datetime, int, str, bytes]] = []
        self._on_air: list[tuple[str, datetime, datetime]] = []
        self._seq = 0

    def station(self, name: str = "") -> PacketRadio:
        radio = PacketRadio(self, name)
        self.radios[name] = radio
        self.stations.append(radio)
        return radio

    def digipeater(self, call: str, **options: object) -> Digipeater:
        digi = Digipeater(call, **options)  # type: ignore[arg-type]
        self.digis[call] = digi
        return digi

    def link(self, a: str, b: str, loss: float = 0.0, *, one_way: bool = False, lose: Collection[int] = ()) -> None:
        """`b` hears `a` (and `a` hears `b` unless `one_way`), losing that share or those frames."""
        self.links[(a, b)] = Link(loss, frozenset(lose))
        if not one_way:
            self.links[(b, a)] = Link(loss, frozenset(lose))

    def cut(self, a: str, b: str) -> None:
        """`b` no longer hears `a`."""
        self.links.pop((a, b), None)

    def transmit(self, sender: object, payload: bytes) -> None:
        name = sender.name if isinstance(sender, PacketRadio) else str(sender)
        self.send(name, payload)

    def send(self, name: str, payload: bytes) -> None:
        now = self.clock()
        end = now + timedelta(seconds=self.frame_sec)
        self._on_air.append((name, now, end))
        self._schedule(end, f"heard:{name}", payload)
        self.flush()

    def _schedule(self, due: datetime, what: str, payload: bytes) -> None:
        self._seq += 1
        self._pending.append((due, self._seq, what, payload))

    def flush(self) -> None:
        """Hand on every frame whose time has come (`run` calls it after each move of the clock)."""
        while True:
            now = self.clock()
            due = sorted(p for p in self._pending if p[0] <= now)
            if not due:
                break
            item = due[0]
            self._pending.remove(item)
            _, _, what, payload = item
            kind, name = what.split(":", 1)
            if kind == "heard":
                self._arrive(name, payload, item[0])
            else:
                self.send(name, payload)
        self._on_air = [t for t in self._on_air if t[2] > self.clock() - timedelta(seconds=self.frame_sec + 1)]

    def _collides(self, sender: str, receiver: str, end: datetime) -> bool:
        start = end - timedelta(seconds=self.frame_sec)
        return self.frame_sec > 0 and any(
            other != sender and (other, receiver) in self.links and s < end and e > start
            for other, s, e in self._on_air
        )

    def _arrive(self, sender: str, payload: bytes, end: datetime) -> None:
        frame = ax25.decode(payload)
        text = frame.tnc2()
        for (source, receiver), link in list(self.links.items()):
            if source != sender:
                continue
            link.count += 1
            if link.count in link.lose or (link.loss and self.rng.random() < link.loss):
                self.log.append(Carried(end, sender, receiver, text, "lost"))
                continue
            if self._collides(sender, receiver, end):
                self.log.append(Carried(end, sender, receiver, text, "collision"))
                continue
            self.log.append(Carried(end, sender, receiver, text, "heard"))
            if receiver in self.radios:
                radio = self.radios[receiver]
                radio.fed += 1
                radio.feed(kiss.encode(payload))
            elif receiver in self.digis:
                out = self.digis[receiver].process(frame, end)
                if out is not None:
                    self._schedule(end, f"repeat:{receiver}", ax25.encode(out))

    def heard_by(self, name: str) -> list[str]:
        return [c.text for c in self.log if c.receiver == name and c.outcome == "heard"]


class AirWorld(World):
    """A World on the test air: one clock, the Packet air of `PacketAir`, the HF air with links too."""

    def __init__(self, tmp_path: Path, seed: int = 1, packet_frame_sec: float = 0.0, hf_frame_sec: float = 0.2) -> None:
        clock = FixedClock()
        super().__init__(tmp_path, frame_sec=hf_frame_sec, fm_air=PacketAir(clock, seed, packet_frame_sec), clock=clock)
        self.packet: PacketAir = self.fm_air  # type: ignore[assignment]
        self.rng = random.Random(seed)
        self.hf_links: dict[tuple[str, str], Link] = {}
        self.hf_log: list[Carried] = []
        self.air.lose = self._hf_lose
        self._ticks: dict[str, int] = {}
        self._ticked_now = asyncio.Event()

    async def add(
        self, call: str, lat: float = 60.17, lon: float = 24.94, fm: bool = False, hf: bool = True, **settings: str
    ) -> Env:
        e = await super().add(call, lat, lon, fm=fm, hf=hf, **settings)
        self._ticks[call] = 0
        e.ctl.messaging.tick_sec = STEP_TICK_SEC
        retries = e.ctl.messaging.retries
        tick = retries.tick

        def counted() -> None:
            tick()
            # The digipeater's waiting frames and the gateway's retries, on the air's clock
            e.ctl.digipeater.tick()
            self._ticks[call] += 1
            self._ticked_now.set()

        retries.tick = counted  # type: ignore[method-assign]
        return e

    def link(self, a: str, b: str, loss: float = 0.0, *, one_way: bool = False, lose: Collection[int] = ()) -> None:
        self.packet.link(a, b, loss, one_way=one_way, lose=lose)

    def hf_link(self, a: str, b: str, loss: float = 0.0, *, one_way: bool = False, lose: Collection[int] = ()) -> None:
        """On HF every station hears every other unless a link of the pair is set: then only by it."""
        self.hf_links[(a, b)] = Link(loss, frozenset(lose))
        if not one_way:
            self.hf_links[(b, a)] = Link(loss, frozenset(lose))

    def _hf_name(self, station: FakeMercury) -> str:
        return next((call for call, e in self.stations.items() if e.hf_radio is station), "not ours")

    def _hf_lose(self, sender: FakeMercury, receiver: FakeMercury, payload: bytes) -> bool:
        a, b = self._hf_name(sender), self._hf_name(receiver)
        text = " | ".join(f.tnc2() for f in hf_frames(payload))
        link = self.hf_links.get((a, b))
        pair_set = any(k[0] in (a, b) and k[1] in (a, b) for k in self.hf_links)
        lost = False
        if link is not None:
            link.count += 1
            lost = link.count in link.lose or (link.loss > 0 and self.rng.random() < link.loss)
        elif pair_set:
            lost = True
        self.hf_log.append(Carried(self.packet.clock(), a, b, text, "lost" if lost else "heard"))
        return lost

    def hf_sent_by(self, call: str) -> list[ax25.Frame]:
        station = self[call].hf_radio
        return [f for p in station.frames_in for f in hf_frames(p)] if station is not None else []

    def packet_sent_by(self, call: str) -> list[ax25.Frame]:
        radio = self[call].radio
        return [ax25.decode(p) for p in radio.frames_in] if isinstance(radio, PacketRadio) else []

    def _quiet_now(self) -> bool:
        if self.air.transmitting:
            return False
        for e in self.stations.values():
            if len(e.ctl.messaging.inbox.tasks):
                return False  # a message heard and acked is not yet kept
            radio = e.radio
            if isinstance(radio, PacketRadio):
                tnc = e.tnc
                if radio.bytes_heard != tnc.stats.bytes_out or radio.fed != tnc.stats.packets:
                    return False
            if e.hf_radio is not None:
                got = sum(len(hf_frames(p)) for _, other, p in self.air.delivered if other is e.hf_radio)
                if e.hf_radio.bytes_heard != e.hf.stats.bytes_out or got != e.hf.stats.packets or len(e.hf.door):
                    return False
        return True

    async def quiet(self) -> None:
        """Wait until every frame on its way is heard, every message heard is kept, and every station's ticker
        has run since."""
        while True:
            await until(self._quiet_now)
            await self._ticked(dict(self._ticks))
            if self._quiet_now():
                return

    async def _ticked(self, seen: dict[str, int]) -> None:
        """Wait, woken by each tick, until every station's ticker has run TICKS_PER_STEP times since `seen`."""
        while not all(self._ticks[c] >= seen[c] + TICKS_PER_STEP for c in seen):
            self._ticked_now.clear()
            await asyncio.wait_for(self._ticked_now.wait(), PATIENCE_SEC)

    async def run(
        self, seconds: float, step: float = PACKET_STEP_SEC, stop: Callable[[], object] | None = None
    ) -> bool:
        """Move the clock on by `seconds` in steps, letting everything act after each; stop early, and
        return True, once `stop` comes true."""
        await self.quiet()
        moved = 0.0
        while moved < seconds:
            if stop is not None and stop():
                return True
            self.clock.advance(step)  # type: ignore[union-attr]
            moved += step
            self.packet.flush()
            await self.quiet()
        return stop is not None and bool(stop())


def load_evening(path: Path) -> dict[str, object]:
    """Read a recorded evening (stations, digipeaters, links, sends) from a support file."""
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
