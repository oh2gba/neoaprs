"""A Packet radio (Direwolf on a sound card) keyed by its control, the operator's flrig or rigctld: Direwolf keys
nothing itself and sends longer flags first; its `PTT 0 = 1` and `PTT 0 = 0` lines key the rig."""

import logging
import sys
from pathlib import Path

import pytest

from neoaprs import direwolf, direwolfmodem, direwolftune, rigkeyer, rigptt
from neoaprs.direwolf import conf_text
from neoaprs.claims import Claims
from neoaprs.mercury import Keying
from neoaprs.rigfollow import MARKER_FILE, NO_CONTROL
from neoaprs.rigcontrol import ControlSlot, Kind, RigControl, RigSpec
from neoaprs.rigkeyer import RIG_SILENT, RigKeyer
from tests.support import fakedirewolf
from tests.support.env import remember_stop, until, until_started
from tests.support.fakedriver import spec
from tests.support.fakerig import FakeFlrig, FakeRig, FakeRigctld, end_left
from tests.test_direwolf_modem import (
    CARD,
    _ports_of_this_test as _ports_of_this_test,
    _winmm_numbers_of_the_made_up_cards as _winmm_numbers_of_the_made_up_cards,
    kiss_send,
    modem,
    running,
)


def control_of(fake: FakeRig, radio: int = 3) -> RigControl:
    """The control of a radio whose Radio control is the operator's flrig or rigctld at the fake (not reading)."""
    kind: Kind = "flrig" if isinstance(fake, FakeFlrig) else "rigctld"
    return RigControl(RigSpec(radio, kind, host="127.0.0.1", port=fake.port, by_control=True), Path(), bool, bool, bool)


FAKES = pytest.mark.parametrize("fake_kind", [FakeFlrig, FakeRigctld], ids=["flrig", "rigctld"])


@pytest.fixture(autouse=True)
def _quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rigkeyer, "PROBE_SEC", 0.05)
    monkeypatch.setattr(rigkeyer, "RETRY_SEC", (0.02, 0.05))
    monkeypatch.setattr(rigkeyer, "STOP_SEC", 0.5)
    monkeypatch.setattr(rigkeyer, "RECHECK_SEC", 0.05)
    monkeypatch.setattr(rigptt, "ANSWER_SEC", 0.3)
    remember_stop(end_left)


def test_direwolf_keyed_by_its_control_has_no_ptt_line_and_sends_longer_flags_first() -> None:
    for keying in (Keying("rig"), Keying("rig", "dtr")):
        text = conf_text("plughw:1,0", keying, 8002)
        assert "\nPTT " not in text and f"TXDELAY {direwolf.RIG_TXDELAY_MS // 10}\n" in text
    assert "TXDELAY" not in conf_text("plughw:1,0", Keying("vox"), 8002), "the others keep Direwolf's own 300 ms"
    assert direwolf.RIG_TXDELAY_MS > 300


def test_a_key_down_may_last_the_flags_the_frames_handed_and_the_tail() -> None:
    one = direwolf.keyed_limit(1200, 1)
    assert 3.5 < one < 5.0 and direwolf.keyed_limit(1200, 3) == pytest.approx(one + 2 * direwolf.frame_sec(1200))
    assert direwolf.frame_sec(300) == pytest.approx(4 * direwolf.frame_sec(1200))


@FAKES
async def test_a_frame_handed_to_direwolf_keys_the_rig_and_its_end_lets_it_go(tmp_path: Path, fake_kind: type) -> None:
    fake = await fake_kind().start()
    m = modem(tmp_path)
    m.control = control_of(fake)
    await m.start(CARD, "rig", 0)
    await running(m)
    await until(lambda: m.frame_hold() == "")
    assert "PTT" not in (m.home / direwolf.CONF_FILE).read_text()
    assert await kiss_send(m.kiss_port, b"\xc0\x00frame\xc0") == b"\xc0\x00frame\xc0"
    await until(lambda: len(fake.downs) == 1 and fake.ptt == 0 and m.rig is not None and m.rig.state is False)
    assert m.frames_keyed == 1 and m.rig_problem == ""
    await m.stop()


