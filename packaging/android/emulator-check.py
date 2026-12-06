"""The emulator's checks of the Android app, run on the machine that runs the emulator (android.yml).

    python packaging/android/emulator-check.py page               the page answers through adb forward
    python packaging/android/emulator-check.py pretend CAPTURE --token TOKEN
                                                                  a pretend TNC plays recorded KISS frames

`pretend` listens where the debug build's bridge connects for bt://00:00:00:00:00:00 (the emulator's
10.0.2.2 is this machine's loopback), adds a KISS TNC radio with that address over the page's socket,
and waits until a station of the recording shows in the page's packets. The socket carries the app's
token, which only the debug build keeps where `adb run-as` reads it.
"""

import argparse
import asyncio
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from tornado.httpclient import HTTPRequest
from tornado.websocket import websocket_connect

from neoaprs import ax25, kiss
from neoaprs.web.access import APP_COOKIE

PAGE_PORT = 7303
TNC_PORT = 8111
PRETEND = "bt://00:00:00:00:00:00"
CALL = "N0CALL"
PLAY_EVERY_SEC = 2.0


def page_answers(seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while True:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PAGE_PORT}/", timeout=5) as answer:  # noqa: S310  (the loopback)
                if answer.status == 200 and b"<html" in answer.read().lower():
                    print("emulator-check: the page answers")
                    return
        except OSError as e:
            if time.monotonic() > deadline:
                raise SystemExit(f"emulator-check: the page did not answer in {seconds:.0f} s: {e}") from e
        time.sleep(2)


def stranger_refused() -> None:
    """adb forward reaches the app from the phone's loopback as any other app does: without the token it is no
    operator."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PAGE_PORT}/access", timeout=5) as answer:  # noqa: S310  (the loopback)
            raise SystemExit(f"emulator-check: the loopback without the token is let in ({answer.status})")
    except urllib.error.HTTPError as e:
        if e.code != 401:
            raise SystemExit(f"emulator-check: the loopback without the token got {e.code}, not 401") from e
    print("emulator-check: the loopback without the token is not let in")


def sources(capture: bytes) -> list[str]:
    found = []
    for frame in kiss.KissDecoder().feed(capture):
        try:
            found.append(str(ax25.decode(frame.payload).source))
        except ValueError:
            continue
    return found


async def pretend(capture: bytes, seconds: float, token: str) -> None:
    connections: list[int] = []
    open_writers: set[asyncio.StreamWriter] = set()

    async def play(writer: asyncio.StreamWriter) -> None:
        """The recording again and again, as a channel is heard, the first time after the open has settled."""
        while True:
            await asyncio.sleep(PLAY_EVERY_SEC)
            for start in range(0, len(capture), 256):
                writer.write(capture[start : start + 256])
                await writer.drain()

    async def tnc(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        connections.append(1)
        open_writers.add(writer)
        print("emulator-check: the bridge connected to the pretend TNC")
        player = asyncio.create_task(play(writer))
        try:
            while await reader.read(4096):
                pass
        finally:
            player.cancel()
            await asyncio.gather(player, return_exceptions=True)
            open_writers.discard(writer)
            writer.close()

    server = await asyncio.start_server(tnc, "127.0.0.1", TNC_PORT)
    ws = await websocket_connect(
        HTTPRequest(f"ws://127.0.0.1:{PAGE_PORT}/ws", headers={"Cookie": f"{APP_COOKIE}={token}"})
    )
    topics: dict[str, object] = {}
    added: list[int] = []

    async def read() -> None:
        while (raw := await ws.read_message()) is not None:
            if not isinstance(raw, str):
                continue
            message = json.loads(raw)
            if message.get("type") == "state":
                topics[message["topic"]] = message["value"]
            elif message.get("type") == "patch":
                value = topics.setdefault(message["topic"], {})
                for op in message["ops"]:
                    if op["op"] == "replace":
                        topics[message["topic"]] = value = op["value"]
                    elif op["op"] == "set" and isinstance(value, dict):
                        value[op["key"]] = op["value"]
            elif message.get("type") == "radio_added":
                added.append(int(message["id"]))
            elif message.get("type") == "error":
                print(f"emulator-check: the daemon answered an error: {message}")

    reader = asyncio.create_task(read())
    wanted = set(sources(capture))
    deadline = time.monotonic() + seconds
    try:
        await ws.write_message(json.dumps({"cmd": "set_config", "values": {"station/call": CALL}}))
        await ws.write_message(json.dumps({"cmd": "radio_add", "type": "kiss", "name": "Pretend"}))
        while not added:
            assert time.monotonic() < deadline, "no radio was added"
            await asyncio.sleep(0.2)
        await ws.write_message(json.dumps({"cmd": "set_config", "values": {f"radio/{added[0]}/port": PRETEND}}))
        while True:
            seen = json.dumps(topics.get("packets", {}))
            heard = sorted(call for call in wanted if call in seen)
            if heard:
                print(f"emulator-check: the page shows packets of {', '.join(heard)} from the pretend TNC")
                return
            assert time.monotonic() < deadline, (
                f"no packet of {sorted(wanted)} reached the page "
                f"(the bridge connected {len(connections)} times; radios: {json.dumps(topics.get('radios'))})"
            )
            await asyncio.sleep(0.5)
    finally:
        reader.cancel()
        await asyncio.gather(reader, return_exceptions=True)
        ws.close()
        server.close()
        for writer in list(open_writers):
            writer.close()
        await server.wait_closed()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=["page", "pretend"])
    parser.add_argument("capture", nargs="?", type=Path)
    parser.add_argument("--wait", type=float, default=300.0)
    parser.add_argument("--token", default="")
    args = parser.parse_args()
    page_answers(args.wait)
    stranger_refused()
    if args.what == "pretend":
        if args.capture is None:
            parser.error("pretend needs the recording")
        asyncio.run(pretend(args.capture.read_bytes(), args.wait, args.token))
    return 0


if __name__ == "__main__":
    sys.exit(main())
