"""Replay the busy episodes of a station's log through `HoldBudget` and give what the radio was held.

A fixture line is `seconds-from-start kind value`: `busy` (value: its length in s, the time is its start),
`heard` (a Mercury frame decoded) or `due` (a message kept for the Mercury radio: its first attempt).
"""

from dataclasses import dataclass
from pathlib import Path

from neoaprs.busyhold import HoldBudget

FRAME_SIZED_SEC = (3.0, 6.5)
LONG_HOLD_SEC = 10.0
LATE_SEC = 2.0


@dataclass(frozen=True)
class Events:
    busy: list[tuple[float, float]]
    heard: list[float]
    due: list[float]


@dataclass(frozen=True)
class Figures:
    held_min: float
    long_holds: int
    late: int
    late_sec: float
    frames_cut: int
    held: list[float]


def read(path: Path) -> Events:
    busy: list[tuple[float, float]] = []
    heard: list[float] = []
    due: list[float] = []
    for line in path.read_text().splitlines():
        at, kind, value = line.split()
        if kind == "busy":
            busy.append((float(at), float(value)))
        elif kind == "heard":
            heard.append(float(at))
        elif kind == "due":
            due.append(float(at))
        else:
            raise ValueError(f"unknown kind {kind!r}")
    return Events(busy, heard, due)


def replay(events: Events, budget: HoldBudget) -> Figures:
    """Drive `budget` by the transitions and decodes in time order; each BUSY holds what it allows at its start."""
    # At one time a BUSY's end comes before a decode and a decode before a BUSY's start.
    timeline = sorted(
        [(start, 2, i) for i, (start, _) in enumerate(events.busy)]
        + [(start + length, 0, i) for i, (start, length) in enumerate(events.busy)]
        + [(at, 1, -1) for at in events.heard]
    )
    held = [0.0] * len(events.busy)
    for at, what, i in timeline:
        if what == 2:
            budget.busy(True, at)
            held[i] = min(events.busy[i][1], budget.allowed_sec)
        elif what == 0:
            budget.busy(False, at)
        else:
            budget.heard(at)
    delays = [_delay(events.busy, held, at) for at in events.due]
    late = [d for d in delays if d >= LATE_SEC]
    low, high = FRAME_SIZED_SEC
    return Figures(
        held_min=sum(held) / 60,
        long_holds=sum(1 for h in held if h >= LONG_HOLD_SEC),
        late=len(late),
        late_sec=sum(late),
        frames_cut=sum(
            1 for (_, length), h in zip(events.busy, held, strict=True) if low <= length <= high and h < length
        ),
        held=held,
    )


def _delay(busy: list[tuple[float, float]], held: list[float], at: float) -> float:
    """Return how long a frame due at `at` waits: until the end of the hold of the BUSY that covers it."""
    for (start, _), h in zip(busy, held, strict=True):
        if start <= at < start + h:
            return start + h - at
    return 0.0
