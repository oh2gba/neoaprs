"""The Satellite look's pictures: EOX's Sentinel-2 cloudless of 2016 (the layer `s2cloudless_3857`, CC BY 4.0; the
later editions are for non-commercial use only and are not used), fetched tile by tile as the page asks and kept in
the data folder (`imagery/`).

Only a tile that meets the map's box (`map/radius_km` round the station) and is at most zoom 13 (Sentinel-2 has 10 m
to the pixel) is fetched; nothing is fetched ahead. At most FETCHES_AT_ONCE questions are open, each with a short
timeout and a User-Agent that names NeoAPRS and its site. The folder keeps at most MAX_BYTES (300 MB, about 12 000
tiles): the tile looked at longest ago goes first. NEOAPRS_UPDATE_CHECK=0 asks nothing, as for the map's other
services; NEOAPRS_IMAGERY_URL on this computer replaces EOX even then. A tile that cannot be had is None (the page
draws the map under it); the log says why, once until a tile comes again. A busy answer (429, 503) or none at all
stops every question until its Retry-After, else BUSY_SEC or DOWN_SEC; a tile the page no longer waits for when its
turn comes is not asked."""

import asyncio
import logging
import math
import os
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path

from neoaprs.config import Config
from neoaprs.geo import box_around
from neoaprs.updatefetch import FeedAnswer, fetch_feed
from neoaprs.versions import on_this_computer

from .updatecheck import ENV_SWITCH

log = logging.getLogger("neoaprs.map")

EOX_URL = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/GoogleMapsCompatible/{z}/{y}/{x}.jpg"
ENV_URL = "NEOAPRS_IMAGERY_URL"
AGENT = "NeoAPRS/{version} (https://neo.oh2gba.eu)"
FOLDER = "imagery"
MAX_ZOOM = 13
MAX_BYTES = 300 * 1024 * 1024
FETCHES_AT_ONCE = 4
TIMEOUT_SEC = 10.0
MAX_TILE = 1024 * 1024  # a JPEG tile of EOX is some 10-60 kB
JPEG = b"\xff\xd8\xff"
BUSY = (429, 503)
BUSY_SEC = 60.0
DOWN_SEC = 30.0

Box = tuple[float, float, float, float]
Key = tuple[int, int, int]
Wanted = Callable[[], bool]
# (url, version, platform, headers, max packed, max unpacked, timeout) -> the answer, None without one
Fetch = Callable[[str, str, str, Mapping[str, str], int, int, float], Awaitable[FeedAnswer | None]]


def tile_box(z: int, x: int, y: int) -> Box:
    """Return west, south, east, north of a Web Mercator tile in degrees."""
    n = 2**z

    def lat(row: int) -> float:
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * row / n))))

    return x / n * 360.0 - 180.0, lat(y + 1), (x + 1) / n * 360.0 - 180.0, lat(y)


