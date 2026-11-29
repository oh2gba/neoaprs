"""Seven simulated days of one station with everything on: six Dummy radios of three kinds, the
gateway to a fake APRS-IS with a feed of its own, the digipeater, a GPS, the aircraft layer and the
satellites, the HF tests board, the chat and the update check against stand-ins, messages and acks
both ways, bulletins, and a page connected the whole time beside one that comes and goes each hour.

Each simulated hour tests/support/soak.py measures what the daemon holds; the soak fails when a
measure grows without bound, a WARNING comes more often than its rule allows, an ERROR is logged,
or a table holds more than its bound. The record of the hours is written to NEOAPRS_SOAK_RECORD
(the nightly workflow keeps it), else into the test's folder. It runs longer than a test's limit, and
pytest's own capture of the log would keep every line of the week: NEOAPRS_TEST_LIMIT_SEC=2400
pytest -m nightly -p no:logging -o faulthandler_timeout=0 tests/test_soak.py (the stack dump after
two minutes once ended the process with a segmentation fault).
"""

import asyncio
import json
import logging
import os
import random
import sys
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from neoaprs import controller as controller_module, dummyline, station as station_module, tasks
from neoaprs.aprsis import passcode_of
from neoaprs.clock import iso, utc
from neoaprs.controller import Controller
from neoaprs.dummyscene import call_of
from neoaprs.services.beacon import Beacon
from neoaprs.store import DB_NAME
from tests.support import soak
from tests.support.clock import FixedClock
from tests.support.env import Env, until, until_started
from tests.support.fakeaprsis import FakeAprsIs, fake_aprsis
from tests.support.fakechat import FakeChat, chat_server
from tests.support.fakelayers import SATELLITES_PATH, FakeLayers, layers_server, satellites_file
from tests.support.fakeskeds import FakeSkeds, skeds_server
from tests.support.fakeversionpage import version_page
from tests.support.gps import FakeGpsd, fake_gpsd, tpv
from tests.support.wsclient import WsClient

pytestmark = [
    pytest.mark.skipif(sys.platform != "linux", reason="the measures are read from /proc"),
]

START = utc(2026, 11, 2, 0, 0, 0)
DAYS = int(os.environ.get("NEOAPRS_SOAK_DAYS", "7"))
STEP_SEC = 60  # the clock moves a minute at a time ...
STEP_WAIT_SEC = 0.03  # ... after this much real time, once every timer has seen the minute before
TICK_SEC = 0.002  # how often a Dummy line, a beacon and the own senders look at the clock
ME = "OH2GBA"
HELSINKI = (60.17, 24.94)
FM1, HF1, FM2, HF2, LORA1, LORA2 = 1, 2, 3, 4, 5, 6
# Who answers a message in each Dummy world (neoaprs/dummyscene.py, dummyhfscene.py, dummylorascene.py)
ANSWERS = {FM1: call_of("Q1ABC", FM1), FM2: call_of("Q1ABC", FM2), HF1: "Q3TKU", LORA1: call_of("Q9KOT", LORA1)}
# The internet's stations: a hundred that stay, and each day twenty that are new
STAYING, NEW_A_DAY = 100, 20
FEED_PER_STEP = 4  # lines of the feed each simulated minute
# Packets and stations are kept a day here (seven by the policy), so that a table that is pruned
# is level after the warm-up: the prune itself runs every six simulated hours
KEEP_DAYS = 1
# A station's track holds its last fifty places (station.TRACK_MAX): a station that sends every
# half hour fills it in a day, so here it holds five, and the tracks are full within the warm-up
TRACK_MAX = 5
# Each WARNING the soak may log, how often a day, and why it comes
RULES = [
    soak.WarningRule(
        "neoaprs.db: a write of the database ran for ",
        24,
        "how fast the machine's disk was while others ran beside the soak (tests/support/logs.py, SLOW_DISK)",
    ),
    soak.WarningRule(
        "neoaprs.beacon: no beacon: the receiver has no position fix yet",
        4,
        "at the start, before the GPS's first fix: once for each radio that sends beacons",
    ),
    soak.WarningRule(
        "neoaprs.mercury: no Mercury program at ",
        2,
        "at the start, once for each Dummy Mercury radio: a tree from git has no Mercury of its own",
    ),
    soak.WarningRule(
        "neoaprs.mercury: Mercury: waiting: the Mercury program is not in this installation",
        2,
        "the same, as the radio's state",
    ),
]
# The oldest row a pruned table may hold, in hours: what is kept, and one prune's six hours more
# (controller.PRUNE_EVERY_SEC), and an hour that the round may lag on the stepped clock of a busy machine
BOUNDS = {table: KEEP_DAYS * 24 + 6 + 1 for table in soak.AGED}
# Every message is kept, whatever its age and however many there are (tests/test_messaging.py,
# "no message is dropped by count or by age"): these grow by the messages of the week
KEPT = ("message", "message_attempt", "message_hop")


