"""The Satellite look's pictures (neoaprs/services/imagery.py): fetched only as the page asks, only within the map's
box and to zoom 13, never with the services off; kept in the data folder up to a size, the one looked at longest
ago going first; served to the page behind its login, a tile there is none of empty."""

import asyncio
import logging
import math
import os
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from neoaprs.config import DEFAULTS, Config
from neoaprs.services import imagery as imagery_module
from neoaprs.services.imagery import EOX_URL, MAX_ZOOM, Imagery, meets, tile_box
from neoaprs.updatefetch import FeedAnswer
from tests.support.env import Env
from tests.support.fakehttp import http_server

HELSINKI = replace(DEFAULTS, station_call="OH2GBA", station_lat=60.17, station_lon=24.94, map_radius_km=50)
NOWHERE = replace(HELSINKI, station_lat=None, station_lon=None)
ON: Mapping[str, str] = {}
JPEG = b"\xff\xd8\xff\xe0" + b"j" * 96  # a hundred bytes that start as a JPEG does


def tile_at(lat: float, lon: float, z: int) -> tuple[int, int, int]:
    """The tile under a place (the inverse of tile_box)."""
    n = 2**z
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return z, x, y


class Fetch:
    """EOX's stand-in: every question noted, each answered by `answer`."""

    def __init__(self) -> None:
        self.answer: FeedAnswer | None = FeedAnswer(200, JPEG)
        self.urls: list[str] = []
        self.agents: list[str] = []
        self.gate: asyncio.Event | None = None

    async def __call__(
        self, url: str, version: str, platform: str, headers: Mapping[str, str], *_: object
    ) -> FeedAnswer | None:
        self.urls.append(url)
        self.agents.append(headers.get("User-Agent", ""))
        if self.gate is not None:
            await self.gate.wait()
        return self.answer


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def made(
    tmp_path: Path, config: Config = HELSINKI, environ: Mapping[str, str] = ON, **kw: object
) -> tuple[Imagery, Fetch]:
    fetch = Fetch()
    return Imagery(tmp_path, lambda: config, "0.44.0", "linux", fetch, environ, **kw), fetch  # type: ignore[arg-type]


def test_a_tile_meets_the_box_it_lies_in_and_not_one_far_away() -> None:
    box = (24.0, 59.7, 25.9, 60.6)
    assert meets(box, tile_box(*tile_at(60.17, 24.94, 13)))
    assert meets(box, tile_box(0, 0, 0))
    assert not meets(box, tile_box(*tile_at(48.85, 2.35, 13)))
    west, south, east, north = tile_box(1, 1, 0)
    assert (west, east) == (0.0, 180.0) and south == pytest.approx(0.0, abs=1e-9) and north > 85


async def test_a_tile_of_the_map_s_box_is_fetched_from_eox_s_2016_layer_once_and_kept(tmp_path: Path) -> None:
    pictures, fetch = made(tmp_path)
    z, x, y = tile_at(60.17, 24.94, 13)
    assert await pictures.tile(z, x, y) == JPEG
    assert fetch.urls == [EOX_URL.format(z=z, x=x, y=y)]
    assert "/s2cloudless_3857/" in fetch.urls[0] and f"/{z}/{y}/{x}.jpg" in fetch.urls[0]
    assert fetch.agents == ["NeoAPRS/0.44.0 (https://neo.oh2gba.eu)"]
    assert (tmp_path / "imagery" / str(z) / str(x) / f"{y}.jpg").read_bytes() == JPEG
    assert await pictures.tile(z, x, y) == JPEG and len(fetch.urls) == 1


