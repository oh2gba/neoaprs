"""Map traffic layers (aircraft and ships): a thing's shape, sources, polling rules, limits.

Plain values and rules, no I/O. A thing is never a station and never reaches the station book.
"""

import heapq
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import datetime
from math import ceil, cos, hypot, radians
from typing import Literal

from .geo import distance_km
from .units import NAUTICAL_MILE_KM

Layer = Literal["aircraft", "ships"]
Source = Literal["none", "adsbfi", "adsblol", "fintraffic", "openwaters", "radarcape", "receiver"]
Feed = Literal["adsbfi", "adsblol", "aircraft_receiver", "fintraffic_locations", "fintraffic_vessels"]
LAYERS: tuple[Layer, ...] = ("aircraft", "ships")
AIRCRAFT_SOURCES: tuple[Source, ...] = ("none", "adsbfi", "adsblol", "radarcape", "receiver")
SHIP_SOURCES: tuple[Source, ...] = ("none", "fintraffic", "openwaters", "receiver")
SOURCES: dict[Layer, tuple[Source, ...]] = {"aircraft": AIRCRAFT_SOURCES, "ships": SHIP_SOURCES}
SERVICES: frozenset[Source] = frozenset({"adsbfi", "adsblol", "fintraffic", "openwaters"})
OWN_RECEIVERS: frozenset[Source] = frozenset({"radarcape", "receiver"})

# Fintraffic coverage: south, north, west, east (degrees)
FINTRAFFIC_BOX = (57.7, 65.8, 16.5, 32.5)
ADSBFI_URL = "https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{nm}"
ADSBLOL_URL = "https://api.adsb.lol/v2/lat/{lat}/lon/{lon}/dist/{nm}"
FINTRAFFIC_LOCATIONS = "https://meri.digitraffic.fi/api/ais/v1/locations"
FINTRAFFIC_VESSELS = "https://meri.digitraffic.fi/api/ais/v1/vessels"
FINTRAFFIC_HEADERS = {"Digitraffic-User": "NeoAPRS"}
OPENWATERS_URL = "wss://ais.openwaters.io/v1/stream"
# Open Waters asks every client to name itself, its version and an address
OPENWATERS_AGENT = "NeoAPRS/{version} (https://neo.oh2gba.eu)"
# a request reaches this far beyond the circle so rounding does not lose a thing at the edge
AREA_MARGIN_KM = 8
MAX_NM = 250  # the most either aircraft service answers for

EVERY_SEC: dict[Feed, int] = {
    "adsbfi": 30,
    "adsblol": 60,
    "aircraft_receiver": 5,
    "fintraffic_locations": 60,
    "fintraffic_vessels": 900,
}
BACKOFF_MAX_SEC = 900  # the longest wait after failures in a row
# a service answering one of these is not asked again until restart
STOP_CODES = frozenset({400, 401, 403, 404})
TELL_EVERY_SEC = 5
AGE_CHECK_SEC = 60
AIS_RETRY_SEC = (5, 300)

AIRCRAFT_RECEIVER_AGE_SEC = 60
AIRCRAFT_SERVICE_AGE_SEC = 90
SHIPS_AGE_SEC = 1800
MAX_AGE_SEC = {
    "aircraft_receiver": AIRCRAFT_RECEIVER_AGE_SEC,
    "aircraft_service": AIRCRAFT_SERVICE_AGE_SEC,
    "ships": SHIPS_AGE_SEC,
}

# a service's answer keeps the nearest LIMIT things plus emergencies
LIMIT = 300
RECEIVER_BOUND = 2000
MAX_PACKED = 4 * 1024 * 1024
MAX_UNPACKED = 16 * 1024 * 1024
AIS_LINE_MAX = 1024  # bytes
AIS_LINES_PER_SEC = 200

AIRCRAFT_PLACES = (
    "/tar1090/data/aircraft.json",
    "/data/aircraft.json",
    "/skyaware/data/aircraft.json",
    "/dump1090/data/aircraft.json",
)
AIRCRAFT_PORTS = (80, 8080)
AIRCRAFT_HOST = "127.0.0.1"
RADARCAPE_PLACE = "/aircraftlist.json?knownposonly=1"
AIS_PORT = 10110
AIS_HOST = "127.0.0.1"


