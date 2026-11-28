"""Rig programs whose every answer a test writes: a server that answers each request with the next of
its bytes, and a client of the keyer (neoaprs/rigkeyer.py) that answers each command as told.

Each records what it was asked and when, by the loop's clock, so that a test can say what reached the
program and in which order.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from tests.support.env import remember_stop

# what a scripted answer can be: the bytes to write, `None` to answer nothing until the client goes
Answer = bytes | None


@dataclass
class ScriptedServer:
    """Answers each request (`line`: one line, rigctld's; `http`: a head and its Content-Length body,
    flrig's) with the next of `answers`; when they run out it answers nothing."""

    kind: Literal["line", "http"]
    answers: list[Answer] = field(default_factory=list)
    requests: list[bytes] = field(default_factory=list)
    connections: int = 0
    ended: int = 0  # connections the client closed
    port: int = 0
    _server: asyncio.Server | None = None

    async def start(self, host: str = "127.0.0.1") -> "ScriptedServer":
        self._server = await asyncio.start_server(self._client, host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]
        remember_stop(self.stop)
        return self

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            self._server = None

    async def _request(self, reader: asyncio.StreamReader) -> bytes:
        if self.kind == "line":
            return await reader.readline()
        head = await reader.readuntil(b"\r\n\r\n")
        length = next(int(f.split(b":", 1)[1]) for f in head.split(b"\r\n") if f.lower().startswith(b"content-length:"))
        return head + await reader.readexactly(length)

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.connections += 1
        try:
            while request := await self._request(reader):
                self.requests.append(request)
                answer = self.answers.pop(0) if self.answers else None
                if answer is None:
                    await reader.read()
                    break
                writer.write(answer)
                await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        self.ended += 1
        writer.transport.abort()


def http_answer(body: str, status: str = "HTTP/1.1 200 OK", length: str | None = None) -> bytes:
    """An HTTP answer as flrig's XmlRpc++ writes it, with its own status line and length when given."""
    size = str(len(body.encode())) if length is None else length
    return (
        f"{status}\r\nServer: XMLRPC++ 0.8\r\nContent-Type: text/xml\r\nContent-length: {size}\r\n\r\n{body}".encode()
    )


def xml_value(value_xml: str) -> str:
    return f'<?xml version="1.0"?>\r\n<methodResponse><params><param>\r\n\t{value_xml}\r\n</param></params></methodResponse>\r\n'


# flrig's answer to set_ptt with a radio (an empty value), and its answers of an integer
FLRIG_DONE = http_answer(xml_value(""))


def flrig_int(n: int) -> bytes:
    return http_answer(xml_value(f"<value><i4>{n}</i4></value>"))


Outcome = BaseException | asyncio.Event | None


@dataclass
class ScriptedPtt:
    """A client of a rig program for the keyer: each `set` takes the next of `outcomes` (an exception to
    raise, an Event to wait for before it is done, None for done), then `default`; `probe` takes
    `probe_outcome` each time. `sets` holds (on, loop time) of every command as it was asked."""

    where: str = "rig:1"
    outcomes: list[Outcome] = field(default_factory=list)
    default: Outcome = None
    probe_outcome: Outcome = None
    sets: list[tuple[bool, float]] = field(default_factory=list)
    probes: list[float] = field(default_factory=list)
    done: list[bool] = field(default_factory=list)  # the commands that were carried out, in order
    look: Callable[[], object] | None = None  # what to note as each set begins
    seen_by_set: list[object] = field(default_factory=list)

    def describe(self) -> str:
        return f"the rig program at {self.where}"

    def address(self) -> str:
        return self.where

    @staticmethod
    async def _carry_out(outcome: Outcome) -> None:
        if isinstance(outcome, asyncio.Event):
            await outcome.wait()
        elif outcome is not None:
            raise outcome

    async def set(self, on: bool) -> None:
        self.sets.append((on, asyncio.get_running_loop().time()))
        if self.look is not None:
            self.seen_by_set.append(self.look())
        await self._carry_out(self.outcomes.pop(0) if self.outcomes else self.default)
        self.done.append(on)

    async def probe(self) -> None:
        self.probes.append(asyncio.get_running_loop().time())
        await self._carry_out(self.probe_outcome)

    def ons(self) -> list[bool]:
        return [on for on, _ in self.sets]

    def times(self, on: bool) -> list[float]:
        return [at for o, at in self.sets if o is on]
