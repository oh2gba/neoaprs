"""Fills a data folder by a release's own daemon code: run by scripts/make-release-db with the
current folder at the root of that release's tree and its own environment's Python.

  python release-db-fill.py DATA_FOLDER EXPECT_JSON [--packets N]

It builds the daemon as that release's own tests do (tests/support/env.py `Env`: the Controller on
a fake TCP radio and a clock the script holds), changes settings from their defaults, adds radios
where the release has them, plays a capture of the air, takes in a message and a bulletin, sends
messages that end acked, sent and waiting, posts a bulletin and sets an object of ours. What it put
in is written to EXPECT_JSON. Only this file's own standard library and the release's code are
used; nothing of today's tree.
"""

import argparse
import asyncio
import inspect
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, os.getcwd())

from tests.support import env as envmod  # noqa: E402  (the release's own)
from tests.support.clock import FixedClock  # noqa: E402

ME = "OH2FIX"
# The settings changed from their defaults, where the release has the key
SETTINGS = {
    "station/call": ME,
    "station/lat": "61.4981",
    "station/lon": "23.7608",
    "station/symbol_table": "/",
    "station/symbol_code": "-",
    "station/comment": "fixture station",
    "station/status": "fixture status",
    "beacon/interval_min": "25",
    "beacon/power_w": "10",
    "beacon/antenna_height_m": "12",
    "beacon/antenna_gain_db": "3",
    "beacon/antenna_direction": "NE",
    "messages/attempts": "4",
    "log/keep_days": "21",
    "map/hide_after_min": "90",
    "status/interval_min": "45",
}
PATH = "WIDE1-1"  # radio 1's path (beacon/path before radios had their own)
# Beside the capture: a weather station, a status and another station's object
HEARD = (
    ("OH2WX", "@211200z6130.00N/02345.00E_090/005g010t050r000p000P000h80b10132"),
    ("OH2ST", ">fixture status heard"),
    ("OH2OB", ";OBJFX    *211200z6131.00N/02346.00E-heard object"),
)
HEARD_BULLETIN = ("OH2BLN", "BLN1", "fixture bulletin heard")
RECEIVED = ("OH2SND", "hello fixture", "42")
ACKED, SENT, WAITING = ("OH2ACK", "fixture acked"), ("OH2SNT", "fixture sent"), ("OH2WAT", "fixture waiting")
OWN_BULLETIN = ("BLN2", "fixture bulletin ours")
OBJECT = ("FIXOBJ", "fixture object")
CLOCK = FixedClock()


def address(call: str, last: bool, repeated: bool = False) -> bytes:
    name, _, ssid = call.partition("-")
    body = bytes(ord(c) << 1 for c in name.ljust(6)[:6])
    return body + bytes([0x60 | (int(ssid or 0) << 1) | (0x80 if repeated else 0) | (1 if last else 0)])


def kiss(source: str, info: str, destination: str = "APRS") -> bytes:
    frame = address(destination, False) + address(source, True) + b"\x03\xf0" + info.encode("ascii")
    escaped = frame.replace(b"\xdb", b"\xdb\xdd").replace(b"\xc0", b"\xdb\xdc")
    return b"\xc0\x00" + escaped + b"\xc0"


def message(source: str, to: str, text: str, ident: str = "") -> bytes:
    return kiss(source, f":{to.ljust(9)}:{text}" + (f"{{{ident}" if ident else ""))


async def wait(condition: Any, seconds: float = 30.0) -> bool:
    loop = asyncio.get_running_loop()
    began = loop.time()
    while loop.time() < began + seconds:
        if condition():
            return True
        CLOCK.advance(0.5)  # the time a pace or a retry waits for passes
        await asyncio.sleep(0.02)
    caller = inspect.stack()[1]
    print(f"release-db-fill: line {caller.lineno} waited {seconds:.0f} s in vain", file=sys.stderr)
    return False


async def out(e: Any, what: str) -> None:
    """Waits for a frame of ours on the radio."""
    if not await e.heard(1, 20.0):
        print(f"release-db-fill: {what} did not go out", file=sys.stderr)


def known_keys() -> set[str]:
    from neoaprs import config

    return {s.key for s in config.SETTINGS}


def record_of(e: Any, number: int) -> Any:
    return e.ctl.messaging.get(number)


def number_of(record: Any) -> int:
    return int(getattr(record, "number", None) or record.id)


