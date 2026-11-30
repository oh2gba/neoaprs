"""A radio's control (neoaprs/rigcontrol.py) through its own rigctld, against the scripted fake on a loop whose
timers are skipped: following the rig, a frequency change and its confirmation, a radio that is off or whose
cable is pulled, and the take-over of an owed key-up across a restart of the modem."""

import asyncio
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest

from neoaprs import rigkeyer
from neoaprs.rigbackends import FOREIGN_TRIES, DummyRig, OwnRig, RigReading
from neoaprs.rigcontrol import CONFIRM_SEC, NO_ANSWER, READ_SEC, RETUNE_WAIT_SEC, RETUNING, RigControl, RigSpec
from neoaprs.rigptt import Unless, never
from neoaprs.rigfollow import MARKER_FILE
from neoaprs.rigkeyer import RigKeyer
from neoaprs.rigmodels import Line, models
from tests.support.env import remember_stop, until
from tests.support.fakerig import Behaviour, FakeRigctld, end_left
from tests.support.virtualtime import virtual_time

CAT = "/dev/ttyUSB0"


@pytest.fixture(autouse=True)
async def _virtual() -> AsyncIterator[None]:
    async with virtual_time():
        yield


def now() -> float:
    return asyncio.get_running_loop().time()


class StubProgram:
    """The program of an OwnRig whose rigctld is the fake in the test's loop: it 'starts' on the fake's port."""

    def __init__(self, fake: FakeRigctld) -> None:
        self.fake = fake
        self.on_ended: Callable[[int], None] = lambda code: None
        self.starts = 0
        self.stopped: list[float] = []

    async def start(self, model: object, cat_port: str, speed: object, line: Line, home: Path) -> int:
        self.starts += 1
        return self.fake.port

    async def stop(self) -> None:
        self.stopped.append(now())


class Air:
    """What the control asks of the radio's modem: whether it is idle and whether the rig is keyed."""

    def __init__(self) -> None:
        self.keyed = False
        self.idle = True
        self.changes = 0


async def controlled(
    tmp_path: Path,
    model: int = 1040,
    line: Line = "",
    air: Air | None = None,
    **fields: object,
) -> tuple[FakeRigctld, RigControl, StubProgram, Air]:
    fake = await FakeRigctld(pathname=CAT, **fields).start()  # type: ignore[arg-type]
    program = StubProgram(fake)
    air = air or Air()
    backend = OwnRig(
        3,
        models()[model],
        CAT,
        None,
        line,
        tmp_path,
        lambda: (tmp_path / MARKER_FILE).exists(),
        program=program,  # type: ignore[arg-type]
    )
    spec = RigSpec(3, "hamlib", model, CAT, line=line, by_control=True)

    def changed() -> None:
        air.changes += 1

    control = RigControl(spec, tmp_path, changed, lambda: air.idle, lambda: air.keyed, backend=backend)
    remember_stop(control.stop)
    remember_stop(end_left)
    await control.start()
    await until(lambda: control.state == "answers")
    return fake, control, program, air


def reads(fake: FakeRigctld, since: float = 0.0) -> list[float]:
    return [line.at for line in fake.lines if line.text == "f" and line.at >= since]


async def test_the_dial_and_mode_are_read_every_two_seconds(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path)
    assert control.reading is not None and (control.reading.hz, control.reading.mode) == (14_074_000, "PKTUSB")
    await until(lambda: len(reads(fake)) >= 4)
    times = reads(fake)
    assert all(abs(b - a - READ_SEC) < 0.05 for a, b in zip(times, times[1:], strict=False))


async def test_a_dial_turned_by_hand_is_followed_within_one_read(tmp_path: Path) -> None:
    fake, control, _, air = await controlled(tmp_path)
    turned = now() + 0.3
    fake.hand_turn(7_054_100, turned)
    await until(lambda: control.reading is not None and control.reading.hz == 7_054_100)
    assert now() - turned <= READ_SEC + 0.05 and air.changes > 0


async def test_a_chosen_frequency_ended_by_a_hand_turn_takes_the_rigs_value_and_is_never_sent_again(
    tmp_path: Path,
) -> None:
    fake, control, _, _ = await controlled(tmp_path)
    assert await control.set_dial(14_107_000) == ""
    assert control.pending_hz == 14_107_000 and control.holds() == RETUNING
    await until(lambda: "F 14107000" in fake.heard())
    fake.hand_turn(3_585_000, now())
    await until(lambda: control.pending_hz is None)
    assert control.reading is not None and control.reading.hz == 3_585_000 and control.holds() == ""
    await asyncio.sleep(5 * READ_SEC)
    assert [line for line in fake.heard() if line.startswith("F")] == ["F 14107000"], "the rig is never put back"


