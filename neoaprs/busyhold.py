"""How long each BUSY of the channel holds our frames: a floor of one frame, a cap, and a budget per chain.

Driven only by the channel's busy transitions and by frames decoded, with their monotonic times.
"""

import math

from .mercury import BUSY_CHAIN_GAP_SEC, BUSY_FLOOR_SEC, BUSY_HOLD_MAX_SEC


class HoldBudget:
    """A BUSY holds `min(its length, cap, floor + what is left of its chain's budget)`.

    A BUSY that begins within `gap_sec` of the end of the one before belongs to its chain; a decoded frame ends the chain.
    """

    def __init__(
        self,
        floor_sec: float = BUSY_FLOOR_SEC,
        cap_sec: float = BUSY_HOLD_MAX_SEC,
        budget_sec: float = BUSY_HOLD_MAX_SEC,
        gap_sec: float = BUSY_CHAIN_GAP_SEC,
    ) -> None:
        self.floor_sec, self.cap_sec, self.budget_sec, self.gap_sec = floor_sec, cap_sec, budget_sec, gap_sec
        self.used_sec = 0.0
        self.started_at: float | None = None
        self.allowed_sec = 0.0
        self._ended_at = -math.inf
        self._decoded = False

    @property
    def left_sec(self) -> float:
        """What is left of the chain's budget."""
        return max(0.0, self.budget_sec - self.used_sec)

    def busy(self, on: bool, now: float) -> None:
        """Take a transition of the channel's busy state; a repeated state changes nothing."""
        if on and self.started_at is None:
            if now - self._ended_at > self.gap_sec:
                self.used_sec = 0.0
            self.started_at, self._decoded = now, False
            self.allowed_sec = min(self.cap_sec, self.floor_sec + self.left_sec)
        elif not on and self.started_at is not None:
            held = min(now - self.started_at, self.allowed_sec)
            self.used_sec += max(0.0, held - self.floor_sec)
            self.started_at, self._ended_at = None, now
            if self._decoded:
                self.used_sec = 0.0

    def heard(self, now: float) -> None:
        """Take a decoded frame: the chain ends with the BUSY it came in, or at once if the channel is clear."""
        if self.started_at is None:
            self.used_sec = 0.0
        else:
            self._decoded = True

    def holds(self, now: float) -> bool:
        """Whether a BUSY is under way and still holds our frames."""
        return self.started_at is not None and now - self.started_at < self.allowed_sec