async def fill(data: Path, packets: int) -> dict[str, Any]:
    keys = known_keys()
    settings = {k: v for k, v in SETTINGS.items() if k in keys or k.startswith("station/call")}
    has_radios = hasattr(envmod.Controller, "add_radio")
    flat_hf = "hf/profile" in keys
    rows = dict(settings)
    rows["beacon/path"] = PATH
    if flat_hf and not has_radios:
        rows.update({"hf/profile": "dummy-hf", "hf/enabled": "false"})
    e = envmod.Env(data, clock=CLOCK, settings=rows)
    await e.start()
    tnc = e.tnc
    await wait(lambda: getattr(tnc, "usable", True))
    put: dict[str, Any] = {"settings": settings, "radio_1_path": PATH, "radios": [], "messages": [], "bulletins": []}

    radios: list[dict[str, Any]] = [{"id": 1, "kind": "fm", "type": "kenwood-tnc2", "enabled": True, "name": ""}]
    if flat_hf and not has_radios:
        radios.append({"id": 2, "kind": "hf", "type": "dummy-hf", "enabled": False, "name": ""})
    if has_radios:
        for type, name, own in (("dummy-hf", "", {}), ("dummy", "FixDummy", {"path": "WIDE2-1"})):
            add = e.ctl.add_radio
            params = inspect.signature(add).parameters
            id = await (add(type, name=name) if name and "name" in params else add(type))
            if name and "name" not in params:
                await e.ctl.change_radio(id, name=name)
            if own:
                assert await e.ctl.save_radio_settings(id, own), f"radio {id}: {own} refused"
            assert await e.ctl.change_radio(id, enabled=False)
            kind = "hf" if type == "dummy-hf" else "fm"
            radios.append({"id": id, "kind": kind, "type": type, "enabled": False, "name": name, "settings": own})
        await wait(lambda: e.tnc.state.name == "CONNECTED" if hasattr(e.tnc.state, "name") else True)
        await wait(lambda: getattr(e.tnc, "usable", True))
    put["radios"] = radios

    # The air: a capture, a bulletin and a message to us
    frames = await e.play()
    put["capture_frames"] = frames
    for source, info in HEARD:
        e.feed(kiss(source, info))
    e.feed(message(HEARD_BULLETIN[0], HEARD_BULLETIN[1], HEARD_BULLETIN[2]))
    e.feed(message(RECEIVED[0], ME, RECEIVED[1], RECEIVED[2]))
    await wait(lambda: any(r.state == "received" for r in e.ctl.messaging.records()))
    await out(e, "our ack of the message")
    put["bulletins"].append({"from": HEARD_BULLETIN[0], "slot": HEARD_BULLETIN[1], "text": HEARD_BULLETIN[2]})
    put["messages"].append({"from": RECEIVED[0], "to": ME, "text": RECEIVED[1], "state": "received"})

    own = getattr(e.ctl, "ownbulletins", None)
    if own is not None:
        params = list(inspect.signature(own.post).parameters)
        posted = own.post("bulletin", OWN_BULLETIN[1]) if params[0] == "kind" else own.post(*OWN_BULLETIN)
        put["own_bulletin"] = {"text": OWN_BULLETIN[1], "slot": getattr(posted, "slot", OWN_BULLETIN[0])}
    objects = getattr(e.ctl, "ownobjects", None)
    if objects is not None:
        objects.set(OBJECT[0], "object", 61.5, 23.8, "/", "r", OBJECT[1])
        put["own_object"] = {"name": OBJECT[0], "comment": OBJECT[1], "lat": 61.5, "lon": 23.8}

    # Ours: one acked, one sent and not answered
    acked = await e.ctl.messaging.send(ACKED[0], ACKED[1])
    await wait(lambda: record_of(e, number_of(acked)).attempts >= 1)
    ident = getattr(record_of(e, number_of(acked)), "msg_id", None) or acked.msg_id
    e.feed(message(ACKED[0], ME, f"ack{ident}"))
    assert await wait(lambda: record_of(e, number_of(acked)).state == "acked"), "no ack taken"
    put["messages"].append({"to": ACKED[0], "text": ACKED[1], "state": "acked", "msg_id": ident})
    sent = await e.ctl.messaging.send(SENT[0], SENT[1])
    assert await wait(lambda: record_of(e, number_of(sent)).attempts >= 1), "the message was not sent"
    put["messages"].append(
        {"to": SENT[0], "text": SENT[1], "state": "sending", "attempts": record_of(e, number_of(sent)).attempts}
    )

    # A message while the radio is gone: kept with no attempt
    e.unplug()
    await wait(lambda: e.tnc.state.name != "CONNECTED")
    waiting = await e.ctl.messaging.send(WAITING[0], WAITING[1])
    put["messages"].append({"to": WAITING[0], "text": WAITING[1], "state": "sending", "attempts": 0})
    assert record_of(e, number_of(sent)).state == "sending" and record_of(e, number_of(waiting)).state == "sending"

    if packets:
        await bulk(e, packets)
        put["bulk_packets"] = packets
    await e.settled()
    await e.stop()
    await envmod.stop_all()
    return put


async def bulk(e: Any, count: int) -> None:
    """Many packets of the air through the release's own packet log, as its radio would give them:
    the capture's frames again, each under a call of its own number."""
    await e.plug()
    await wait(lambda: e.tnc.state.name == "CONNECTED")
    await wait(lambda: getattr(e.tnc, "usable", True))
    before = e.tnc.stats.packets
    chunk = []
    for i in range(count):
        call = f"OH{i % 10}B{i // 10 % 100:02d}"
        minutes = (i % 600) / 10
        chunk.append(kiss(call, f"!60{minutes:05.2f}N/02456.00E-bulk {i}"))
        if len(chunk) == 200:
            e.feed(b"".join(chunk))
            chunk.clear()
            done = before + i + 1
            await wait(lambda done=done: e.tnc.stats.packets >= done, 60.0)
            await e.settled()
    if chunk:
        e.feed(b"".join(chunk))
    await wait(lambda: e.tnc.stats.packets >= before + count, 60.0)
    await e.settled()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("expect", type=Path)
    parser.add_argument("--packets", type=int, default=0)
    args = parser.parse_args()
    args.data.mkdir(parents=True, exist_ok=True)
    put = asyncio.run(fill(args.data, args.packets))
    files = [p for p in args.data.iterdir() if p.suffix in (".sqlite", ".db") and p.is_file()]
    assert len(files) == 1, f"one database file, not {files}"
    db = sqlite3.connect(files[0])
    put["schema_version"] = int(db.execute("PRAGMA user_version").fetchone()[0])
    put["tables"] = sorted(r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'"))
    put["stations"] = sorted(r[0] for r in db.execute("SELECT call FROM station"))
    put["packets"] = int(db.execute("SELECT count(*) FROM packet").fetchone()[0])
    db.close()
    put["file"] = files[0].name
    args.expect.write_text(json.dumps(put, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