async def test_the_confirmation_of_a_set_is_the_first_reading_a_second_after_it(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, behaviour=Behaviour.CACHED, lands_on=14_106_900)
    await control.set_dial(14_107_000)
    await until(lambda: control.pending_hz is None)
    (set_at,) = [line.at for line in fake.lines if line.text == "F 14107000"]
    assert all(at >= set_at + CONFIRM_SEC for at in reads(fake, set_at)), "no echo of the cache is taken"
    assert control.reading is not None and control.reading.hz == 14_106_900, "the rig's own value wins"


@pytest.mark.parametrize("refusal", ["RPRT -1", "silence"])
async def test_a_refused_set_clears_the_choice_at_once(tmp_path: Path, refusal: str) -> None:
    fields: dict[str, object] = (
        {"behaviour": Behaviour.REFUSES, "refused": frozenset({"F"})} if refusal == "RPRT -1" else {}
    )
    fake, control, _, _ = await controlled(tmp_path, **fields)
    if refusal == "silence":
        fake.behaviour = Behaviour.RADIO_OFF
        await fake.die()
    await control.set_dial(14_107_000)
    await until(lambda: control.pending_hz is None)
    assert control.holds() == "" and control.reading is not None and control.reading.hz == 14_074_000


async def test_an_empty_mode_keeps_the_frequency_and_warns_of_nothing(tmp_path: Path) -> None:
    _, control, _, _ = await controlled(tmp_path, behaviour=Behaviour.EMPTY_MODE)
    assert control.reading is not None and (control.reading.hz, control.reading.mode) == (14_074_000, "")
    assert not control.mode_warns()


async def test_a_set_waits_for_the_radio_to_be_idle_holds_new_frames_and_is_given_up_after_thirty_seconds(
    tmp_path: Path,
) -> None:
    air = Air()
    air.idle = False
    fake, control, _, _ = await controlled(tmp_path, air=air)
    chosen = now()
    await control.set_dial(14_107_000)
    assert await control.set_dial(7_054_100) == "dial.busy"
    assert control.holds() == RETUNING
    await until(lambda: control.pending_hz is None, RETUNE_WAIT_SEC + 10)
    assert now() - chosen >= RETUNE_WAIT_SEC and control.holds() == ""
    assert not any(line.startswith("F") for line in fake.heard()), "never set while the radio was not idle"
    await control.set_dial(14_107_000)
    await asyncio.sleep(5.0)
    assert control.holds() == RETUNING and "F 14107000" not in fake.heard()
    air.idle = True
    await until(lambda: control.holds() == "" and "F 14107000" in fake.heard())


async def test_a_radio_that_is_off_is_silent_keeps_its_last_reading_and_is_asked_again(tmp_path: Path) -> None:
    fake, control, _, air = await controlled(tmp_path)
    fake.behaviour = Behaviour.RADIO_OFF
    await until(lambda: control.state == "silent")
    assert control.reading is not None and control.reading.hz == 14_074_000, "the last value stays, shown muted"
    silent_at = now()
    await until(lambda: fake.unanswered >= 3, 120)
    assert control.state == "silent" and now() - silent_at >= 2 * fake.close_after
    fake.behaviour = Behaviour.ANSWERS
    await until(lambda: control.state == "answers", 60)
    assert air.changes >= 2


async def test_a_cable_pulled_while_connected_makes_the_radio_silent_and_plugged_in_again_it_answers(
    tmp_path: Path,
) -> None:
    fake, control, _, _ = await controlled(tmp_path, behaviour=Behaviour.CABLE_PULLED)
    fake.pull()
    await until(lambda: control.state == "silent")
    fake.plug_in()
    await until(lambda: control.state == "answers", 60)


async def keyed_through(control: RigControl, tmp_path: Path) -> RigKeyer:
    keyer = RigKeyer(control.ptt(), lambda: None, marker=tmp_path / MARKER_FILE)
    remember_stop(keyer.stop)
    remember_stop(end_left)  # after the keyer's stop: a key-up it still asks for is ended
    keyer.start()
    return keyer


