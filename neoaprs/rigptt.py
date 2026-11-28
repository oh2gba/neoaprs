"""Key a radio through a rig program the operator runs: flrig's XML-RPC server or Hamlib's rigctld.

Each call is one short connection on the event loop; `set` returns once the program says the rig is
in the state asked for. Everything that goes wrong is a `RigRefused` whose text is ready for the log.
"""

import asyncio
import ipaddress
import logging
import socket
import xmlrpc.client
from collections.abc import Awaitable, Callable
from functools import partial
from typing import Any, Protocol

from . import nodevices

log = logging.getLogger("neoaprs.rig")

ANSWER_SEC = 2.0  # from the connection; flrig's set_ptt waits up to 1 s for the rig's own state
STAGGER_SEC = 0.25
MAX_ANSWER_BYTES = 65536
# rigctld's answer to `t` from a rig whose PTT cannot be read: RIG_ENIMPL, RIG_ENAVAIL (Hamlib rig.h)
PTT_UNREADABLE = ("RPRT -4", "RPRT -11")

Talk = Callable[[asyncio.StreamReader, asyncio.StreamWriter], Awaitable[Any]]


class RigRefused(Exception):
    """The rig program did not do what it was asked, did not answer, or cannot be reached.

    `answered`: the program said the rig is not keyed, or nothing listens there (a refused key-down keyed nothing)."""

    def __init__(self, text: str, answered: bool = False) -> None:
        super().__init__(text)
        self.answered = answered


class Ptt(Protocol):
    def describe(self) -> str: ...
    def address(self) -> str: ...
    async def set(self, on: bool) -> None: ...
    async def probe(self) -> None: ...


def _host_text(host: str) -> str:
    return f"[{host}]" if ":" in host else host


def _literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


# one lookup of a host name at a time: a resolver that hangs keeps one thread, not one per attempt
_looking_up: dict[tuple[str, int], "asyncio.Task[list[str]]"] = {}


async def _lookup(host: str, port: int) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos]


async def _addresses(host: str, port: int) -> list[str]:
    if _literal(host):
        return [host]
    loop, key = asyncio.get_running_loop(), (host, port)
    task = _looking_up.get(key)
    if task is None or task.get_loop() is not loop:
        task = _looking_up[key] = loop.create_task(_lookup(host, port), name="rig-lookup")
        task.add_done_callback(partial(_looked_up, key))
    return await asyncio.shield(task)


def _looked_up(key: tuple[str, int], task: "asyncio.Task[list[str]]") -> None:
    if _looking_up.get(key) is task:
        del _looking_up[key]
    if not task.cancelled():
        task.exception()  # taken: the caller that waited for it may have given up


Streams = tuple[asyncio.StreamReader, asyncio.StreamWriter]

# the address of a host name that took the latest connection: tried first next time
_worked: dict[tuple[str, int], str] = {}


def _close(attempt: "asyncio.Task[Streams]") -> None:
    if not attempt.cancelled() and attempt.exception() is None:
        attempt.result()[1].transport.abort()


async def _connect(host: str, port: int) -> Streams:
    """Open a connection to the first of the host's addresses that takes it.

    The next address is tried when one fails or has not connected in STAGGER_SEC (RFC 8305): an
    address that only times out, as a closed port of Windows' loopback does for 2 s, costs no more."""
    addresses = list(await _addresses(host, port))  # one lookup's list serves every caller
    if (good := _worked.get((host, port))) in addresses:
        addresses = [good] + [a for a in addresses if a != good]
    loop = asyncio.get_running_loop()
    running: dict[asyncio.Task[Streams], str] = {}
    error: BaseException = ConnectionRefusedError()
    try:
        while addresses or running:
            if addresses:
                address = addresses.pop(0)
                running[loop.create_task(asyncio.open_connection(address, port, limit=MAX_ANSWER_BYTES))] = address
            done, _ = await asyncio.wait(
                running, timeout=STAGGER_SEC if addresses else None, return_when=asyncio.FIRST_COMPLETED
            )
            for attempt in done:
                address = running.pop(attempt)
                if (e := attempt.exception()) is None:
                    _worked[(host, port)] = address
                    return attempt.result()
                error = e
        raise error
    finally:
        for attempt in running:  # a second connection made meanwhile is closed unused
            attempt.cancel()
            attempt.add_done_callback(_close)


async def _exchange(host: str, port: int, what: str, talk: Talk, timeout_sec: float) -> Any:
    """Run `talk(reader, writer)` on a fresh connection; raise RigRefused for any failure.

    The lookup and the connection have `timeout_sec`, and the answer has it again from the connection."""
    where = f"{what} at {_host_text(host)}:{port}"
    try:
        nodevices.check_host(host, what)
        async with asyncio.timeout(timeout_sec):
            reader, writer = await _connect(host, port)
        try:
            async with asyncio.timeout(timeout_sec):
                return await talk(reader, writer)
        finally:
            writer.transport.abort()
    except RigRefused:
        raise
    except TimeoutError:
        raise RigRefused(f"{where} gave no answer in {timeout_sec:g} s") from None
    except ConnectionRefusedError:
        # nothing listens there, so nothing was keyed through it
        raise RigRefused(f"{where} refused the connection: is it running?", answered=True) from None
    except (asyncio.IncompleteReadError, ConnectionError):
        raise RigRefused(f"{where} hung up") from None
    except OSError as e:
        raise RigRefused(f"{where}: {e.strerror or e}") from None
    except Exception as e:
        raise RigRefused(f"{where}: {type(e).__name__}: {e}") from None


