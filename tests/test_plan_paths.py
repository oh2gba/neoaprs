"""The gateway plan's cases for part A, one rule for the path (aprs-reference/gateway-plan.md), on the test
air from every seat: the 2 m station, the gateway and the HF station are whole NeoAPRS stations."""

from pathlib import Path

import pytest

from neoaprs.radiospec import HF_ID
from tests.support.planair import (
    GW,
    HF,
    RCH,
    RDG,
    RDK,
    TWO,
    TYPED,
    acks,
    attempts,
    exchange_typed,
    gateway_air,
    messages,
    path,
    received,
    state,
)
from tests.support.testair import AirWorld

SLOW = pytest.mark.slow("runs whole stations and made-up Mercury modems on the test air")
BACK = f"{RDG},{RCH},{GW}"


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t1_hf_writes_to_2m_through_the_gateway_and_the_ack_and_reply_go_back_by_the_reversed_route(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    await s.hf.ctl.prefbook.set_path(TWO, TYPED, HF_ID)
    first = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(200, stop=lambda: state(s.hf, first) == "acked"), "the message is delivered"
    assert received(s.two, HF) == ["Moi"]
    assert [path(f) for f in acks(s.w.packet_sent_by(TWO), HF)] == [BACK], "the ack goes back by the reversed route"
    reply = await s.two.ctl.messaging.send(HF, "Hei")
    assert await s.w.run(200, stop=lambda: state(s.two, reply) == "acked"), "the reply is delivered"
    assert attempts(s.two, reply) == [BACK]
    assert received(s.hf, TWO) == ["Hei"]


@pytest.mark.xfail(strict=True, reason="needs parts A and B")
@SLOW
async def test_t2_the_last_digipeater_towards_2m_dead_attempt_3_by_the_gateway_and_wide2_2_delivers_and_starts_the_next(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    await exchange_typed(s)
    s.w.packet.digis[RDG].dead = True
    second = await s.hf.ctl.messaging.send(TWO, "Toinen")
    assert await s.w.run(600, stop=lambda: state(s.hf, second) in ("acked", "failed"))
    assert state(s.hf, second) == "acked"
    learned = f"{GW},{RCH},{RDG}"
    assert attempts(s.hf, second) == [learned, learned, f"{GW},WIDE2-2"], "attempts 1-2 lost, attempt 3 delivered"
    third = await s.hf.ctl.messaging.send(TWO, "Kolmas")
    assert await s.w.run(200, stop=lambda: state(s.hf, third) == "acked")
    assert attempts(s.hf, third)[0] == f"{GW},WIDE2-2", "the next message starts on the path that got the ack"


@pytest.mark.xfail(strict=True, reason="needs parts A and B")
@SLOW
async def test_t3_2m_to_hf_with_the_first_digipeater_dead_attempt_3_by_wide2_2_and_the_gateway_delivers(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path, rdk_to=GW)
    await exchange_typed(s)
    s.w.packet.digis[RDG].dead = True
    second = await s.two.ctl.messaging.send(HF, "Toinen")
    assert await s.w.run(600, stop=lambda: state(s.two, second) in ("acked", "failed"))
    assert state(s.two, second) == "acked"
    assert attempts(s.two, second) == [BACK, BACK, f"WIDE2-2,{GW}"]
    assert received(s.hf, TWO) == ["Hei", "Toinen"]


@pytest.mark.xfail(strict=True, reason="needs parts A and B")
@SLOW
async def test_t4_hf_never_heard_2m_and_types_only_the_gateway_delivered(tmp_path: Path) -> None:
    s = await gateway_air(tmp_path)
    for _ in range(2):
        assert s.two.beacon.send_now()
        await s.w.run(30)
    await s.hf.ctl.prefbook.set_path(TWO, GW, HF_ID)
    record = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(600, stop=lambda: state(s.hf, record) in ("acked", "failed"))
    assert state(s.hf, record) == "acked" and received(s.two, HF) == ["Moi"]


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t5_a_one_way_digipeater_the_wide_path_delivers_and_two_hours_later_the_acked_path_is_the_start(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AA", fm=True, hf=False, **{"beacon/path": "WIDE2-2"})
    b = await w.add("OH2BB", 60.3, 25.1, fm=True, hf=False, **{"beacon/path": "WIDE2-2"})
    w.packet.digipeater("OH2DA")
    w.packet.digipeater("OH2DB")
    w.link("OH2DA", "OH2AA", one_way=True)  # A hears DA; DA does not hear A
    w.link("OH2AA", "OH2DB")
    w.link("OH2DA", "OH2BB")
    w.link("OH2DB", "OH2BB")
    w.link("OH2DA", "OH2DB")
    await w.start()
    w.packet.digis["OH2DB"].dead = True
    for _ in range(2):
        assert b.beacon.send_now()
        await w.run(30)
    w.packet.digis["OH2DB"].dead = False
    first = await a.ctl.messaging.send("OH2BB", "Moi")
    assert await w.run(600, stop=lambda: state(a, first) in ("acked", "failed"))
    assert state(a, first) == "acked"
    assert attempts(a, first) == ["OH2DA", "OH2DA", "WIDE2-2,OH2DA"]
    w.pass_time(2 * 3600)
    second = await a.ctl.messaging.send("OH2BB", "Toinen")
    assert await w.run(200, stop=lambda: state(a, second) == "acked")
    assert attempts(a, second)[0] == "WIDE2-2,OH2DA", "not by the dead one alone"


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t6_two_direct_packets_and_fifty_by_a_digipeater_the_first_attempt_goes_by_the_digipeater(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AA", fm=True, hf=False, **{"beacon/path": "WIDE2-2"})
    b = await w.add("OH2BB", 60.3, 25.1, fm=True, hf=False, **{"beacon/path": "WIDE1-1"})
    w.packet.digipeater("OH2DD")
    w.link("OH2AA", "OH2DD")
    w.link("OH2BB", "OH2DD")
    w.link("OH2BB", "OH2AA", lose=set(range(3, 53)))
    await w.start()
    for _ in range(52):
        assert b.beacon.send_now()
        await w.run(61, step=61)
    record = await a.ctl.messaging.send("OH2BB", "Moi")
    await w.run(5)
    assert attempts(a, record)[0] == "OH2DD"


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t7_a_radio_path_with_rfonly_and_a_station_heard_direct_the_message_leaves_direct_with_rfonly(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AA", fm=True, hf=False, **{"beacon/path": "WIDE1-1,RFONLY"})
    b = await w.add("OH2BB", 60.3, 25.1, fm=True, hf=False)
    w.link("OH2AA", "OH2BB")
    await w.start()
    for _ in range(2):
        assert b.beacon.send_now()
        await w.run(30)
    record = await a.ctl.messaging.send("OH2BB", "Moi")
    assert await w.run(60, stop=lambda: state(a, record) == "acked")
    assert [path(f) for f in messages(w.packet_sent_by("OH2AA"), "OH2BB")] == ["RFONLY"]


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t8_two_hf_stations_on_a_solid_direct_link_send_with_no_path_and_a_third_repeats_nothing(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OK1AA")
    b = await w.add("OK1BB", 50.5, 14.9)
    c = await w.add("OK1CC", 49.2, 16.6, **{"hf/digipeat": "fillin"})
    await w.start()
    assert b.beacon_2.send_now()
    await w.run(10)
    record = await a.ctl.messaging.send("OK1BB", "Moi")
    assert await w.run(120, stop=lambda: state(a, record) == "acked")
    reply = await b.ctl.messaging.send("OK1AA", "Hei")
    assert await w.run(120, stop=lambda: state(b, reply) == "acked")
    for call in ("OK1AA", "OK1BB"):
        assert all(path(f) == "" for f in messages(w.hf_sent_by(call)) + acks(w.hf_sent_by(call))), call
    assert messages(w.hf_sent_by("OK1CC")) == acks(w.hf_sent_by("OK1CC")) == [], "the third repeats nothing"
    assert c.ctl.radios.get(HF_ID) is not None


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t18_a_digipeater_that_drops_the_second_copy_kills_the_named_path_and_the_wide_path_delivers(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AA", fm=True, hf=False, **{"beacon/path": "WIDE2-2"})
    b = await w.add("OH2BB", 60.3, 25.1, fm=True, hf=False, **{"beacon/path": "WIDE3-3"})
    w.packet.digipeater("OH2D1", wide_max=3)
    w.packet.digipeater("OH2D2", wide_max=3)
    w.packet.digipeater("OH2D3", notes_all=True, wide_max=3)
    w.link("OH2AA", "OH2D1")
    w.link("OH2D1", "OH2D2")
    w.link("OH2D2", "OH2D3")
    w.link("OH2D1", "OH2D3")
    w.link("OH2D3", "OH2BB")
    await w.start()
    w.packet.cut("OH2D3", "OH2D1")
    for _ in range(2):
        assert b.beacon.send_now()
        await w.run(31)
    w.link("OH2D1", "OH2D3")
    first = await a.ctl.messaging.send("OH2BB", "Moi")
    assert await w.run(600, stop=lambda: state(a, first) in ("acked", "failed"))
    assert state(a, first) == "acked"
    named = "OH2D1,OH2D2,OH2D3"
    assert attempts(a, first) == [named, named, "WIDE2-2,OH2D3"]
    second = await a.ctl.messaging.send("OH2BB", "Toinen")
    assert await w.run(200, stop=lambda: state(a, second) == "acked")
    assert attempts(a, second)[0] == "WIDE2-2,OH2D3"


@pytest.mark.xfail(strict=True, reason="needs part A")
@SLOW
async def test_t23_two_hf_stations_the_next_message_ninety_minutes_later_starts_by_the_way_packets_come_now(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OK1AA")
    b = await w.add("OK1BB", 50.5, 14.9, **{"hf/path": "WIDE1-1"})
    await w.add("OK1CC", 49.2, 16.6, **{"hf/digipeat": "fillin"})
    w.hf_link("OK1AA", "OK1CC")
    w.hf_link("OK1BB", "OK1CC")
    w.hf_link("OK1AA", "OK1BB", loss=1.0)
    await w.start()
    assert b.beacon_2.send_now()
    await w.run(60)
    first = await a.ctl.messaging.send("OK1BB", "Moi")
    assert await w.run(200, stop=lambda: state(a, first) == "acked")
    assert attempts(a, first)[0] == "OK1CC"
    w.pass_time(90 * 60)
    w.hf_link("OK1AA", "OK1BB")
    for _ in range(2):
        assert b.beacon_2.send_now()
        await w.run(31)
    second = await a.ctl.messaging.send("OK1BB", "Toinen")
    assert await w.run(200, stop=lambda: state(a, second) == "acked")
    assert attempts(a, second)[0] == "", "direct, the way its packets come now, not by the kept path"


__all__ = ["RDK"]
