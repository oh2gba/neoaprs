"""The rigctld NeoAPRS carries, run as a child for one radio: on a loopback port the system gives, and
only once the listener on that port is seen to be the child's.

Under the no-devices switch only Hamlib's Dummy (model 1) is ever started.
"""

import asyncio
import logging
import signal
import socket
import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from . import childprogram, hamlib, keyingport, nodevices, tcplisten
from .childprogram import Command
from .rigmodels import Line, RigModel
from .rigsetting import SERIAL_DEVICE
from .source import os_error_text

log = logging.getLogger("neoaprs.rig")
program_log = logging.getLogger("neoaprs.rig.program")

PID_FILE = "rig.pid"
EXIT_SEC = 2.0  # a rigctld that cannot listen ends within this
LISTEN_SEC = 15.0  # it opens the rig before it listens: a silent radio's open (riglink.LINK_ANSWER_SEC) fits
POLL_SEC = 0.1
TRIES = 3
STOP_WAIT_SEC = 3.0


class RigFailed(Exception):
    """rigctld could not be started; the text is for the log."""


class NoProgram(RigFailed):
    """This installation carries no rigctld (a wheel)."""


def free_port() -> int:
    """Return a port of the loopback that the system gives and that nothing holds now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((hamlib.LOOPBACK, 0))
        return int(probe.getsockname()[1])


def serial_name(port: str) -> bool:
    """Whether rigctld opens `port` as a serial port: a path or a COM port (Hamlib's parse_hoststr, src/misc.c:2141-2150
    takes anything else for a host name and connects to it); never a URL."""
    return "://" not in port and ("/" in port or SERIAL_DEVICE.fullmatch(port) is not None)


def listener_state(
    port: int,
    pid: int,
    system: str | None = None,
    found: Callable[..., list[tcplisten.Listener]] = tcplisten.listeners,
    parents: Callable[[], Mapping[int, int]] | None = None,
) -> str:
    """Return "ours" when only the child `pid` or its children listen on the port, "foreign" when another does,
    "" while none does yet; "ours" where the system has no table of listeners (macOS: the CAT port's answer
    decides). On Windows a program started through a launcher listens from the launcher's child."""
    on = system or sys.platform
    if not (on == "win32" or on.startswith("linux")):
        return "ours"
    seen = found((port,), pid, on)
    if tcplisten.not_ours((port,), pid, lambda ports, ours: seen, parents, on):
        return "foreign"
    return "ours" if seen else ""


def is_ours(pid: int, written: float) -> bool:
    """Return whether process `pid` is a rigctld NeoAPRS started (its -C value), or on Windows the shipped one."""
    cmdline = Path(f"/proc/{pid}/cmdline")
    if cmdline.exists():
        try:
            args = cmdline.read_bytes().decode("utf-8", "replace").split("\0")
        except OSError:
            return False
        conf = ",".join(hamlib.CONF)
        return any(flag == "-C" and value.startswith(conf) for flag, value in zip(args, args[1:], strict=False))
    return (
        sys.platform == "win32"
        and childprogram._running_windows(pid)
        and childprogram.image_is(childprogram._windows_image(pid), hamlib.expected_program())
        and childprogram.made_before(childprogram.windows_created(pid), written)
    )


def end_stale(pid_file: Path) -> bool:
    """End a rigctld an earlier daemon left running for this radio; return whether one was ended."""
    tree = (lambda pid: childprogram.end_tree_of(pid, STOP_WAIT_SEC)) if sys.platform == "win32" else None
    return childprogram.end_stale(pid_file, is_ours, "rigctld", signal.SIGTERM, STOP_WAIT_SEC, tree)


def end_left_behind(radios: Path) -> None:
    """End every rigctld an unclean stop left in the radios' folders; blocks, so run it in a thread."""
    for pid_file in sorted(radios.glob(f"*/{PID_FILE}")):
        end_stale(pid_file)


class Child(childprogram.Program):
    name = "rigctld"

    def __init__(self, on_ended: Callable[[int | None, list[str]], None]) -> None:
        super().__init__(on_ended, log, program_log)
        self.keying = ""  # `rts:COM3` or `dtr:COM3` when the CAT port's line keys, lowered after the end on Windows

    def _end(self, process: subprocess.Popen[str]) -> None:
        """POSIX: SIGTERM (rigctld's handler ends its loops), then kill; Windows: end the tree at once."""
        if sys.platform == "win32":
            self._end_windows(process)
        elif not self.ask(process, signal.SIGTERM, STOP_WAIT_SEC):
            self.kill(process)

    def _end_windows(self, process: subprocess.Popen[str], port: Any = None) -> None:
        """End the tree; the keying line a killed rigctld may leave up is lowered."""
        childprogram.end_tree(process, STOP_WAIT_SEC)
        childprogram.lower_line(self.keying, port)


