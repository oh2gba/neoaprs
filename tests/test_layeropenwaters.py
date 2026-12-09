"""Ships from Open Waters on a whole daemon, against the stand-in of tests/support/fakeopenwaters.py:
the User-Agent and the subscription, ships and their credits on the wire, the area limit, an error or a
close for a limit and the back-off after it, the layer switched off, a new Radius, a lost or stalled
connection; and the source alone."""

import asyncio
import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from neoaprs import VERSION, nodevices
from neoaprs.config import Config
from neoaprs.openwaters import area, boxes
from neoaprs.services import layeropenwaters
from neoaprs.services.layerasked import SourceContext
from neoaprs.store import DB_NAME
from tests.support.env import Env, until
from tests.support.fakeopenwaters import FakeOpenWaters, openwaters, position, static
from tests.test_migration_54 import KEY, version_53
from tests.test_scripts import load_script


@pytest.fixture
def under_the_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(nodevices.ENV, "1")


async def started(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **more: str) -> tuple[Env, Any, FakeOpenWaters]:
    server = await openwaters()
    monkeypatch.setenv("NEOAPRS_OPENWATERS_URL", server.url)
    e = Env(tmp_path / "data", web=True, settings={"map/ships": "openwaters", **more})
    await e.start()
    tab = await e.ws()
    await tab.expect("state", "map")
    return e, tab, server


def told(tab: Any) -> list[dict[str, Any]]:
    return [m for m in tab.messages if m["type"] == "layer_things" and m["layer"] == "ships"]


def ships(tab: Any) -> list[dict[str, Any]]:
    tables = told(tab)
    return tables[-1]["things"] if tables else []


def at(e: Env) -> str:
    return e.now().strftime("%Y-%m-%dT%H:%M:%SZ")


def bbox(lat: float, lon: float, radius: int) -> list[list[float]]:
    return [[s, w, n, e] for (s, w), (n, e) in boxes(lat, lon, radius)]


async def test_a_page_that_looks_gets_the_ships_of_the_box_round_the_radius_with_their_credits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    e, tab, server = await started(tmp_path, monkeypatch, **{"map/radius_km": "100"})
    assert server.connections == 0, "nothing is asked while no page looks"
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.subscriptions, 15.0)
    assert server.subscriptions[0].boxes == bbox(60.17, 24.94, 100)
    assert server.agents == [f"NeoAPRS/{VERSION} (https://neo.oh2gba.eu)"]
    assert server.compressed, "permessage-deflate was asked for"
    server.send(
        static(230111000, "AURA", 70, "ROSTOCK", at(e)),
        position(230111000, 60.1, 24.9, at(e), sog=10.0, cog=80.0, heading=79),
        position(230222000, 60.3, 25.1, at(e), sog=0.0, cog=360.0, source="aishub"),
        position(230333000, 58.0, 20.0, at(e), source="kystverket"),  # outside the Radius
        position(230444000, 60.2, 24.8, at(e), source="station:ed25519:abc"),
    )
    await tab.until(lambda: len(ships(tab)) == 3, 15.0)
    aura = next(t for t in ships(tab) if t["id"] == "230111000")
    assert (aura["name"], aura["destination"], aura["ship_type"]) == ("AURA", "ROSTOCK", 70)
    assert (aura["course_deg"], aura["heading_deg"], round(aura["speed_kmh"], 1)) == (80, 79, 18.5)
    last = told(tab)[-1]
    assert (last["source"], last["away"]) == ("openwaters", False)
    assert last["credits"] == ["aishub", "digitraffic"], "only of the ships shown; a volunteer's is Open Waters' own"
    assert server.connections == 1
    await e.stop()


async def test_a_station_that_had_ships_from_aisstream_in_0_42_2_gets_them_from_open_waters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    server = await openwaters()
    monkeypatch.setenv("NEOAPRS_OPENWATERS_URL", server.url)
    version_53(tmp_path / "data" / DB_NAME, {"map/ships": "aisstream", "map/ships_key": KEY})
    e = Env(tmp_path / "data", web=True)
    await e.start()
    tab = await e.ws()
    await tab.expect("state", "map")
    assert e.ctl.config.map_ships == "openwaters"
    assert "map/ships_key" not in await e.ctl.store.settings()
    assert tab.topics["map"]["layers"][1]["source"] == "openwaters"
    assert "map/ships_key" not in tab.topics["config"]["values"] and KEY not in str(tab.messages)
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.subscriptions, 15.0)
    server.send(position(230111000, 60.1, 24.9, at(e)))
    await tab.until(lambda: len(ships(tab)) == 1, 15.0)
    await e.stop()