def meets(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def valid(z: int, x: int, y: int) -> bool:
    return 0 <= z <= MAX_ZOOM and 0 <= x < 2**z and 0 <= y < 2**z


class Imagery:
    def __init__(
        self,
        data_dir: Path,
        config: Callable[[], Config],
        version: str,
        platform: str,
        fetch: Fetch = fetch_feed,
        environ: Mapping[str, str] = os.environ,
        max_bytes: int = MAX_BYTES,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.folder = data_dir / FOLDER
        self._config = config
        self.version, self.platform = version, platform
        self._fetch = fetch
        self.max_bytes = max_bytes
        given = environ.get(ENV_URL, "").strip()
        self.url = given if on_this_computer(given) else EOX_URL
        self.fetching = environ.get(ENV_SWITCH) != "0" or bool(given and self.url == given)
        # the kept tiles and their sizes, the one looked at longest ago first; read from the folder on first use
        self._kept: OrderedDict[Key, int] | None = None
        self._bytes = 0
        self._loading = asyncio.Lock()
        self._open = asyncio.Semaphore(FETCHES_AT_ONCE)
        self._asking: dict[Key, asyncio.Future[bytes | None]] = {}
        self._wanted: dict[Key, list[Wanted]] = {}
        self._clock = clock
        self._quiet_until = 0.0
        self._failing = False
        self._unkept = False
        self.asked = 0

    def path(self, key: Key) -> Path:
        z, x, y = key
        return self.folder / str(z) / str(x) / f"{y}.jpg"

    def box(self) -> Box | None:
        """The map's box round the station; None without a position."""
        config = self._config()
        place = config.station_position
        return None if place is None else box_around(*place, config.map_radius_km)

    @property
    def kept_bytes(self) -> int:
        return self._bytes

    async def tile(self, z: int, x: int, y: int, wanted: Wanted = lambda: True) -> bytes | None:
        """Return the JPEG of a tile: the kept one, else fetched when allowed; None when there is none.

        `wanted` says whether the page still waits for it; a tile nobody waits for any more is not asked."""
        if not valid(z, x, y):
            return None
        key = (z, x, y)
        kept = await self._read(key)
        if kept is not None:
            return kept
        box = self.box()
        if not self.fetching or box is None or not meets(box, tile_box(z, x, y)) or self._quiet():
            return None
        asking = self._asking.get(key)
        if asking is not None:
            self._wanted[key].append(wanted)
            return await asyncio.shield(asking)
        asking = self._asking[key] = asyncio.get_running_loop().create_future()
        self._wanted[key] = [wanted]
        body: bytes | None = None
        try:
            body = await self._ask(key)
        finally:
            del self._asking[key], self._wanted[key]
            asking.set_result(body)
        return body

    def _quiet(self) -> bool:
        return self._clock() < self._quiet_until

    # ---- the folder
    async def _load(self) -> OrderedDict[Key, int]:
        async with self._loading:
            if self._kept is None:
                self._kept = await asyncio.to_thread(self._scan)
                self._bytes = sum(self._kept.values())
            return self._kept

    def _scan(self) -> OrderedDict[Key, int]:
        found: list[tuple[int, Key, int]] = []
        for file in self.folder.glob("*/*/*.jpg"):
            try:
                key = (int(file.parent.parent.name), int(file.parent.name), int(file.stem))
                status = file.stat()
            except (ValueError, OSError):
                continue
            found.append((status.st_mtime_ns, key, status.st_size))
        return OrderedDict((key, size) for _, key, size in sorted(found))

    async def _read(self, key: Key) -> bytes | None:
        kept = await self._load()
        if key not in kept:
            return None
        try:
            body = await asyncio.to_thread(self._touched, self.path(key))
        except OSError as e:
            log.info("a kept satellite picture could not be read (%s); it is fetched again", e)
            self._bytes -= kept.pop(key, 0)
            return None
        if key in kept:  # (it may have gone to make room while it was read)
            kept.move_to_end(key)
        return body

    @staticmethod
    def _touched(path: Path) -> bytes:
        body = path.read_bytes()
        os.utime(path)
        return body

    async def _keep(self, key: Key, body: bytes) -> None:
        kept = await self._load()
        try:
            await asyncio.to_thread(self._write, self.path(key), body)
        except OSError as e:
            if not self._unkept:
                self._unkept = True
                log.warning(
                    "a satellite picture could not be kept in the data folder (%s); it is shown all the same", e
                )
            else:
                log.debug("a satellite picture could not be kept in the data folder (%s)", e)
            return
        self._unkept = False
        self._bytes += len(body) - kept.pop(key, 0)
        kept[key] = len(body)
        while self._bytes > self.max_bytes and len(kept) > 1:
            old, size = kept.popitem(last=False)
            self._bytes -= size
            try:
                await asyncio.to_thread(self.path(old).unlink, True)
            except OSError as e:
                log.info("an old satellite picture could not be removed (%s)", e)

    @staticmethod
    def _write(path: Path, body: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        try:
            part.write_bytes(body)
            part.replace(path)
        except OSError:
            part.unlink(missing_ok=True)
            raise

    # ---- asking EOX
    async def _ask(self, key: Key) -> bytes | None:
        z, x, y = key
        async with self._open:
            if self._quiet() or not any(wanted() for wanted in self._wanted[key]):
                return None
            self.asked += 1
            answer = await self._fetch(
                self.url.format(z=z, x=x, y=y),
                self.version,
                self.platform,
                {"User-Agent": AGENT.format(version=self.version)},
                MAX_TILE,
                MAX_TILE,
                TIMEOUT_SEC,
            )
        body = answer.body if answer is not None and answer.status == 200 else b""
        if answer is None or answer.status in BUSY:
            wait = answer.retry_after_sec if answer is not None else None
            self._quiet_until = self._clock() + (wait if wait is not None else BUSY_SEC if answer else DOWN_SEC)
        if not body.startswith(JPEG):
            self._failed("no answer" if answer is None else f"the answer {answer.status} is no picture")
            return None
        if self._failing:
            self._failing = False
            log.info("the satellite pictures are fetched again")
        await self._keep(key, body)
        return body

    def _failed(self, why: str) -> None:
        if not self._failing:
            self._failing = True
            log.info("a satellite picture could not be fetched from EOX (%s): the map shows those kept", why)
        else:
            log.debug("a satellite picture could not be fetched from EOX (%s)", why)
