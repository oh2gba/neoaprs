"""The keyer (neoaprs/rigkeyer.py) against a client whose every answer the test writes, on a loop whose
timers are skipped: when each key-down and key-up is sent, how often a key-up is asked again, the
dead-man limit, the questions asked while idle, the stop, the marker file and what the log says."""

import asyncio
import logging
import math
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest

from neoaprs import rigkeyer
from neoaprs.rigkeyer import RIG_SILENT, RigKeyer
from neoaprs.rigptt import RigRefused
from tests.support.env import remember_stop, until
from tests.support.fakerig import end_left
from tests.support.rigscript import ScriptedPtt
from tests.support.virtualtime import virtual_time

LOG = "neoaprs.rig"
EPS = 0.05


@pytest.fixture(autouse=True)
async def _virtual() -> AsyncIterator[None]:
    async with virtual_time(real=False):
        yield


def now() -> float:
    return asyncio.get_running_loop().time()


def keyer_of(ptt: ScriptedPtt, marker: Path | None = None) -> tuple[RigKeyer, list[str]]:
    loop = asyncio.get_running_loop()
    changes: list[str] = []
    keyer = RigKeyer(ptt, lambda: changes.append(keyer.problem), lambda: loop.time(), marker)
    remember_stop(keyer.stop)
    remember_stop(end_left)
    return keyer, changes


async def started(ptt: ScriptedPtt, marker: Path | None = None) -> tuple[RigKeyer, list[str]]:
    keyer, changes = keyer_of(ptt, marker)
    keyer.start()
    await until(lambda: keyer.answering is True or ptt.sets)
    changes.clear()
    return keyer, changes


def said(caplog: pytest.LogCaptureFixture, words: str, level: int | None = None) -> list[logging.LogRecord]:
    return [r for r in caplog.records if words in r.getMessage() and (level is None or r.levelno == level)]


def exactly(caplog: pytest.LogCaptureFixture, text: str, level: int) -> int:
    """How many lines of the log at `level` read `text`, word for word."""
    return len([r for r in caplog.records if r.getMessage() == text and r.levelno == level])


def about(seconds: float, wanted: float) -> bool:
    """Whether `seconds` is `wanted`, by the loop's clock: no sooner, and not later than EPS."""
    return wanted - 1e-3 <= seconds < wanted + EPS


def gaps(times: list[float]) -> list[float]:
    return [b - a for a, b in zip(times, times[1:], strict=False)]


def refused(answered: bool = False) -> RigRefused:
    return RigRefused("the program said no", answered=answered)


async def wait_for(condition: Callable[[], object], seconds: float = 120.0) -> None:
    await until(condition, seconds)


# key-down and key-up


async def test_a_key_down_is_sent_at_once_and_its_key_up_at_the_modems_ptt_off() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    asked = now()
    keyer.key(True, 30.0)
    await until(lambda: keyer.state is True)
    assert ptt.sets[0][0] is True and ptt.sets[0][1] - asked < EPS
    assert keyer.key_downs == 1 and keyer.latency_sec is not None and keyer.latency_sec < EPS
    keyer.key(False)
    await until(lambda: keyer.state is False)
    assert ptt.ons() == [True, False] and keyer.problem == "" and keyer.holds() == ""
    await asyncio.sleep(30.0)
    assert ptt.ons() == [True, False], "a key-down confirmed needs no second key-up"


async def test_the_latency_of_a_key_down_is_from_the_modems_ptt_on_to_the_programs_confirmation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, LOG)
    gate = asyncio.Event()
    ptt = ScriptedPtt(outcomes=[gate])
    keyer, _ = await started(ptt)
    keyer.key(True, 30.0)
    await until(lambda: ptt.sets)
    await asyncio.sleep(0.4)
    gate.set()
    await until(lambda: keyer.state is True)
    assert keyer.latency_sec is not None and about(keyer.latency_sec, 0.4)
    assert exactly(caplog, f"{keyer.describe()} keyed the radio in {keyer.latency_sec:.3f} s", logging.DEBUG) == 1
    keyer.key(False)
    await until(lambda: keyer.state is False)
    keyer.key(True, 30.0)
    await until(lambda: keyer.key_downs == 2)
    assert keyer.latency_sec is not None and keyer.latency_sec < EPS


