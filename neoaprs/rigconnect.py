"""Connect to a rig program by a host name or an address: each of the name's addresses gets its chance.

Used by the keying (`rigptt`) and the reading of frequency and mode (`rigctld`)."""

import asyncio
import ipaddress
import socket
from functools import partial

STAGGER_SEC = 0.25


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


async def connect(host: str, port: int, limit: int) -> Streams:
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
                running[loop.create_task(asyncio.open_connection(address, port, limit=limit))] = address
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
