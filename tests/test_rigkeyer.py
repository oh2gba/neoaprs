"""Keying a radio through flrig or rigctld (neoaprs/rigptt.py, neoaprs/rigkeyer.py) against stand-ins
that record each key-down and key-up and can hang, refuse, leave the rig keyed or die mid-frame."""

import asyncio
import contextlib
import logging
import sys
import time
from pathlib import Path

import pytest

from neoaprs import rigkeyer
from neoaprs.rigkeyer import RIG_SILENT, RigKeyer
from neoaprs.rigptt import Flrig, Rigctld, RigRefused
from tests.support.env import remember_stop, until
from tests.support.fakerig import FakeFlrig, FakeRig, FakeRigctld, end_left

ANSWER_SEC = 0.3
# for a test that is not about a late answer: a busy runner answers within it
PATIENT_SEC = 10.0


@pytest.fixture(autouse=True)
def _quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rigkeyer, "PROBE_SEC", 0.05)
    monkeypatch.setattr(rigkeyer, "RETRY_SEC", (0.02, 0.05))
    monkeypatch.setattr(rigkeyer, "STOP_SEC", 0.5)
    monkeypatch.setattr(rigkeyer, "RECHECK_SEC", 0.05)


FAKES = pytest.mark.parametrize("fake_kind", [FakeFlrig, FakeRigctld], ids=["flrig", "rigctld"])


async def keyer_on(
    fake: FakeRig, answer_sec: float = ANSWER_SEC, marker: Path | None = None
) -> tuple[RigKeyer, list[str]]:
    client = (Flrig if isinstance(fake, FakeFlrig) else Rigctld)("127.0.0.1", fake.port, answer_sec)
    changes: list[str] = []
    keyer = RigKeyer(client, lambda: changes.append(keyer.problem), **({"marker": marker} if marker else {}))
    keyer.start()
    remember_stop(keyer.stop)
    remember_stop(end_left)
    return keyer, changes


@FAKES
async def test_a_key_down_and_its_key_up_reach_the_rig_program_and_the_key_down_is_quick(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.holds() == "" and keyer.answering)
    asked = time.monotonic()
    keyer.key(True, 10.0)
    await until(lambda: fake.ptt == 1 and keyer.state is True)
    latency = fake.downs[0] - asked
    keyer.key(False)
    await until(lambda: fake.ptt == 0 and keyer.state is False)
    assert [k.on for k in fake.keyed] == [True, False], "no key-up before a key-down of its own"
    assert latency < 0.1 and keyer.latency_sec is not None, f"a key-down took {latency:.3f} s to reach the program"
    assert keyer.problem == "" and keyer.holds() == ""


@FAKES
@pytest.mark.expects_errors
async def test_a_key_down_the_modem_never_ends_is_ended_by_its_own_limit_and_the_radio_shows_it(
    fake_kind: type, caplog: pytest.LogCaptureFixture
) -> None:
    fake = await fake_kind().start()
    keyer, changes = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 0.3)
    await until(lambda: fake.ptt == 1)
    await until(lambda: fake.ptt == 0)
    held = fake.ups[-1] - fake.downs[-1]
    assert 0.25 < held < 0.6, f"keyed for {held:.2f} s against a limit of 0.3 s"
    assert keyer.problem == "rig_keyed_long" and "rig_keyed_long" in changes
    assert any(
        "keyed for longer than its frame" in r.getMessage() for r in caplog.records if r.levelno == logging.ERROR
    )
    keyer.key(True, 5.0)
    assert keyer.problem == "rig_keyed_long" and not keyer.want, "the modem's PTT ON it did not end is the same"
    keyer.key(False)  # the modem's late PTT OFF: shown no more once the rig is confirmed up
    await until(lambda: keyer.problem == "" and keyer.state is False)
    assert changes[-1] == "" and fake.ptt == 0
    keyer.key(True, 5.0)
    await until(lambda: fake.ptt == 1)