async def test_a_ptt_on_or_off_said_twice_sends_one_command() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 30.0)
    keyer.key(True, 30.0)
    await until(lambda: keyer.state is True)
    keyer.key(False)
    keyer.key(False)
    await until(lambda: keyer.state is False)
    await asyncio.sleep(1.0)
    assert ptt.ons() == [True, False]


async def test_no_key_up_is_sent_that_no_key_down_of_this_keyer_needs() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(False)
    await asyncio.sleep(25.0)
    assert ptt.sets == [] and len(ptt.probes) >= 3


# the dead-man limit


@pytest.mark.expects_errors
async def test_a_key_down_is_ended_at_its_limit_and_the_log_and_the_problem_say_so(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt()
    keyer, changes = await started(ptt)
    keyer.key(True, 3.0)
    await wait_for(lambda: len(ptt.sets) == 2)
    down, up = ptt.times(True)[0], ptt.times(False)[0]
    assert about(up - down, 3.0) and ptt.ons() == [True, False]
    assert keyer.problem == "rig_keyed_long" and changes == ["rig_keyed_long"] and not keyer.want
    dead_man = (
        "the radio was keyed for longer than its frame and the modem has not ended it: key-up is sent to "
        + keyer.describe()
    )
    assert exactly(caplog, dead_man, logging.ERROR) == 1
    assert keyer.holds() == "", "frames may go: the rig answers and is up"
    keyer.key(False)
    assert keyer.problem == "" and changes[-1] == ""


@pytest.mark.expects_errors
async def test_a_key_down_lengthened_lasts_its_longer_limit() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 3.0)
    await until(lambda: keyer.state is True)
    keyer.extend(2.0)
    await wait_for(lambda: len(ptt.sets) == 2, 30.0)
    assert about(ptt.times(False)[0] - ptt.times(True)[0], 5.0)


@pytest.mark.expects_errors
async def test_a_lengthening_after_the_key_up_changes_nothing() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 3.0)
    await until(lambda: keyer.state is True)
    keyer.key(False)
    await until(lambda: keyer.state is False)
    keyer.extend(100.0)
    keyer.key(True, 2.0)
    await wait_for(lambda: len(ptt.sets) == 4, 30.0)
    assert about(ptt.times(False)[1] - ptt.times(True)[1], 2.0)


@pytest.mark.expects_errors
async def test_a_key_down_whose_command_hangs_is_given_up_at_its_limit_and_keyed_up_twice(
    caplog: pytest.LogCaptureFixture,
) -> None:
    hang = asyncio.Event()
    ptt = ScriptedPtt(outcomes=[hang])
    keyer, _ = await started(ptt)
    keyer.key(True, 2.0)
    await wait_for(lambda: len(ptt.sets) == 3, 60.0)
    down, first_up, second_up = (at for _, at in ptt.sets)
    assert ptt.ons() == [True, False, False]
    assert about(first_up - down, 2.0), "the limit bounds a command not answered"
    assert about(second_up - first_up, rigkeyer.RECHECK_SEC), "it may reach the rig late"
    assert keyer.keyed_long and not keyer.maybe_keyed
    probes = len(ptt.probes)
    await asyncio.sleep(30.0)
    assert len(ptt.sets) == 3, "the late key-down is keyed up once more, then never again"
    assert len(ptt.probes) == probes + 3, "then it is idle again: a question every ten seconds"
    assert not said(caplog, "failed:")
    await keyer.stop()
    assert not rigkeyer._left
    hang.set()


@pytest.mark.expects_errors
async def test_a_key_down_cut_by_its_limit_is_shown_until_the_modem_ends_it_and_the_rig_is_up() -> None:
    gate = asyncio.Event()
    ptt = ScriptedPtt(outcomes=[None, gate])
    keyer, changes = await started(ptt)
    keyer.key(True, 1.0)
    await wait_for(lambda: len(ptt.sets) == 2)
    keyer.key(False)
    assert keyer.problem == "rig_keyed_long", "the rig is not yet confirmed up"
    gate.set()
    await until(lambda: keyer.state is False)
    assert keyer.problem == "" and changes[0] == "rig_keyed_long" and set(changes[1:]) == {""}


async def test_a_key_down_with_no_limit_is_never_ended_by_the_keyer() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True)
    await asyncio.sleep(3600.0)
    assert ptt.ons() == [True] and keyer.problem == ""
    keyer.key(False)
    await until(lambda: keyer.state is False)


# refusals and the key-up asked again


