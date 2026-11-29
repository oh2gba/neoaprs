"""The hold of our frames on a busy channel: a floor of one frame, a cap, and a budget per chain of busy."""

import logging
import time
from pathlib import Path

import pytest

from neoaprs.busyhold import HoldBudget
from neoaprs.mercury import BUSY_CHAIN_GAP_SEC, BUSY_FLOOR_SEC, BUSY_HOLD_MAX_SEC, FRAME_SEC
from neoaprs.mercurychannel import CHANNEL_BUSY
from neoaprs.mercurymodem import Mercury


def held(budget: HoldBudget, start: float, length: float) -> float:
    """Run one BUSY from `start` for `length` s and return how long it held our frames."""
    budget.busy(True, start)
    allowed = budget.allowed_sec
    holds = [budget.holds(start + t / 10) for t in range(int(length * 10))]
    budget.busy(False, start + length)
    assert not budget.holds(start + length), "a clear channel holds nothing"
    assert holds == [t / 10 < min(length, allowed) for t in range(int(length * 10))], (
        "it holds from its start, then not"
    )
    return min(length, allowed)


def spent(budget: HoldBudget) -> float:
    """Spend the chain's budget with two long BUSYs; return the end of the second."""
    assert held(budget, 0.0, 60.0) == BUSY_HOLD_MAX_SEC, "the floor and 7.5 s of the budget"
    assert held(budget, 70.0, 60.0) == BUSY_FLOOR_SEC + 4.5, "the floor and the rest"
    assert budget.left_sec == 0.0
    return 130.0


def test_the_numbers() -> None:
    assert BUSY_FLOOR_SEC == FRAME_SEC + 0.7 == 4.5
    assert BUSY_HOLD_MAX_SEC == 12.0 and BUSY_CHAIN_GAP_SEC == 30.0


def test_one_busy_of_20_s_holds_12_s() -> None:
    assert held(HoldBudget(), 100.0, 20.0) == 12.0


def test_a_busy_of_3_s_right_after_a_spent_chain_holds_its_3_s() -> None:
    budget = HoldBudget()
    end = spent(budget)
    assert budget.left_sec == 0.0
    assert held(budget, end + 1.0, 3.0) == 3.0, "the floor is never cut by the budget"


def test_a_busy_of_8_s_right_after_a_spent_chain_holds_4_5_s() -> None:
    budget = HoldBudget()
    end = spent(budget)
    assert held(budget, end + 1.0, 8.0) == BUSY_FLOOR_SEC
    assert budget.left_sec == 0.0, "the floor is never taken from the budget"


def test_the_time_beyond_the_floor_is_shared_by_the_chain() -> None:
    budget = HoldBudget()
    assert held(budget, 0.0, 10.0) == 10.0
    assert budget.left_sec == 12.0 - (10.0 - BUSY_FLOOR_SEC)
    assert held(budget, 20.0, 20.0) == BUSY_FLOOR_SEC + 12.0 - 5.5
    assert held(budget, 60.0, 20.0) == BUSY_FLOOR_SEC


def test_the_budget_is_back_31_s_after_the_end_of_the_last_busy() -> None:
    budget = HoldBudget()
    end = spent(budget)
    assert held(budget, end + 29.0, 20.0) == BUSY_FLOOR_SEC, "29 s later: the same chain"
    assert held(budget, end + 29.0 + 20.0 + 31.0, 20.0) == 12.0, "31 s later: a new chain"


def test_a_decode_ends_the_chain() -> None:
    budget = HoldBudget()
    budget.busy(True, 0.0)
    budget.heard(5.0)
    assert budget.holds(11.9), "the BUSY it came in keeps its own hold"
    budget.busy(False, 60.0)
    assert held(budget, 61.0, 20.0) == 12.0, "the next BUSY starts with the whole budget"
    end = 61.0 + 20.0
    budget.heard(end + 2.0)
    assert held(budget, end + 4.0, 20.0) == 12.0, "a frame decoded on a clear channel ends the chain too"


def test_a_decode_inside_a_busy_never_lengthens_its_hold_beyond_12_s() -> None:
    budget = HoldBudget()
    budget.busy(True, 0.0)
    for at in (1.0, 6.0, 11.0, 11.9, 30.0):
        budget.heard(at)
    assert budget.holds(11.9) and not budget.holds(12.0) and not budget.holds(40.0)
    budget = HoldBudget()
    end = spent(budget)
    budget.busy(True, end + 1.0)
    budget.heard(end + 2.0)
    assert not budget.holds(end + 1.0 + BUSY_FLOOR_SEC), "a spent chain's BUSY keeps its floor only"


def test_only_transitions_drive_it_so_polling_changes_nothing() -> None:
    budget = HoldBudget()
    budget.busy(True, 0.0)
    for i in range(1000):
        assert budget.holds(i * 0.01)
    for i in range(1000):
        budget.busy(True, 5.0 + i * 0.001)
    assert budget.started_at == 0.0 and budget.used_sec == 0.0
    budget.busy(False, 20.0)
    for i in range(1000):
        budget.busy(False, 20.0 + i * 0.001)
        assert not budget.holds(20.0 + i * 0.001)
    assert budget.used_sec == 12.0 - BUSY_FLOOR_SEC


# ---- the Mercury modem's channel


def spent_mercury(ended_at: float) -> Mercury:
    """A Mercury whose chain of busy (by its own detector) was spent and ended at `ended_at`."""
    m = Mercury(Path("."))
    start = ended_at - 130.0
    for on, at in ((True, start), (False, start + 60.0), (True, start + 70.0), (False, ended_at)):
        m._on_busy(on, at)
    assert m._hold.left_sec == 0.0
    return m


def test_a_busy_after_a_spent_chain_holds_a_frame_and_a_frame_decoded_gives_the_whole_budget_back(
    caplog: pytest.LogCaptureFixture,
) -> None:
    now = time.monotonic()
    m = spent_mercury(now - 10.0)
    m._on_busy(True, now - 6.0)
    assert m.busy and m.hold() == "" and not m.busy_holds, "6 s into it, beyond the floor: our frames go"
    m = spent_mercury(now - 10.0)
    m._on_busy(True, now - 1.0)
    assert m.hold() == CHANNEL_BUSY and m.busy_holds, "within the floor: they wait"
    m = spent_mercury(now - 10.0)
    m.take_reading()
    m._on_busy(True, now - 6.0)
    assert m.hold() == CHANNEL_BUSY, "a frame was decoded: the chain is new"
    with caplog.at_level(logging.INFO, "neoaprs.mercury"):
        m = spent_mercury(time.monotonic() - 10.0)
    assert "(our frames were held for the first 9 s)" in caplog.text, "the second BUSY of the chain"


def test_the_line_of_a_cleared_busy_says_how_wide_the_signal_was(caplog: pytest.LogCaptureFixture) -> None:
    m = Mercury(Path("."))
    now = time.monotonic()
    with caplog.at_level(logging.INFO, "neoaprs.mercury"):
        m.auto_busy(True, now)
        m.auto_busy(False, now + 3.8, width=4)
    assert "Mercury: the channel was busy for 3.8 s (by the spectrum) (4 bands wide)" in caplog.text
