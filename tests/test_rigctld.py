"""The rig reading (neoaprs/rigctld.py) on a server that answers badly: a hang-up, an empty mode, an
unreachable network. Good answers and refusals are in tests/test_rigstatus.py.
"""

import asyncio
import errno
import socket
import sys
from typing import Any

import pytest

from neoaprs.rigctld import Reading, RigError, read_rig, set_freq
from tests.support.env import remember_stop
from tests.support.fakes import FakeLineServer


async def server(responder: object = None) -> FakeLineServer:
    fake = FakeLineServer()
    fake.responder = responder  # type: ignore[assignment]
    await fake.start()
    remember_stop(fake.stop)
    return fake


async def hanging_up() -> int:
    """A server that reads the whole request and closes the connection (an end of the stream, not a
    reset)."""

    async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readexactly(len(b"f\nm\n"))
        writer.close()

    listening = await asyncio.start_server(serve, "127.0.0.1", 0)

    async def stop() -> None:
        listening.close()
        await listening.wait_closed()

    remember_stop(stop)
    return int(listening.sockets[0].getsockname()[1])


async def test_a_rigctld_that_hangs_up_before_it_answers_is_a_rig_error() -> None:
    port = await hanging_up()
    with pytest.raises(RigError, match="rigctld hung up"):
        await read_rig("127.0.0.1", port, 2.0)


async def test_a_rigctld_that_gives_an_empty_mode_keeps_the_frequency_with_no_mode() -> None:
    fake = await server(lambda line: b"14074000\n" if line == "f" else b"\n")
    assert await read_rig("127.0.0.1", fake.port, 2.0) == Reading(14_074_000, "")


async def test_a_network_that_cannot_be_reached_is_said_in_the_words_of_the_system(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def unreachable(host: str, port: int, **kwargs: Any) -> None:
        raise OSError(errno.ENETUNREACH, "Network is unreachable")

    monkeypatch.setattr("asyncio.open_connection", unreachable)
    with pytest.raises(RigError, match="Network is unreachable"):
        await read_rig("10.9.9.9", 4532, 2.0)


async def test_an_error_with_no_words_of_its_own_is_said_as_the_error_is(monkeypatch: pytest.MonkeyPatch) -> None:
    async def odd(host: str, port: int, **kwargs: Any) -> None:
        raise OSError("something odd")

    monkeypatch.setattr("asyncio.open_connection", odd)
    with pytest.raises(RigError, match="something odd"):
        await read_rig("10.9.9.9", 4532, 2.0)


@pytest.mark.skipif(sys.platform == "win32", reason="the held connect stands in for Windows' own loopback")
async def test_a_name_whose_first_address_holds_its_connect_is_read_at_the_next_within_the_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Windows gives localhost's ::1 first and refuses a closed port of its loopback only after 2 s
    fake = await server(lambda line: b"14074000\n" if line == "f" else b"USB\n2400\n")
    loop = asyncio.get_running_loop()
    real_lookup, real_connect, held = loop.getaddrinfo, loop.sock_connect, []

    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        if host != "rig.localhost":
            return await real_lookup(host, port, **kwargs)
        return [
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::1", port, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port)),
        ]

    async def connect(sock: socket.socket, address: Any) -> None:
        if address[0] == "::1":
            try:
                await asyncio.sleep(2.0)
            finally:
                held.append(address[0])
            raise ConnectionRefusedError()
        await real_connect(sock, address)

    monkeypatch.setattr(loop, "getaddrinfo", lookup)
    monkeypatch.setattr(loop, "sock_connect", connect)
    assert await read_rig("rig.localhost", fake.port, 1.0) == Reading(14074000, "USB")


async def test_a_half_line_is_no_answer_a_refused_mode_keeps_the_frequency_and_a_wild_number_is_no_reading() -> None:
    async def cut(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readline()
        writer.write(b"14070")
        await writer.drain()
        writer.close()

    listening = await asyncio.start_server(cut, "127.0.0.1", 0)

    async def stop() -> None:
        listening.close()
        await listening.wait_closed()

    remember_stop(stop)
    with pytest.raises(RigError, match="hung up"):
        await read_rig("127.0.0.1", listening.sockets[0].getsockname()[1], 2.0)
    refused = await server(lambda line: b"14074000\n" if line == "f" else b"RPRT -11\n")
    assert await read_rig("127.0.0.1", refused.port, 2.0) == Reading(14_074_000, "")
    for wild in (b"1e30\n", b"inf\n", b"0\n"):
        fake = await server(lambda line, wild=wild: wild if line == "f" else b"USB\n2400\n")  # type: ignore[misc]
        with pytest.raises(RigError, match="for the frequency"):
            await read_rig("127.0.0.1", fake.port, 2.0)


async def test_an_answer_over_the_limit_is_a_rig_error() -> None:
    fake = await server(lambda line: b"1" * 70000)
    with pytest.raises(RigError):
        await read_rig("127.0.0.1", fake.port, 2.0)
    with pytest.raises(RigError):
        await set_freq("127.0.0.1", fake.port, 14_074_000, 2.0)


async def test_the_answer_has_the_limit_again_from_the_connection_as_the_keying_has(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = await server(lambda line: b"7054100\n" if line == "f" else b"USB\n2400\n")

    async def slow_answer(writer: asyncio.StreamWriter) -> None:
        await asyncio.sleep(0.6)

    fake.on_client = slow_answer
    loop = asyncio.get_running_loop()
    real_connect = loop.sock_connect

    async def slow_connect(sock: socket.socket, address: Any) -> None:
        await asyncio.sleep(0.6)
        await real_connect(sock, address)

    monkeypatch.setattr(loop, "sock_connect", slow_connect)
    assert await read_rig("127.0.0.1", fake.port, 1.0) == Reading(7054100, "USB"), (
        "0.6 s to connect and 0.6 s to answer are each inside the limit"
    )
