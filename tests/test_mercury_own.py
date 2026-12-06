"""A Mercury the operator runs himself (type `mercury-own`): that Mercury keys the radio, so NeoAPRS never keys it through
flrig or rigctld nor waits for them, whatever keying an earlier type of the radio left stored; and a Mercury that is
not there is said to be not answering (stand-ins: tests/support/fakemercury.py, tests/support/fakerig.py)."""

import asyncio
from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs import rigkeyer, rigptt
from neoaprs.config import Config
from neoaprs.mercurymodem import Mercury
from neoaprs.rigcontrol import RigControl, spec_of
from neoaprs.radiotype import HF_ID
from neoaprs.source import Backoff
from tests.support import fakemercury
from tests.support.env import remember_stop, until, until_started
from tests.support.fakemercury import Air, FakeMercury, of_radio
from tests.support.fakerig import FakeFlrig, end_left
from tests.support.modemports import own_ports
from tests.support.radioconfig import with_radio
from tests.test_mercury_modem import HF


@pytest.fixture(autouse=True)
def _quick(monkeypatch: pytest.MonkeyPatch) -> None:
    own_ports(monkeypatch)
    monkeypatch.setattr(rigkeyer, "PROBE_SEC", 0.05)
    monkeypatch.setattr(rigkeyer, "RETRY_SEC", (0.02, 0.05))
    monkeypatch.setattr(rigptt, "ANSWER_SEC", 0.3)


def own_radio(url: str, rig_port: int, rtype: str = "mercury-own") -> Config:
    """The settings with radio 2 of `rtype` at `url`, keyed `rig` by flrig as the type before left it stored."""
    host, port = url.removeprefix("socket://").rsplit(":", 1)
    return with_radio(
        replace(HF, mercury_keying="rig"),
        HF_ID,
        type=rtype,
        keying="rig",
        rig=f"flrig:127.0.0.1:{rig_port}",
        tcp_host=host,
        tcp_port=port,
    )


def modem(tmp_path: Path) -> Mercury:
    m = Mercury(
        tmp_path,
        finder=fakemercury.program,
        backoff=Backoff([0.1]),
        control_backoff=Backoff([0.05]),
        **of_radio(tmp_path),
    )
    m.ports = lambda: []
    remember_stop(m.stop)
    return m


def test_the_control_of_an_own_mercury_never_keys_whatever_keying_is_left_stored() -> None:
    config = own_radio("socket://127.0.0.1:8100", 12345)
    own = spec_of(config.radio(HF_ID))
    started = spec_of(own_radio("socket://127.0.0.1:8100", 12345, rtype="mercury").radio(HF_ID))
    assert own is not None and not own.by_control
    assert started is not None and started.by_control, "the Mercury NeoAPRS starts is keyed by the control as set"


async def test_an_own_mercury_sends_while_flrig_does_not_answer_and_flrig_is_never_keyed(tmp_path: Path) -> None:
    fake = await FakeFlrig().start()
    fake.mode = "refuse"
    remember_stop(end_left)
    air = Air(frame_sec=0.2)
    station = air.station()
    await air.start()
    remember_stop(air.aclose)
    config = own_radio(station.url, fake.port)
    m = modem(tmp_path)
    rig = spec_of(config.radio(HF_ID))
    assert rig is not None
    m.control = RigControl(rig, Path(), bool, bool, bool)
    await m.start(config, attach=station.url)
    await until_started(lambda: m.state == "running")
    assert m.rig is None and m.rig_problem == "" and m.frame_hold() == ""
    station.say_control("PTT ON")
    await until(lambda: m.keyed)
    station.say_control("PTT OFF")
    await until(lambda: not m.keyed and m.frame_hold() == "")
    assert fake.keyed == []


async def test_an_own_mercury_that_is_not_running_does_not_answer_until_it_is_started(tmp_path: Path) -> None:
    gone = FakeMercury(Air())
    url, control_port = gone.url, gone.control_port
    await gone.aclose()  # its ports are free: nothing listens there
    m = modem(tmp_path)
    await m.start(own_radio(url, 1), attach=url)
    await until_started(lambda: m.state == "waiting")
    assert m.reason == "no_answer" and m.frame_hold() != ""
    assert "does not answer" in m.describe()

    async def control(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        writer.write(b"IAMALIVE\r")
        await reader.read()
        writer.close()

    server = await asyncio.start_server(control, "127.0.0.1", control_port)
    try:
        await until_started(lambda: m.state == "running")
        assert m.reason == ""
    finally:
        await m.stop()
        server.close()
        await server.wait_closed()