@dataclass(frozen=True)
class Thing:
    """The one shape of an aircraft or a ship."""

    # aircraft: readsb's `hex`, lower case; ship: the MMSI as text
    id: str
    lat: float
    lon: float
    at: datetime  # UTC
    heading_deg: int | None  # 0..359
    speed_kmh: float | None
    name: str = ""  # aircraft: the flight; ship: its name
    # aircraft only, except ship_type and destination (ships only) and course_deg (both)
    emergency: bool = False
    altitude_m: int | None = None
    registration: str = ""
    type: str = ""
    category: str = ""  # emitter category ("A3")
    designator: str = ""  # ICAO type designator ("A321")
    ship_type: int | None = None  # AIS type 1..99
    course_deg: int | None = None
    destination: str = ""
    origin: str = ""
    vertical_ms: float | None = None


@dataclass(frozen=True)
class ReceiverState:
    state: Literal["looking", "connected", "receiving", "no_answer", "no_ais"]
    things: int
    heard_at: datetime | None


# The upstream sources of Open Waters whose credit is owed with its own (`openwaters.UPSTREAMS`).
Upstream = Literal["aishub", "aisstream", "barentswatch", "digitraffic", "kystverket"]


@dataclass(frozen=True)
class LayerState:
    layer: Layer
    source: Source
    offered: tuple[Source, ...]
    receiver: ReceiverState | None


# The way the things went while the source was asked, kept for a page that starts to look:
# points of the last half hour, at most 400 a thing, for at most LIMIT things.
TRAIL_MAX_AGE_SEC = 1800
TRAIL_MAX_POINTS = 400

TrailPoint = tuple[float, float, datetime]  # lon, lat, when
# What a page is handed is thinner: the newest TRAIL_WHOLE_SEC whole, older points at most one every
# TRAIL_STEP_SEC, and of those only where the way bends by more than TRAIL_BEND_KM (Douglas-Peucker).
TRAIL_WHOLE_SEC = 60
TRAIL_STEP_SEC = 60
TRAIL_BEND_KM = 0.05
_KM_PER_DEGREE = 111.195


@dataclass(frozen=True)
class ThingTrail:
    id: str
    points: tuple[TrailPoint, ...]


@dataclass(frozen=True)
class LayerTable:
    layer: Layer
    source: Source
    away: bool
    things: tuple[Thing, ...]
    trails: tuple[ThingTrail, ...] = ()
    credits: tuple[Upstream, ...] = ()  # whose things are in `things`, besides the source itself


class TrailBook:
    """The trails of one layer's things, grown from each table told; memory only."""

    def __init__(self) -> None:
        self._trails: dict[str, list[TrailPoint]] = {}

    def grow(self, things: Iterable[Thing], now: datetime) -> None:
        for thing in things:
            points = self._trails.setdefault(thing.id, [])
            last = points[-1] if points else None
            if last is None or (thing.at >= last[2] and (last[0], last[1]) != (thing.lon, thing.lat)):
                points.append((thing.lon, thing.lat, thing.at))
        for key, points in list(self._trails.items()):
            fresh = [p for p in points if (now - p[2]).total_seconds() <= TRAIL_MAX_AGE_SEC][-TRAIL_MAX_POINTS:]
            if fresh:
                self._trails[key] = fresh
            else:
                del self._trails[key]
        if len(self._trails) > LIMIT:
            newest = heapq.nlargest(LIMIT, self._trails.items(), key=lambda item: item[1][-1][2])
            self._trails = dict(newest)

    def trails(self, ids: Collection[str] | None = None, now: datetime | None = None) -> tuple[ThingTrail, ...]:
        """Return every trail, or with `ids` and `now` those things' trails thinned for a page."""
        if ids is None or now is None:
            return tuple(ThingTrail(key, tuple(points)) for key, points in self._trails.items())
        return tuple(ThingTrail(key, thinned(self._trails[key], now)) for key in ids if key in self._trails)

    def clear(self) -> None:
        self._trails.clear()


def _off_km(point: TrailPoint, a: TrailPoint, b: TrailPoint) -> float:
    """Return how far the point is from the line a-b, on a plane local to them."""
    scale = cos(radians(a[1]))
    ax, ay, bx, by = a[0] * scale, a[1], b[0] * scale, b[1]
    px, py = point[0] * scale, point[1]
    dx, dy = bx - ax, by - ay
    length = hypot(dx, dy)
    if length == 0:
        return hypot(px - ax, py - ay) * _KM_PER_DEGREE
    return abs(dx * (ay - py) - dy * (ax - px)) / length * _KM_PER_DEGREE


