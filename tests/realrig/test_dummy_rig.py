"""The shipped rigctld on Hamlib's Dummy (model 1) as NeoAPRS runs it: on the loopback alone, every `-C` token
taken, the dial set and read back exactly, the key commands, and a run killed while keyed whose key-up goes
through the next one."""

import sys
from pathlib import Path

import pytest

from neoaprs import hamlib, rigkeyer, tcplisten
from neoaprs.rigbackends import OwnRig
from neoaprs.rigcontrol import RigControl, RigSpec
from neoaprs.rigfollow import MARKER_FILE
from neoaprs.riglink import IDENTITY, LinkPtt, RigLink
from neoaprs.rigkeyer import RigKeyer
from neoaprs.rigmodels import DUMMY, models
from neoaprs.rigprogram import RigProgram
from tests.support.env import remember_stop, until_started
from tests.support.fakerig import end_left

pytestmark = pytest.mark.realrig


def cat(tmp_path: Path) -> str:
    """A CAT port for the Dummy, which opens none: a path (a name without "/" would be taken for a network host)."""
    return str(tmp_path / "cat")


async def started(tmp_path: Path) -> tuple[RigProgram, RigLink]:
    program = RigProgram()
    remember_stop(program.stop)
    port = await program.start(models()[DUMMY], cat(tmp_path), None, "", tmp_path)
    link = RigLink(port, cat(tmp_path))
    remember_stop(link.close)
    return program, link


async def test_it_listens_on_this_computer_only_and_names_the_cat_port_it_was_given(tmp_path: Path) -> None:
    program, link = await started(tmp_path)
    assert program.pid is not None
    if sys.platform.startswith("linux") or sys.platform == "win32":
        found = tcplisten.listeners((program.port,), program.pid)
        assert found and {(f.address, f.pid) for f in found} == {("127.0.0.1", program.pid)}
    assert await link.ask([IDENTITY]) == [f"rig_pathname={cat(tmp_path)}"]


async def test_every_conf_token_of_the_command_line_is_taken(tmp_path: Path) -> None:
    _, link = await started(tmp_path)
    for token in hamlib.CONF:
        name = token.partition("=")[0]
        assert await link.ask([f"\\get_conf {name}"]) == [token]
    # the line states are tokens of a serial port's rig: the Dummy has none (a real model: the hand check)
    for token in hamlib.line_states(models()[DUMMY].handshake, ""):
        assert await link.ask([f"\\get_conf {token.partition('=')[0]}"]) == ["RPRT -1"]


async def test_a_frequency_set_is_read_back_exactly_and_the_key_commands_are_taken(tmp_path: Path) -> None:
    _, link = await started(tmp_path)
    assert await link.ask(["F 14107030"]) == ["RPRT 0"]
    assert (await link.ask(["f"]))[0] == "14107030"
    ptt = LinkPtt(link, 3, False)
    await ptt.set(True)
    assert await link.ask(["t"]) == ["1"]
    await ptt.set(False)
    assert await link.ask(["t"]) == ["0"]


@pytest.mark.slow("starts rigctld twice as a process of its own")
@pytest.mark.expects_errors
async def test_a_rigctld_killed_while_keyed_is_started_again_at_once_and_the_key_up_goes_through_the_new_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rigkeyer, "RETRY_SEC", (0.02, 0.05))
    remember_stop(end_left)
    rig = OwnRig(3, models()[DUMMY], cat(tmp_path), None, "", tmp_path, lambda: (tmp_path / MARKER_FILE).exists())
    control = RigControl(
        RigSpec(3, "hamlib", DUMMY, cat(tmp_path), by_control=True), tmp_path, lambda: None, bool, bool, backend=rig
    )
    remember_stop(control.stop)
    await control.start()
    await until_started(lambda: control.state == "answers")
    keyer = RigKeyer(control.ptt(), lambda: None, marker=tmp_path / MARKER_FILE)
    remember_stop(keyer.stop)
    remember_stop(end_left)  # after the keyer's stop: a key-up it still asks for is ended
    keyer.start()
    keyer.key(True, 60.0)
    await until_started(lambda: keyer.state is True)
    first = rig.program.pid
    assert first is not None and (tmp_path / MARKER_FILE).is_file()
    rig.program._child._process.kill()  # type: ignore[union-attr]  # (its own child, by its handle)
    keyer.key(False)
    await until_started(lambda: not keyer.maybe_keyed and rig.program.pid not in (None, first))
    assert rig.backoff.index == 0, "started again at once: a key-up was owed"
    assert await rig.link.ask(["t"]) == ["0"] and not (tmp_path / MARKER_FILE).exists()
