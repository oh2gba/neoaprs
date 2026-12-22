"""Packed frames on the Mercury radio and its door from every seat on the test air (docs/mercury-packing.md):
a 2 m station, the gateway, Mercury stations, a station that is not ours, and an older NeoAPRS on Mercury
(the frame reader of f69cebe5, tests/test_airpack_old_reader.py) that hears every Mercury frame."""

import asyncio
from collections.abc import Callable
from pathlib import Path

import pytest

from neoaprs import airpack, ax25
from neoaprs.aprsmessage import format_message
from neoaprs.radiospec import FM_ID
from neoaprs.services.radioset import our_frame
from neoaprs.web.views import packet_row
from tests.support.env import Env, until
from tests.support.planair import GW, HF, RCH, RDG, TWO, acks, gateway_air, messages, received, state
from tests.support.testair import AirWorld, hf_frames
from tests.test_airpack_old_reader import old_reader

SLOW = pytest.mark.slow("runs whole stations and made-up Mercury modems on the test air")
LONG = "Arriving at the club at six, can you bring the spare coax? 73 Mike"
NOISE = bytes(range(0x80, 0xD7))  # 87 bytes no coding shortens: with five calls packed 126 bytes, one cut 121


def sent_on_hf(w: AirWorld, call: str) -> list[bytes]:
    station = w[call].hf_radio
    assert station is not None
    return list(station.frames_in)


def old_neoaprs_hears(w: AirWorld) -> list[str]:
    """What an older NeoAPRS on Mercury made of every frame on the air: the TNC2 text, or dropped (as damaged
    or as no APRS frame, both without a fault)."""
    heard = []
    for _, _, payload in w.air.delivered:
        frame = old_reader(payload)
        heard.append("dropped" if isinstance(frame, str) else frame.tnc2())
    return heard


