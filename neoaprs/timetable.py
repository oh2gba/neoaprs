"""A radio's timetable of frequencies (`radio/<id>/timetable`): rows of a UTC time of day and a frequency in Hz.

A row holds from its time until the next row's time, around midnight. Stored as `HH:MM=HZ` rows parted by commas,
in time order (`06:00=7041000,18:00=3585000`); empty is no timetable.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from .coded import CodedError
from .rigsetting import MAX_DIAL_HZ

MAX_ROWS = 24
DAY_MIN = 24 * 60


@dataclass(frozen=True)
class Row:
    minute: int  # of the UTC day, 0 to 1439
    hz: int


def _row_of(part: str) -> Row:
    clock, _, number = part.strip().partition("=")
    hours, _, minutes = clock.partition(":")
    if not (hours.isascii() and hours.isdigit() and minutes.isascii() and minutes.isdigit() and number.isascii()):
        raise ValueError(part)
    if len(hours) != 2 or len(minutes) != 2 or not number.isdigit():
        raise ValueError(part)
    row = Row(int(hours) * 60 + int(minutes), int(number))
    if int(hours) > 23 or int(minutes) > 59 or not 1 <= row.hz <= MAX_DIAL_HZ:
        raise ValueError(part)
    return row


def rows_of(text: str) -> tuple[Row, ...]:
    """Return the rows of a stored timetable in time order; raise ValueError for one that is none."""
    if text.strip() == "":
        return ()
    rows = sorted((_row_of(part) for part in text.split(",")), key=lambda row: row.minute)
    if len(rows) > MAX_ROWS or len({row.minute for row in rows}) != len(rows):
        raise ValueError(text)
    return tuple(rows)


def text_of(rows: tuple[Row, ...]) -> str:
    return ",".join(f"{row.minute // 60:02d}:{row.minute % 60:02d}={row.hz}" for row in rows)


def timetable_setting(text: str) -> str:
    """Return the timetable as it is stored; raise CodedError (`setting.not_timetable`)."""
    try:
        return text_of(rows_of(text))
    except ValueError:
        raise CodedError(f"{text!r} is not a timetable", "setting.not_timetable", value=text) from None


def stored_rows(text: str) -> tuple[Row, ...]:
    """Return the rows of a stored timetable; none for one that is not (it was checked when stored)."""
    try:
        return rows_of(text)
    except ValueError:
        return ()


@dataclass(frozen=True)
class InForce:
    since: datetime  # when the row last began
    hz: int


def in_force(rows: tuple[Row, ...], now: datetime) -> InForce | None:
    """Return the row that holds at `now` and when it began: the last row begun today, else yesterday's last."""
    if not rows:
        return None
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    minute = now.hour * 60 + now.minute
    begun = [row for row in rows if row.minute <= minute]
    if begun:
        return InForce(midnight + timedelta(minutes=begun[-1].minute), begun[-1].hz)
    return InForce(midnight - timedelta(days=1) + timedelta(minutes=rows[-1].minute), rows[-1].hz)