@pytest.mark.expects_errors
async def test_a_key_up_refused_is_asked_again_ever_more_slowly_and_said_once_a_minute(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt()
    keyer, changes = await started(ptt)
    keyer.key(True, 600.0)
    await until(lambda: keyer.state is True)
    ptt.default = refused()
    keyer.key(False)
    await wait_for(lambda: len(ptt.times(False)) >= 20, 200.0)
    ups = ptt.times(False)
    for gap, want in zip(gaps(ups), (0.2, 0.5, 1.0, 2.0, 5.0, 5.0, 5.0), strict=False):
        assert about(gap, want), f"a key-up asked again after {gap:.2f} s, not {want} s"
    shouts = said(caplog, "may still be keyed", logging.ERROR)
    span = ups[-1] - ups[0]
    assert len(shouts) == 1 + int(span // rigkeyer.SHOUT_SEC), f"{len(shouts)} errors in {span:.0f} s"
    assert shouts[0].getMessage() == (
        f"the radio may still be keyed: {keyer.describe()} did not confirm the key-up (the program said no); "
        "it is asked again"
    )
    assert keyer.problem == "rig_silent" and keyer.holds() == RIG_SILENT and changes == ["rig_silent"]
    assert not said(caplog, "failed:"), "the keyer's own round never fails on the way"
    assert keyer.maybe_keyed and all(p < ups[0] for p in ptt.probes), "no question while a key-up is owed"
    ptt.default = None
    await wait_for(lambda: keyer.state is False)
    assert exactly(caplog, f"{keyer.describe()} confirmed the key-up", logging.WARNING) == 1
    assert keyer.problem == "" and changes == ["rig_silent", ""]


@pytest.mark.expects_errors
async def test_the_key_up_asked_again_starts_quick_again_after_a_confirmed_one(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    for _ in range(2):
        keyer.key(True, 600.0)
        await until(lambda: keyer.state is True)
        ptt.outcomes = [refused(), refused(), refused()]
        before = len(ptt.times(False))
        keyer.key(False)
        await wait_for(lambda: keyer.state is False)
        ups = ptt.times(False)[before:]
        assert len(ups) == 4
        for gap, want in zip(gaps(ups), (0.2, 0.5, 1.0), strict=True):
            assert about(gap, want)
    assert len(said(caplog, "may still be keyed", logging.ERROR)) == 2, "each new failure is said at once"
    assert len(said(caplog, "confirmed the key-up", logging.WARNING)) == 2


async def test_a_key_up_confirmed_at_the_first_try_says_nothing(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, LOG)
    ptt = ScriptedPtt()
    keyer, changes = await started(ptt)
    caplog.clear()
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    keyer.key(False)
    await until(lambda: keyer.state is False)
    assert not [r for r in caplog.records if r.levelno >= logging.INFO and r.name == LOG]
    assert changes == []


async def test_a_key_down_refused_by_a_program_that_keyed_nothing_sends_no_key_up(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    caplog.set_level(logging.INFO, LOG)
    marker = tmp_path / "rig-keyed"
    ptt = ScriptedPtt(outcomes=[refused(answered=True)])
    keyer, changes = await started(ptt, marker)
    keyer.key(True, 30.0)
    await until(lambda: keyer.problem == "rig_silent")
    await asyncio.sleep(1.0)
    assert ptt.ons() == [True] and not keyer.maybe_keyed and not keyer.want and not marker.exists()
    assert keyer.holds() == RIG_SILENT and changes == ["rig_silent"]
    words = (
        f"{keyer.describe()} did not key the radio (the program said no): the frame goes out unheard, "
        "and frames wait until it answers"
    )
    assert exactly(caplog, words, logging.WARNING) == 1
    await wait_for(lambda: keyer.problem == "", 30.0)
    assert keyer.holds() == "" and changes == ["rig_silent", ""]
    assert exactly(caplog, f"{keyer.describe()} answers", logging.INFO) == 2, "at the start and again now"


async def test_a_key_down_refused_by_a_program_that_may_have_keyed_is_keyed_up_at_once() -> None:
    ptt = ScriptedPtt(outcomes=[refused()])
    keyer, _ = await started(ptt)
    keyer.key(True, 30.0)
    await until(lambda: keyer.state is False)
    assert ptt.ons() == [True, False] and ptt.sets[1][1] - ptt.sets[0][1] < EPS
    assert not keyer.maybe_keyed and keyer.problem == ""


@pytest.mark.expects_errors
async def test_a_key_down_that_keyed_nothing_leaves_an_earlier_key_up_owed() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 600.0)
    await until(lambda: keyer.state is True)
    ptt.default = refused()
    keyer.key(False)
    await until(lambda: len(ptt.times(False)) >= 2)
    ptt.outcomes = [refused(answered=True)]
    keyer.key(True, 600.0)
    await until(lambda: not ptt.outcomes and not keyer.want)
    ups = len(ptt.times(False))
    await wait_for(lambda: len(ptt.times(False)) > ups + 2)
    assert keyer.maybe_keyed, "the rig may still be keyed from the first frame"
    ptt.default = None
    await wait_for(lambda: keyer.state is False and not keyer.maybe_keyed)


@pytest.mark.expects_errors
async def test_a_key_up_that_hangs_is_given_up_by_the_client_and_asked_again(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 600.0)
    await until(lambda: keyer.state is True)
    ptt.outcomes = [TimeoutError(), TimeoutError()]
    keyer.key(False)
    await wait_for(lambda: keyer.state is False)
    assert ptt.ons() == [True, False, False, False] and keyer.problem == ""
    words = f"the radio may still be keyed: {keyer.describe()} did not confirm the key-up (TimeoutError: ); it is asked again"
    assert exactly(caplog, words, logging.ERROR) == 1


# the questions asked while idle


async def test_an_idle_keyer_asks_the_program_every_ten_seconds_and_never_while_keyed() -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    await wait_for(lambda: len(ptt.probes) >= 4)
    for gap in gaps(ptt.probes):
        assert about(gap, rigkeyer.PROBE_SEC)
    keyer.key(True, 600.0)
    await until(lambda: keyer.state is True)
    asked = len(ptt.probes)
    await asyncio.sleep(100.0)
    assert len(ptt.probes) == asked
    keyer.key(False)
    await wait_for(lambda: len(ptt.probes) > asked)


async def test_a_keyer_holds_the_frames_until_the_program_first_answers() -> None:
    gate = asyncio.Event()
    ptt = ScriptedPtt(probe_outcome=gate)
    keyer, changes = keyer_of(ptt)
    assert keyer.holds() == RIG_SILENT and keyer.problem == ""
    began = now()
    keyer.start()
    await until(lambda: ptt.probes)
    assert ptt.probes[0] - began < EPS, "the program is asked at once"
    assert keyer.holds() == RIG_SILENT and keyer.problem == ""
    gate.set()
    await until(lambda: keyer.answering is True)
    assert keyer.holds() == "" and changes == [""]


async def test_a_program_that_stops_answering_is_said_once_and_its_return_once(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, LOG)
    ptt = ScriptedPtt()
    keyer, changes = await started(ptt)
    ptt.probe_outcome = refused()
    await wait_for(lambda: keyer.problem == "rig_silent")
    asked = len(ptt.probes)
    await wait_for(lambda: len(ptt.probes) >= asked + 3)
    assert keyer.holds() == RIG_SILENT and changes == ["rig_silent"]
    gone = f"{keyer.describe()} does not answer (the program said no): frames for the radio wait until it does"
    assert exactly(caplog, gone, logging.WARNING) == 1
    ptt.probe_outcome = None
    await wait_for(lambda: keyer.problem == "")
    assert keyer.holds() == "" and changes == ["rig_silent", ""]
    assert exactly(caplog, f"{keyer.describe()} answers", logging.INFO) == 2


async def test_a_question_under_way_gives_way_to_a_key_down_and_is_asked_again_after_the_key_up() -> None:
    gate = asyncio.Event()
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    ptt.probe_outcome = gate
    await wait_for(lambda: len(ptt.probes) == 2)
    asked = now()
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    assert ptt.sets[0][1] - asked < EPS
    ptt.probe_outcome = None
    keyer.key(False)
    await until(lambda: keyer.state is False)
    await until(lambda: len(ptt.probes) == 3)
    assert ptt.probes[2] - ptt.times(False)[0] < EPS, "the question cut short is asked at once"
    assert keyer.holds() == "" and keyer.answering is True


async def test_a_program_answering_again_after_a_refused_key_down_lets_the_frames_go(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, LOG)
    ptt = ScriptedPtt(outcomes=[refused(answered=True)])
    keyer, _ = await started(ptt)
    keyer.key(True, 30.0)
    await until(lambda: keyer.failing)
    assert keyer.answering is False
    await wait_for(lambda: keyer.holds() == "", 30.0)
    assert not keyer.failing and keyer.answering is True


# the stop


async def test_a_stop_keys_up_waits_for_the_confirmation_and_says_it(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, LOG)
    gate = asyncio.Event()
    ptt = ScriptedPtt(outcomes=[None, gate])
    keyer, _ = await started(ptt)
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    stopping = asyncio.ensure_future(keyer.stop())
    await asyncio.sleep(1.0)
    assert not stopping.done() and ptt.ons() == [True, False]
    gate.set()
    await stopping
    assert exactly(caplog, f"{keyer.describe()}: key-up confirmed", logging.INFO) == 1
    keyer.key(True, 60.0)
    await asyncio.sleep(20.0)
    assert ptt.ons() == [True, False] and len(ptt.probes) == 1, "a stopped keyer sends nothing more"
    assert not rigkeyer._left


async def test_a_stop_of_an_idle_keyer_sends_nothing_and_says_nothing(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, LOG)
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    began = now()
    await keyer.stop()
    assert now() - began < EPS and ptt.sets == []
    assert not said(caplog, "key-up confirmed")
    await keyer.stop()


@pytest.mark.expects_errors
async def test_a_stop_returns_at_its_limit_and_the_key_up_is_asked_for_until_it_is_confirmed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    ptt.default = refused()
    began = now()
    await keyer.stop()
    took = now() - began
    assert about(took, rigkeyer.STOP_SEC)
    stopped = (
        f"the radio may still be keyed: {keyer.describe()} did not confirm the key-up before the radio stopped; "
        "it is asked again"
    )
    assert exactly(caplog, stopped, logging.ERROR) == 1
    assert rigkeyer._left[ptt.address()] is keyer
    probes = len(ptt.probes)
    await wait_for(lambda: len(ptt.times(False)) >= 8)
    assert len(ptt.probes) == probes, "no question while a key-up is owed"
    ptt.default = None
    await wait_for(lambda: not keyer.maybe_keyed)
    await until(lambda: not rigkeyer._left)
    assert not said(caplog, "key-up confirmed", logging.INFO), "the stop had returned: said by the warning"


@pytest.mark.expects_errors
async def test_a_keyer_started_on_the_address_of_a_stopped_one_takes_over_its_key_up() -> None:
    old_ptt = ScriptedPtt(where="rig:9")
    old, _ = await started(old_ptt)
    old.key(True, 60.0)
    await until(lambda: old.state is True)
    old_ptt.default = asyncio.Event()
    await old.stop()
    new_ptt = ScriptedPtt(where="rig:9")
    new, _ = keyer_of(new_ptt)
    new.start()
    assert new.maybe_keyed and new.holds() == RIG_SILENT
    await until(lambda: new.state is False)
    sent = len(old_ptt.sets)
    await wait_for(lambda: len(new_ptt.sets) == 2)
    assert new_ptt.ons() == [False, False], "the old command was abandoned: it may reach the rig late"
    assert about(new_ptt.sets[1][1] - new_ptt.sets[0][1], rigkeyer.RECHECK_SEC)
    await asyncio.sleep(30.0)
    assert len(old_ptt.sets) == sent and len(new_ptt.sets) == 2 and not old._tasks
    await new.stop()


async def test_a_keyer_on_the_address_of_one_stopped_cleanly_owes_nothing() -> None:
    ptt = ScriptedPtt(where="rig:8")
    old, _ = await started(ptt)
    old.key(True, 60.0)
    await until(lambda: old.state is True)
    await old.stop()
    other = ScriptedPtt(where="rig:8")
    new, _ = await started(other)
    await asyncio.sleep(20.0)
    assert other.sets == [] and not new.maybe_keyed


@pytest.mark.expects_errors
async def test_a_keyer_on_another_address_takes_over_nothing() -> None:
    old_ptt = ScriptedPtt(where="rig:7")
    old, _ = await started(old_ptt)
    old.key(True, 60.0)
    await until(lambda: old.state is True)
    old_ptt.default = asyncio.Event()
    await old.stop()
    other = ScriptedPtt(where="rig:6")
    new, _ = await started(other)
    assert other.sets == [] and not new.maybe_keyed and rigkeyer._left["rig:7"] is old
    assert isinstance(old_ptt.default, asyncio.Event)
    old_ptt.default.set()
    await until(lambda: not old.maybe_keyed)


# the marker file


@pytest.mark.expects_errors
async def test_the_mark_is_written_before_the_key_down_is_sent_and_removed_once_the_key_up_is_confirmed(
    tmp_path: Path,
) -> None:
    marker = tmp_path / "rig-keyed"

    def mark() -> str | None:
        return marker.read_text("utf-8") if marker.exists() else None

    ptt = ScriptedPtt(look=mark)
    keyer, _ = await started(ptt, marker)
    assert not marker.exists()
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    assert ptt.seen_by_set == [ptt.address()]
    ptt.default = refused()
    keyer.key(False)
    await until(lambda: len(ptt.times(False)) >= 3)
    assert mark() == ptt.address(), "kept while the key-up is not confirmed"
    ptt.default = None
    await until(lambda: keyer.state is False)
    assert not marker.exists()


@pytest.mark.parametrize("written", ["rig:1", "rig:1\n", " rig:1 \r\n"])
async def test_a_mark_an_ended_run_left_for_this_address_is_keyed_up_first_of_all(
    written: str, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    marker = tmp_path / "rig-keyed"
    marker.write_text(written, "utf-8")
    ptt = ScriptedPtt()
    ptt.look = lambda: len(ptt.probes)
    keyer, _ = keyer_of(ptt, marker)
    keyer.start()
    assert keyer.maybe_keyed and keyer.holds() == RIG_SILENT
    await until(lambda: keyer.state is False)
    assert ptt.ons() == [False] and ptt.seen_by_set == [0] and not marker.exists()
    earlier = f"{keyer.describe()}: a key-down of an earlier run may not have ended: key-up is sent"
    assert exactly(caplog, earlier, logging.WARNING) == 1


@pytest.mark.parametrize("written", ["", "rig:2", "rig:11", "flrig rig:1"])
async def test_a_mark_of_another_address_or_an_empty_one_sends_nothing(written: str, tmp_path: Path) -> None:
    marker = tmp_path / "rig-keyed"
    marker.write_text(written, "utf-8")
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt, marker)
    await asyncio.sleep(15.0)
    assert ptt.sets == [] and not keyer.maybe_keyed


async def test_a_mark_that_cannot_be_removed_or_written_keys_as_ever_and_is_said_in_the_debug_log(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, LOG)
    marker = tmp_path / "rig-keyed"
    marker.mkdir()
    (marker / "kept").write_text("", "utf-8")
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt, marker)
    await until(lambda: keyer.state is False)
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    keyer.key(False)
    await until(lambda: keyer.state is False)
    assert ptt.ons() == [False, True, False], "a mark that cannot be read is keyed up first"
    marks = said(caplog, "the mark of a key-down", logging.DEBUG)
    assert len(marks) == 4
    try:
        marker.rmdir()
    except OSError as e:
        removed = e
    assert marks[0].getMessage() == f"{keyer.describe()}: the mark of a key-down in {marker}: {removed}"
    assert marker.is_dir()


async def test_a_mark_removed_meanwhile_is_no_trouble(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, LOG)
    marker = tmp_path / "rig-keyed"
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt, marker)
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    marker.unlink()
    keyer.key(False)
    await until(lambda: keyer.state is False)
    assert not said(caplog, "the mark of a key-down")


async def test_a_keyer_without_a_marker_keys_as_ever(tmp_path: Path) -> None:
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt)
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    keyer.key(False)
    await until(lambda: keyer.state is False)
    assert list(tmp_path.iterdir()) == []


