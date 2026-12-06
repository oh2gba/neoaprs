"""The connection to NeoAPRS's own rigctld (neoaprs/riglink.py) against the scripted fake, on a loop whose timers
are skipped: the identity line first, the radio off and the cable pulled, and how a key is sent (`T 1`, `T 3`)."""

import asyncio
import sys
from collections.abc import AsyncIterator

import pytest

from neoaprs.riglink import IDENTITY, LinkPtt, RigForeign, RigLink, RigSilent, identity_answer
from tests.support.env import remember_stop, until
from tests.support.fakerig import Behaviour, FakeRigctld
from tests.support.ptyline import posix_only
from tests.support.virtualtime import virtual_time

CAT = "/dev/ttyUSB0"


@pytest.fixture(autouse=True)
async def _virtual() -> AsyncIterator[None]:
    async with virtual_time():
        yield


async def linked(**fields: object) -> tuple[FakeRigctld, RigLink, list[int]]:
    fake = await FakeRigctld(pathname=CAT, **fields).start()  # type: ignore[arg-type]
    foreign: list[int] = []
    link = RigLink(fake.port, CAT, foreign=lambda: foreign.append(1))
    remember_stop(link.close)
    return fake, link, foreign


async def test_the_identity_line_goes_first_on_each_connection_and_then_the_commands_in_order() -> None:
    fake, link, _ = await linked()
    assert await link.ask(["f", "m"]) == ["14074000", "PKTUSB", "3000"]
    assert await link.ask(["F 7054100"]) == ["RPRT 0"]
    assert fake.heard() == [IDENTITY, "f", "m", "F 7054100"] and fake.connections == 1 and link.connected


async def test_a_program_that_names_another_cat_port_is_told_nothing_else_and_said_to_be_foreign() -> None:
    fake, link, foreign = await linked(behaviour=Behaviour.FOREIGN)
    with pytest.raises(RigForeign):
        await link.ask(["T 1", "t"], urgent=True)
    assert fake.heard() == [IDENTITY] and foreign == [1] and fake.ptt == 0 and not link.connected


async def test_a_radio_that_is_off_is_silent_and_asked_again_with_a_growing_wait() -> None:
    fake, link, _ = await linked(behaviour=Behaviour.RADIO_OFF)
    for _ in range(4):
        with pytest.raises(RigSilent) as e:
            await link.ask(["f", "m"])
        assert not e.value.answered and not link.connected
        await asyncio.sleep(link.backoff.delays_sec[-1])
    tried = [line.at for line in fake.lines if line.text == IDENTITY]
    gaps = [b - a for a, b in zip(tried, tried[1:], strict=False)]
    assert len(tried) == 4 and fake.unanswered == 4 and all(gap >= fake.close_after for gap in gaps)


async def test_a_question_while_the_link_waits_to_try_again_is_silent_at_once_and_a_key_command_tries_at_once() -> None:
    fake, link, _ = await linked(behaviour=Behaviour.RADIO_OFF)
    with pytest.raises(RigSilent):
        await link.ask(["f", "m"])
    loop = asyncio.get_running_loop()
    asked = loop.time()
    with pytest.raises(RigSilent):
        await link.ask(["f", "m"])
    assert loop.time() - asked < 0.5 and fake.connections == 1, "no connection while the back-off runs"
    with pytest.raises(RigSilent):
        await link.ask(["T 0", "t"], urgent=True)
    assert fake.connections == 2, "a key command does not wait for the back-off"


async def test_a_cable_pulled_while_connected_is_silent_and_answers_again_once_it_is_back() -> None:
    fake, link, _ = await linked(behaviour=Behaviour.CABLE_PULLED)
    assert await link.ask(["f"]) == ["14074000"]
    fake.pull()
    with pytest.raises(RigSilent):
        await link.ask(["f"])
    fake.plug_in()
    await until(lambda: link.backoff.index > 0)
    for _ in range(10):
        try:
            assert await link.ask(["f"]) == ["14074000"]
            break
        except RigSilent:
            await asyncio.sleep(link.backoff.delays_sec[-1])
    assert link.connected and fake.connections >= 2