async def test_the_subscription_waits_for_the_welcome_and_fits_the_area_it_allows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    e, tab, server = await started(tmp_path, monkeypatch, **{"map/radius_km": "300"})
    server.area = 20.0
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.subscriptions, 15.0)
    await tab.quiet(1.5)
    [only] = server.subscriptions
    assert area(_boxes(only.boxes)) <= 20.0 < area(boxes(60.17, 24.94, 300)) and server.open == 1
    await e.stop()


async def test_without_a_welcome_the_subscription_goes_after_a_while_with_the_area_known(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    monkeypatch.setattr(layeropenwaters, "WELCOME_SEC", 0.5)
    e, tab, server = await started(tmp_path, monkeypatch, **{"map/radius_km": "100"})
    server.welcome = False
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.subscriptions, 15.0)
    assert server.subscriptions[0].boxes == bbox(60.17, 24.94, 100) and server.subscriptions[0].after_sec >= 0.4
    await e.stop()


def _boxes(sent: list[list[float]]) -> tuple[tuple[tuple[float, float], tuple[float, float]], ...]:
    return tuple(((s, w), (n, e)) for s, w, n, e in sent)


@pytest.mark.slow("waits out the long back-off after a limit")
async def test_an_error_frame_is_logged_shown_as_nothing_and_backed_off_long(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(layeropenwaters, "AIS_RETRY_SEC", (0.2, 1.0))
    monkeypatch.setattr(layeropenwaters, "LIMITED_RETRY_SEC", (2.0, 4.0))
    e, tab, server = await started(tmp_path, monkeypatch)
    server.error = "subscription not allowed"
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.subscriptions and server.open == 0, 15.0)
    assert "Open Waters answered: subscription not allowed" in caplog.text
    assert "problem" not in tab.topics["map"]["layers"][1], "nothing for the operator to mend"
    await tab.quiet(0.8)
    assert server.connections == 1, "not again soon"
    server.error = ""
    await until(lambda: server.connections == 2 and server.open == 1, 15.0)
    await e.stop()


@pytest.mark.slow("waits out the long back-off after a limit")
async def test_a_close_with_a_reason_is_a_limit_and_waits_long_before_the_next_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(layeropenwaters, "AIS_RETRY_SEC", (0.1, 0.2))
    monkeypatch.setattr(layeropenwaters, "LIMITED_RETRY_SEC", (2.0, 4.0))
    e, tab, server = await started(tmp_path, monkeypatch)
    server.close_reason = "too many connections"
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.closed == 1, 15.0)
    await tab.quiet(0.8)
    assert server.connections == 1, "a plain lost connection would have been made again by now"
    assert "Open Waters closed the connection: too many connections" in caplog.text
    server.close_reason = ""
    await until(lambda: server.connections == 2 and server.open == 1, 15.0)
    await e.stop()


async def test_the_connection_is_closed_when_the_page_stops_looking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    e, tab, server = await started(tmp_path, monkeypatch)
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.open == 1 and server.subscriptions, 15.0)
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": False})
    await until(lambda: server.open == 0, 15.0)
    await tab.quiet(1.0)
    assert server.connections == 1, "nothing is asked while the layer is off"
    await e.stop()


@pytest.mark.slow("serves made-up feeds on the loopback through the layer's rounds")
async def test_a_new_radius_is_one_new_subscription_on_the_same_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    e, tab, server = await started(tmp_path, monkeypatch, **{"map/radius_km": "100"})
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: len(server.subscriptions) == 1, 15.0)
    await tab.send({"cmd": "set_config", "values": {"map/radius_km": "250"}})
    await until(lambda: len(server.subscriptions) == 2, 15.0)
    await tab.quiet(2.5)
    assert len(server.subscriptions) == 2 and server.connections == 1
    assert server.subscriptions[1].boxes == bbox(60.17, 24.94, 250)
    await e.stop()