async def test_nothing_is_fetched_beyond_the_radius_or_zoom_13_or_without_a_position(tmp_path: Path) -> None:
    pictures, fetch = made(tmp_path)
    assert await pictures.tile(*tile_at(48.85, 2.35, 13)) is None  # Paris, far beyond 50 km
    assert await pictures.tile(*tile_at(60.17, 24.94, MAX_ZOOM + 1)) is None
    assert await pictures.tile(13, -1, 0) is None and await pictures.tile(2, 4, 0) is None
    nowhere, asked = made(tmp_path, NOWHERE)
    assert await nowhere.tile(*tile_at(60.17, 24.94, 13)) is None
    assert fetch.urls == [] and asked.urls == []


async def test_nothing_is_fetched_with_the_services_switched_off_and_the_kept_tiles_are_still_shown(
    tmp_path: Path,
) -> None:
    here = tile_at(60.17, 24.94, 12)
    on, _ = made(tmp_path)
    assert await on.tile(*here) == JPEG
    off, fetch = made(tmp_path, environ={"NEOAPRS_UPDATE_CHECK": "0"})
    assert await off.tile(*here) == JPEG
    assert await off.tile(*tile_at(60.17, 24.94, 13)) is None
    assert fetch.urls == []


async def test_without_an_answer_the_tile_is_empty_and_the_log_says_why_once(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    clock = Clock()
    pictures, fetch = made(tmp_path, clock=clock)
    fetch.answer = None
    with caplog.at_level(logging.INFO, "neoaprs.map"):
        assert await pictures.tile(*tile_at(60.17, 24.94, 13)) is None
        clock.now += imagery_module.DOWN_SEC
        assert await pictures.tile(*tile_at(60.17, 24.94, 12)) is None
        clock.now += imagery_module.DOWN_SEC
        fetch.answer = FeedAnswer(503, b"busy")
        assert await pictures.tile(*tile_at(60.17, 24.94, 11)) is None
    said = [r.getMessage() for r in caplog.records if r.levelno >= logging.INFO]
    assert said == ["a satellite picture could not be fetched from EOX (no answer): the map shows those kept"]
    assert not (tmp_path / "imagery").exists() or not any((tmp_path / "imagery").rglob("*.jpg"))
    fetch.answer = FeedAnswer(200, JPEG)
    clock.now += imagery_module.BUSY_SEC
    with caplog.at_level(logging.INFO, "neoaprs.map"):
        assert await pictures.tile(*tile_at(60.17, 24.94, 13)) == JPEG
    assert caplog.records[-1].getMessage() == "the satellite pictures are fetched again"


async def test_an_answer_that_is_no_picture_is_not_kept(tmp_path: Path) -> None:
    pictures, fetch = made(tmp_path)
    fetch.answer = FeedAnswer(200, b"<html>not a tile</html>")
    assert await pictures.tile(*tile_at(60.17, 24.94, 13)) is None
    assert pictures.kept_bytes == 0


async def test_the_folder_keeps_at_most_its_size_the_tile_looked_at_longest_ago_going_first(tmp_path: Path) -> None:
    pictures, fetch = made(tmp_path, max_bytes=3 * len(JPEG))
    z, x, y = tile_at(60.17, 24.94, 13)
    tiles = [(z, x + i, y) for i in range(-2, 2)]
    for tile in tiles[:3]:
        assert await pictures.tile(*tile) == JPEG
    assert await pictures.tile(*tiles[0]) == JPEG  # looked at again: now the newest
    assert await pictures.tile(*tiles[3]) == JPEG
    assert pictures.kept_bytes == 3 * len(JPEG)
    kept = {p.relative_to(tmp_path / "imagery").as_posix() for p in (tmp_path / "imagery").rglob("*.jpg")}
    assert kept == {f"{t[0]}/{t[1]}/{t[2]}.jpg" for t in (tiles[0], tiles[2], tiles[3])}
    assert len(fetch.urls) == 4
    # a restart reads the folder and its times: the oldest goes first again
    for age, tile in enumerate((tiles[2], tiles[3], tiles[0])):
        os.utime(tmp_path / "imagery" / f"{tile[0]}/{tile[1]}/{tile[2]}.jpg", (1_000_000 + age, 1_000_000 + age))
    again, more = made(tmp_path, max_bytes=3 * len(JPEG))
    assert await again.tile(*tiles[1]) == JPEG and len(more.urls) == 1
    assert again.kept_bytes == 3 * len(JPEG)
    assert not (tmp_path / "imagery" / str(z) / str(tiles[2][1]) / f"{y}.jpg").exists()


def test_the_cap_is_300_mb() -> None:
    assert imagery_module.MAX_BYTES == 300 * 1024 * 1024 and imagery_module.FETCHES_AT_ONCE <= 4


async def test_a_tile_asked_by_two_pages_at_once_is_fetched_once(tmp_path: Path) -> None:
    pictures, fetch = made(tmp_path)
    fetch.gate = asyncio.Event()
    here = tile_at(60.17, 24.94, 13)
    both = asyncio.gather(pictures.tile(*here), pictures.tile(*here))
    await asyncio.sleep(0)
    fetch.gate.set()
    assert await both == [JPEG, JPEG]
    assert len(fetch.urls) == 1


async def test_the_stand_in_on_this_computer_is_asked_in_place_of_eox_even_with_the_services_off(
    tmp_path: Path,
) -> None:
    server = await http_server()
    z, x, y = tile_at(60.17, 24.94, 13)
    server.route(f"/t/{z}/{x}/{y}.jpg", body=JPEG, headers={"Content-Type": "image/jpeg"})
    environ = {"NEOAPRS_UPDATE_CHECK": "0", "NEOAPRS_IMAGERY_URL": server.url("/t/{z}/{x}/{y}.jpg")}
    pictures = Imagery(tmp_path, lambda: HELSINKI, "0.44.0", "linux", environ=environ)
    assert await pictures.tile(z, x, y) == JPEG
    assert server.requests == [f"/t/{z}/{x}/{y}.jpg"]
    assert "User-Agent: NeoAPRS/0.44.0 (https://neo.oh2gba.eu)" in server.heads[0]


def test_a_stand_in_elsewhere_is_ignored(tmp_path: Path) -> None:
    environ = {"NEOAPRS_UPDATE_CHECK": "0", "NEOAPRS_IMAGERY_URL": "https://example.org/{z}/{x}/{y}.jpg"}
    pictures = Imagery(tmp_path, lambda: HELSINKI, "0.44.0", "linux", environ=environ)
    assert pictures.url == EOX_URL and not pictures.fetching


def test_the_tests_never_reach_eox() -> None:
    assert os.environ.get("NEOAPRS_UPDATE_CHECK") == "0"


async def test_the_page_gets_a_tile_behind_its_login_and_an_empty_answer_for_one_there_is_none_of(
    tmp_path: Path,
) -> None:
    e = Env(tmp_path, web=True, radio=False)
    await e.start()
    try:
        z, x, y = tile_at(60.17, 24.94, 13)
        assert (await e.fetch(f"/imagery/{z}/{x}/{y}.jpg", secret=False)).code == 401
        empty = await e.fetch(f"/imagery/{z}/{x}/{y}.jpg")  # the tests' run asks no service
        assert empty.code == 204 and empty.body == b"" and empty.headers["Cache-Control"] == "max-age=60"
        folder = e.ctl.data_dir / "imagery" / str(z) / str(x)
        folder.mkdir(parents=True)
        (folder / f"{y}.jpg").write_bytes(JPEG)
        e.ctl.imagery._kept = None  # (read the folder again)
        kept = await e.fetch(f"/imagery/{z}/{x}/{y}.jpg")
        assert kept.code == 200 and kept.body == JPEG and kept.headers["Content-Type"] == "image/jpeg"
        assert (await e.fetch("/imagery/14/1/1.jpg")).code == 204
        assert (await e.fetch("/imagery/a/1/1.jpg")).code != 200
    finally:
        await e.stop()


async def test_a_busy_answer_stops_every_question_until_its_retry_after(tmp_path: Path) -> None:
    clock = Clock()
    pictures, fetch = made(tmp_path, clock=clock)
    fetch.answer = FeedAnswer(429, b"", 120.0)
    assert await pictures.tile(*tile_at(60.17, 24.94, 13)) is None
    fetch.answer = FeedAnswer(200, JPEG)
    clock.now += 119
    assert await pictures.tile(*tile_at(60.17, 24.94, 12)) is None
    assert len(fetch.urls) == 1
    clock.now += 1
    assert await pictures.tile(*tile_at(60.17, 24.94, 12)) == JPEG
    fetch.answer = FeedAnswer(503, b"")
    assert await pictures.tile(*tile_at(60.17, 24.94, 11)) is None
    clock.now += imagery_module.BUSY_SEC - 1
    assert await pictures.tile(*tile_at(60.17, 24.94, 11)) is None
    assert len(fetch.urls) == 3


async def test_a_tile_the_page_no_longer_waits_for_is_not_asked_when_its_turn_comes(tmp_path: Path) -> None:
    pictures, fetch = made(tmp_path)
    await pictures._load()
    fetch.gate = asyncio.Event()
    z, x, y = tile_at(60.17, 24.94, 13)
    first = [asyncio.ensure_future(pictures.tile(z, x + i, y)) for i in range(imagery_module.FETCHES_AT_ONCE)]
    gone = asyncio.ensure_future(pictures.tile(z, x + 10, y, wanted=lambda: False))
    shared = [asyncio.ensure_future(pictures.tile(z, x + 11, y, wanted=w)) for w in (lambda: False, lambda: True)]
    for _ in range(3):
        await asyncio.sleep(0)
    fetch.gate.set()
    assert await asyncio.gather(*first) == [JPEG] * imagery_module.FETCHES_AT_ONCE
    assert await gone is None and await asyncio.gather(*shared) == [JPEG, JPEG]
    assert EOX_URL.format(z=z, x=x + 10, y=y) not in fetch.urls
    assert len(fetch.urls) == imagery_module.FETCHES_AT_ONCE + 1


async def test_a_tile_made_room_for_while_it_was_read_is_still_shown(tmp_path: Path) -> None:
    pictures, _ = made(tmp_path)
    here = tile_at(60.17, 24.94, 13)
    assert await pictures.tile(*here) == JPEG
    kept = await pictures._load()
    real = pictures._touched

    def evicted(path: Path) -> bytes:
        kept.pop(here, None)
        return real(path)

    pictures._touched = evicted  # type: ignore[method-assign]
    assert await pictures.tile(*here) == JPEG

    def unreadable(path: Path) -> bytes:
        kept.pop(here, None)
        raise OSError("gone")

    kept[here] = len(JPEG)
    pictures._touched = unreadable  # type: ignore[method-assign]
    assert await pictures.tile(*here) == JPEG  # (fetched again)


async def test_a_full_disk_warns_once_and_leaves_no_part_file(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    pictures, _ = made(tmp_path)
    real = Path.replace

    def full(self: Path, target: Path) -> Path:
        if self.suffix == ".part":
            raise OSError(28, "No space left on device")
        return real(self, target)

    monkeypatch.setattr(Path, "replace", full)
    z, x, y = tile_at(60.17, 24.94, 13)
    with caplog.at_level(logging.INFO, "neoaprs.map"):
        for i in range(3):
            assert await pictures.tile(z, x + i, y) == JPEG
    warned = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(warned) == 1
    assert list((tmp_path / "imagery").rglob("*.part")) == [] and pictures.kept_bytes == 0


def test_the_page_of_what_leaves_the_computer_names_the_host_the_pictures_come_from() -> None:
    page = (Path(__file__).resolve().parent.parent / "docs" / "manual" / "privacy.md").read_text(encoding="utf-8")
    assert f"EOX ({urlsplit(EOX_URL).hostname})" in page