@FAKES
async def test_a_direwolf_that_dies_keyed_lets_the_rig_go(tmp_path: Path, fake_kind: type) -> None:
    fake = await fake_kind().start()
    m = modem(tmp_path, die_after_sec=1.5)
    m.control = control_of(fake)
    await m.start(CARD, "rig", 0)
    await running(m)
    m._line("PTT 0 = 1")  # as Direwolf says it; then it dies
    await until(lambda: fake.ptt == 1)
    await until_started(lambda: m.reason == "stopped")
    await until(lambda: fake.ptt == 0)
    await m.stop()


@FAKES
@pytest.mark.expects_errors  # (on Windows a closed port gives no answer in time: the key-down may have keyed)
async def test_a_rig_program_that_stops_answering_holds_the_frames_of_a_packet_radio(
    tmp_path: Path, fake_kind: type
) -> None:
    fake = await fake_kind().start()
    m = modem(tmp_path)
    m.control = control_of(fake)
    await m.start(CARD, "rig", 0)
    await running(m)
    await until(lambda: m.frame_hold() == "")
    await fake.die()
    m._line("PTT 0 = 1")
    await until(lambda: m.rig_problem == "rig_silent" and m.frame_hold() == RIG_SILENT)
    await m.stop()


async def test_the_keying_test_of_a_radio_keyed_through_rigctld_keys_the_rig(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(direwolfmodem, "RIG_MARGIN_SEC", 30.0)  # the end of the run lets the rig go, not the limit
    if sys.platform == "win32":  # a busy runner takes seconds to start the program that keys
        monkeypatch.setattr(direwolftune, "KEY_TEST_SEC", 15.0)
    fake = await FakeRigctld().start()
    m = modem(tmp_path)
    m.control = control_of(fake)
    await m.start(CARD, "rig", 0)
    await running(m)
    await until(lambda: m.frame_hold() == "")
    await m.key_test()
    await until_started(lambda: fake.ptt == 1)
    await until_started(lambda: not m.test and fake.ptt == 0)
    assert [run[-2:] for run in fakedirewolf.runs(m.home) if "-x" in run] == [["-x", "p"]], "the PTT alone, no tone"
    await m.stop()


@FAKES
async def test_the_key_up_goes_out_before_direwolf_is_stopped(tmp_path: Path, fake_kind: type) -> None:
    fake = await fake_kind().start()
    m = modem(tmp_path)
    m.control = control_of(fake)
    await m.start(CARD, "rig", 0)
    await running(m)
    await until(lambda: m.frame_hold() == "")
    m._line("PTT 0 = 1")
    await until(lambda: fake.ptt == 1)
    at_program_stop: list[int] = []
    program_stop = m._program.stop
    m._program.stop = lambda: (at_program_stop.append(fake.ptt), program_stop())[1]  # type: ignore[method-assign]
    await m.stop()
    assert at_program_stop == [0]


async def test_a_second_radio_on_the_same_rig_program_gets_no_control_holds_its_frames_and_never_ends_the_first_ones_frame(
    tmp_path: Path,
) -> None:
    fake = await FakeRigctld().start()
    claims = Claims()
    a, b = modem(tmp_path, claims=claims, holder=3), modem(tmp_path, claims=claims, holder=4)
    first, second = ControlSlot(3, claims, a.home), ControlSlot(4, claims, b.home)
    rig = f"rigctld:127.0.0.1:{fake.port}"
    await first.start(spec(3, "fm", type="direwolf", rig=rig, keying="rig"), a)
    remember_stop(lambda: first.stop(a))
    await a.start(CARD, "rig", 0)
    await running(a)
    await until(lambda: a.frame_hold() == "")
    a._line("PTT 0 = 1")
    await until(lambda: fake.ptt == 1)
    await second.start(spec(4, "fm", type="direwolf", rig=rig, keying="rig"), b)
    assert b.control is None and claims.holder_of("serial", f"rig loopback:{fake.port}") == 3
    await b.start("plughw:CARD=Device,DEV=0", "rig", 0)
    await running(b)
    assert b.rig is None and b.frame_hold() == NO_CONTROL, "keyed by a control it has not: its frames wait"
    assert b.rig_problem == "no_control"
    b._line("PTT 0 = 1")
    b._line("PTT 0 = 0")
    assert fake.ptt == 1 and [k.on for k in fake.keyed] == [True]
    await b.stop()
    await second.stop(b)
    assert fake.ptt == 1
    await a.stop()
    await first.stop(a)
    assert fake.ptt == 0 and claims.holder_of("serial", f"rig loopback:{fake.port}") is None


async def test_a_key_down_an_ended_run_left_is_keyed_up_even_when_the_start_fails_before_direwolf_runs(
    tmp_path: Path,
) -> None:
    fake = await FakeRigctld(ptt=1).start()
    claims = Claims()
    a, b = modem(tmp_path, claims=claims, holder=3), modem(tmp_path, claims=claims, holder=4)
    await a.start(CARD, "vox", 0)
    await running(a)
    b.home.mkdir(parents=True, exist_ok=True)
    (b.home / MARKER_FILE).write_text(f"127.0.0.1:{fake.port}")
    b.control = control_of(fake, 4)
    await b.start(CARD, "rig", 0)
    assert b.state == "waiting" and b.problem == f"the sound card {CARD} is held by radio 3"
    await until(lambda: fake.ptt == 0 and not (b.home / MARKER_FILE).exists())
    await b.stop()
    await a.stop()


async def test_localhost_and_127_0_0_1_are_one_rig_program_and_a_second_radio_set_to_it_by_the_other_name_gets_no_control(
    tmp_path: Path,
) -> None:
    fake = await FakeRigctld().start()
    claims = Claims()
    a, b = modem(tmp_path, claims=claims, holder=3), modem(tmp_path, claims=claims, holder=4)
    first, second = ControlSlot(3, claims, a.home), ControlSlot(4, claims, b.home)
    await first.start(spec(3, "fm", type="direwolf", rig=f"rigctld:localhost:{fake.port}", keying="rig"), a)
    remember_stop(lambda: first.stop(a))
    assert [c.value for c in claims.all() if c.kind == "serial"] == [f"rig loopback:{fake.port}"]
    await second.start(spec(4, "fm", type="direwolf", rig=f"rigctld:127.0.0.1:{fake.port}", keying="rig"), b)
    assert b.control is None and claims.holder_of("serial", f"rig loopback:{fake.port}") == 3
    await second.stop(b)
    await first.stop(a)


@pytest.mark.expects_errors
async def test_a_removed_radio_keys_up_what_it_owes_once_and_its_keyer_then_ends(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    fake = await FakeRigctld().start()
    m = modem(tmp_path, claims=Claims(), holder=3)
    m.control = control_of(fake)
    await m.start(CARD, "rig", 0)
    await running(m)
    await until(lambda: m.frame_hold() == "")
    m._line("PTT 0 = 1")
    await until(lambda: fake.ptt == 1)
    keyer = m.rig
    assert keyer is not None
    fake.mode = "stuck"
    await m.stop()
    assert keyer._tasks and rigkeyer._left, "a stopped radio's key-up is asked for until it is confirmed"
    asked = len(fake.keyed)
    await m.rig_retire()
    assert not keyer._tasks and not rigkeyer._left and len(fake.keyed) >= asked
    assert [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR][-1].endswith(
        "did not confirm the key-up, and is not asked again as the radio's keying is gone"
    )


@pytest.mark.expects_errors
async def test_a_radio_keyed_otherwise_ends_the_keyer_its_stop_left_and_one_keyed_the_same_takes_it_over(
    tmp_path: Path,
) -> None:
    fake = await FakeRigctld().start()
    m = modem(tmp_path, claims=Claims(), holder=3)
    m.control = control_of(fake)

    async def stopped_owing_a_key_up() -> RigKeyer:
        await m.start(CARD, "rig", 0)  # the program still stuck: the keyer the stop left cannot end on its own first
        fake.mode = "ok"
        await running(m)
        await until(lambda: m.frame_hold() == "")
        m._line("PTT 0 = 1")
        await until(lambda: fake.ptt == 1)
        assert (keyer := m.rig) is not None
        fake.mode = "stuck"
        await m.stop()
        assert keyer._tasks and keyer.maybe_keyed
        return keyer

    first = await stopped_owing_a_key_up()
    second = await stopped_owing_a_key_up()
    assert first._taken and not first._tasks, "the same keying takes over what the stop left"
    await m.start(CARD, "vox", 0)
    assert not second._tasks and not rigkeyer._left and m.rig is None, "the keyer of the keying of before ended"
    await m.stop()