def _bends(points: list[TrailPoint]) -> list[TrailPoint]:
    """Douglas-Peucker: the points where the way bends by more than TRAIL_BEND_KM, ends kept."""
    if len(points) <= 2:
        return points
    far, at = max((_off_km(p, points[0], points[-1]), i) for i, p in enumerate(points[1:-1], 1))
    if far <= TRAIL_BEND_KM:
        return [points[0], points[-1]]
    return _bends(points[: at + 1])[:-1] + _bends(points[at:])


def thinned(points: list[TrailPoint], now: datetime) -> tuple[TrailPoint, ...]:
    """Return a trail as a page is handed it (see TRAIL_WHOLE_SEC)."""
    old = [p for p in points if (now - p[2]).total_seconds() > TRAIL_WHOLE_SEC]
    new = points[len(old) :]
    spaced: list[TrailPoint] = []
    for point in old:
        if not spaced or (point[2] - spaced[-1][2]).total_seconds() >= TRAIL_STEP_SEC:
            spaced.append(point)
    if old and spaced[-1] is not old[-1]:
        spaced.append(old[-1])
    return tuple(_bends(spaced) + new)


def reaches_box(
    position: tuple[float, float] | None, radius_km: int, box: tuple[float, float, float, float] = FINTRAFFIC_BOX
) -> bool:
    """Return whether the circle round the position reaches the box."""
    if position is None:
        return False
    lat, lon = position
    south, north, west, east = box
    return distance_km(lat, lon, min(max(lat, south), north), min(max(lon, west), east)) <= radius_km


def offered(layer: Layer, position: tuple[float, float] | None, radius_km: int) -> tuple[Source, ...]:
    """Return the sources offered, "none" first; Fintraffic only within its waters."""
    if layer == "aircraft":
        return AIRCRAFT_SOURCES
    return tuple(source for source in SHIP_SOURCES if source != "fintraffic" or reaches_box(position, radius_km))


def in_force(layer: Layer, chosen: str, offered: Iterable[Source]) -> Source:
    """Return the chosen source while offered, else "none"."""
    none: Source = "none"
    return next((source for source in offered if source == chosen and source in SOURCES[layer]), none)


def _tenth(value: float) -> str:
    return f"{round(value, 1) + 0.0:.1f}"  # + 0.0 turns a -0.0 into 0.0


def request_point(lat: float, lon: float) -> tuple[str, str]:
    """Return one decimal each, never "-0.0"."""
    return _tenth(lat), _tenth(lon)


def request_nm(radius_km: int) -> int:
    return min(MAX_NM, ceil((radius_km + AREA_MARGIN_KM) / NAUTICAL_MILE_KM))


def service_url(source: Source, lat: float, lon: float, radius_km: int) -> str:
    """Return an aircraft service's request URL; raise ValueError for other sources."""
    pattern = {"adsbfi": ADSBFI_URL, "adsblol": ADSBLOL_URL}.get(source)
    if pattern is None:
        raise ValueError(f"{source} is not an aircraft service")
    at_lat, at_lon = request_point(lat, lon)
    return pattern.format(lat=at_lat, lon=at_lon, nm=request_nm(radius_km))


def max_age_sec(layer: Layer, source: Source) -> int:
    if layer == "ships":
        return MAX_AGE_SEC["ships"]
    return MAX_AGE_SEC["aircraft_receiver" if source in OWN_RECEIVERS else "aircraft_service"]


def backoff_sec(every_sec: float, failures: int) -> float:
    """Return the interval doubled per failure, at most BACKOFF_MAX_SEC."""
    return float(min(every_sec * (1 << max(failures, 0)), BACKOFF_MAX_SEC))


def _km(thing: Thing, centre: tuple[float, float]) -> float:
    return distance_km(centre[0], centre[1], thing.lat, thing.lon)


def within(things: Iterable[Thing], centre: tuple[float, float], radius_km: float) -> list[Thing]:
    return [thing for thing in things if _km(thing, centre) <= radius_km]


def nearest(things: Iterable[Thing], centre: tuple[float, float], limit: int = LIMIT) -> list[Thing]:
    """Return the `limit` nearest things, nearest first, then the emergencies beyond."""
    ranked = sorted(things, key=lambda thing: _km(thing, centre))
    return ranked[:limit] + [thing for thing in ranked[limit:] if thing.emergency]


def newest(things: Iterable[Thing], bound: int = RECEIVER_BOUND) -> list[Thing]:
    """Return at most `bound` things, the newest positions; no cut by distance."""
    listed = list(things)
    if len(listed) <= bound:
        return listed
    # a heap, not a full sort: other threads run between its steps
    kept = {id(thing) for thing in heapq.nlargest(bound, listed, key=lambda thing: thing.at)}

    return [thing for thing in listed if id(thing) in kept]