@pytest.mark.parametrize(("data", "down"), [(False, "T 1"), (True, "T 3")], ids=["plain", "data"])
async def test_a_key_down_is_t_1_or_t_3_for_a_model_that_keys_data_and_a_key_up_t_0(data: bool, down: str) -> None:
    fake, link, _ = await linked()
    ptt = LinkPtt(link, 4, data)
    await ptt.set(True)
    assert fake.ptt == int(down[-1])
    await ptt.set(False)
    assert fake.heard()[1:] == [down, "t", "T 0", "t"] and fake.ptt == 0 and ptt.address() == "own:4"


async def test_a_closed_link_is_silent_and_a_link_to_no_program_keyed_nothing() -> None:
    _, link, _ = await linked()
    link.point(0)
    with pytest.raises(RigSilent) as e:
        await link.ask(["T 1", "t"], urgent=True)
    assert e.value.answered, "nothing listens: nothing was keyed"
    await link.close()
    with pytest.raises(RigSilent):
        await link.ask(["t"])


async def test_an_answer_over_the_limit_drops_the_connection_and_the_next_answer_is_its_own() -> None:
    fake, link, _ = await linked()
    await link.ask(["t"])
    fake.mode = "huge"
    with pytest.raises(RigSilent):
        await link.ask(["t"])
    assert not link.connected
    fake.mode = "ok"
    await asyncio.sleep(2.0)  # (the back-off)
    assert await link.ask(["f"]) == ["14074000"]


async def test_a_late_answer_of_the_rigctld_before_a_restart_retires_nothing() -> None:
    gate = asyncio.Event()
    old, link, foreign = await linked(behaviour=Behaviour.FOREIGN, gate=gate)
    new = await FakeRigctld(pathname=CAT).start()
    asking = asyncio.ensure_future(link.ask(["t"], urgent=True))
    await until(lambda: IDENTITY in old.heard())
    link.point(new.port)
    gate.set()
    with pytest.raises(RigSilent):
        await asking
    assert foreign == [], "the new program is not taken for a foreign one"
    assert await link.ask(["f"]) == ["14074000"] and new.heard()[0] == IDENTITY


async def test_closing_the_link_ends_the_question_on_the_wire() -> None:
    fake, link, _ = await linked()
    await link.ask(["t"])
    fake.gate = asyncio.Event()  # no answer from here on
    asking = asyncio.ensure_future(link.ask(["f"]))
    await until(lambda: "f" in fake.heard())
    await link.close()
    async with asyncio.timeout(1.0):
        with pytest.raises(RigSilent):
            await asking
    fake.gate.set()


@posix_only  # on Windows a CAT port is a COM port, ASCII alone
async def test_a_cat_port_with_a_letter_outside_ascii_is_known_in_the_answer_of_its_own_rigctld() -> None:
    port = "/dev/serial/by-id/usb-Jörg_CAT-if00"
    fake = await FakeRigctld(pathname=port).start()
    foreign: list[int] = []
    link = RigLink(fake.port, port, foreign=lambda: foreign.append(1))
    remember_stop(link.close)
    assert await link.ask(["f"]) == ["14074000"] and foreign == []


def test_a_com_port_is_its_own_rigctlds_answer_as_it_is() -> None:
    assert identity_answer("COM7") == b"rig_pathname=COM7"
    assert identity_answer("\\\\.\\COM12") == b"rig_pathname=\\\\.\\COM12"


@pytest.mark.skipif(sys.platform != "win32", reason="the ANSI code page is Windows's")
def test_on_windows_the_answer_is_in_the_ansi_code_page_the_c_runtime_makes_argv_in() -> None:
    port = "/dev/ttyJörg"
    if sys.platform == "win32":
        import ctypes

        size = ctypes.windll.kernel32.WideCharToMultiByte(0, 0, port, -1, None, 0, None, None)
        ansi = ctypes.create_string_buffer(size)
        ctypes.windll.kernel32.WideCharToMultiByte(0, 0, port, -1, ansi, size, None, None)
        assert identity_answer(port) == b"rig_pathname=" + ansi.value


async def test_a_key_down_whose_caller_gave_up_while_the_link_connected_is_never_written(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake, link, _ = await linked()
    connect = link._connect

    async def slow() -> None:
        await asyncio.sleep(6.0)
        await connect()

    monkeypatch.setattr(link, "_connect", slow)
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(link.ask(["T 1"], urgent=True), 5.1)
    monkeypatch.setattr(link, "_connect", connect)
    assert await link.ask(["T 0"], urgent=True) == ["RPRT 0"]
    assert "T 1" not in fake.heard() and fake.ptt == 0