@FAKES
@pytest.mark.expects_errors  # (rigctld's RPRT -1 to T 1: the rig may have keyed, and T 0 is refused too)
async def test_a_program_that_refuses_the_key_down_holds_the_frames_until_it_keys_again(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, changes = await keyer_on(fake)
    await until(lambda: keyer.answering)
    fake.mode = "refuse"
    keyer.key(True, 5.0)
    await until(lambda: keyer.problem == "rig_silent")
    assert keyer.holds() == RIG_SILENT and RIG_SILENT.code == "radio.rig_silent"
    assert fake.ptt == 0 and not keyer.want, "the key-down is given up and a key-up is asked for"
    fake.mode = "ok"
    await until(lambda: keyer.problem == "" and keyer.holds() == "")
    assert fake.ptt == 0 and not any(k.on for k in fake.keyed) and changes[-1] == ""


@FAKES
@pytest.mark.expects_errors
async def test_a_program_that_hangs_mid_frame_is_asked_for_the_key_up_until_it_confirms(
    fake_kind: type, caplog: pytest.LogCaptureFixture
) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: fake.ptt == 1 and keyer.state is True)
    fake.mode = "hang"
    keyer.key(False)
    await until(lambda: keyer.problem == "rig_silent" and keyer.holds() == RIG_SILENT)
    assert fake.ptt == 1
    assert any("may still be keyed" in r.getMessage() for r in caplog.records if r.levelno == logging.ERROR)
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and keyer.problem == "" and keyer.state is False)
    assert any("confirmed the key-up" in r.getMessage() for r in caplog.records)


@FAKES
@pytest.mark.expects_errors
async def test_a_program_that_dies_mid_frame_gets_the_key_up_once_it_is_back(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: fake.ptt == 1 and keyer.state is True)
    await fake.die()
    keyer.key(False)
    await until(lambda: keyer.problem == "rig_silent")
    back = fake_kind(port=fake.port, ptt=1)
    await back.start()
    await until(lambda: back.ptt == 0 and keyer.state is False and keyer.problem == "")


@FAKES
@pytest.mark.expects_errors
async def test_a_rig_that_stays_keyed_after_the_key_up_is_asked_again(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    fake.mode = "stuck"
    keyer.key(False)
    await until(lambda: len(fake.ups) >= 3 and keyer.problem == "rig_silent")
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and keyer.state is False and keyer.problem == "")


@FAKES
async def test_a_stop_keys_up_a_rig_that_is_keyed(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    await keyer.stop()
    assert fake.ptt == 0 and fake.keyed[-1].on is False


@pytest.mark.expects_errors
async def test_a_stop_that_cannot_get_the_key_up_says_so_in_the_log(caplog: pytest.LogCaptureFixture) -> None:
    fake = await FakeRigctld().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    await fake.die()
    await keyer.stop()
    assert any(
        "did not confirm the key-up before the radio stopped; it is asked again" in r.getMessage()
        for r in caplog.records
        if r.levelno == logging.ERROR
    )


@FAKES
async def test_a_program_that_is_not_running_at_the_start_holds_the_frames_and_is_found_when_it_comes(
    fake_kind: type,
) -> None:
    gone = await fake_kind().start()
    port = gone.port
    await gone.die()
    keyer, _ = await keyer_on(gone)
    await until(lambda: keyer.problem == "rig_silent")
    assert keyer.holds() == RIG_SILENT
    fake = await fake_kind(port=port).start()
    await until(lambda: keyer.problem == "" and keyer.holds() == "")
    assert fake.keyed == [], "nothing keyed, and no key-up of a key-down it never sent"


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="Windows answers a closed port of the loopback only after its retries: no refusal in time",
)
async def test_a_refused_connection_is_a_rig_not_keyed_and_the_stop_after_it_logs_no_error() -> None:
    gone = await FakeRigctld().start()
    await gone.die()
    keyer, _ = await keyer_on(gone)
    keyer.key(True, 5.0)
    await until(lambda: keyer.problem == "rig_silent" and not keyer.want)
    assert not keyer.maybe_keyed, "nothing listens there: nothing was keyed"
    await keyer.stop()


async def test_flrig_without_a_radio_and_rigctld_refusing_are_refusals_with_words_for_the_log() -> None:
    flrig = await FakeFlrig(mode="refuse").start()
    with pytest.raises(RigRefused, match="no radio connected"):
        await Flrig("127.0.0.1", flrig.port, ANSWER_SEC).set(True)
    await Flrig("127.0.0.1", flrig.port, ANSWER_SEC).probe()  # its server still answers
    rigctld = await FakeRigctld(mode="refuse").start()
    with pytest.raises(RigRefused, match="RPRT -1"):
        await Rigctld("127.0.0.1", rigctld.port, ANSWER_SEC).set(True)
    with pytest.raises(RigRefused, match="no answer in 0.3 s"):
        hang = await FakeRigctld(mode="hang").start()
        await Rigctld("127.0.0.1", hang.port, ANSWER_SEC).probe()


@FAKES
@pytest.mark.expects_errors
@pytest.mark.parametrize("mode", ["garbage", "huge", "reset"])
async def test_an_answer_that_cannot_be_read_mid_frame_still_ends_in_a_confirmed_key_up(
    fake_kind: type, mode: str
) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    fake.mode = mode
    keyer.key(True, 5.0)
    await until(lambda: fake.downs)
    await until(lambda: keyer.maybe_keyed and not keyer.want and keyer.problem == "rig_silent")
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and keyer.state is False and not keyer.maybe_keyed)
    keyer.key(False)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    keyer.key(False)
    await until(lambda: keyer.state is False and keyer.problem == "")


