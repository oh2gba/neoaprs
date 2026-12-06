"""The seats of the gateway plan's cases on the test air (tests/support/testair.py): a 2 m station, the
gateway, HF stations, and the digipeaters between, modelled on those of the evening of 3 December."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from neoaprs import ax25
from neoaprs.message import MessageRecord
from neoaprs.radiospec import FM_ID, HF_ID
from tests.support.env import Env
from tests.support.testair import AirWorld

GW = "OH2GBA"
TWO = "OH2TWO"
HF = "OK1HF"
HF2 = "HG7HF"
# Near the gateway; near the 2 m station; the other way to the 2 m station
RCH, RDG, RDK = "OH2RCH-2", "OH2RDG", "OH2RDK-7"
PAIR: dict[str, Any] = {"pair/1/2/enabled": "true"}
PACKET: dict[str, Any] = {"beacon/path": "WIDE2-2"}
TYPED = f"{GW},{RCH},{RDG}"


@dataclass
class Seats:
    w: AirWorld
    gw: Env
    two: Env
    hf: Env
    hf2: Env | None = None


async def gateway_air(
    tmp_path: Path, *, rdk_to: str = RCH, hf2: bool = False, seed: int = 1, start: bool = True
) -> Seats:
    """HF -- GW -- RCH -- RDG -- 2 m, and 2 m -- RDK -- `rdk_to`: the 2 m station two digipeaters from the
    gateway, with a second way by RDK."""
    w = AirWorld(tmp_path, seed=seed)
    gw = await w.add(GW, fm=True, hf=True, **PAIR, **PACKET)
    two = await w.add(TWO, 60.20, 24.90, fm=True, hf=False, **PACKET)
    hf = await w.add(HF, 50.10, 14.40, fm=False, hf=True)
    other = await w.add(HF2, 47.50, 19.00, fm=False, hf=True) if hf2 else None
    for call in (RCH, RDG, RDK):
        w.packet.digipeater(call)
    w.link(GW, RCH)
    w.link(RCH, RDG)
    w.link(RDG, TWO)
    w.link(TWO, RDK)
    w.link(RDK, rdk_to)
    if start:
        await w.start()
    return Seats(w, gw, two, hf, other)


def state(e: Env, record: MessageRecord) -> str:
    found = e.ctl.messaging.get(record.id)
    return "" if found is None else found.state


def attempts(e: Env, record: MessageRecord) -> list[str]:
    """The path of each attempt of our message, as sent."""
    return [",".join(a.path) for a in e.ctl.messaging.delivery.attempts_of(record.id)]


def messages(frames: list[ax25.Frame], to: str = "") -> list[ax25.Frame]:
    return [
        f
        for f in frames
        if f.info.startswith(b":")
        and b"{" in f.info
        and b":ack" not in f.info
        and (not to or f.info[1:10].rstrip() == to.encode())
    ]


def acks(frames: list[ax25.Frame], to: str = "") -> list[ax25.Frame]:
    return [f for f in frames if b":ack" in f.info and (not to or f.info[1:10].rstrip() == to.encode())]


def received(e: Env, sender: str) -> list[str]:
    return [m.text for m in e.ctl.messaging.records() if m.direction == "in" and m.from_call == sender]


def path(frame: ax25.Frame) -> str:
    return ",".join(str(hop).rstrip("*") for hop in frame.path)


async def exchange_typed(s: Seats) -> None:
    """The HF operator writes to 2 m by the path typed for it, 2 m answers: each side has heard the other."""
    await s.hf.ctl.prefbook.set_path(TWO, TYPED, HF_ID)
    first = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(200, stop=lambda: state(s.hf, first) == "acked")
    reply = await s.two.ctl.messaging.send(HF, "Hei")
    assert await s.w.run(200, stop=lambda: state(s.two, reply) == "acked")
    await s.hf.ctl.prefbook.clear_path(TWO, HF_ID)


__all__ = ["FM_ID", "HF_ID"]