@pytest.mark.expects_errors
async def test_a_key_up_owed_by_a_stopped_modem_run_is_taken_over_by_the_next_run_through_the_same_control(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rigkeyer, "STOP_SEC", 0.5)
    fake, control, program, _ = await controlled(tmp_path)
    first = await keyed_through(control, tmp_path)
    first.key(True, 30.0)
    await until(lambda: fake.ptt == 1 and first.state is True)
    assert isinstance(control.backend, OwnRig)
    control.backend.link.point(0)  # rigctld is being started again: no key-up reaches the rig
    await first.stop()
    assert rigkeyer.owed("own:3") and fake.ptt == 1 and (tmp_path / MARKER_FILE).read_text() == "own:3"
    second = await keyed_through(control, tmp_path)
    assert first._taken and not rigkeyer.owed("own:3")
    control.backend.link.point(program.fake.port)
    await until(lambda: fake.ptt == 0 and not second.maybe_keyed)
    assert not (tmp_path / MARKER_FILE).exists()


def test_the_control_of_a_radio_names_its_keyers_address_and_the_operators_programs_have_none() -> None:
    assert RigSpec(3, "hamlib", 1040, CAT).address == "own:3"
    assert RigSpec(3, "rigctld", host="127.0.0.1", port=4532).address == ""


class Breaks(DummyRig):
    """A Dummy whose reading or set fails by an error no rig program gives."""

    def __init__(self) -> None:
        super().__init__(3, 14_074_000)
        self.read_fails = self.set_fails = False

    async def read(self) -> RigReading:
        if self.read_fails:
            raise ValueError("an answer over the reader's limit")
        return await super().read()

    async def set_freq(self, hz: int, unless: Unless = never) -> None:
        if self.set_fails:
            raise ValueError("an answer over the reader's limit")
        await super().set_freq(hz, unless)


@pytest.mark.expects_errors
async def test_a_set_or_a_reading_that_fails_by_any_error_leaves_no_choice_pending_and_the_reading_goes_on(
    tmp_path: Path,
) -> None:
    backend = Breaks()
    control = RigControl(RigSpec(3, "dummy"), tmp_path, lambda: None, lambda: True, lambda: False, backend=backend)
    remember_stop(control.stop)
    await control.start()
    await until(lambda: control.state == "answers")
    backend.set_fails = True
    await control.set_dial(14_107_000)
    await until(lambda: control.pending_hz is None)
    assert not control.retuning and control.holds() == "" and await control.set_dial(14_107_000) == ""
    backend.set_fails = False
    await until(lambda: control.pending_hz is None)
    backend.read_fails = True
    await until(lambda: control.state == "silent")
    assert await control.test() == NO_ANSWER
    backend.read_fails = False
    await until(lambda: control.state == "answers")


async def test_a_radio_silent_after_a_set_does_not_keep_the_choice_pending(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path)
    await control.set_dial(14_107_000)
    await until(lambda: "F 14107000" in fake.heard())
    fake.behaviour = Behaviour.RADIO_OFF
    (set_at,) = [line.at for line in fake.lines if line.text == "F 14107000"]
    await until(lambda: control.pending_hz is None, RETUNE_WAIT_SEC + 10.0)
    assert now() - set_at >= RETUNE_WAIT_SEC - 0.5 and control.settled().result() is None
    assert await control.set_dial(7_054_100) == "", "no dial.busy while the radio stays silent"


async def test_the_outcome_of_a_choice_is_the_frequency_the_reading_confirmed_or_none(tmp_path: Path) -> None:
    fake, control, _, air = await controlled(tmp_path, lands_on=14_106_900)
    await control.set_dial(14_107_000)
    assert await control.settled() == 14_106_900, "the rig's own value"
    air.idle = False
    await control.set_dial(7_054_100)
    assert await asyncio.wait_for(control.settled(), RETUNE_WAIT_SEC + 5.0) is None, "dropped"


@pytest.mark.expects_errors
async def test_a_program_that_names_another_cat_port_run_after_run_is_not_started_again(tmp_path: Path) -> None:
    fake = await FakeRigctld(pathname=CAT, behaviour=Behaviour.FOREIGN).start()
    program = StubProgram(fake)
    backend = OwnRig(3, models()[1040], CAT, None, "", tmp_path, lambda: False, program=program)  # type: ignore[arg-type]
    control = RigControl(
        RigSpec(3, "hamlib", 1040, CAT), tmp_path, lambda: None, lambda: True, lambda: False, backend=backend
    )
    remember_stop(control.stop)
    await control.start()
    await until(lambda: program.starts >= FOREIGN_TRIES, 120.0)
    await asyncio.sleep(300.0)
    assert program.starts == FOREIGN_TRIES and control.state == "silent"
