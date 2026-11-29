"""Read and set the frequency and mode of the radio through Hamlib's rigctld, on a fresh short connection.

A failing command is answered with `RPRT -n`. Everything that goes wrong is a `RigError` whose
text is ready for the log.
"""

import asyncio
from dataclasses import dataclass

from . import nodevices, rigconnect

TIMEOUT_SEC = 5.0
MAX_LINE_BYTES = 65536


class RigError(Exception):
    """The radio cannot be read: rigctld is not there, does not answer, or says the radio is off."""


@dataclass(frozen=True)
class Reading:
    hz: int
    mode: str


def _line(raw: bytes) -> str:
    if not raw:
        raise RigError("rigctld hung up")
    line = raw.decode("latin-1").strip()
    if line.startswith("RPRT"):
        raise RigError(f"rigctld answered {line}")
    return line


def _hz(line: str) -> int:
    try:
        hz = round(float(line))
    except (ValueError, OverflowError):
        raise RigError(f"rigctld gave {line!r} for the frequency") from None
    if hz <= 0:
        raise RigError(f"rigctld gave {line!r} for the frequency")
    return hz


async def read_rig(host: str, port: int, timeout_sec: float = TIMEOUT_SEC) -> Reading:
    """Return the frequency and the mode (`f` and `m` on one connection); raise RigError."""
    try:
        nodevices.check_host(host, "rigctld")
        async with asyncio.timeout(timeout_sec):
            reader, writer = await rigconnect.connect(host, port, MAX_LINE_BYTES)
            try:
                writer.write(b"f\nm\n")
                hz = _hz(_line(await reader.readline()))
                # the passband that follows is not read
                # an empty mode keeps the frequency: the mode is then not known
                return Reading(hz, _line(await reader.readline()))
            finally:
                writer.transport.abort()
    except TimeoutError:
        raise RigError("no answer in time") from None
    except ConnectionRefusedError:
        raise RigError("connection refused") from None
    except OSError as e:
        raise RigError(e.strerror or str(e)) from None


async def set_freq(host: str, port: int, hz: int, timeout_sec: float = TIMEOUT_SEC) -> None:
    """Set the dial (`F`, answered `RPRT 0`); raise RigError."""
    try:
        nodevices.check_host(host, "rigctld")
        async with asyncio.timeout(timeout_sec):
            reader, writer = await rigconnect.connect(host, port, MAX_LINE_BYTES)
            try:
                writer.write(f"F {hz}\n".encode())
                raw = await reader.readline()
            finally:
                writer.transport.abort()
    except TimeoutError:
        raise RigError("no answer in time") from None
    except ConnectionRefusedError:
        raise RigError("connection refused") from None
    except OSError as e:
        raise RigError(e.strerror or str(e)) from None
    answer = raw.decode("latin-1").strip()
    if answer != "RPRT 0":
        raise RigError(f"rigctld answered {answer[:40]!r} to F {hz}" if raw else "rigctld hung up")
