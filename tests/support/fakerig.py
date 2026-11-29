"""Stand-ins for the rig programs an operator runs: flrig's XML-RPC server and Hamlib's rigctld.

Each records every key-down and key-up with its time (`time.monotonic`) and can be told to misbehave
(`Mode`); `gate`, when set, holds each answer until it is opened. A set of the PTT takes effect before
the answer is written, as a real program's does, whatever the answer is.
"""

import asyncio
import time
import xmlrpc.client
from dataclasses import dataclass, field
from typing import Literal

from neoaprs import rigkeyer
from tests.support.env import remember_stop

# hang: read and never answer; refuse: flrig has no radio, rigctld `RPRT -1` (nothing keyed); stuck: the key-up
# is not taken; split: each answer in pieces; garbage, huge, reset: an answer that cannot be read, one over
# every limit, half an answer and the connection reset; error: rigctld keys on `T 1` but answers `RPRT -5`
# to every `T` and takes no `T 0`; unreadable: rigctld cannot read the PTT (`t` answers `RPRT -11`);
# deaf_probe: the question asked while idle is never answered, the rest is
Mode = Literal[
    "ok", "hang", "refuse", "stuck", "split", "garbage", "huge", "reset", "error", "unreadable", "deaf_probe"
]
HUGE = 70000  # over asyncio's and the client's 64 KiB


