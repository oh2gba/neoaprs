"""One connection to the rigctld NeoAPRS runs for a radio, one command at a time.

Key commands go first, then a frequency set, then the reader's questions; a command on the wire is
never overtaken. Each connection is first asked for the CAT port its rigctld has open, and nothing else
goes until that is ours. A connection that brings no answer is "silent" and tried again with a back-off.
"""

import asyncio
import heapq
import itertools
import logging
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass, field

from . import rigconnect
from .rigptt import PTT_UNREADABLE, RigBusy, RigRefused, Unless
from .source import Backoff

log = logging.getLogger("neoaprs.rig")

LOOPBACK = "127.0.0.1"
LINK_ANSWER_SEC = 6.0  # one rig open cycle of a model with a long timeout fits
IDENTITY = "\\get_conf rig_pathname"
MAX_LINE_BYTES = 65536
RETRY_DELAYS_SEC = [1.0, 2.0, 4.0, 8.0, 10.0]
KEY, SET, READ = 0, 1, 2  # the order in which waiting commands go


class RigSilent(RigRefused):
    """The rig gave no answer: rigctld is not up, or it cannot open the radio (off, or its cable out)."""


class RigForeign(RigRefused):
    """The program on the port has another CAT port open: it is not ours."""

    def __init__(self, text: str) -> None:
        super().__init__(text, answered=True)


def identity_answer(cat_port: str) -> bytes:
    """Return the answer of our rigctld to IDENTITY, in the bytes it was given the CAT port in (its argv): on
    Windows the C runtime makes its argv in the ANSI code page."""
    port = cat_port.encode("mbcs", "replace") if sys.platform == "win32" else os.fsencode(cat_port)
    return b"rig_pathname=" + port


def answer_lines(command: str, first: str) -> int:
    """Return how many lines rigctld answers `command` with, given its first: `m` gives the mode and the passband."""
    return 2 if command == "m" and not first.startswith("RPRT") else 1


@dataclass(order=True)
class _Ask:
    priority: int
    seq: int
    lines: list[str] = field(compare=False)
    urgent: bool = field(compare=False)
    future: "asyncio.Future[list[str]]" = field(compare=False)
    unless: Unless | None = field(default=None, compare=False)


