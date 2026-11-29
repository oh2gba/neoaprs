"""Made-up satellites for the demo daemon's map (scripts/demo-daemon --satellites), a module of that script.

The project's list of satellites merged with the elements of the test fixture, as the server merges
them, every epoch moved by the same amount to an hour ago, so that the daemon draws them on any day;
with `over`, one of them is moved along and round its orbit to be over a place at a time (scripts/screenshots.py)."""

import csv
import io
import json
import math
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ELEMENTS = ROOT / "tests" / "fixtures" / "satellites" / "amateur.csv"
LISTED = ROOT / "server" / "neo" / "private" / "satellites-list.json"
FILE_NAME = "satellites.json"  # the name the daemon reads in its data folder (neoaprs/satellitelist.py)
SECONDS_A_DAY = 86400
STEP_SEC = 2  # the steps along the orbit in which the place's latitude is looked for

sys.path.insert(0, str(ROOT))
from neoaprs.satellites import gmst_rad, orbit_of, sub_point  # noqa: E402

Over = tuple[float, float, datetime]  # a place (lat, lon) and the time a satellite is to be over it


def _epoch(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def _ground(row: dict[str, str], when: datetime, back: float) -> tuple[float, float] | None:
    """Where the satellite of `row` is over the ground at `when` with its epoch `back` seconds earlier."""
    orbit = orbit_of(row)
    then = when + timedelta(seconds=back)  # the same elements an earlier epoch: where it is later, turned by the Earth
    point = None if orbit is None else sub_point(orbit, then)
    if point is None:
        return None
    return point.lat, (point.lon + math.degrees(gmst_rad(then) - gmst_rad(when)) + 180) % 360 - 180


def _move_over(row: dict[str, str], over: Over) -> None:
    """Move the satellite of `row` along its orbit to the place's latitude, and its orbit round the Earth's axis
    (its ascending node) to the place's longitude, at the time of `over`."""
    lat, lon, when = over
    period = int(SECONDS_A_DAY / float(row["MEAN_MOTION"]))
    places = {back: _ground(row, when, back) for back in range(0, period, STEP_SEC)}
    back, (_, at_lon) = min(
        ((back, at) for back, at in places.items() if at is not None), key=lambda one: abs(one[1][0] - lat)
    )
    row["EPOCH"] = (
        (_epoch(row["EPOCH"]) - timedelta(seconds=back)).replace(tzinfo=None).isoformat(timespec="microseconds")
    )
    row["RA_OF_ASC_NODE"] = f"{(float(row['RA_OF_ASC_NODE']) + lon - at_lon) % 360:.4f}"


def satellites_file(now: datetime, over: Over | None = None) -> bytes:
    """The satellites file the project's server would serve, with its newest epoch an hour before `now`, or
    further back by what brings one of them over the place of `over` at its time."""
    rows = {int(row["NORAD_CAT_ID"]): row for row in csv.DictReader(io.StringIO(ELEMENTS.read_text(encoding="utf-8")))}
    shift = now - timedelta(hours=1) - max(_epoch(row["EPOCH"]) for row in rows.values())
    for row in rows.values():
        row["EPOCH"] = (_epoch(row["EPOCH"]) + shift).replace(tzinfo=None).isoformat(timespec="microseconds")
    listed = json.loads(LISTED.read_text(encoding="utf-8"))["satellites"]
    if over is not None:
        # the first of the list whose orbit reaches the place's latitude
        _move_over(next(rows[one["id"]] for one in listed if float(rows[one["id"]]["INCLINATION"]) > over[0] + 5), over)
    satellites = [
        {**{k: v for k, v in one.items() if k != "source"}, "elements": rows[one["id"]]}
        for one in listed
        if one["id"] in rows
    ]
    stamp = now.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    return json.dumps({"v": 1, "made": stamp, "elements_at": stamp, "satellites": satellites}).encode()


def put(data: Path, now: datetime, over: Over | None = None) -> Path:
    """Write the made-up file into the data folder `data`; return its path."""
    path = data / FILE_NAME
    path.write_bytes(satellites_file(now, over))
    return path
