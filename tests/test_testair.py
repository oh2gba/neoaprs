"""Tests for the test air itself (tests/support/testair.py): digipeaters rewrite the path as the real ones
do, links go one way and lose frames as seeded, frames with a frame time collide, and whole stations
exchange a message on it with the one clock."""

from pathlib import Path

from neoaprs import ax25
from tests.support.clock import FixedClock
from tests.support.testair import AirWorld, PacketAir


def frame(path: str, info: bytes = b">hello") -> bytes:
    return ax25.encode(
        ax25.Frame(
            ax25.Address.parse("APZNEO"),
            ax25.Address.parse("OH2AA"),
            tuple(ax25.Address.parse(p) for p in path.split(",") if p),
            info=info,
        )
    )


def heard(air: PacketAir, receiver: str) -> list[str]:
    return [text.split(":", 1)[0] for text in air.heard_by(receiver)]


def test_a_digipeater_answers_its_call_and_the_aliases_it_takes_and_inserts_its_call_before_an_alias() -> None:
    air = PacketAir(FixedClock())
    air.digipeater("OH2D1", fill_in=True, wide_max=2)
    air.digipeater("OH2D2", fill_in=False, wide_max=2)
    for a, b in (("A", "OH2D1"), ("OH2D1", "OH2D2"), ("OH2D2", "Z"), ("OH2D1", "Y")):
        air.link(a, b)
    air.send("A", frame("WIDE2-2"))
    assert heard(air, "Z") == ["OH2AA>APZNEO,OH2D1,OH2D2,WIDE2*"]
    air.send("A", frame("WIDE1-1", b">fill"))
    assert heard(air, "Y")[-1] == "OH2AA>APZNEO,OH2D1,WIDE1*", "a fill-in takes WIDE1-1"
    assert len(heard(air, "Z")) == 1, "the second digipeater, no fill-in, does not take WIDE1-1"
    air.send("A", frame("OH2D1,OH2D2", b">named"))
    assert heard(air, "Z")[-1] == "OH2AA>APZNEO,OH2D1,OH2D2*"


def test_a_one_way_link_a_dead_digipeater_and_scripted_and_seeded_losses() -> None:
    air = PacketAir(FixedClock(), seed=7)
    air.digipeater("OH2D1")
    air.link("OH2D1", "A", one_way=True)
    air.link("B", "OH2D1")
    air.link("B", "A", lose={2})
    air.send("A", frame("OH2D1"))
    assert air.heard_by("OH2D1") == [], "the digipeater does not hear A"
    air.send("B", frame("", b">1"))
    air.send("B", frame("", b">2"))
    assert [c.outcome for c in air.log if c.sender == "B" and c.receiver == "A"] == ["heard", "lost"]
    air.digis["OH2D1"].dead = True
    air.send("B", frame("OH2D1", b">3"))
    assert not any("OH2D1*" in text for text in air.heard_by("A"))
    lossy = PacketAir(FixedClock(), seed=3)
    lossy.link("B", "A", loss=0.5)
    for n in range(40):
        lossy.send("B", frame("", f">{n}".encode()))
    again = PacketAir(FixedClock(), seed=3)
    again.link("B", "A", loss=0.5)
    for n in range(40):
        again.send("B", frame("", f">{n}".encode()))
    outcomes = [c.outcome for c in lossy.log]
    assert outcomes == [c.outcome for c in again.log] and 5 < outcomes.count("lost") < 35, "seeded, repeatable"


def test_with_a_frame_time_two_frames_that_overlap_at_a_receiver_are_both_lost_there() -> None:
    clock = FixedClock()
    air = PacketAir(clock, frame_sec=1.0)
    air.link("A", "C")
    air.link("B", "C")
    air.send("A", frame("", b">a"))
    clock.advance(0.5)
    air.send("B", frame("", b">b"))
    clock.advance(1.0)
    air.flush()
    assert [c.outcome for c in air.log] == ["collision", "collision"]
    clock.advance(1.0)
    air.send("A", frame("", b">c"))
    clock.advance(1.0)
    air.flush()
    assert air.log[-1].outcome == "heard"


async def test_whole_stations_exchange_a_message_through_a_digipeater_on_the_one_clock(tmp_path: Path) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AA", fm=True, hf=False, **{"beacon/path": "WIDE1-1"})
    b = await w.add("OH2BB", fm=True, hf=False, **{"beacon/path": "WIDE1-1"})
    w.packet.digipeater("OH2DD")
    w.link("OH2AA", "OH2DD")
    w.link("OH2DD", "OH2BB")
    await w.start()
    assert a.now is b.now, "one clock"
    record = await a.ctl.messaging.send("OH2BB", "hi")
    assert await w.run(200, stop=lambda: a.ctl.messaging.get(record.id).state == "acked")  # type: ignore[union-attr]
    assert [m.text for m in b.ctl.messaging.records() if m.direction == "in"] == ["hi"]
