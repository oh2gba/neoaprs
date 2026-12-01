"""Read and set the frequency and mode of the radio through Hamlib's rigctld, on a fresh short connection.

A failing command is answered with `RPRT -n`. Everything that goes wrong is a `RigError` whose
text is ready for the log.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass

from . import nodevices, rigconnect
from .rigsetting import MAX_DIAL_HZ

TIMEOUT_SEC = 5.0
MAX_LINE_BYTES = 65536


class RigError(Exception):
    """The radio cannot be read: rigctld is not there, does not answer, or says the radio is off."""


class Busy(RigError):
    """A set was not written: `unless` said the radio is on the air."""


def _never() -> bool:
    return False


@dataclass(frozen=True)
class Reading:
    hz: int
    mode: str


def _text(raw: bytes) -> str:
    if not raw.endswith(b"\n"):
        raise RigError("rigctld hung up")
    return raw.decode("latin-1").strip()


def _line(raw: bytes) -> str:
    line = _text(raw)
    if line.startswith("RPRT"):
        raise RigError(f"rigctld answered {line[:40]}")
    return line


def _hz(line: str) -> int:
    try:
        hz = round(float(line))
    except (ValueError, OverflowError):
        raise RigError(f"rigctld gave {line[:40]!r} for the frequency") from None
    if not 0 < hz <= MAX_DIAL_HZ:
        raise RigError(f"rigctld gave {line[:40]!r} for the frequency")
    return hz


async def read_rig(host: str, port: int, timeout_sec: float = TIMEOUT_SEC) -> Reading:
    """Return the frequency and the mode (`f` and `m` on one connection); raise RigError.

    The lookup and the connection have `timeout_sec`, and the answer has it again from the connection."""
    try:
        nodevices.check_host(host, "rigctld")
        async with asyncio.timeout(timeout_sec):
            reader, writer = await rigconnect.connect(host, port, MAX_LINE_BYTES)
        try:
            async with asyncio.timeout(timeout_sec):
                writer.write(b"f\nm\n")
                hz = _hz(_line(await reader.readline()))
                # the passband that follows is not read; an empty or refused mode keeps the frequency
                mode = _text(await reader.readline())
                return Reading(hz, "" if mode.startswith("RPRT") else mode)
        finally:
            writer.transport.abort()
    except TimeoutError:
        raise RigError("no answer in time") from None
    except ConnectionRefusedError:
        raise RigError("connection refused") from None
    except OSError as e:
        raise RigError(e.strerror or str(e)) from None
    except ValueError:
        raise RigError("an answer longer than any of rigctld's") from None


async def set_freq(
    host: str, port: int, hz: int, timeout_sec: float = TIMEOUT_SEC, unless: Callable[[], bool] = _never
) -> None:
    """Set the dial (`F`, answered `RPRT 0`); raise RigError, Busy when `unless` says so before it is written.

    The lookup and the connection have `timeout_sec`, and the answer has it again from the connection."""
    await _set(host, port, f"F {hz}", timeout_sec, unless)


async def set_mode(
    host: str, port: int, mode: str, timeout_sec: float = TIMEOUT_SEC, unless: Callable[[], bool] = _never
) -> None:
    """Set the mode and leave the passband (`M <mode> -1`); raise as `set_freq` does."""
    await _set(host, port, mode_command(mode), timeout_sec, unless)


def mode_command(mode: str) -> str:
    """Return rigctld's command for the mode; -1 is Hamlib's RIG_PASSBAND_NOCHANGE (the operator's filter stays)."""
    return f"M {mode} -1"


async def _set(host: str, port: int, line: str, timeout_sec: float, unless: Callable[[], bool]) -> None:
    try:
        nodevices.check_host(host, "rigctld")
        async with asyncio.timeout(timeout_sec):
            reader, writer = await rigconnect.connect(host, port, MAX_LINE_BYTES)
        try:
            if unless():
                raise Busy("the radio is on the air")
            async with asyncio.timeout(timeout_sec):
                writer.write(f"{line}\n".encode())
                raw = await reader.readline()
        finally:
            writer.transport.abort()
    except TimeoutError:
        raise RigError("no answer in time") from None
    except ConnectionRefusedError:
        raise RigError("connection refused") from None
    except OSError as e:
        raise RigError(e.strerror or str(e)) from None
    except ValueError:
        raise RigError("an answer longer than any of rigctld's") from None
    answer = _text(raw)
    if answer != "RPRT 0":
        raise RigError(f"rigctld answered {answer[:40]!r} to {line}")
