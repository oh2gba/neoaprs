"""The busy episodes of two stations' logs of 29 November 2026, replayed through `HoldBudget`.

The fixtures were made once from the logs, on that day only: for each line "Mercury: the channel was busy for N s"
a `busy` at the line's time minus N with the value N; for each "Mercury frame heard from" a `heard`; for each
"message N to X is kept: ... on the Mercury radio" a `due`; the times in seconds from the first event, sorted.
"""

import math
from pathlib import Path

import pytest

from neoaprs.busyhold import HoldBudget
from neoaprs.mercury import BUSY_FLOOR_SEC
from tests.support.busymodel import Figures, read, replay

FIXTURES = Path(__file__).parent / "fixtures"


def figures(name: str, budget: HoldBudget | None = None) -> Figures:
    return replay(read(FIXTURES / f"busy-29nov-{name}.txt"), budget or HoldBudget())


@pytest.mark.parametrize(
    ("name", "episodes", "minutes", "over_20"),
    [("station", 346, 92.0, 85), ("hg7whd", 274, 70.1, 84)],
)
def test_the_fixtures_hold_the_days_episodes(name: str, episodes: int, minutes: float, over_20: int) -> None:
    events = read(FIXTURES / f"busy-29nov-{name}.txt")
    assert len(events.busy) == episodes
    assert sum(length for _, length in events.busy) / 60 == pytest.approx(minutes, abs=0.05)
    assert sum(1 for _, length in events.busy if length > 20) == over_20


@pytest.mark.parametrize(("name", "minutes", "long_holds"), [("station", 48.6, 104), ("hg7whd", 46.2, 117)])
def test_the_old_hold_of_20_s_each_gives_the_days_figures(name: str, minutes: float, long_holds: int) -> None:
    today = figures(name, HoldBudget(floor_sec=0.0, cap_sec=20.0, budget_sec=math.inf))
    assert round(today.held_min, 1) == minutes and today.long_holds == long_holds


@pytest.mark.parametrize(
    ("name", "minutes", "long_holds", "late", "late_sec", "frames_cut"),
    [("station", 27.7, 37, 4, 26, 46), ("hg7whd", 29.2, 72, 3, 9, 4)],
)
def test_the_floor_the_cap_and_the_chains_budget_give_the_v2_figures(
    name: str, minutes: float, long_holds: int, late: int, late_sec: int, frames_cut: int
) -> None:
    v2 = figures(name)
    assert v2.held_min == pytest.approx(minutes, rel=0.01)
    assert (v2.long_holds, v2.late, round(v2.late_sec), v2.frames_cut) == (long_holds, late, late_sec, frames_cut)
    events = read(FIXTURES / f"busy-29nov-{name}.txt")
    assert all(h >= min(length, BUSY_FLOOR_SEC) for (_, length), h in zip(events.busy, v2.held, strict=True)), (
        "every BUSY holds a frame's length, or all of itself if shorter"
    )
    assert max(v2.held) <= 12.0
