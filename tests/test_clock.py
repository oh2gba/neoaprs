"""The clock (neoaprs/clock.py): every time is UTC and aware; a clock is a function so that a test
can hold it."""

import random
import sys
import time as time_module
from datetime import UTC, date, datetime, time, timedelta, timezone

import pytest


from neoaprs.clock import (
    AheadWatch,
    StepWatch,
    at,
    days,
    due_or_now,
    from_unix,
    iso,
    monotonic_of,
    since_boot,
    to_unix,
    utc,
    utcnow,
    wait_left,
)
from tests.support.clock import FixedClock


def reference(t: datetime | None) -> str | None:
    """iso as the plain conversion and strftime write it."""
    if t is None:
        return None
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_utcnow_is_aware_and_utc() -> None:
    now = utcnow()
    assert now.tzinfo is UTC and abs((datetime.now(tz=UTC) - now).total_seconds()) < 5


def test_iso_writes_what_the_conversion_and_strftime_write() -> None:
    rng = random.Random(11)
    zones = [UTC, timezone(timedelta(hours=2)), timezone(timedelta(hours=-5, minutes=-30)), timezone(timedelta(0))]
    for _ in range(2000):
        t = from_unix(rng.uniform(-2e9, 4.2e9)).replace(microsecond=rng.choice((0, 1, 999999, rng.randrange(1000000))))
        t = t.astimezone(rng.choice(zones))
        assert iso(t) == reference(t), t
    assert iso(None) is None


def test_iso_at_the_edges() -> None:
    assert iso(utc(2026, 10, 21, 18, 5, 0)) == "2026-10-21T18:05:00Z"
    assert iso(from_unix(0)) == "1970-01-01T00:00:00Z"
    # the fraction is cut, not rounded
    assert iso(datetime(2026, 10, 9, 18, 5, 59, 999999, tzinfo=UTC)) == "2026-10-09T18:05:59Z"
    assert iso(datetime(2026, 10, 9, 23, 30, tzinfo=timezone(timedelta(hours=-3)))) == "2026-10-10T02:30:00Z"
    for t in (
        datetime(5, 1, 1, tzinfo=UTC),
        datetime(999, 12, 31, 23, 59, 59, tzinfo=UTC),
        datetime(1000, 1, 1, tzinfo=UTC),
        datetime(9999, 12, 31, 23, 59, 59, tzinfo=UTC),
    ):
        assert iso(t) == reference(t)


def test_unix_seconds_round_trip() -> None:
    t = utc(2026, 10, 21, 12, 30, 15)
    assert to_unix(t) == 1792585815 and from_unix(to_unix(t)) == t


def test_the_small_helpers() -> None:
    assert at(date(2026, 10, 21), time(18, 5)) == utc(2026, 10, 21, 18, 5)
    assert days(2) == timedelta(days=2)


def test_the_fixed_clock_stands_still_until_it_is_moved() -> None:
    clock = FixedClock()
    first = clock()
    assert clock() == first
    clock.advance(90)
    assert (clock() - first).total_seconds() == 90.0
    clock.set(utc(2030, 1, 1))
    assert clock() == utc(2030, 1, 1)


def test_the_system_monotonic_time_of_the_step_watch_counts_time_asleep() -> None:
    # time.monotonic stands while the machine sleeps on Linux: a night asleep would look like a step
    if sys.platform != "linux":
        pytest.skip("CLOCK_BOOTTIME is Linux's")
    boot = time_module.clock_gettime(time_module.CLOCK_BOOTTIME)
    assert monotonic_of(utcnow) is since_boot and abs(since_boot() - boot) < 1


def test_the_step_watch_tells_a_step_either_way_and_only_beyond_the_monotonic_time() -> None:
    clock = FixedClock()
    watch = StepWatch()
    assert watch.moved(clock) == timedelta(0)
    clock.advance(600)
    assert watch.moved(clock) == timedelta(0), "time passing is no step"
    clock.step(3600)
    assert watch.moved(clock) == timedelta(hours=1)
    clock.step(-7200)
    assert watch.moved(clock) == timedelta(hours=-2)
    clock.step(-3600)
    assert watch.forward(clock) == timedelta(0), "forward tells a step forward alone"
    clock.step(2)
    assert watch.moved(clock) == timedelta(0), "a step under a few seconds is none"


def test_a_clock_a_month_ahead_of_the_newest_stored_time_at_the_first_look_is_held_to_a_day_after_it() -> None:
    watch = AheadWatch(timedelta(hours=24), timedelta(hours=12))
    newest, now = utc(2026, 11, 1), utc(2026, 12, 1)
    assert watch.fresh
    assert watch.cut_from(now, 100.0, newest) == (newest + timedelta(hours=24), True)
    assert not watch.fresh
    assert watch.cut_from(now + timedelta(hours=6), 100.0 + 6 * 3600, None) == (newest + timedelta(hours=30), True)
    later = now + timedelta(hours=12)
    assert watch.cut_from(later, 100.0 + 12 * 3600, None) == (later, False)


def test_a_clock_within_a_day_of_the_newest_stored_time_or_behind_it_is_taken() -> None:
    watch = AheadWatch(timedelta(hours=24), timedelta(hours=12))
    newest = utc(2026, 12, 1)
    assert watch.cut_from(newest + timedelta(hours=20), 0.0, newest) == (newest + timedelta(hours=20), False)
    assert watch.cut_from(newest - timedelta(days=3), 60.0, None) == (newest - timedelta(days=3), False)


def test_a_due_time_further_ahead_than_its_longest_wait_is_now_and_a_wait_from_the_future_is_none() -> None:
    now = utc(2026, 12, 1, 12)
    assert due_or_now(now + timedelta(minutes=20), now, timedelta(minutes=20)) == now + timedelta(minutes=20)
    assert due_or_now(now + timedelta(hours=3), now, timedelta(minutes=20)) == now
    assert wait_left(None, now, 60) == 0.0
    assert wait_left(now - timedelta(seconds=45), now, 60) == 15.0
    assert wait_left(now + timedelta(hours=3), now, 60) <= 0.0
