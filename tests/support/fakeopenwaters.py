"""A stand-in for Open Waters AIS's `/v1/stream` on a free loopback port: a WebSocket server
(permessage-deflate when the client offers it) that keeps each connection's User-Agent and every
subscription, sends a welcome with its limits first (unless `welcome` is off), sends the test's
events to every subscribed connection, answers a subscription larger than its area with an error
frame (or every one, with `error`), and can drop or stall the connections, or close each with a
reason (a limit)."""

import asyncio
import contextlib
import json
import struct
import time
import zlib
from dataclasses import dataclass, field
from typing import Any

from neoaprs.websocketclient import CLOSE, PING, PONG, TEXT, accept_of, frame
from tests.support.env import remember_stop
from tests.support.loopbackserver import LoopbackServer


@dataclass
class Subscription:
    boxes: list[list[float]]  # [minLat, minLon, maxLat, maxLon] each
    after_sec: float  # since the upgrade of its connection


@dataclass
class _Client:
    writer: asyncio.StreamWriter
    packer: Any | None  # a zlib compressobj while permessage-deflate is on
    subscribed: bool = False


@dataclass
class FakeOpenWaters(LoopbackServer):
    area: float = 100.0
    welcome: bool = True  # a welcome is sent first on each connection
    subscriptions: list[Subscription] = field(default_factory=list)
    agents: list[str] = field(default_factory=list)  # the User-Agent of each connection
    connections: int = 0
    closed: int = 0  # connections ended, by either side
    compressed: bool = False  # the last connection asked for permessage-deflate
    stalled: bool = False  # while true nothing is sent, pings are not answered
    error: str = ""  # while set, every subscription is answered by an error frame with these words
    close_reason: str = ""  # while set, a subscription is answered by a close with this reason (code 1008)
    _clients: list[_Client] = field(default_factory=list)

    @property
    def url(self) -> str:
        return f"ws://127.0.0.1:{self.port}/v1/stream"

    @property
    def open(self) -> int:
        return len(self._clients)

    def send(self, *messages: dict[str, Any]) -> None:
        """Send each message to every subscribed connection, as a text frame of JSON."""
        for client in [c for c in self._clients if c.subscribed]:
            for message in messages:
                self._write(client, TEXT, json.dumps(message).encode())

    def drop(self) -> None:
        for client in list(self._clients):
            client.writer.close()
        self._clients.clear()

    def _write(self, client: _Client, opcode: int, payload: bytes) -> None:
        if self.stalled:
            return
        if client.packer is None:
            client.writer.write(frame(opcode, payload))
            return
        packed = client.packer.compress(payload) + client.packer.flush(zlib.Z_SYNC_FLUSH)
        head = frame(opcode, packed[:-4])  # (RFC 7692: without the empty block's tail)
        client.writer.write(bytes([head[0] | 0x40]) + head[1:])

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = (await reader.readuntil(b"\r\n\r\n")).decode("latin-1")
        except (OSError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            writer.close()
            return
        headers = {
            n.strip().lower(): v.strip()
            for n, _, v in (line.partition(":") for line in head.split("\r\n")[1:] if ":" in line)
        }
        deflate = "permessage-deflate" in headers.get("sec-websocket-extensions", "")
        self.compressed = deflate
        self.agents.append(headers.get("user-agent", ""))
        writer.write(
            b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            + f"Sec-WebSocket-Accept: {accept_of(headers.get('sec-websocket-key', ''))}\r\n".encode()
            + (b"Sec-WebSocket-Extensions: permessage-deflate\r\n" if deflate else b"")
            + b"\r\n"
        )
        client = _Client(writer, zlib.compressobj(wbits=-zlib.MAX_WBITS) if deflate else None)
        self.connections += 1
        self._clients.append(client)
        limits = {"conns": 2, "rate": 20, "area": self.area}
        welcome = {"type": "welcome", "sub": "anon:127.0.0.1", "role": "anonymous", "limits": limits}
        if self.welcome:
            self._write(client, TEXT, json.dumps(welcome).encode())
        upgraded = time.monotonic()
        try:
            await self._read(reader, client, upgraded)
        except (OSError, asyncio.IncompleteReadError, TimeoutError):
            pass
        finally:
            self.closed += 1
            if client in self._clients:
                self._clients.remove(client)
            writer.close()

    async def _read(self, reader: asyncio.StreamReader, client: _Client, upgraded: float) -> None:
        while True:
            first, second = await reader.readexactly(2)
            size = second & 0x7F
            if size == 126:
                size = struct.unpack(">H", await reader.readexactly(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", await reader.readexactly(8))[0]
            mask = await reader.readexactly(4)
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(await reader.readexactly(size)))
            opcode = first & 0x0F
            if opcode == CLOSE:
                client.writer.write(frame(CLOSE, data[:2]))
                return
            if opcode == PING and not self.stalled:
                client.writer.write(frame(PONG, data))
            elif opcode == TEXT and not self._subscribe(client, data, upgraded):
                return

    def _subscribe(self, client: _Client, data: bytes, upgraded: float) -> bool:
        """Keep the subscription; False when the connection is to end (a close with a reason)."""
        message = json.loads(data)
        if message.get("type") != "subscribe":
            return True
        boxes = message.get("bbox", [])
        self.subscriptions.append(Subscription(boxes, time.monotonic() - upgraded))
        if self.close_reason:
            client.writer.write(frame(CLOSE, struct.pack(">H", 1008) + self.close_reason.encode()))
            return False
        too_large = sum((n - s) * (e - w) for s, w, n, e in boxes) > self.area
        if self.error or too_large:
            error = {"type": "error", "error": self.error or "bbox not allowed for this key"}
            self._write(client, TEXT, json.dumps(error).encode())
            return True  # the socket stays, the subscription is unchanged
        client.subscribed = True
        return True

    async def stop(self) -> None:
        self.drop()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(super().stop(), 30)


async def openwaters() -> FakeOpenWaters:
    """A started stand-in, stopped when the test is over."""
    server = await FakeOpenWaters().start()
    remember_stop(server.stop)
    return server


def event(mmsi: int, kind: str, body: dict[str, Any], at: str, source: str, lat: float, lon: float) -> dict[str, Any]:
    return {
        "type": "event",
        "id": f"{mmsi:x}{kind}",
        "time": at,
        "source": source,
        "station": source,
        "channel": "",
        "mmsi": mmsi,
        "msg_type": kind,
        "lat": lat,
        "lon": lon,
        "message": {"UserID": mmsi, "Valid": True, **body},
        "synthesized": True,
    }


def position(
    mmsi: int,
    lat: float,
    lon: float,
    at: str,
    sog: float = 12.0,
    cog: float = 90.0,
    heading: int = 511,
    kind: str = "PositionReport",
    source: str = "digitraffic",
) -> dict[str, Any]:
    """A position report as Open Waters sends it; `at` is the time as `2026-12-09T12:00:00Z`."""
    body = {"Latitude": lat, "Longitude": lon, "Sog": sog, "Cog": cog, "TrueHeading": heading, "NavigationalStatus": 0}
    return event(mmsi, kind, body, at, source, lat, lon)


def static(
    mmsi: int, name: str, ship_type: int, destination: str, at: str, source: str = "digitraffic"
) -> dict[str, Any]:
    """A ShipStaticData event as Open Waters sends it."""
    body = {
        "Name": name.ljust(20, "@"),
        "Type": ship_type,
        "Destination": destination.ljust(20),
        "Dimension": {"A": 100, "B": 20, "C": 10, "D": 10},
    }
    return event(mmsi, "ShipStaticData", body, at, source, 60.0, 25.0)