@pytest.mark.expects_errors
async def test_the_keyer_and_its_stop_outlive_any_error_of_the_program_client() -> None:
    class Broken:
        def describe(self) -> str:
            return "a broken client"

        def address(self) -> str:
            return "broken:1"

        async def set(self, on: bool) -> None:
            raise KeyError(on)

        async def probe(self) -> None:
            pass

    keyer = RigKeyer(Broken(), lambda: None)
    keyer.start()
    remember_stop(end_left)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: not keyer.want and keyer.maybe_keyed and keyer.problem == "rig_silent")
    await keyer.stop()
    assert keyer._tasks, "the key-up is still asked for"


@FAKES
@pytest.mark.expects_errors
async def test_a_key_down_left_unanswered_is_ended_at_its_limit_and_keyed_up_again_later(
    fake_kind: type, caplog: pytest.LogCaptureFixture
) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake, answer_sec=5.0)
    await until(lambda: keyer.answering)
    fake.mode = "hang"
    keyer.key(True, 0.05)
    await until(lambda: keyer.keyed_long and not keyer.want)
    assert any("keyed for longer than its frame" in r.getMessage() for r in caplog.records)
    for event in fake._hanging:
        event.set()
    fake.mode = "ok"
    await until(lambda: len(fake.ups) >= 2 and keyer.state is False and not keyer.maybe_keyed)
    keyer.key(False)
    await until(lambda: keyer.problem == "")


@FAKES
@pytest.mark.expects_errors
async def test_a_stop_cancelled_while_the_program_hangs_still_ends_in_a_confirmed_key_up(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    fake.mode = "hang"
    stopping = asyncio.ensure_future(keyer.stop())
    await until(lambda: fake._hanging)
    stopping.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await stopping
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and keyer.state is False)


@FAKES
@pytest.mark.expects_errors
async def test_a_keyer_started_on_the_address_of_one_stopped_mid_key_up_takes_over_its_key_up(
    fake_kind: type,
) -> None:
    fake = await fake_kind().start()
    old, _ = await keyer_on(fake)
    await until(lambda: old.answering)
    old.key(True, 5.0)
    await until(lambda: old.state is True)
    fake.mode = "hang"
    stopping = asyncio.ensure_future(old.stop())
    await until(lambda: fake._hanging)
    stopping.cancel()
    new, _ = await keyer_on(fake)
    assert new.maybe_keyed and new.holds() == RIG_SILENT
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and new.state is False and not new.maybe_keyed and new.holds() == "")
    assert stopping.cancelled() and not old._tasks


@pytest.mark.expects_errors
async def test_an_error_answer_to_a_key_down_is_a_rig_that_may_be_keyed(caplog: pytest.LogCaptureFixture) -> None:
    fake = await FakeRigctld().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    fake.mode = "error"  # the CAT command keyed the rig, its answer was lost; T 0 does not get through
    keyer.key(True, 5.0)
    await until(lambda: fake.ptt == 1 and not keyer.want)
    await keyer.stop()
    assert keyer.maybe_keyed and any(
        "may still be keyed" in r.getMessage() for r in caplog.records if r.levelno == logging.ERROR
    )
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and not keyer.maybe_keyed)


async def test_a_rig_that_cannot_read_its_ptt_is_keyed_and_let_go_without_a_complaint(
    caplog: pytest.LogCaptureFixture,
) -> None:
    fake = await FakeRigctld(mode="unreadable").start()
    keyer, changes = await keyer_on(fake)
    await until(lambda: keyer.answering and keyer.holds() == "")
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True and fake.ptt == 1)
    keyer.key(False)
    await until(lambda: keyer.state is False and fake.ptt == 0)
    assert keyer.problem == "" and "rig_silent" not in changes and not keyer.maybe_keyed
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


@FAKES
async def test_a_second_keyer_on_the_address_never_ends_the_first_ones_frame(fake_kind: type) -> None:
    fake = await fake_kind().start()
    first, _ = await keyer_on(fake, PATIENT_SEC)
    await until(lambda: first.answering)
    first.key(True, 5.0)
    await until(lambda: first.state is True and fake.ptt == 1)
    second, _ = await keyer_on(fake, PATIENT_SEC)
    await until(lambda: second.answering)
    assert fake.ptt == 1 and [k.on for k in fake.keyed] == [True], "a keyer sends no key-up it does not owe"
    first.key(False)
    await until(lambda: fake.ptt == 0 and first.state is False)


