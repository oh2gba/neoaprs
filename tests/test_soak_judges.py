"""The soak's judges (tests/support/soak.py) against a planted fault of each kind, on a week of
hours made here in a moment: a week that holds level passes, and each fault fails it by its own
measure. Where the measure is cheap it is the real one of this process (open files, tasks, a
database's oldest row, the log)."""

import asyncio
import logging
import random
import sqlite3
import sys
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest

from neoaprs.clock import utc
from tests.support import soak

START = utc(2026, 11, 2)
PACKETS_AN_HOUR = 600


def level_week(change: Callable[[int, soak.Hour], None] = lambda hour, h: None) -> list[soak.Hour]:
    """A week of a daemon that holds level, with the noise a soak here showed: the resident memory
    up and down by some megabytes, the objects by hundreds, a task or a socket coming and going."""
    rng = random.Random(1)
    hours = []
    for hour in range(soak.HOURS):
        h = soak.Hour(
            hour=hour,
            rss_kib=160_000 + rng.randrange(-6_000, 6_000) + min(hour, 30) * 400,
            fds=31 + rng.randrange(0, 2),
            sockets=17 + rng.randrange(0, 2),
            threads=4,
            tasks=50 + rng.randrange(-2, 3),
            db_bytes=40_000_000 + rng.randrange(-5_000_000, 5_000_000),
            objects={"builtins.dict": 90_000 + rng.randrange(-800, 800), "neoaprs.packet.Packet": 2_000},
            rows={"packet": 46_000 + rng.randrange(-4_000, 4_000), "station": 1_070},
            oldest={"packet": 24 + hour % 6, "station": 24 + hour % 6},
            lines={"DEBUG": 285 + rng.randrange(-5, 5), "INFO": 1_700 + rng.randrange(-30, 30)},
        )
        change(hour, h)
        hours.append(h)
    return hours


RULES = [soak.WarningRule("neoaprs.beacon: no beacon: the receiver has no position fix yet", 4, "at the start")]
BOUNDS = {"packet": 30.0, "station": 30.0}


def judged(hours: list[soak.Hour]) -> list[str]:
    return [
        *soak.errors(hours),
        *soak.warned_too_often(hours, RULES),
        *soak.over_bounds(hours, BOUNDS),
        *soak.grown(hours),
    ]


def test_a_week_that_holds_level_passes_with_its_warning_at_the_start() -> None:
    hours = level_week()
    hours[0].warnings = {RULES[0].starts: 4}
    assert judged(hours) == []


def test_a_list_that_grows_by_one_for_each_packet_is_found_by_its_objects() -> None:
    def kept(hour: int, h: soak.Hour) -> None:
        h.objects["builtins.tuple"] = 5_000 + PACKETS_AN_HOUR * hour
        h.rss_kib += hour * PACKETS_AN_HOUR // 10

    assert [f for f in judged(level_week(kept)) if f.startswith("objects builtins.tuple rose by")], judged(
        level_week(kept)
    )


@pytest.mark.skipif(sys.platform != "linux", reason="the open files are read from /proc")
def test_a_file_left_open_each_hour_is_found_by_the_open_files_of_this_process(tmp_path: Path) -> None:
    left = []
    week = level_week()
    try:
        for h in week:
            left.append(open(tmp_path / f"{h.hour}.txt", "w", encoding="utf-8"))  # noqa: SIM115
            h.fds, h.sockets = soak.open_files()
    finally:
        for f in left:
            f.close()
    found = judged(week)
    assert [f for f in found if f.startswith("fds rose by 119 ")] and not [
        f for f in found if f.startswith("sockets")
    ], found


async def test_a_task_never_awaited_each_hour_is_found_by_the_tasks_of_the_loop() -> None:
    stuck = asyncio.Event()
    left = []
    week = level_week()
    try:
        for h in week:
            left.append(asyncio.ensure_future(stuck.wait()))
            h.tasks = len(asyncio.all_tasks())
    finally:
        for t in left:
            t.cancel()
        await asyncio.gather(*left, return_exceptions=True)
    assert [f for f in judged(week) if f.startswith("tasks rose by 119 ")], judged(week)


def test_a_table_never_pruned_is_found_by_its_oldest_row_and_its_rows(tmp_path: Path) -> None:
    path = tmp_path / "neoaprs.sqlite"
    db = sqlite3.connect(path)
    db.execute("PRAGMA synchronous = OFF")
    db.execute("CREATE TABLE packet (id INTEGER PRIMARY KEY, heard_at TEXT)")
    db.execute("CREATE TABLE station (call TEXT PRIMARY KEY, last_heard TEXT)")
    db.execute("CREATE TABLE weather (station TEXT, at TEXT)")
    week = level_week()
    for h in week:
        now = START + timedelta(hours=h.hour)
        stamp = now.strftime("%Y-%m-%dT%H:%M:%S.000000Z")
        db.executemany("INSERT INTO packet (heard_at) VALUES (?)", [(stamp,)] * 10)
        db.execute("INSERT OR REPLACE INTO station VALUES ('OH2GBA', ?)", (stamp,))
        db.execute("INSERT OR REPLACE INTO station VALUES (?, ?)", (f"OH{h.hour % 20}X", stamp))
        db.commit()
        h.rows = soak.table_rows(path)
        h.oldest = soak.oldest_rows(path, now, "OH2GBA")
    db.close()
    found = judged(week)
    assert [f for f in found if f.startswith("table packet held a row 167.0 hours old at hour 167")], found
    assert [f for f in found if f.startswith("rows packet rose by")] and not [
        f for f in found if f.startswith("table station")
    ], found


def test_a_warning_each_minute_and_an_error_once_are_found_in_the_log() -> None:
    tally = soak.LogTally()
    log = logging.getLogger("neoaprs.planted")
    log.addHandler(tally)
    log.propagate = False
    week = level_week()
    try:
        for h in week:
            for minute in range(60):
                log.warning("the radio %d is down (%d)", 3, minute)
            if h.hour == 100:
                log.error("planted")
            h.lines, h.warnings, h.errors = tally.take()
    finally:
        log.removeHandler(tally)
        log.propagate = True
    found = judged(week)
    assert found[0] == "an ERROR, 1 times: neoaprs.planted: planted", found
    assert "day 1: a WARNING no rule allows, 1440 times: neoaprs.planted: the radio N is down (N)" in found, found
    assert len([f for f in found if "no rule allows" in f]) == 7, "one line for each day"


def test_a_warning_of_its_rule_that_comes_more_often_than_the_rule_allows_is_found() -> None:
    week = level_week()
    for h in week[48:]:
        h.warnings = {RULES[0].starts: 1}
    found = judged(week)
    assert found and all(f.endswith(f"(its rule: 4 a day): {RULES[0].starts}") for f in found), found
