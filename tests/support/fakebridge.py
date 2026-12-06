"""The Bluetooth bridge of the Android app's shell, on the loopback: it answers the daemon's first line as
packaging/android's BluetoothBridge does, then is a FakeRadio (a pretend TNC) for the bytes after it.
"""

import asyncio
from typing import cast

from neoaprs import androidbt
from tests.support.fakeradio import FakeRadio, _Tap

ADDRESS = "00:11:22:33:44:55"
TOKEN = "s3cret-of-this-start"


class FakeBridge(FakeRadio):
    def __init__(self, address: str = ADDRESS) -> None:
        super().__init__()
        self.url = f"bt://{address}"
        self.asked: list[str] = []  # every first line, as it came
        self.refusal = ""  # a code the next OPEN is answered with ("" is OK)
        self.paired: list[tuple[str, str]] = [(ADDRESS, "TH-D75")]

    @property
    def environ(self) -> dict[str, str]:
        return {androidbt.ENV: f"{self.port} {TOKEN}"}

    async def start(self) -> None:
        if self._server is None and self._sock is not None:
            self._server = await asyncio.get_running_loop().create_server(lambda: _BridgeTap(self), sock=self._sock)


class _BridgeTap(_Tap):
    """One connection: the first line, then the radio's bytes."""

    def __init__(self, bridge: FakeBridge) -> None:
        super().__init__(bridge)
        self._bridge = bridge
        self._line = bytearray()
        self._open = False

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self._transport = cast(asyncio.Transport, transport)

    def data_received(self, data: bytes) -> None:
        if self._open:
            super().data_received(data)
            return
        self._line += data
        if b"\n" not in self._line:
            return
        line, _, rest = bytes(self._line).partition(b"\n")
        assert self._transport is not None
        words = line.decode().split(" ", 3)
        self._bridge.asked.append(line.decode())
        if len(words) < 3 or words[0] != androidbt.HELLO or words[1] != TOKEN:
            self._transport.close()
        elif words[2] == "LIST":
            listed = "".join(f"{address}\t{name}\n" for address, name in self._bridge.paired)
            self._transport.write(f"OK\n{listed}\n".encode())
            self._transport.close()
        elif self._bridge.refusal:
            self._transport.write(f"ERR {self._bridge.refusal}\n".encode())
            self._transport.close()
        elif words[2] == "OPEN" and len(words) == 4 and words[3] == self._bridge.url:
            self._transport.write(b"OK\n")
            self._open = True
            super().connection_made(self._transport)
            if rest:
                super().data_received(rest)
        else:
            self._transport.write(b"ERR bad_address\n")
            self._transport.close()