def every_on(clock: FixedClock) -> Callable[..., Awaitable[None]]:
    """tasks.every with its waits on the soak's clock, for the controller's rounds: the care of the
    database every six simulated hours and the station book's recount every minute, as on a station
    that runs a week (the services' own timers look at the clock every TICK_SEC)."""

    async def every(sec: Any, fn: tasks.Round, what: str, first: float | None = None, at_start: bool = False) -> None:
        failures = tasks.Failures(what)
        if at_start:
            await tasks._round(fn, failures)
        wait = first
        while True:
            due = clock() + timedelta(seconds=wait if wait is not None else sec() if callable(sec) else sec)
            while clock() < due:
                await asyncio.sleep(0.005)
            wait = None
            await tasks._round(fn, failures)

    return every


class Station:
    """The daemon, its stand-ins and its clock."""

    def __init__(
        self, tmp_path: Path, clock: FixedClock, aprsis: FakeAprsIs, gpsd: FakeGpsd, layers: FakeLayers, version: str
    ) -> None:
        self.clock = clock
        self.aprsis, self.gpsd, self.layers = aprsis, gpsd, layers
        self.ticked: dict[object, Any] = {}
        self.e = Env(
            tmp_path,
            clock=clock,
            radio=False,
            web=True,
            settings={
                "station/lat": str(HELSINKI[0]),
                "station/lon": str(HELSINKI[1]),
                "tnc/profile": "dummy",
                "hf/enabled": "true",
                "hf/profile": "dummy-hf",
                "beacon/interval_min": "20",
                "digi/enabled": "true",
                "messages/alert": "false",
                "station/status": "QRV 145.500",
                "status/source": "text",
                "status/interval_min": "60",
                "igate/enabled": "true",
                "igate/gate": "true",
                "igate/server": aprsis.address,
                "igate/password": passcode_of(ME),
                "gps/source": "gpsd",
                "gps/host": gpsd.address,
                "map/aircraft": "receiver",
                "map/aircraft_host": layers.address,
                "update/url": version,
            },
        )
        ctl = self.e.ctl
        self.e.mercury._finder = lambda: None
        ctl.messaging.tick_sec = ctl.ownobjects.tick_sec = ctl.ownbulletins.tick_sec = TICK_SEC
        self.senders: tuple[object, ...] = (ctl.ownobjects, ctl.ownbulletins)
        for repeater in self.senders:
            tick = repeater.tick  # type: ignore[attr-defined]
            repeater.tick = self._seen(repeater, tick)  # type: ignore[attr-defined]

    def _seen(self, owner: object, tick: Callable[[], bool]) -> Callable[[], bool]:
        def ticked() -> bool:
            sent = tick()
            self.ticked[owner] = self.clock()
            return sent

        return ticked

    async def minute(self) -> None:
        """The clock a minute on, once every beacon and sender has seen the minute it stands at."""
        ctl = self.e.ctl
        await until(
            lambda: (
                all(self.ticked.get(r.beacon) == self.clock() for r in ctl.radios.all() if r.beacon.running)
                and all(self.ticked.get(s) == self.clock() for s in self.senders)
            )
        )
        self.clock.advance(STEP_SEC)
        await asyncio.sleep(STEP_WAIT_SEC)


def internet_line(rng: random.Random, day: int) -> bytes:
    """A line of the feed: a position of a station near the station, now and then a message to us
    or a status."""
    if rng.random() < 0.8:
        call = f"OH{rng.randrange(10)}IS{rng.randrange(STAYING):02d}"
    else:
        call = f"OH{day % 10}N{day % 26 + 10:02d}{rng.randrange(NEW_A_DAY):02d}"[:9]
    lat = HELSINKI[0] + rng.uniform(-1.0, 1.0)
    lon = HELSINKI[1] + rng.uniform(-2.0, 2.0)
    where = f"{int(lat):02d}{(lat % 1) * 60:05.2f}N/{int(lon):03d}{(lon % 1) * 60:05.2f}E"
    kind = rng.random()
    info = f"!{where}-internet station" if kind < 0.9 else f">QRV {rng.randrange(144000, 146000) / 1000:.3f}"
    return f"{call}>APRS,TCPIP*,qAC,T2FINLAND:{info}".encode()


