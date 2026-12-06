"""The HF side of the test air for the door's timing: stations on one frequency, one clock, each with the
daemon's own door (neoaprs.txdoor) and Mercury's busy hold (neoaprs.busyhold), a frame-time per frame.

A station senses another's frame from the instant it starts, unless the pair is `weak` (a signal its
detector does not see); a carrier of noise can be put on the air for a span. Pure code: no modem."""

import importlib
import random
from dataclasses import dataclass, field
from typing import Any

from neoaprs.busyhold import HoldBudget
from neoaprs.mercury import FRAME_SEC

STEP_SEC = 0.01


@dataclass
class Sent:
    station: str
    start: float
    end: float
    item: Any


@dataclass
class SimStation:
    name: str
    door: Any
    hold: HoldBudget = field(default_factory=HoldBudget)
    busy: bool = False


class HfSim:
    def __init__(self, names: list[str], frame_sec: float = FRAME_SEC, seed: int = 0) -> None:
        door = importlib.import_module("neoaprs.txdoor").TxDoor
        self.frame_sec = frame_sec
        self.now = 0.0
        self.stations = {
            name: SimStation(name, door(frame_sec, True, random.Random(f"{seed}/{name}"))) for name in names
        }
        self.sent: list[Sent] = []
        self.noise: list[tuple[float, float]] = []
        self.weak: set[tuple[str, str]] = set()  # (sender, listener) pairs not seen by the detector

    def put(self, station: str, item: Any, kind: str) -> None:
        self.stations[station].door.put(item, kind, self.now)

    def transmit(self, station: str, item: Any = "theirs") -> None:
        """A station that is not ours (no door) starts a frame now."""
        self.sent.append(Sent(station, self.now, self.now + self.frame_sec, item))

    def carrier(self, start: float, end: float) -> None:
        self.noise.append((start, end))

    def _busy_for(self, name: str) -> bool:
        on = any(
            s.start <= self.now < s.end for s in self.sent if s.station != name and (s.station, name) not in self.weak
        )
        return on or any(a <= self.now < b for a, b in self.noise)

    def run(self, seconds: float) -> None:
        end = self.now + seconds
        while self.now < end:
            for st in self.stations.values():
                busy = self._busy_for(st.name)
                if busy != st.busy:
                    st.hold.busy(busy, self.now)
                    st.busy = busy
                keyed = any(s.station == st.name and s.start <= self.now < s.end for s in self.sent)
                held = keyed or (busy and st.hold.holds(self.now))
                item = st.door.take(self.now, held)
                if item is not None:
                    self.sent.append(Sent(st.name, self.now, self.now + self.frame_sec, item))
            self.now = round(self.now + STEP_SEC, 6)

    def of(self, station: str) -> list[Sent]:
        return [s for s in self.sent if s.station == station]

    def collisions(self) -> int:
        return sum(
            1
            for i, a in enumerate(self.sent)
            for b in self.sent[i + 1 :]
            if a.station != b.station and a.start < b.end and b.start < a.end
        )
