"""The alert of this computer for a message to us, a line of a chat or a station alert: NeoAPRS's own
pop-up (silent) and the operator's command, each where it is ticked.

The text travels in the environment (`NEOAPRS_*`), never in the command line. A command is
killed after TIMEOUT_SEC; a failure is logged once an hour; nothing here raises.
"""

import asyncio
import logging
import os
import shutil
import signal
import subprocess
import sys
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from neoaprs import androidbt, nodevices
from neoaprs.chat import Line
from neoaprs.neo import Line as NeoLine
from neoaprs.alertcommand import POPUP_COMMAND, POWERSHELL_RUN, SCRIPT_VARIABLE
from neoaprs.childenv import child_environment, windows_program
from neoaprs.clock import Clock, iso, utcnow
from neoaprs.coded import CodedError
from neoaprs.message import MessageRecord, is_query_only
from neoaprs.pref import Fired
from neoaprs.services.common import ConfigSource
from neoaprs.tasks import TaskSet

log = logging.getLogger("neoaprs.alerts")

TIMEOUT_SEC = 60.0 if sys.platform == "win32" else 20.0
TOLD_EVERY = timedelta(hours=1)
TEST_FROM = "NEOAPRS"
TEST_TEXT = "This is a test of the NeoAPRS alert"
# more alerts than this are dropped
MAX_RUNNING = 5
# alerts told in a minute, of one sender and in all; more are dropped (the messages stay in the list)
PER_SENDER_PER_MIN = 3
IN_ALL_PER_MIN = 10
PACE_WINDOW = timedelta(minutes=1)
MAX_LINE = 200
MAX_OUTPUT = 400
# the script goes in on standard input: an encoded command looks like malware to Defender
POWERSHELL_ARGS = ("-NoProfile", "-NonInteractive", "-OutputFormat", "Text", "-Command", "-")
# the Windows counterpart of `set -e`
POWERSHELL_PRELUDE = "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';"
POWERSHELL_POSTLUDE = ";if($LASTEXITCODE){exit $LASTEXITCODE}"


