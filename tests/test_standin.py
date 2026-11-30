"""The stand-in programs of the tests (tests/support/standin.py) are the processes the daemon starts, as
Mercury and Direwolf are: never the child of a venv's launcher, which on Windows could hold the ports
after the started process had ended.
"""

import asyncio
import subprocess
import sys

import pytest

from neoaprs import mercuryhelper, tcplisten
from neoaprs.mercury import CONTROL_OFFSET
from neoaprs.mercuryhelper import free_ports
from tests.support import fakedirewolf, fakemercury, standin
from tests.support.env import until
from tests.support.modemports import base_of_this_test


def test_a_stand_in_runs_in_the_process_that_was_started() -> None:
    started = subprocess.Popen(
        standin.python_command("import os; print(os.getpid())"), stdout=subprocess.PIPE, text=True
    )
    out, _ = started.communicate()
    assert int(out.strip()) == started.pid


def test_the_fake_modems_are_started_by_the_base_interpreter_with_this_checkout_and_its_packages() -> None:
    assert fakemercury.program()[0] == fakedirewolf.program()[0] == standin.PYTHON
    assert standin.PYTHON == getattr(sys, "_base_executable", sys.executable)
    done = subprocess.run(
        standin.python_command("import neoaprs, tests.support.fakemercuryui; print(neoaprs.__file__)"),
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout.strip().startswith(str(standin.ROOT))


@pytest.mark.skipif(sys.platform == "darwin", reason="macOS has no table of listeners to read")
async def test_the_fake_mercury_listens_in_the_process_started_and_its_ports_are_free_when_the_stop_returns() -> None:
    kiss, control = free_ports(base_of_this_test())
    assert control == kiss + CONTROL_OFFSET
    ended: list[int | None] = []
    program = mercuryhelper.Program(lambda code, lines: ended.append(code))
    program.start([*fakemercury.program(), "-b", str(kiss), "-p", str(control)], standin.ROOT)
    try:
        pid = program.pid
        await until(lambda: len(tcplisten.listeners((kiss, control), pid)) == 2)
        assert {listener.pid for listener in tcplisten.listeners((kiss, control), pid)} == {pid}
    finally:
        await asyncio.to_thread(program.stop)
    assert tcplisten.listeners((kiss, control), pid) == [] and mercuryhelper.pair_free(kiss)