class RigLink:
    """The connection to our own rigctld on 127.0.0.1:`port` for the CAT port `cat_port`.

    `foreign` is called when the program on the port names another CAT port (the caller ends it)."""

    def __init__(
        self,
        port: int,
        cat_port: str,
        answer_sec: float = LINK_ANSWER_SEC,
        *,
        foreign: Callable[[], None] | None = None,
        host: str = LOOPBACK,
    ) -> None:
        self.port, self.cat_port, self.answer_sec, self.host = port, cat_port, answer_sec, host
        self._foreign = foreign
        self.connected = False
        self.closed = False
        self.identified = 0  # connections whose program named our CAT port
        self.backoff = Backoff(list(RETRY_DELAYS_SEC))
        self._next_try = 0.0
        self._streams: tuple[asyncio.StreamReader, asyncio.StreamWriter] | None = None
        self._queue: list[_Ask] = []
        self._current: _Ask | None = None
        self._seq = itertools.count()
        self._wake = asyncio.Event()
        self._worker: asyncio.Task[None] | None = None

    def describe(self) -> str:
        return f"rigctld for {self.cat_port}" + (f" on port {self.port}" if self.port else "")

    def point(self, port: int) -> None:
        """Talk to the rigctld now on `port` (0: none is up); an open connection to the last one is dropped."""
        self._drop()
        self.port, self._next_try = port, 0.0
        self.backoff.reset()

    async def ask(
        self, lines: list[str], urgent: bool = False, priority: int | None = None, unless: Unless | None = None
    ) -> list[str]:
        """Send the commands and return every line answered, in order; raise RigSilent, RigForeign or RigRefused.

        `urgent` (a key command) goes before anything waiting and tries a connection at once; `unless`, asked
        just before the commands are written, raises RigBusy instead."""
        if self.closed:
            raise RigSilent(f"{self.describe()} is closed")
        loop = asyncio.get_running_loop()
        ask = _Ask(
            KEY if urgent else READ if priority is None else priority,
            next(self._seq),
            lines,
            urgent,
            loop.create_future(),
            unless,
        )
        heapq.heappush(self._queue, ask)
        if self._worker is None or self._worker.done():
            self._worker = loop.create_task(self._work(), name="rig-link")
        self._wake.set()
        return await ask.future

    async def close(self) -> None:
        self.closed = True
        worker, self._worker = self._worker, None
        current = self._current
        if worker is not None:
            worker.cancel()
            try:
                await worker
            except asyncio.CancelledError:
                pass
        self._drop()
        for ask in [*self._queue, *([current] if current is not None else [])]:
            if not ask.future.done():
                ask.future.set_exception(RigSilent(f"{self.describe()} is closed"))
        self._queue.clear()

    async def _work(self) -> None:
        while True:
            while not self._queue:
                self._wake.clear()
                await self._wake.wait()
            ask = heapq.heappop(self._queue)
            if ask.future.done():
                continue  # its caller gave up before it went
            self._current = ask
            try:
                answers = await self._exchange(ask)
            except RigRefused as e:
                if not ask.future.done():
                    ask.future.set_exception(e)
            except Exception as e:
                if not ask.future.done():
                    ask.future.set_exception(RigSilent(f"{self.describe()}: {type(e).__name__}: {e}"))
            else:
                if not ask.future.done():
                    ask.future.set_result(answers)
            finally:
                self._current = None

    async def _exchange(self, ask: _Ask) -> list[str]:
        loop = asyncio.get_running_loop()
        if not self.port:
            raise RigSilent(f"{self.describe()} is not running", answered=True)
        if self._streams is None:
            if not ask.urgent and loop.time() < self._next_try:
                raise RigSilent(f"{self.describe()} gave no answer; it is asked again shortly")
            await self._connect()
        assert self._streams is not None
        reader, writer = self._streams
        if ask.future.done():
            raise RigSilent("its caller gave up while the link connected")
        if ask.unless is not None and ask.unless():
            raise RigBusy()
        try:
            async with asyncio.timeout(self.answer_sec):
                return await self._send(reader, writer, ask.lines)
        except RigRefused:
            raise
        except (TimeoutError, asyncio.IncompleteReadError, ConnectionError, OSError, ValueError) as e:
            self._failed()
            raise RigSilent(f"{self.describe()} gave no answer ({type(e).__name__})") from None

    async def _send(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, lines: list[str]) -> list[str]:
        answers: list[str] = []
        for line in lines:
            writer.write(f"{line}\n".encode())
            command = line.partition(" ")[0]
            first = await self._line(reader)
            answers.append(first)
            for _ in range(answer_lines(command, first) - 1):
                answers.append(await self._line(reader))
        self.backoff.reset()
        return answers

    async def _line(self, reader: asyncio.StreamReader) -> str:
        return (await self._raw_line(reader)).decode("latin-1").strip()

    async def _raw_line(self, reader: asyncio.StreamReader) -> bytes:
        raw = await reader.readline()
        if not raw.endswith(b"\n"):
            raise ConnectionError("the connection was closed without an answer")
        return raw.rstrip(b"\r\n")

    async def _connect(self) -> None:
        port = self.port
        try:
            async with asyncio.timeout(self.answer_sec):
                reader, writer = await rigconnect.connect(self.host, port, MAX_LINE_BYTES)
                try:
                    writer.write(f"{IDENTITY}\n".encode())
                    answer = await self._raw_line(reader)
                except BaseException:
                    writer.transport.abort()
                    raise
        except ConnectionRefusedError:
            self._failed(port)
            raise RigSilent(f"{self.describe()} refused the connection", answered=True) from None
        except (TimeoutError, asyncio.IncompleteReadError, ConnectionError, OSError, ValueError) as e:
            self._failed(port)
            raise RigSilent(f"{self.describe()} gave no answer ({type(e).__name__})") from None
        if port != self.port:
            writer.transport.abort()  # the link was pointed at another rigctld meanwhile: this answer is not its
            raise RigSilent(f"{self.describe()} is being started again")
        if answer.strip() != identity_answer(self.cat_port):
            writer.transport.abort()
            log.warning(
                "the program on port %d answered %r, not the CAT port %s: it is not NeoAPRS's rigctld and is not talked to",
                self.port,
                answer[:80].decode("latin-1"),
                self.cat_port,
            )
            self._failed()
            if self._foreign is not None:
                self._foreign()
            raise RigForeign(f"the program on port {self.port} is not NeoAPRS's rigctld")
        self._streams = (reader, writer)
        self.identified += 1
        if not self.connected:
            self.connected = True
            log.info("%s answers", self.describe())

    def _failed(self, port: int | None = None) -> None:
        """Drop the connection and try again after the back-off; nothing for a try of a port no longer pointed at."""
        if port is not None and port != self.port:
            return
        self._drop()
        self._next_try = asyncio.get_running_loop().time() + self.backoff.next_delay_sec()

    def _drop(self) -> None:
        streams, self._streams = self._streams, None
        if streams is not None:
            streams[1].transport.abort()
        self.connected = False


class LinkPtt:
    """Keys the radio through its own rigctld: `T 1`, or `T 3` (data) for a model that keys data apart."""

    def __init__(self, link: RigLink, radio_id: int | str, data: bool) -> None:
        self.link, self.radio_id, self.data = link, radio_id, data
        self.unreadable = False

    def address(self) -> str:
        return f"own:{self.radio_id}"

    def describe(self) -> str:
        return f"the radio's control ({self.link.describe()})"

    def _cannot_read(self, answer: str) -> bool:
        if answer not in PTT_UNREADABLE:
            return False
        if not self.unreadable:
            self.unreadable = True
            log.info("%s cannot read the rig's PTT (%s): its answer to T is taken", self.describe(), answer)
        return True

    async def set(self, on: bool) -> None:
        word = (3 if self.data else 1) if on else 0
        reply, state = await self.link.ask([f"T {word}", "t"], urgent=True)
        if reply != "RPRT 0":
            raise RigRefused(f"{self.describe()} answered {reply[:40]!r} to T {word}")
        if self._cannot_read(state):
            return
        if state not in (("1", "2", "3") if on else ("0",)):
            # a key-down taken may still reach the rig: a key-up is owed whatever the state reads
            raise RigRefused(f"{self.describe()} says the PTT is {state[:40]!r} after it was set to {word}")

    async def probe(self) -> None:
        (state,) = await self.link.ask(["t"])
        if state not in ("0", "1", "2", "3") and not self._cannot_read(state):
            raise RigRefused(f"{self.describe()} answered {state[:40]!r} when asked for the PTT")