# what goes wrong in the keyer's own round


@pytest.mark.expects_errors
async def test_an_error_in_a_round_is_logged_and_the_rounds_go_on_after_a_pause(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt()
    loop = asyncio.get_running_loop()
    calls: list[float] = []

    def changed() -> None:
        calls.append(loop.time())
        if len(calls) == 1:
            raise RuntimeError("the page is gone")

    keyer = RigKeyer(ptt, changed, lambda: loop.time())
    remember_stop(end_left)
    keyer.start()
    await until(lambda: calls)
    failed = f"the keying through {keyer.describe()} failed: RuntimeError: the page is gone"
    assert exactly(caplog, failed, logging.ERROR) == 1
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    assert ptt.sets[0][1] - calls[0] >= rigkeyer.RETRY_SEC[-1] - EPS, "a failed round pauses before the next"
    keyer.key(False)
    await until(lambda: keyer.state is False)
    await keyer.stop()


@pytest.mark.expects_errors
async def test_a_key_down_cut_by_its_limit_whose_key_up_is_refused_is_a_program_that_does_not_answer() -> None:
    ptt = ScriptedPtt(outcomes=[None, refused()])
    keyer, changes = await started(ptt)
    keyer.key(True, 1.0)
    await wait_for(lambda: len(ptt.times(False)) == 1 and keyer.failing)
    assert keyer.keyed_long and keyer.problem == "rig_silent" and keyer.holds() == RIG_SILENT
    await until(lambda: keyer.state is False)
    assert keyer.problem == "rig_keyed_long" and changes == ["rig_keyed_long", "rig_silent", "rig_keyed_long"]
    keyer.key(False)
    assert keyer.problem == ""


@pytest.mark.expects_errors
async def test_a_keyer_taking_over_a_stopped_ones_key_up_keeps_its_mark_and_says_no_earlier_run(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    marker = tmp_path / "rig-keyed"
    old_ptt = ScriptedPtt(where="rig:5")
    old, _ = await started(old_ptt, marker)
    old.key(True, 60.0)
    await until(lambda: old.state is True)
    hang = old_ptt.default = asyncio.Event()
    await old.stop()
    assert marker.read_text("utf-8") == "rig:5"
    new_ptt = ScriptedPtt(where="rig:5")
    new, _ = keyer_of(new_ptt, marker)
    new.start()
    assert marker.read_text("utf-8") == "rig:5", "the rig may still be keyed"
    assert not said(caplog, "a key-down of an earlier run")
    await until(lambda: new.state is False)
    await until(lambda: not new.maybe_keyed)
    assert not marker.exists()
    hang.set()


@pytest.mark.expects_errors
async def test_a_keyer_taking_over_a_stopped_ones_late_check_keys_up_once_more() -> None:
    hang = asyncio.Event()
    old_ptt = ScriptedPtt(where="rig:4", outcomes=[hang])
    old, _ = await started(old_ptt)
    old.key(True, 1.0)
    await wait_for(lambda: len(old_ptt.sets) == 2)
    old.key(False)
    await old.stop()
    assert old_ptt.ons() == [True, False], "the late check is still to come"
    new_ptt = ScriptedPtt(where="rig:4")
    new, _ = keyer_of(new_ptt)
    new.start()
    await wait_for(lambda: len(new_ptt.sets) >= 1)
    await asyncio.sleep(30.0)
    assert old_ptt.ons() == [True, False] and new_ptt.ons() == [False, False]
    hang.set()


@pytest.mark.expects_errors
async def test_a_key_up_an_ended_run_owes_is_asked_again_from_the_quickest_pause(tmp_path: Path) -> None:
    marker = tmp_path / "rig-keyed"
    marker.write_text("rig:1", "utf-8")
    ptt = ScriptedPtt(outcomes=[refused(), refused(), refused()])
    keyer, _ = keyer_of(ptt, marker)
    keyer.start()
    await wait_for(lambda: keyer.state is False)
    for gap, want in zip(gaps(ptt.times(False)), (0.2, 0.5, 1.0), strict=True):
        assert about(gap, want)
    assert not marker.exists()


@pytest.mark.expects_errors
async def test_a_key_down_whose_command_hangs_with_little_of_its_limit_left_is_given_up_at_that_limit() -> None:
    hang = asyncio.Event()
    ptt = ScriptedPtt(outcomes=[hang])
    keyer, _ = await started(ptt)
    keyer.key(True, 0.3)
    await wait_for(lambda: len(ptt.sets) == 2, 30.0)
    assert about(ptt.sets[1][1] - ptt.sets[0][1], 0.3)
    hang.set()


async def test_a_program_that_refused_a_key_down_is_not_said_again_not_to_answer(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ptt = ScriptedPtt(outcomes=[refused(answered=True)])
    keyer, _ = await started(ptt)
    ptt.probe_outcome = refused()
    keyer.key(True, 30.0)
    await until(lambda: keyer.failing)
    probes = len(ptt.probes)
    await wait_for(lambda: len(ptt.probes) >= probes + 2, 60.0)
    assert not said(caplog, "does not answer"), "the refused key-down said it already"
    assert keyer.holds() == RIG_SILENT


async def test_a_keyer_started_on_the_address_just_after_an_idle_one_stopped_sends_nothing() -> None:
    old, _ = await started(ScriptedPtt(where="rig:3"))
    await old.stop()
    new_ptt = ScriptedPtt(where="rig:3")
    new, _ = keyer_of(new_ptt)
    new.start()
    assert not new.maybe_keyed
    await asyncio.sleep(15.0)
    assert new_ptt.sets == [] and new.holds() == ""


@pytest.mark.expects_errors
async def test_a_keyer_taking_over_from_a_stop_under_way_leaves_no_false_word_of_the_old_one(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, LOG)
    old_ptt = ScriptedPtt(where="rig:2")
    old, _ = await started(old_ptt)
    old.key(True, 60.0)
    await until(lambda: old.state is True)
    hang = old_ptt.default = asyncio.Event()
    stopping = asyncio.ensure_future(old.stop())
    await until(lambda: len(old_ptt.sets) == 2)
    stopping.cancel()
    new_ptt = ScriptedPtt(where="rig:2")
    new, _ = keyer_of(new_ptt)
    new.start()
    await until(lambda: new.state is False)
    await asyncio.sleep(3 * rigkeyer.STOP_SEC)
    assert not said(caplog, "key-up confirmed"), "the old keyer's key-up was never confirmed"
    assert not said(caplog, "before the radio stopped"), "the new keyer took the key-up over"
    hang.set()


@pytest.mark.expects_errors
async def test_a_keyer_started_while_a_stopped_one_that_owes_nothing_pauses_after_an_error_sends_nothing() -> None:
    loop = asyncio.get_running_loop()
    calls: list[float] = []

    def changed() -> None:
        calls.append(loop.time())
        raise RuntimeError("the page is gone")

    old = RigKeyer(ScriptedPtt(where="rig:12"), changed, lambda: loop.time())
    remember_stop(old.stop)
    remember_stop(end_left)
    old.start()
    await until(lambda: calls)
    await old.stop()
    new_ptt = ScriptedPtt(where="rig:12")
    new, _ = keyer_of(new_ptt)
    new.start()
    assert not new.maybe_keyed
    await asyncio.sleep(15.0)
    assert new_ptt.sets == [], "the stopped keyer owed no key-up"


@pytest.mark.expects_errors
async def test_a_frame_cut_by_its_limit_and_keyed_up_after_the_stop_leaves_no_problem() -> None:
    ptt = ScriptedPtt(outcomes=[None, refused()])
    keyer, _ = await started(ptt)
    keyer.key(True, 1.0)
    await wait_for(lambda: keyer.keyed_long and keyer.failing)
    await keyer.stop()
    await until(lambda: keyer.state is False)
    assert keyer.problem == "" and not keyer.keyed_long


@pytest.mark.expects_errors
async def test_a_stopped_keyer_whose_key_up_is_never_confirmed_gives_up_once_and_leaves_the_mark(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    marker = tmp_path / "rig-keyed"
    ptt = ScriptedPtt()
    keyer, _ = await started(ptt, marker)
    keyer.key(True, 60.0)
    await until(lambda: keyer.state is True)
    ptt.default = refused()  # the link is closed: every key-up fails
    stopped = now()
    await keyer.stop()
    await wait_for(lambda: keyer._ended.is_set(), rigkeyer.LEFT_MAX_SEC + 30.0)
    assert now() - stopped >= rigkeyer.LEFT_MAX_SEC
    asked = len(ptt.sets)
    await asyncio.sleep(60.0)
    assert len(ptt.sets) == asked, "asked no more"
    assert len(said(caplog, "within 120 s of the radio's stop", logging.ERROR)) == 1
    assert marker.read_text() == ptt.address() and rigkeyer.owed(ptt.address()), "the next start keys it up"


@pytest.mark.expects_errors  # (the key-down's limit)
async def test_the_wait_for_a_stopped_keyers_key_up_covers_the_second_key_up_of_a_key_down_given_up() -> None:
    ptt = ScriptedPtt(outcomes=[asyncio.Event()])  # the key-down is never answered
    keyer, _ = await started(ptt)
    keyer.key(True, 2.0)
    await until(lambda: keyer._recheck_at < math.inf)
    assert ptt.ons() == [True, False]
    stopping = asyncio.ensure_future(keyer.stop())
    await until(lambda: ptt.address() in rigkeyer._left)
    assert await rigkeyer.key_up_waited(ptt.address(), 10.0)
    assert ptt.ons() == [True, False, False], "the key-down may have reached the rig late: keyed up again first"
    await stopping
