"""The soak's record and its judges (tests/test_soak.py): what a daemon holds, measured each
simulated hour, and the rules that say a measure grew without bound.

A measure is flat when its least-squares line over the judged days (the last five, after a warm-up
of two) rises less than its margin over those days. The margins are what three soaks here rose at
the most, with room (docs/development.md, "The soak"). A WARNING may come at most as often as its
rule says, an ERROR never, and a table pruned by age never holds a row older than its bound.
"""

import gc
import json
import re
import logging
import os
import mmap
import sqlite3
import threading
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

WARMUP_HOURS = 2 * 24
JUDGED_HOURS = 5 * 24
HOURS = WARMUP_HOURS + JUDGED_HOURS
# The most each measure may rise over the judged days by its line (and the floor of the margin of a
# type of object, a table and a log level)
MARGINS: dict[str, float] = {
    "rss_kib": 32 * 1024,
    "fds": 4,
    "sockets": 4,
    "threads": 2,
    "tasks": 8,
    "db_bytes": 8 * 1024 * 1024,  # the file and its log rise and fall by some 6 MB between prunes
}
OBJECTS_MARGIN = 6_000  # objects of one type
TOP_TYPES = 40  # the types kept in the record: the most numerous at each hour
ROWS_MARGIN = 500  # rows of a table, or a twentieth of what it holds
ROWS_SHARE = 0.05
LINES_MARGIN = 200  # log lines of a level in an hour


@dataclass
class Hour:
    """What the daemon held at the end of a simulated hour, and what its log said in the hour."""

    hour: int
    rss_kib: int = 0
    fds: int = 0
    sockets: int = 0
    threads: int = 0
    tasks: int = 0
    db_bytes: int = 0
    objects: dict[str, int] = field(default_factory=dict)
    rows: dict[str, int] = field(default_factory=dict)
    # hours since the oldest row of each table that is pruned by its age
    oldest: dict[str, float] = field(default_factory=dict)
    lines: dict[str, int] = field(default_factory=dict)  # log lines of each level in the hour
    warnings: dict[str, int] = field(default_factory=dict)  # each WARNING's text (its template) in the hour
    errors: dict[str, int] = field(default_factory=dict)


NUMBER = re.compile(r"\d+")  # a WARNING's numbers: the same warning whatever they are


class LogTally(logging.Handler):
    """Counts the log's lines by level, and the WARNING and ERROR lines by their text, since the
    last `take`."""

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self._lines: Counter[str] = Counter()
        self._warnings: Counter[str] = Counter()
        self._errors: Counter[str] = Counter()
        self._lock = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        if record.levelno < logging.WARNING:
            with self._lock:
                self._lines[record.levelname] += 1
            return
        text = f"{record.name}: {NUMBER.sub('N', record.getMessage())[:300]}"
        with self._lock:
            self._lines[record.levelname] += 1
            if record.levelno >= logging.ERROR:
                self._errors[text] += 1
            elif record.levelno >= logging.WARNING:
                self._warnings[text] += 1

    def take(self) -> tuple[dict[str, int], dict[str, int], dict[str, int]]:
        with self._lock:
            taken = dict(self._lines), dict(self._warnings), dict(self._errors)
            self._lines.clear()
            self._warnings.clear()
            self._errors.clear()
        return taken


def resident_kib() -> int:
    with open("/proc/self/statm", encoding="ascii") as f:
        pages = int(f.read().split()[1])
    return pages * mmap.PAGESIZE // 1024


def open_files() -> tuple[int, int]:
    """The open descriptors of this process and how many of them are sockets."""
    fds = sockets = 0
    for name in os.listdir("/proc/self/fd"):
        try:
            target = os.readlink(f"/proc/self/fd/{name}")
        except OSError:
            continue
        fds += 1
        sockets += target.startswith("socket:")
    return fds, sockets


def objects_by_type() -> dict[str, int]:
    gc.collect()
    counts: Counter[str] = Counter()
    for thing in gc.get_objects():
        kind = type(thing)
        counts[f"{kind.__module__}.{kind.__qualname__}"] += 1
    return dict(counts.most_common(TOP_TYPES))


def table_rows(path: Path) -> dict[str, int]:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        return {t: int(db.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0]) for t in tables}
    finally:
        db.close()


# The tables pruned by age, and the time each row is judged by
AGED = {"packet": "heard_at", "station": "last_heard", "weather": "at"}