class Flrig:
    """flrig's XML-RPC server: `rig.set_ptt` then `rig.get_ptt` (flrig's src/server/xml_server.cxx)."""

    def __init__(self, host: str, port: int, timeout_sec: float = ANSWER_SEC) -> None:
        self.host, self.port, self.timeout_sec = host, port, timeout_sec

    def address(self) -> str:
        return f"{_host_text(self.host.lower())}:{self.port}"

    def describe(self) -> str:
        return f"flrig at {_host_text(self.host)}:{self.port}"

    async def _call(self, method: str, *params: Any) -> Any:
        body = xmlrpc.client.dumps(params, method).encode()

        async def talk(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> bytes:
            writer.write(
                (
                    f"POST /RPC2 HTTP/1.1\r\nHost: {_host_text(self.host)}:{self.port}\r\nContent-Type: text/xml\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n"
                ).encode()
                + body
            )
            head = await reader.readuntil(b"\r\n\r\n")
            status, *fields = head.decode("latin-1").split("\r\n")
            if " 200 " not in f"{status} ":
                raise RigRefused(f"flrig answered {status.strip()[:80]!r}")
            length = next((f.split(":", 1)[1] for f in fields if f.lower().startswith("content-length:")), "")
            if not length.strip().isdigit() or int(length) > MAX_ANSWER_BYTES:
                raise RigRefused("flrig's answer has no length")
            return await reader.readexactly(int(length))

        answer = await _exchange(self.host, self.port, "flrig", talk, self.timeout_sec)
        try:
            values, _ = xmlrpc.client.loads(answer.decode("utf-8", "replace"))
        except xmlrpc.client.Fault as e:
            raise RigRefused(f"flrig refused {method}: {str(e.faultString)[:80]}") from None
        except Exception as e:
            raise RigRefused(f"flrig's answer to {method} cannot be read: {type(e).__name__}") from None
        return values[0] if len(values) == 1 else None

    async def set(self, on: bool) -> None:
        # flrig answers set_ptt with 0 at once while it has no radio (or its XML-RPC is off), else with nothing
        if await self._call("rig.set_ptt", int(on)) == 0:
            raise RigRefused("flrig has no radio connected, or its XML-RPC control is switched off", answered=True)
        state = await self._call("rig.get_ptt")
        if state != int(on):
            raise RigRefused(f"flrig says the PTT is {state!r:.20} after it was set to {int(on)}", answered=state == 0)

    async def probe(self) -> None:
        await self._call("main.get_version")


class Rigctld:
    """Hamlib's rigctld: `T 1` / `T 0`, answered `RPRT 0`, then `t` (rigctld(1), set_ptt and get_ptt).

    A rig whose PTT cannot be read (`t` answers PTT_UNREADABLE) is believed on the `RPRT 0` of its `T`."""

    def __init__(self, host: str, port: int, timeout_sec: float = ANSWER_SEC) -> None:
        self.host, self.port, self.timeout_sec = host, port, timeout_sec
        self.unreadable = False

    def address(self) -> str:
        return f"{_host_text(self.host.lower())}:{self.port}"

    def describe(self) -> str:
        return f"rigctld at {_host_text(self.host)}:{self.port}"

    async def _ask(self, lines: list[str]) -> list[str]:
        async def talk(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> list[str]:
            answers = []
            for line in lines:
                writer.write(f"{line}\n".encode())
                raw = await reader.readline()
                if not raw.endswith(b"\n"):
                    raise RigRefused(f"{self.describe()} hung up")
                answers.append(raw.decode("latin-1").strip())
            return answers

        answers: list[str] = await _exchange(self.host, self.port, "rigctld", talk, self.timeout_sec)
        return answers

    def _cannot_read(self, answer: str) -> bool:
        if answer not in PTT_UNREADABLE:
            return False
        if not self.unreadable:
            self.unreadable = True
            log.info("%s cannot read the rig's PTT (%s): its answer to T is taken", self.describe(), answer)
        return True

    async def set(self, on: bool) -> None:
        reply, state = await self._ask([f"T {int(on)}", "t"])
        if reply != "RPRT 0":
            # an error or timeout of the rig's own line: the command may have reached the rig
            raise RigRefused(f"{self.describe()} answered {reply[:40]!r} to T {int(on)}")
        if self._cannot_read(state):
            return
        if state not in (("1", "2", "3") if on else ("0",)):
            raise RigRefused(
                f"{self.describe()} says the PTT is {state[:40]!r} after it was set to {int(on)}", answered=state == "0"
            )

    async def probe(self) -> None:
        (state,) = await self._ask(["t"])
        if state not in ("0", "1", "2", "3") and not self._cannot_read(state):
            raise RigRefused(f"{self.describe()} answered {state[:40]!r} when asked for the PTT")


def ptt_for(kind: str, host: str, port: int) -> Ptt:
    """Return the client of the rig program `kind` (`flrig`, `rigctld`)."""
    return (Flrig if kind == "flrig" else Rigctld)(host, port, ANSWER_SEC)