@SLOW
async def test_a_long_message_from_2m_goes_packed_onto_mercury_the_ack_comes_back_plain_and_an_old_neoaprs_drops_only_the_packed(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    await s.two.ctl.prefbook.set_path(HF, f"{RDG},{RCH},{GW},RFONLY", FM_ID)
    sent = await s.two.ctl.messaging.send(HF, LONG)
    assert await s.w.run(300, stop=lambda: state(s.two, sent) == "acked"), "delivered and acked"
    assert received(s.hf, TWO) == [LONG]
    [passed] = sent_on_hf(s.w, GW)
    [frame] = hf_frames(passed)
    assert airpack.is_packed(passed) and len(ax25.encode(frame)) > 123 >= len(passed), "packed: it fits only so"
    assert frame.path_text == f"{RDG},{RCH},{GW}*,RFONLY", "the whole path, nothing cut"
    [ack] = sent_on_hf(s.w, HF)
    assert not airpack.is_packed(ack), "the ack fits plain and goes plain"
    assert old_neoaprs_hears(s.w) == ["dropped", ax25.decode(ack).tnc2()], (
        "the old one drops the packed, reads the plain"
    )
    for payload in s.gw.radio.frames_in:  # type: ignore[union-attr]
        assert not airpack.is_packed(payload) and ax25.encode(ax25.decode(payload)) == payload, "plain APRS on 2 m"
    assert [path for path in (p.path for p in await s.hf.packets() if p.direction == "in")] and not any(
        p.path_cut for p in await s.hf.packets()
    )


@SLOW
async def test_a_frame_cut_to_fit_mercury_shows_its_mark_at_the_station_that_heard_it_and_is_kept_with_it(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AAA", hf=True)
    b = await w.add("OK1BBB", 50.1, 14.4, hf=True)
    await w.start()
    hops = tuple(ax25.Address.parse(h) for h in ("OH2RDP*", "OH2RCH-2*", "OH2GBA*", "OH2XYZ", "OH2ZZZ"))
    passed = ax25.Frame(ax25.Address("APDR15"), ax25.Address("OH3XYZ", 9), hops, info=b">" + NOISE)
    assert a.hf.send_frame(passed), "a gateway's pass onto Mercury (its path used up to the gateway)"
    await w.run(30, stop=lambda: b.hf.stats.packets >= 1)
    [heard] = [p for p in await b.packets() if p.source == "OH3XYZ-9"]
    assert heard.path_cut and heard.path == ("OH2RCH-2*", "OH2GBA*", "OH2XYZ", "OH2ZZZ"), "the oldest used call went"
    assert packet_row(1, heard)["path_cut"] is True, "the page is told"
    [out] = [p for p in await a.packets() if p.direction == "out"]
    assert out.path_cut and out.path == heard.path, "the sender's own Packets show what went"
    assert old_neoaprs_hears(w) == ["dropped"]


@SLOW
async def test_a_cut_frame_digipeated_again_on_mercury_keeps_its_mark(tmp_path: Path) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AAA", hf=True)
    await w.add("OK1BB", 50.1, 14.4, hf=True, **{"hf/digipeat": "fillin"})
    c = await w.add("OK1CC", 49.2, 16.6, hf=True)
    w.hf_link("OH2AAA", "OK1CC", 1.0)
    await w.start()
    hops = tuple(ax25.Address.parse(h) for h in ("OH2RDP*", "OH2RCH-2*", "OH2GBA*", "OK1BB", "OH2ZZZ"))
    passed = ax25.Frame(ax25.Address("APDR15"), ax25.Address("OH3XYZ", 9), hops, info=b">" + NOISE)
    assert a.hf.send_frame(passed)
    await w.run(120, stop=lambda: c.hf.stats.packets >= 1)
    [heard] = [p for p in await c.packets() if p.source == "OH3XYZ-9"]
    assert heard.path == ("OH2RCH-2*", "OH2GBA*", "OK1BB*", "OH2ZZZ"), "repeated by OK1BB, nothing more cut"
    assert heard.path_cut, "the mark of the first cut is carried"


@SLOW
async def test_a_status_and_a_message_handed_together_go_in_one_frame_and_are_two_packets_in_order_at_the_other(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AAA", hf=True)
    b = await w.add("OK1BBB", 50.1, 14.4, hf=True)
    await w.start()
    config = a.ctl.config
    status = our_frame(config, (), b">Listening on 7.0410 MHz USB")
    message = our_frame(config, (), b":" + format_message("OK1BBB", "Moi, kuuletko?", "A1"))
    assert a.hf.send_frame(status) and a.hf.send_frame(message), "handed in one turn of the loop"
    assert await w.run(60, stop=lambda: received(b, "OH2AAA") == ["Moi, kuuletko?"])
    [both] = sent_on_hf(w, "OH2AAA")
    assert [f.info for f in hf_frames(both)] == [message.info, status.info], (
        "one frame: the message first, then the status"
    )
    assert len(both) < len(ax25.encode(status)) + len(ax25.encode(message))
    heard = [p.info for p in reversed(await b.packets()) if p.direction == "in" and p.source == "OH2AAA"]
    assert heard == [message.info, status.info], "two packets at the other station, in order"
    assert await w.run(60, stop=lambda: bool(acks(w.hf_sent_by("OK1BBB"), "OH2AAA"))), "and it acks the message"
    assert old_neoaprs_hears(w)[0] == "dropped"


@SLOW
@pytest.mark.parametrize("seed", [1, 2, 3])
async def test_three_stations_with_a_message_while_a_fourth_transmits_none_starts_before_it_ends_or_into_one_it_saw(
    tmp_path: Path, seed: int
) -> None:
    w = AirWorld(tmp_path, seed=seed)
    stations = [await w.add(call, 50.0 + n, 14.0 + n, hf=True) for n, call in enumerate(("OK1AAA", "OK1BBB", "OK1CCC"))]
    await w.start()
    loop = asyncio.get_running_loop()
    starts: list[tuple[str, float]] = []
    busy_seen: dict[str, list[float]] = {call: [] for call in w.stations}
    handed: dict[str, list[float]] = {call: [] for call in w.stations}  # when the door let a frame go to the modem
    transmit = w.air.transmit

    def noted(station: object, payload: bytes) -> None:
        starts.append((next((c for c, e in w.stations.items() if e.hf_radio is station), "theirs"), loop.time()))
        transmit(station, payload)  # type: ignore[arg-type]

    w.air.transmit = noted  # type: ignore[method-assign]
    for call, e in w.stations.items():
        on_busy = e.mercury._on_busy

        def seen(on: bool, now: float, call: str = call, on_busy: object = on_busy) -> None:
            if on:
                busy_seen[call].append(loop.time())
            on_busy(on, now)  # type: ignore[operator]

        e.mercury._on_busy = seen  # type: ignore[method-assign]
        told = e.hf.handed

        def given(call: str = call, told: Callable[[], None] = told) -> None:
            handed[call].append(loop.time())
            told()

        e.hf.handed = given
    theirs = w.air.station()
    await theirs.start()
    w.air.transmit(theirs, ax25.encode(ax25.Frame(ax25.Address("APRS"), ax25.Address("DL1XYZ"), info=b">QRL?")))
    await until(lambda: all(e.mercury.busy for e in stations))
    sent = []
    for e, to in zip(stations, ("OK1BBB", "OK1CCC", "OK1AAA")):
        sent.append((e, await e.ctl.messaging.send(to, f"Hello {to}")))
    assert await w.run(120, stop=lambda: all(state(e, r) == "acked" for e, r in sent)), "every message delivered"
    theirs_end = starts[0][1] + w.air.frame_sec
    ours = [(call, at) for call, at in starts if call != "theirs"]
    assert all(at >= theirs_end - 0.05 for _, at in ours), "none starts before the fourth ends"
    # Two doors whose waits end closer than a BUSY takes to reach the other station do collide, as on the air
    # where the detector lags; what the door promises is never to key into a frame it has seen.
    into_seen = [
        (first, second)
        for n, (first, began) in enumerate(ours)
        for second, at in ours[n + 1 :]
        if at - began < w.air.frame_sec
        and any(began <= seen < max(t for t in handed[second] if t <= at) for seen in busy_seen[second])
    ]
    assert into_seen == [], "none keys into a frame whose BUSY it had seen"


@SLOW
async def test_after_a_frame_of_its_own_a_station_listens_a_frame_time_before_its_next(tmp_path: Path) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AAA", hf=True)
    b = await w.add("OK1BBB", 50.1, 14.4, hf=True)
    await w.start()
    loop = asyncio.get_running_loop()
    starts: list[float] = []
    transmit = w.air.transmit

    def noted(station: object, payload: bytes) -> None:
        if station is a.hf_radio:
            starts.append(loop.time())
        transmit(station, payload)  # type: ignore[arg-type]

    w.air.transmit = noted  # type: ignore[method-assign]
    first = await a.ctl.messaging.send("OK1BBB", "Yksi")
    second = await a.ctl.messaging.send("OK1BBB", "Kaksi")
    assert await w.run(120, stop=lambda: state(a, first) == state(a, second) == "acked")
    assert len(messages(w.hf_sent_by("OH2AAA"), "OK1BBB")) >= 2
    assert all(later - earlier >= 2 * w.air.frame_sec - 0.05 for earlier, later in zip(starts, starts[1:])), (
        "a frame-time on the air and a frame-time of listening between two of its own"
    )
    assert w.air.collisions == 0 and isinstance(b, Env)
