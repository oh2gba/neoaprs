"""The order in which a radio's own rigctld is told things (neoaprs/riglink.py, rigcontrol.py), on a loop whose
timers are skipped: a key command before the reader's questions and never overtaking one on the wire, no
question while the rig is keyed nor a second after, and the stop: the key-up confirmed, then the control, then
the program, with its limit."""

import asyncio
import logging
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from neoaprs import rigkeyer
from neoaprs.riglink import KEY, READ, LinkPtt, RigLink
from neoaprs.rigcontrol import AFTER_KEY_SEC, KEYUP_WAIT_SEC
from neoaprs.rigfollow import MARKER_FILE
from neoaprs.rigkeyer import RigKeyer
from tests.support.env import remember_stop, until
from tests.support.fakerig import Behaviour, FakeRigctld, end_left
from tests.support.virtualtime import virtual_time
from tests.test_rigcontrol import CAT, Air, controlled, now, reads

assert KEY < READ


@pytest.fixture(autouse=True)
async def _virtual() -> AsyncIterator[None]:
    async with virtual_time():
        yield


async def test_a_key_command_goes_before_the_questions_that_wait_and_after_the_one_on_the_wire() -> None:
    fake = await FakeRigctld(pathname=CAT, behaviour=Behaviour.SLOW, delay=0.5).start()
    link = RigLink(fake.port, CAT)
    remember_stop(link.close)
    await link.ask(["t"])
    first = asyncio.ensure_future(link.ask(["f", "m"]))
    await until(lambda: "f" in fake.heard())
    then = asyncio.ensure_future(link.ask(["f"]))
    key = asyncio.ensure_future(LinkPtt(link, 3, False).set(True))
    await asyncio.gather(first, then, key)
    assert fake.heard()[2:] == ["f", "m", "T 1", "t", "f"]
    m_answered = next(line.at for line in fake.said if line.text.startswith("PKTUSB"))
    t_sent = next(line.at for line in fake.lines if line.text == "T 1")
    assert t_sent >= m_answered, "a command on the wire is never overtaken"


async def test_the_reader_asks_nothing_while_the_rig_is_keyed_nor_for_a_second_after(tmp_path: Path) -> None:
    fake, _, _, air = await controlled(tmp_path)
    air.keyed = True
    keyed = now()
    await asyncio.sleep(20.0)
    assert reads(fake, keyed + 0.3) == []
    air.keyed = False
    up = now()
    await until(lambda: reads(fake, up))
    assert reads(fake, up)[0] >= up + AFTER_KEY_SEC - 0.3


async def test_the_stop_waits_for_the_key_up_then_ends_the_link_and_then_the_program(tmp_path: Path) -> None:
    fake, control, program, _ = await controlled(tmp_path)
    keyer = RigKeyer(control.ptt(), lambda: None, marker=tmp_path / MARKER_FILE)
    remember_stop(keyer.stop)
    remember_stop(end_left)
    keyer.start()
    keyer.key(True, 30.0)
    await until(lambda: fake.ptt == 1)
    await keyer.stop()  # the modem's stop, first
    await control.stop()
    key_up = next(line.at for line in fake.lines if line.text == "T 0")
    assert fake.ptt == 0 and program.stopped and key_up <= program.stopped[0]


@pytest.mark.expects_errors
async def test_a_key_up_not_confirmed_holds_the_stop_ten_seconds_at_most_and_the_mark_stays(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(rigkeyer, "STOP_SEC", 0.5)
    remember_stop(end_left)
    fake, control, program, _ = await controlled(tmp_path, air=Air())
    keyer = RigKeyer(control.ptt(), lambda: None, marker=tmp_path / MARKER_FILE)
    remember_stop(keyer.stop)
    remember_stop(end_left)
    keyer.start()
    keyer.key(True, 30.0)
    await until(lambda: fake.ptt == 1)
    fake.mode = "stuck"  # the key-up is not taken
    await keyer.stop()
    began = now()
    await control.stop()
    assert KEYUP_WAIT_SEC <= now() - began < KEYUP_WAIT_SEC + 1.0 and program.stopped
    assert (tmp_path / MARKER_FILE).read_text() == "own:3", "the next start keys up first"
    assert any(
        r.levelno == logging.ERROR and "did not confirm the key-up within" in r.getMessage() for r in caplog.records
    )