@pytest.mark.slow("serves made-up feeds on the loopback through the layer's rounds")
async def test_a_lost_or_stalled_connection_is_made_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, under_the_switch: None
) -> None:
    monkeypatch.setattr(layeropenwaters, "STALL_SEC", 2.0)
    monkeypatch.setattr(layeropenwaters, "PING_SEC", 0.5)
    monkeypatch.setattr(layeropenwaters, "AIS_RETRY_SEC", (0.2, 1.0))
    e, tab, server = await started(tmp_path, monkeypatch)
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await until(lambda: server.open == 1 and server.subscriptions, 15.0)
    server.drop()
    await until(lambda: server.connections == 2 and server.open == 1, 15.0)
    assert any(m["away"] for m in told(tab)), "the lost connection was told as away"
    server.stalled = True
    await until(lambda: server.closed >= 2 and server.connections >= 3, 20.0)
    await e.stop()


async def test_without_a_local_stand_in_nothing_goes_to_open_waters(
    tmp_path: Path, under_the_switch: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NEOAPRS_OPENWATERS_URL", "wss://ais.openwaters.io/v1/stream")
    e = Env(tmp_path / "data", web=True, settings={"map/ships": "openwaters"})
    await e.start()
    tab = await e.ws()
    await tab.send({"cmd": "layer_look", "layer": "ships", "on": True})
    await tab.until(lambda: any(m["type"] == "layer_things" for m in tab.messages), 10.0)
    await tab.quiet(1.0)
    assert e.ctl.layers.stream == "" and not e.ctl.layers.stream_on
    assert all(m["away"] for m in told(tab))
    await e.stop()


@pytest.mark.slow("serves made-up feeds on the loopback through the layer's rounds")
async def test_the_probe_runs_the_product_source(capsys: pytest.CaptureFixture[str]) -> None:
    server = await openwaters()
    probe = load_script("openwaters-probe")

    async def feed() -> None:
        await until(lambda: server.subscriptions and server.open, 10.0)
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        server.send(static(230111000, "AURA", 70, "ROSTOCK", now), position(230111000, 60.1, 24.9, now))

    feeding = asyncio.create_task(feed())
    assert await probe.probe(60.17, 24.94, 100, 2.0, server.url) == 0
    await feeding
    out = capsys.readouterr().out
    assert "position reports: 1" in out and "230111000 AURA" in out and "credits owed: digitraffic" in out


# ---- the source alone


def source(url: str = "wss://ais.openwaters.io/v1/stream") -> layeropenwaters.OpenWatersShips:
    ctx = SourceContext(
        "ships",
        "openwaters",
        lambda: Config(),
        lambda: (60.17, 24.94),
        None,  # type: ignore[arg-type]  # never fetches
        "1.0",
        "linux",
        lambda: datetime(2026, 12, 9, 12, 0, tzinfo=UTC),
        time.monotonic,
        True,
        "",
        None,  # type: ignore[arg-type]
        lambda: None,
        lambda: None,
        url,
    )
    return layeropenwaters.OpenWatersShips(ctx, url)


async def test_under_the_switch_no_connection_to_open_waters_is_even_tried(
    under_the_switch: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    tried: list[str] = []

    async def connect(host: str, *args: Any, **kwargs: Any) -> None:
        tried.append(host)
        raise OSError("not here")

    monkeypatch.setattr(layeropenwaters.WebSocketClient, "connect", connect)
    ships = source()
    assert await ships.ask() and tried == []
    assert ships.wait_sec() is not None and ships.wait_sec() > 0, "never at once again"


async def test_failures_in_a_row_wait_longer_each_time_up_to_the_most(monkeypatch: pytest.MonkeyPatch) -> None:
    ships = source()
    monkeypatch.setattr(layeropenwaters.random, "uniform", lambda low, high: high)

    async def failed() -> bool:
        raise OSError("no route")

    monkeypatch.setattr(ships, "_connection", failed)
    waits = []
    for _ in range(8):
        await ships.ask()
        waits.append(round(ships.wait_sec() or 0))
    assert waits[:3] == [10, 20, 40] and waits[-1] == 300


async def test_one_ship_on_a_short_connection_does_not_reset_the_back_off(monkeypatch: pytest.MonkeyPatch) -> None:
    ships = source()

    async def short() -> bool:
        return True  # a ship came, then the server closed at once

    monkeypatch.setattr(ships, "_connection", short)
    for _ in range(3):
        await ships.ask()
    assert ships._failures == 3