class RigProgram:
    """One rigctld for one radio. `on_ended` is called with the exit status when it ends by itself."""

    def __init__(
        self,
        finder: Callable[[], Command | None] | None = None,
        choose_port: Callable[[], int] = free_port,
        listening: Callable[[int, int], str] = listener_state,
    ) -> None:
        self._finder = finder or hamlib.find
        self._choose_port, self._listening = choose_port, listening
        self.on_ended: Callable[[int], None] = lambda code: None
        self.port = 0
        self._child = Child(self._on_ended)
        self._exited: asyncio.Event | None = None
        self._code: int | None = None
        self._started = False

    @property
    def pid(self) -> int | None:
        return self._child.pid

    @property
    def running(self) -> bool:
        return self._child.running

    async def start(self, model: RigModel, cat_port: str, speed: int | None, line: Line, home: Path) -> int:
        """Start rigctld for `model` on `cat_port` and return its port once it listens there alone.

        A CAT port whose RTS or DTR keys is parked at speed 0 before each start, as a modem's keying port is.

        Raise FileNotFoundError when the no-devices switch refuses the model, RigFailed when it cannot be run."""
        nodevices.check_rig_model(model.id)
        if not serial_name(cat_port):
            raise RigFailed(f"{cat_port!r} is not a serial port: rigctld would take it for a network address")
        program = self._finder()
        if program is None:
            raise NoProgram(f"there is no rigctld in this installation ({hamlib.expected_program()})")
        try:
            return await self._start(program, model, cat_port, speed, line, home)
        except OSError as e:  # its folder, a free port, the park
            raise RigFailed(f"rigctld could not be started: {os_error_text(e)}") from None

    async def _start(
        self, program: Command, model: RigModel, cat_port: str, speed: int | None, line: Line, home: Path
    ) -> int:
        await asyncio.to_thread(home.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(end_stale, home / PID_FILE)
        why = ""
        for _ in range(TRIES):
            port = self._choose_port()
            argv = hamlib.command(program, model, cat_port, speed, port, line)
            self._exited, self._code, self._started = asyncio.Event(), None, False
            self._child.keying = f"{line}:{cat_port}" if line else ""
            if line:
                await asyncio.to_thread(keyingport.park, cat_port)
            try:
                self._child.start(argv, home, home / PID_FILE)
            except OSError as e:
                raise RigFailed(f"rigctld could not be started: {e.strerror or e}") from None
            why = await self._checked(port)
            if not why:
                self.port, self._started = port, True
                return port
            log.warning("rigctld on port %d: %s; another port is taken", port, why)
            await asyncio.to_thread(self._child.stop)
        raise RigFailed(f"rigctld could not be started on {TRIES} ports; the last: {why}")

    async def _checked(self, port: int) -> str:
        """Return why the run on `port` is not taken ("" when its listener is the child's alone)."""
        assert self._exited is not None
        loop = asyncio.get_running_loop()
        until = loop.time() + LISTEN_SEC
        while True:
            if self._exited.is_set():
                return f"it ended (exit {self._code})"
            pid = self._child.pid
            state = "" if pid is None else await asyncio.to_thread(self._listening, port, pid)
            if state == "ours":
                return ""
            if state == "foreign":
                return "another program listens on the same port"
            if loop.time() >= until:
                return f"it did not listen within {LISTEN_SEC:g} s"
            try:
                async with asyncio.timeout(POLL_SEC):
                    await self._exited.wait()
            except TimeoutError:
                pass

    def _on_ended(self, code: int | None, lines: list[str]) -> None:
        self._code = code
        if self._exited is not None:
            self._exited.set()
        if self._started:
            self._started = False
            log.warning("rigctld ended (exit %s); its last lines: %s", code, " | ".join(lines[-3:]) or "(nothing)")
            self.on_ended(code if code is not None else -1)

    async def stop(self) -> None:
        self._started = False
        self.port = 0
        await asyncio.to_thread(self._child.stop)