def popup_possible(
    system: str = sys.platform,
    environ: Mapping[str, str] = os.environ,
    find: Callable[[str], str | None] = shutil.which,
) -> bool:
    """Whether this computer can show NeoAPRS's own pop-up: Windows always; Linux where a notifier is installed and
    a desktop's session is reachable; never a Mac (its own means are not used) and never a computer without a desktop."""
    if system == "win32":
        return True
    if system != "linux":
        return False
    session = any(environ.get(name) for name in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS"))
    return session and (find("notify-send") is not None or find("kdialog") is not None)


@dataclass(frozen=True)
class Outcome:
    """How a run ended: `problem` if it could not start or timed out, else its status and output."""

    problem: str = ""
    why: Literal["", "timeout", "no_start"] = ""
    status: int = 0
    out: str = ""
    err: str = ""

    @property
    def ok(self) -> bool:
        return not self.problem and self.status == 0

    @property
    def output(self) -> str:
        return (self.out + self.err).strip()[:MAX_OUTPUT]

    @property
    def kind(self) -> Literal["ran", "exit", "timeout", "no_start"]:
        """How it ended, as a code."""
        return self.why or ("ran" if self.status == 0 else "exit")

    def told(self, test: Literal["command", "popup"], seconds: float) -> dict[str, object]:
        """The page's `alert_result` for a test that ended so."""
        return {
            "type": "alert_result",
            "test": test,
            "ok": self.ok,
            "outcome": self.kind,
            "status": self.status,
            "seconds": float(seconds),
            "line": self.first_line if self.kind == "exit" else "",
        }

    @property
    def first_line(self) -> str:
        """The first non-empty line of stderr, or ""."""
        return next((ln.strip() for ln in self.err.splitlines() if ln.strip()), "")[:MAX_LINE]

    @property
    def short(self) -> str:
        """The failure as shown to the operator: the problem, or exit code and first stderr line."""
        if self.problem:
            return self.problem
        line = next((ln.strip() for ln in self.err.splitlines() if ln.strip()), "")
        return f"exit code {self.status}: {line[:MAX_LINE]}" if line else f"exit code {self.status}"


def alert_environment(record: MessageRecord, base: dict[str, str] | None = None) -> dict[str, str]:
    """Return the command environment for a message; NUL bytes are dropped from the text."""
    return _environment(
        "message",
        f"APRS message from {record.from_call}",
        record.from_call,
        record.text,
        record.at,
        record.msg_id or "",
        base,
    )


def station_environment(fired: Fired, base: dict[str, str] | None = None) -> dict[str, str]:
    """Return the command environment for a station alert: kind `station`, no message id."""
    return _environment("station", f"APRS alert: {fired.call}", fired.call, fired.text, fired.at, "", base)


def chat_environment(lines: list[Line], base: dict[str, str] | None = None) -> dict[str, str]:
    """Return the command environment for the new lines of Sked, told as one: kind `chat`, the newest line."""
    last = lines[-1]
    if len(lines) == 1:
        return _environment("chat", f"Sked: {last.call}", last.call, last.text, last.at, "", base)
    title = f"Sked: {len(lines)} new lines"
    return _environment("chat", title, last.call, f"{last.call}: {last.text}", last.at, "", base)


def group_environment(record: MessageRecord, base: dict[str, str] | None = None) -> dict[str, str]:
    """Return the command environment for a line of a CQ chat: kind `chat`."""
    title = f"CQ chat: {record.from_call}"
    return _environment("chat", title, record.from_call, record.text, record.at, "", base)


def neo_environment(lines: list[NeoLine], base: dict[str, str] | None = None) -> dict[str, str]:
    """Return the command environment for a reply of Neo, told as a message: kind `message`, the newest line, from
    the owner's call when he wrote it."""
    last = lines[-1]
    return _environment("message", "Neo", last.by or "Neo", last.text, last.at, "", base)


def _environment(
    kind: str, title: str, sender: str, text: str, at: datetime, msg_id: str, base: dict[str, str] | None
) -> dict[str, str]:
    env = child_environment() if base is None else base
    env.update(
        {
            "NEOAPRS_KIND": kind,
            "NEOAPRS_TITLE": title,
            "NEOAPRS_FROM": sender,
            "NEOAPRS_TEXT": text.replace("\0", ""),
            "NEOAPRS_AT": iso(at) or "",
            "NEOAPRS_MSG_ID": msg_id,
        }
    )
    return env


class AlertPace:
    """How many alerts were told in the last minute, of each sender and in all."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._told: list[tuple[datetime, str]] = []

    def allows(self, sender: str) -> bool:
        """Whether an alert of `sender` may be told now; one that may is counted."""
        now = self._clock()
        self._told = [(at, who) for at, who in self._told if abs(now - at) < PACE_WINDOW]
        if len(self._told) >= IN_ALL_PER_MIN or sum(who == sender for _, who in self._told) >= PER_SENDER_PER_MIN:
            return False
        self._told.append((now, sender))
        return True


class Alerts:
    def __init__(
        self,
        config: ConfigSource,
        clock: Clock = utcnow,
        timeout_sec: float = TIMEOUT_SEC,
        can_popup: Callable[[], bool] = popup_possible,
        popup: str | None = None,
    ) -> None:
        self._config = config
        self.clock = clock
        self.timeout_sec = timeout_sec
        self._can_popup = can_popup
        self._popup = popup
        self._told_at: datetime | None = None
        self._tasks = TaskSet(log, "alert")
        self._pace = AlertPace(clock)

    @property
    def popup_possible(self) -> bool:
        """Whether this computer can show the pop-up (the page offers the row only then)."""
        return self._can_popup()

    def alert(self, record: MessageRecord) -> None:
        """Tell of a message to us heard first time, while Messages is ticked; queries are not announced."""
        if self._config().messages_alert and not is_query_only(record.text):
            self._tell(lambda: alert_environment(record), f"the message from {record.from_call}", record.from_call)

    def station(self, fired: Fired) -> None:
        """Tell of a station alert: an alert set on a station always notifies."""
        self._tell(lambda: station_environment(fired), f"the alert of {fired.call}", fired.call)

    def chat(self, lines: list[Line]) -> None:
        """Tell once of the new lines of Sked, while Chats is ticked."""
        if lines and self._config().messages_chat_alert:
            self._tell(lambda: chat_environment(lines), "Sked", "Sked")

    def group(self, record: MessageRecord) -> None:
        """Tell of a new line in the CQ chat of a radio, while Chats is ticked."""
        if self._config().messages_chat_alert:
            self._tell(lambda: group_environment(record), "a CQ chat", record.from_call)

    def neo(self, lines: list[NeoLine]) -> None:
        """Tell of a new reply of Neo, as of a message, while Messages is ticked."""
        if lines and self._config().messages_alert:
            self._tell(lambda: neo_environment(lines), "Neo", "Neo")

    def _tell(self, environment: Callable[[], dict[str, str]], what: str, sender: str) -> None:
        """Show the pop-up where the station has it ticked and run the command where it is ticked and set."""
        if not self._pace.allows(sender):
            log.debug("%s is not told: too many alerts in the last minute", what)
            return
        config = self._config()
        if config.messages_alert_popup and (script := self._popup_script()) and self._popup_allowed():
            self._start(script, environment(), f"the pop-up for {what}")
        if (
            config.messages_alert_command_on
            and (command := config.messages_alert_command.strip())
            and not androidbt.on_android()
        ):
            self._start(command, environment(), f"the command for {what}")

    def _popup_script(self) -> str:
        return POPUP_COMMAND if self._popup is None else self._popup

    def _popup_allowed(self) -> bool:
        return self._can_popup() and not nodevices.refused("no pop-up is shown on the desktop", logging.INFO)

    def _start(self, command: str, env: dict[str, str], what: str) -> None:
        if len(self._tasks) >= MAX_RUNNING:
            log.debug("%s is dropped: %d alerts are running", what, MAX_RUNNING)
            return
        self._tasks.spawn(self._run(command, env, what), "alert")

    async def stop(self) -> None:
        """Kill running commands and what they started."""
        await self._tasks.cancel_all()

    async def _run(self, command: str, env: dict[str, str], what: str) -> None:
        outcome = await self._execute(command, env)
        log.debug("the alert for %s ended with status %s: %s", what, outcome.status, outcome.output)
        if not outcome.ok:
            self._fail(outcome.problem or f"the alert command ended with status {outcome.status}: {outcome.output}")

    async def test(self) -> "Outcome":
        """Run the saved command for a made-up message; CodedError `alert.no_command` if none."""
        command = self._config().messages_alert_command.strip()
        if not command or androidbt.on_android():
            raise CodedError("no alert command", "alert.no_command")
        outcome = await self._execute(command, self._test_environment())
        if not outcome.ok:
            log.info("the test of the alert command: %s", outcome.short)
        return outcome

    async def test_popup(self) -> "Outcome":
        """Show the pop-up for a made-up message; CodedError `alert.no_popup` where this computer has none."""
        script = self._popup_script()
        if not script or not self._popup_allowed():
            raise CodedError("no pop-up here", "alert.no_popup")
        outcome = await self._execute(script, self._test_environment())
        if not outcome.ok:
            log.info("the test of the pop-up: %s", outcome.short)
        return outcome

    def _test_environment(self) -> dict[str, str]:
        return alert_environment(MessageRecord(0, self.clock(), "in", TEST_FROM, "", TEST_TEXT, None, "received"))

    async def _execute(self, command: str, env: dict[str, str]) -> "Outcome":
        if sys.platform == "win32":
            return await self._execute_in_thread(command, env)
        else:
            return await self._execute_in_shell(command, env)

    async def _execute_in_shell(self, command: str, env: dict[str, str]) -> "Outcome":
        """Run under `set -e` so a failing step is not hidden by the steps after it."""
        proc: asyncio.subprocess.Process | None = None
        try:
            proc = await asyncio.create_subprocess_shell(
                "set -e\n" + command,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
            out, err = await asyncio.wait_for(proc.communicate(), self.timeout_sec)
        except TimeoutError:
            return Outcome(
                problem=f"the alert command did not end within {self.timeout_sec:g} s: killed", why="timeout"
            )
        except Exception as e:  # nothing a command does may stop the daemon
            return Outcome(problem=f"the alert command could not run: {e}", why="no_start")
        finally:
            if proc is not None and proc.returncode is None:
                self._kill(proc)
                await proc.wait()
        return Outcome(
            status=proc.returncode or 0,
            out=out.decode("utf-8", errors="replace"),
            err=err.decode("utf-8", errors="replace"),
        )

    async def _execute_in_thread(self, command: str, env: dict[str, str]) -> "Outcome":
        """Windows: start PowerShell from a thread; cancellation kills it and its children."""
        running = _Running()
        try:
            return await asyncio.to_thread(self._run_powershell, command, env, running)
        finally:
            await asyncio.to_thread(running.kill)  # taskkill may take seconds

    def _run_powershell(self, command: str, env: dict[str, str], running: "_Running") -> "Outcome":
        env = env | {SCRIPT_VARIABLE: POWERSHELL_PRELUDE + command + POWERSHELL_POSTLUDE}
        script = POWERSHELL_RUN.encode("ascii")
        try:
            creation = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            proc = subprocess.Popen(
                [windows_program("WindowsPowerShell", "v1.0", "powershell.exe"), *POWERSHELL_ARGS],
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=creation,
            )
        except Exception as e:
            return Outcome(problem=f"the alert command could not run: {e}", why="no_start")
        if not running.set(proc):
            _Running.end(proc)
            proc.communicate()
            return Outcome(problem="the alert was stopped before it ran", why="no_start")
        try:
            out, err = proc.communicate(script, timeout=self.timeout_sec)
        except subprocess.TimeoutExpired:
            running.kill()
            proc.communicate()
            return Outcome(
                problem=f"the alert command did not end within {self.timeout_sec:g} s: killed", why="timeout"
            )
        except Exception as e:
            running.kill()
            return Outcome(problem=f"the alert command could not run: {e}", why="no_start")
        return Outcome(
            status=proc.returncode or 0,
            out=out.decode("utf-8", errors="replace"),
            err=err.decode("utf-8", errors="replace"),
        )

    @staticmethod
    def _kill(proc: asyncio.subprocess.Process) -> None:
        if sys.platform == "win32":
            proc.kill()
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)  # the shell leads its own session
            except (ProcessLookupError, PermissionError):
                proc.kill()

    def _fail(self, text: str) -> None:
        now = self.clock()
        if self._told_at is None or now - self._told_at >= TOLD_EVERY:
            self._told_at = now
            log.warning("%s (told once an hour)", text)
        else:
            log.debug("%s", text)


class _Running:
    """The process a thread started, so the loop can kill it and its children."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._killed = False

    def set(self, proc: "subprocess.Popen[bytes]") -> bool:
        """Keep the process; False if the alert was already stopped, and the process is to be ended."""
        with self._lock:
            self._proc = proc
            return not self._killed

    def kill(self) -> None:
        with self._lock:
            self._killed = True
            proc = self._proc
        if proc is not None:
            self.end(proc)

    @staticmethod
    def end(proc: "subprocess.Popen[bytes]") -> None:
        """End the process and its children, if it still runs."""
        if proc.poll() is not None:
            return
        try:
            # /T kills the whole tree
            subprocess.run(
                [windows_program("taskkill.exe"), "/T", "/F", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=10,
                check=False,
            )
        except Exception:  # noqa: S110  (nothing a command does may stop the daemon; proc.kill below still runs)
            pass
        try:
            proc.kill()
        except OSError:
            pass
