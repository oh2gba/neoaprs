"""Time, always UTC and always aware. A clock is a function so that tests can set the time."""

import sys
import time as _time
from datetime import UTC, date, datetime, time, timedelta
from typing import Callable

Clock = Callable[[], datetime]
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
# a clock that moves this much more than the monotonic time between two looks was stepped
STEP_SEC = 5.0


def utcnow() -> datetime:
    return datetime.now(tz=UTC)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, second, tzinfo=UTC)


def at(d: date, t: time) -> datetime:
    return datetime.combine(d, t, tzinfo=UTC)


def from_unix(seconds: float) -> datetime:
    # Not fromtimestamp: on Windows it rejects times before 1970 and beyond year 3000.
    return _EPOCH + timedelta(seconds=seconds)


def to_unix(t: datetime) -> int:
    return int(t.timestamp())


def iso(t: datetime | None) -> str | None:
    """Return the time for the page as 2026-10-09T18:05:00Z, or None."""
    if t is None:
        return None
    # Fast path: isoformat is much quicker than strftime.
    if t.tzinfo is UTC and t.year >= 1000:
        return t.isoformat(timespec="seconds")[:-6] + "Z"
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def days(n: int) -> timedelta:
    return timedelta(days=n)


def due_or_now(due: datetime, now: datetime, longest: timedelta) -> datetime:
    """Return `due`, or `now` when it is further ahead than `longest`, the longest wait it can follow: it was
    planned before the clock was set back."""
    return now if due - now > longest else due


def wait_left(before: datetime | None, now: datetime, every_sec: float) -> float:
    """Return the seconds left of a wait of `every_sec` from `before`, zero or less when none is left."""
    if before is None:
        return 0.0
    every = timedelta(seconds=every_sec)
    return (due_or_now(before + every, now, every) - now).total_seconds()


def since_boot() -> float:
    """Return monotonic seconds that count time asleep too, where the system has them (Linux)."""
    if sys.platform == "linux":
        return _time.clock_gettime(_time.CLOCK_BOOTTIME)
    else:
        return _time.monotonic()


def monotonic_of(clock: Clock) -> Callable[[], float]:
    """Return the monotonic seconds that go with `clock`: its own if it keeps them (a test's), else the system's."""
    own = getattr(clock, "monotonic", None)
    return own if callable(own) else since_boot


class StepWatch:
    """Tells how far the clock was stepped between two looks, beyond the monotonic time."""

    def __init__(self) -> None:
        self._last: tuple[datetime, float] | None = None

    def moved(self, clock: Clock) -> timedelta:
        """Return the step since the last look, forward or back, or zero when it is under STEP_SEC (the first look too)."""
        # both read here, together: a time read before a wait would look like a step
        now, mono = clock(), monotonic_of(clock)()
        last, self._last = self._last, (now, mono)
        if last is None:
            return timedelta(0)
        step = now - last[0] - timedelta(seconds=mono - last[1])
        return step if abs(step) > timedelta(seconds=STEP_SEC) else timedelta(0)

    def forward(self, clock: Clock) -> timedelta:
        """Return the step forward since the last look, or zero."""
        step = self.moved(clock)
        return step if step > timedelta(0) else timedelta(0)


class AheadWatch:
    """The time to cut old rows from: the clock, unless it is further ahead than `ahead` of the newest stored time
    plus the monotonic time since the first look; then that bound, until the clock has stayed so far ahead for
    `trust`, when it is believed."""

    def __init__(self, ahead: timedelta, trust: timedelta) -> None:
        self._ahead, self._trust = ahead, trust
        self._base: tuple[datetime, float] | None = None
        self._ahead_since: float | None = None

    @property
    def fresh(self) -> bool:
        """Whether the first look is still to come: only it needs the newest stored time."""
        return self._base is None

    def cut_from(self, now: datetime, mono: float, newest: datetime | None) -> tuple[datetime, bool]:
        """Return the time to cut from and whether it is held back from `now`."""
        if self._base is None:
            self._base = (now if newest is None else min(now, newest), mono)
        bound = self._base[0] + timedelta(seconds=mono - self._base[1]) + self._ahead
        if now <= bound:
            self._ahead_since = None
            return now, False
        if self._ahead_since is None:
            self._ahead_since = mono
        if mono - self._ahead_since >= self._trust.total_seconds():
            self._base, self._ahead_since = (now, mono), None
            return now, False
        return bound, True