def oldest_rows(path: Path, now: datetime, ours: str) -> dict[str, float]:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        found = {}
        for table, column in AGED.items():
            mine = " WHERE call != ?" if table == "station" else ""
            (oldest,) = db.execute(f"SELECT min({column}) FROM {table}{mine}", (ours,) if mine else ()).fetchone()
            if oldest:
                found[table] = (now - datetime.fromisoformat(oldest)).total_seconds() / 3600
        return found
    finally:
        db.close()


def database_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in (path, Path(f"{path}-wal")) if p.exists())


def measure(hour: int, tasks: int, database: Path, tally: LogTally, now: datetime, ours: str) -> Hour:
    fds, sockets = open_files()
    lines, warnings, errors = tally.take()
    return Hour(
        hour=hour,
        rss_kib=resident_kib(),
        fds=fds,
        sockets=sockets,
        threads=threading.active_count(),
        tasks=tasks,
        db_bytes=database_bytes(database),
        objects=objects_by_type(),
        rows=table_rows(database),
        oldest=oldest_rows(database, now, ours),
        lines=lines,
        warnings=warnings,
        errors=errors,
    )


def write(hours: Iterable[Hour], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(asdict(h), sort_keys=True) + "\n" for h in hours), encoding="utf-8")


def read(path: Path) -> list[Hour]:
    return [Hour(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line]


# ---- the judges


def rise(series: Sequence[float]) -> float:
    """How much the least-squares line through the judged part of the series rises over it."""
    judged = list(series[WARMUP_HOURS:])
    n = len(judged)
    if n < 2:
        return 0.0
    mean_x, mean_y = (n - 1) / 2, sum(judged) / n
    slope = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(judged)) / sum((x - mean_x) ** 2 for x in range(n))
    return slope * (n - 1)


def grown(hours: Sequence[Hour], margins: Mapping[str, float] = MARGINS, kept: Iterable[str] = ()) -> list[str]:
    """Every measure that rose by more than its margin over the judged days; the tables `kept` keep
    what they are given by design and are not judged by their rows."""
    found = []
    for name, margin in margins.items():
        up = rise([getattr(h, name) for h in hours])
        if up > margin:
            found.append(f"{name} rose by {up:.0f} over the last five days (margin {margin:.0f})")
    for what, margin in (("objects", OBJECTS_MARGIN), ("rows", ROWS_MARGIN)):
        names = {n for h in hours[WARMUP_HOURS:] for n in getattr(h, what)}
        for name in sorted(names - (set(kept) if what == "rows" else set())):
            series = [getattr(h, what).get(name, 0) for h in hours]
            up = rise(series)
            if what == "rows":
                margin = max(ROWS_MARGIN, ROWS_SHARE * sum(series) / len(series))
            if up > margin:
                found.append(f"{what} {name} rose by {up:.0f} over the last five days (margin {margin:.0f})")
    for level in ("DEBUG", "INFO", "WARNING"):
        up = rise([h.lines.get(level, 0) for h in hours])
        if up > LINES_MARGIN:
            found.append(
                f"log lines of {level} an hour rose by {up:.0f} over the last five days (margin {LINES_MARGIN})"
            )
    return found


@dataclass(frozen=True)
class WarningRule:
    """A WARNING that may come: its text begins with `starts`, at most `per_day` times a day."""

    starts: str
    per_day: int
    why: str


def warned_too_often(hours: Sequence[Hour], rules: Sequence[WarningRule]) -> list[str]:
    """Every WARNING no rule allows, and every one that came more often in a day than its rule
    says; the warm-up counts too."""
    found = []
    days: dict[int, Counter[str]] = {}
    for h in hours:
        days.setdefault(h.hour // 24, Counter()).update(h.warnings)
    for day, said in sorted(days.items()):
        for text, count in sorted(said.items()):
            rule = next((r for r in rules if text.startswith(r.starts)), None)
            if rule is None:
                found.append(f"day {day + 1}: a WARNING no rule allows, {count} times: {text}")
            elif count > rule.per_day:
                found.append(f"day {day + 1}: {count} times (its rule: {rule.per_day} a day): {text}")
    return found


def errors(hours: Sequence[Hour]) -> list[str]:
    said: Counter[str] = Counter()
    for h in hours:
        said.update(h.errors)
    return [f"an ERROR, {count} times: {text}" for text, count in sorted(said.items())]


def over_bounds(hours: Sequence[Hour], bounds: Mapping[str, float]) -> list[str]:
    """Every table pruned by age that held a row older than its bound (hours) at some hour."""
    found = []
    for table, bound in bounds.items():
        most = max((h.oldest.get(table, 0.0), h.hour) for h in hours)
        if most[0] > bound:
            found.append(f"table {table} held a row {most[0]:.1f} hours old at hour {most[1]} (its bound {bound:g})")
    return found