@FAKES
async def test_a_question_asked_while_idle_never_holds_a_key_down_that_was_confirmed(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    fake.mode = "deaf_probe"
    await until(lambda: fake._hanging)  # a question under way, never answered
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True and fake.dropped == 1)
    assert keyer.answering is True and keyer.holds() == "" and keyer.problem == ""
    keyer.key(False)
    await until(lambda: keyer.state is False)


@FAKES
async def test_a_key_down_under_way_is_not_said_to_be_a_program_that_does_not_answer(fake_kind: type) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    gate = fake.gate = asyncio.Event()
    keyer.key(True, 5.0)
    await until(lambda: fake.asked[-1] in ("T 1", "rig.set_ptt"))
    assert keyer.holds() == "" and keyer.problem == ""
    gate.set()
    await until(lambda: keyer.state is True)
    keyer.key(False)
    await until(lambda: keyer.state is False)


@pytest.mark.expects_errors
async def test_a_stop_while_the_program_hangs_returns_at_its_limit() -> None:
    fake = await FakeRigctld().start()
    keyer, _ = await keyer_on(fake, answer_sec=10.0)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    fake.mode = "hang"
    began = time.monotonic()
    await keyer.stop()
    assert time.monotonic() - began < 0.5 + 2.0, "STOP_SEC bounds the stop, not the client's own limit"


@FAKES
async def test_a_key_down_an_ended_run_left_is_keyed_up_and_one_of_this_run_is_marked(
    fake_kind: type, tmp_path: Path
) -> None:
    fake = await fake_kind(ptt=1).start()
    marker = tmp_path / "rig-keyed"
    marker.write_text(f"127.0.0.1:{fake.port}")
    keyer, _ = await keyer_on(fake, marker=marker)
    await until(lambda: fake.ptt == 0 and keyer.state is False and not marker.exists())
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    assert marker.read_text() == f"127.0.0.1:{fake.port}"
    keyer.key(False)
    await until(lambda: keyer.state is False and not marker.exists())
    assert [k.on for k in fake.keyed] == [False, True, False]


@pytest.mark.expects_errors
async def test_a_final_stop_asks_for_the_key_up_until_its_limit_then_says_so_once_and_sends_nothing_more(
    caplog: pytest.LogCaptureFixture,
) -> None:
    fake = await FakeRigctld().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    fake.mode = "stuck"
    await keyer.stop(final=True)
    errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert errors[-1] == (
        f"the radio may still be keyed: {keyer.describe()} did not confirm the key-up, and is not asked again as "
        "the radio's keying is gone"
    ) and not any("before the radio stopped" in e for e in errors), "the stop's limit gives it up, in one line"
    assert [k.on for k in fake.keyed][:2] == [True, False] and not keyer._tasks and not rigkeyer._left
    await keyer.end()
    assert errors == [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR], (
        "an end after it says nothing more"
    )


@FAKES
async def test_an_end_after_a_confirmed_key_up_says_nothing_and_one_taken_over_is_left_to_the_new_keyer(
    fake_kind: type, caplog: pytest.LogCaptureFixture
) -> None:
    fake = await fake_kind().start()
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    await keyer.end()
    assert fake.ptt == 0 and not keyer._tasks and not rigkeyer._left
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]
    old, _ = await keyer_on(fake)
    await until(lambda: old.answering)
    old.key(True, 5.0)
    await until(lambda: old.state is True)
    fake.mode = "hang"
    stopping = asyncio.ensure_future(old.stop())
    await until(lambda: fake._hanging)
    stopping.cancel()
    new, _ = await keyer_on(fake)
    await old.end()
    assert old._taken and new.maybe_keyed, "the new keyer owes the key-up, and the old one ended nothing of it"
    fake.mode = "ok"
    await until(lambda: fake.ptt == 0 and new.state is False and not new.maybe_keyed)


@pytest.mark.expects_errors
async def test_an_end_after_a_stop_that_left_the_key_up_owed_gives_it_up_and_an_idle_keyer_ends_without_a_word(
    caplog: pytest.LogCaptureFixture,
) -> None:
    fake = await FakeRigctld().start()
    idle, _ = await keyer_on(fake)
    await until(lambda: idle.answering)
    await idle.end()
    assert not idle._tasks and not [r for r in caplog.records if r.levelno >= logging.WARNING]
    keyer, _ = await keyer_on(fake)
    await until(lambda: keyer.answering)
    keyer.key(True, 5.0)
    await until(lambda: keyer.state is True)
    fake.mode = "stuck"
    await keyer.stop()
    assert keyer._tasks and rigkeyer._left, "asked again after a stop"
    await keyer.end()
    assert not keyer._tasks and not rigkeyer._left
    assert [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR][-1].endswith(
        "is not asked again as the radio's keying is gone"
    )