def _pieces(answer: bytes) -> list[bytes]:
    """`answer` cut after its first byte, in the end of a head, in a length, in the middle, before its last byte.

    A few pieces, not one a byte: each waits for a timer, and a timer of Windows' loop lasts 15.6 ms."""
    cuts = {1, len(answer) // 2, len(answer) - 1}
    if (end := answer.find(b"\r\n\r\n")) >= 0:
        cuts.add(end + 2)
    if (length := answer.lower().find(b"length: ")) >= 0:
        cuts.add(length + len(b"length: ") + 1)
    ends = sorted(cut for cut in cuts if 0 < cut < len(answer))
    return [answer[a:b] for a, b in zip([0, *ends], [*ends, len(answer)], strict=True)]


@dataclass
class Keyed:
    on: bool
    at: float


@dataclass
class FakeRig:
    """What both stand-ins share: the rig's PTT, what was asked, and how to misbehave."""

    mode: Mode = "ok"
    ptt: int = 0
    keyed: list[Keyed] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)
    heads: list[str] = field(default_factory=list)
    port: int = 0
    host: str = "127.0.0.1"
    gate: asyncio.Event | None = None
    dropped: int = 0  # unanswered questions whose connection the client ended
    _server: asyncio.Server | None = None
    _writers: list[asyncio.StreamWriter] = field(default_factory=list)
    _hanging: list[asyncio.Event] = field(default_factory=list)

    async def start(self) -> "FakeRig":
        self._server = await asyncio.start_server(self._client, self.host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]
        remember_stop(self.die)
        return self

    async def die(self) -> None:
        """Stop listening and drop every connection: the program is gone."""
        for event in self._hanging:
            event.set()
        if self._server is not None:
            self._server.close()
            self._server = None
        for writer in self._writers:
            writer.transport.abort()
        self._writers.clear()

    @property
    def downs(self) -> list[float]:
        return [k.at for k in self.keyed if k.on]

    @property
    def ups(self) -> list[float]:
        return [k.at for k in self.keyed if not k.on]

    def _set(self, on: int) -> bool:
        """Take a set of the PTT; return whether it was refused."""
        if self.mode == "refuse" or (self.mode == "error" and not on):
            return True
        self.keyed.append(Keyed(bool(on), time.monotonic()))
        if not (self.mode == "stuck" and not on):
            self.ptt = on
        return self.mode == "error"

    async def _hang(self, reader: asyncio.StreamReader) -> None:
        """Answer nothing until the program dies or the client gives up."""
        event = asyncio.Event()
        self._hanging.append(event)
        dying, eof = asyncio.ensure_future(event.wait()), asyncio.ensure_future(reader.read())
        try:
            await asyncio.wait((dying, eof), return_when=asyncio.FIRST_COMPLETED)
        finally:
            dying.cancel()
            eof.cancel()
        if eof.done() and not eof.cancelled():
            eof.exception()  # a reset connection: taken
        if not event.is_set():
            self.dropped += 1

    async def _write(self, writer: asyncio.StreamWriter, answer: bytes, garbage: bytes, huge: bytes) -> None:
        if self.gate is not None:
            await self.gate.wait()
        if self.mode == "garbage":
            answer = garbage
        elif self.mode == "huge":
            answer = huge
        if self.mode == "reset":
            writer.write(answer[: len(answer) // 2])
            await writer.drain()
            writer.transport.abort()
            return
        for part in _pieces(answer) if self.mode == "split" else [answer]:
            writer.write(part)
            await writer.drain()
            if self.mode == "split":
                await asyncio.sleep(0.001)

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._writers.append(writer)
        try:
            await self._serve(reader, writer)
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.transport.abort()

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        raise NotImplementedError


class FakeFlrig(FakeRig):
    """flrig's XML-RPC server, answering in the bytes of its XmlRpc++ (src/xmlrpcpp/XmlRpcServer.cpp)."""

    @staticmethod
    def answer(value_xml: str, body: str = "") -> bytes:
        body = (
            body
            or f'<?xml version="1.0"?>\r\n<methodResponse><params><param>\r\n\t{value_xml}\r\n</param></params></methodResponse>\r\n'
        )
        head = (
            f"HTTP/1.1 200 OK\r\nServer: XMLRPC++ 0.8\r\nContent-Type: text/xml\r\nContent-length: {len(body)}\r\n\r\n"
        )
        return (head + body).encode()

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        while True:
            head = (await reader.readuntil(b"\r\n\r\n")).decode("latin-1")
            self.heads.append(head)
            length = next(
                int(f.split(":", 1)[1]) for f in head.split("\r\n") if f.lower().startswith("content-length:")
            )
            params, method = xmlrpc.client.loads((await reader.readexactly(length)).decode())
            self.asked.append(str(method))
            if self.mode == "hang" or (self.mode == "deaf_probe" and method == "main.get_version"):
                await self._hang(reader)
                return
            if method == "rig.set_ptt":
                # flrig answers 0 at once while it has no radio, else nothing (an invalid XmlRpcValue)
                answer = self.answer("<value><i4>0</i4></value>" if self._set(int(str(params[0]))) else "")
            elif method == "rig.get_ptt":
                answer = self.answer(f"<value><i4>{self.ptt}</i4></value>")
            else:
                answer = self.answer("<value>2.0.05</value>")
            # garbage: well-formed XML that is no methodResponse; huge: a head over every limit
            await self._write(writer, answer, self.answer("", "<foo/>"), b"HTTP/1.1 200 OK\r\nX: " + b"x" * HUGE)


class FakeRigctld(FakeRig):
    """rigctld's default protocol for `T` and `t`: `RPRT 0` for a set, the PTT on a line for a get."""

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        first = True
        while raw := await reader.readline():
            line = raw.decode("latin-1").strip()
            self.asked.append(line)
            if self.mode == "hang" or (self.mode == "deaf_probe" and first and line == "t"):
                await self._hang(reader)
                return
            first = False
            if line.startswith("T "):
                answer = b"RPRT -1\n" if self.mode == "refuse" else b"RPRT 0\n"
                if self._set(int(line[2:])) and self.mode == "error":
                    answer = b"RPRT -5\n"
            elif line == "t":
                answer = (
                    b"RPRT -1\n"
                    if self.mode == "refuse"
                    else b"RPRT -11\n"
                    if self.mode == "unreadable"
                    else f"{self.ptt}\n".encode()
                )
            else:
                answer = b"RPRT -4\n"
            await self._write(writer, answer, b"\x00\xff\xfezz\n", b"1" * HUGE)


async def end_left() -> None:
    """End the keyers of this loop that were stopped and still ask for a key-up (rigkeyer's left-overs)."""
    loop = asyncio.get_running_loop()
    left = rigkeyer._left
    for address, keyer in list(left.items()):
        del left[address]
        if keyer._loop is loop:
            await keyer._tasks.cancel_all()