@pytest.fixture
async def stand_ins(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[dict[str, Any]]:
    aprsis = await fake_aprsis()
    gpsd = await fake_gpsd()
    layers = await layers_server()
    layers.route("/tar1090/data/aircraft.json", body=b'{"now": 1794812336, "aircraft": []}')
    layers.route(SATELLITES_PATH, body=satellites_file())
    layers.route(
        "/frequencies.json", body=json.dumps({"frequencies": [{"band": "30 m", "dial": "10.1462 MHz USB"}]}).encode()
    )
    chat, skeds = await chat_server(), await skeds_server()
    skeds.rows = []
    version = await version_page({"version": "0.0.1", "url": "https://oh2gba.github.io/neoaprs/", "message": ""})
    monkeypatch.setenv("NEOAPRS_UPDATE_CHECK", "1")
    for name, url in (
        ("NEOAPRS_CHAT_URL", chat.url),
        ("NEOAPRS_SKEDS_URL", skeds.url),
        ("NEOAPRS_FREQUENCIES_URL", layers.url + "/frequencies.json"),
        ("NEOAPRS_SATELLITES_URL", layers.url + SATELLITES_PATH),
        ("NEOAPRS_LAYERS_URL", layers.url),
        ("NEOAPRS_AISSTREAM_URL", layers.url),
        ("NEOAPRS_SUPPORT_URL", layers.url),
    ):
        monkeypatch.setenv(name, url)
    yield {"aprsis": aprsis, "gpsd": gpsd, "layers": layers, "chat": chat, "skeds": skeds, "version": version.url}


def forget_what_the_stand_ins_kept(page: WsClient, stand: dict[str, Any]) -> None:
    """The stand-ins and the test's page keep all they get: emptied each hour, so that what the soak
    measures is the daemon's."""
    page.messages.clear()
    page.binary.clear()
    page._read = 0
    stand["aprsis"].received.clear()
    stand["gpsd"].received.clear()
    stand["layers"].requests.clear()
    stand["skeds"].gets.clear()
    stand["skeds"].posts.clear()


def quick(monkeypatch: pytest.MonkeyPatch, station: list[Station], clock: FixedClock) -> None:
    monkeypatch.setattr(dummyline, "TICK_SEC", TICK_SEC)
    monkeypatch.setattr(controller_module, "LOG_KEEP_DAYS", KEEP_DAYS)
    monkeypatch.setattr(controller_module, "INTERNET_KEEP_DAYS", KEEP_DAYS)
    monkeypatch.setattr(station_module, "TRACK_MAX", TRACK_MAX)
    monkeypatch.setattr(controller_module, "every", every_on(clock))
    made: Callable[[Controller, object], Beacon] = Controller._make_beacon  # type: ignore[assignment]

    def beacon(self: Controller, radio: object) -> Beacon:
        b = made(self, radio)
        rng = random.Random(b.radio.id)
        b.tick_sec, b.retry_sec, b.jitter = TICK_SEC, 0.05, lambda most: rng.uniform(0.0, most)
        tick = b._tick

        def ticked() -> None:
            tick()
            if station:
                station[0].ticked[b] = b.clock()

        b._tick = ticked  # type: ignore[method-assign]
        return b

    monkeypatch.setattr(Controller, "_make_beacon", beacon)


@pytest.mark.nightly("seven simulated days of a whole station, about twenty minutes")
async def test_a_week_of_a_station_with_everything_on_holds_level_and_logs_nothing_it_should_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stand_ins: dict[str, Any]
) -> None:
    clock = FixedClock(START)
    holder: list[Station] = []
    quick(monkeypatch, holder, clock)
    tally = soak.LogTally()
    root = logging.getLogger()
    root.addHandler(tally)
    level = root.level
    root.setLevel(logging.DEBUG)
    station = Station(
        tmp_path / "data", clock, stand_ins["aprsis"], stand_ins["gpsd"], stand_ins["layers"], stand_ins["version"]
    )
    holder.append(station)
    e = station.e
    hours: list[soak.Hour] = []
    record = Path(os.environ.get("NEOAPRS_SOAK_RECORD") or tmp_path / "soak-hours.jsonl")
    rng = random.Random(7)
    chat: FakeChat = stand_ins["chat"]
    skeds: FakeSkeds = stand_ins["skeds"]
    try:
        await e.start(connected=False)
        for type in ("dummy", "dummy-hf", "dummy-lora", "dummy-lora"):
            await e.ctl.add_radio(type)
        assert [(s.id, s.type) for s in e.ctl.config.live_radios] == [
            (FM1, "dummy"),
            (HF1, "dummy-hf"),
            (FM2, "dummy"),
            (HF2, "dummy-hf"),
            (LORA1, "dummy-lora"),
            (LORA2, "dummy-lora"),
        ]
        await until_started(lambda: all(r.usable and r.beacon.running for r in e.ctl.radios.all()))
        await until_started(lambda: e.ctl.igate.state == "connected")
        if os.environ.get("NEOAPRS_SOAK_PLANT") == "packets":
            planted: list[object] = []  # a planted leak, to show the soak fails on one
            e.ctl.radio_packet.connect(planted.append)
        page = await e.ws()
        # It keeps no copy of the topics: its stations' tracks, up to fifty places each, would fill
        # for days in this process and be measured as the daemon's
        page._apply = lambda message: None  # type: ignore[method-assign]
        await page.send({"cmd": "layer_look", "layer": "aircraft", "on": True})
        database = e.dir / DB_NAME
        sent: list[int] = []
        for hour in range(DAYS * 24):
            day = hour // 24
            visitor = await e.ws()
            await visitor.send({"cmd": "layer_look", "layer": "aircraft", "on": True})
            await visitor.until(lambda v=visitor: "radios" in v.topics and bool(v.of("layer_things")))
            if hour % 24 == 1:
                e.ctl.ownbulletins.post("bulletin", f"net tonight, day {day + 1}")
            if hour % 6 == 2:
                chat.add("OH2CHT", f"hour {hour}", at=iso(clock()) or "")
                skeds.rows = [
                    {
                        "id": f"{hour:012x}",
                        "call": "OH2SKD",
                        "from": iso(clock() + timedelta(hours=2)) or "",
                        "to": iso(clock() + timedelta(hours=4)) or "",
                        "dial": "7.0541 MHz USB",
                        "note": "Mercury, 10 W",
                    }
                ]
            for minute in range(60):
                for _ in range(FEED_PER_STEP):
                    stand_ins["aprsis"].send(internet_line(rng, day))
                stand_ins["gpsd"].send(tpv(HELSINKI[0] + 0.001 * (minute % 5), HELSINKI[1], time=iso(clock())))
                if minute == 5:
                    radio = (FM1, FM2, LORA1, HF1)[hour % 4]
                    record_of = await e.ctl.messaging.send(ANSWERS[radio], f"hour {hour}")
                    sent.append(record_of.id)
                if minute == 30 and hour % 3 == 0:
                    stand_ins["aprsis"].send(
                        f"OH{hour % 10}IS01>APRS,TCPIP*,qAC,T2FINLAND::{ME:9}:from the internet {hour}{{{hour % 90 + 1}".encode()
                    )
                await station.minute()
            await visitor.aclose()
            e.pages.remove(visitor)
            forget_what_the_stand_ins_kept(page, stand_ins)
            await e.settled()
            hours.append(soak.measure(hour, len(asyncio.all_tasks()), database, tally, clock(), ME))
            soak.write(hours, record)
        states = [getattr(e.ctl.messaging.get(i), "state", None) for i in sent]
        assert page.closed_with is None, "the page that stays is connected all the week"
        assert max(len(s.track) for s in e.ctl.stationbook.stations()) == TRACK_MAX
    finally:
        root.removeHandler(tally)
        root.setLevel(level)
        await e.stop()
    soak.write(hours, record)
    found = [
        *soak.errors(hours),
        *soak.warned_too_often(hours, RULES),
        *soak.over_bounds(hours, BOUNDS),
        *(soak.grown(hours, kept=KEPT) if DAYS == 7 else []),
    ]
    acked = sum(s == "acked" for s in states)
    assert acked >= len(states) - 4, f"of {len(states)} messages {acked} acked: {states}"
    assert not found, "\n".join(found)
