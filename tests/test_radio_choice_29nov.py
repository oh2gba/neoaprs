"""The radio a message goes on, replayed from the station log of 29 November 2026 and against the
cases a third-party or relayed copy could get wrong: packets through the station book, the radio
from the registry's `for_station`, a Packet radio 1 and a Mercury radio 2 on a fixed clock.
"""

from dataclasses import replace
from datetime import datetime
from pathlib import Path

from neoaprs import ax25, messagerule
from neoaprs.clock import utc
from neoaprs.packet import Packet
from neoaprs.radiospec import RadioHeard, RadioId
from neoaprs.route import Route
from neoaprs.station import Station
from neoaprs.tnc2line import frame_of
from neoaprs.tncmode import packet_of
from tests.support.env import ON_AIR
from tests.support.fakedriver import Rig, registry_of, spec, with_radios
from tests.test_web import with_page

PACKET, MERCURY = 1, 2


def at(hh: int, mm: int, ss: int = 0) -> datetime:
    return utc(2026, 11, 29, hh, mm, ss)


def heard(text: str, radio: RadioId, when: datetime) -> Packet:
    """A packet heard on the radio, from the text of the log's line."""
    frame = frame_of(text.encode("latin-1"))
    return packet_of("in", ax25.encode(frame), frame, when, radio_id=radio)


def station(packet_first: bool = True, *, me: str = "OH2GBA") -> Rig:
    """The registry of a Packet radio and a Mercury radio, Packet first unless not."""
    radios = [spec(PACKET, position=1 if packet_first else 2), spec(MERCURY, "hf", position=2 if packet_first else 1)]
    rig = registry_of(with_radios(ON_AIR, radios))
    if me:
        rig.book.set_me(me, 60.2, 24.9)
    return rig


def radio_for(rig: Rig, call: str, now: datetime) -> RadioId | None:
    rig.clock.now = now
    found = rig.registry.for_station(call)
    return None if found is None else found.id


def take(rig: Rig, *packets: Packet) -> None:
    for packet in packets:
        rig.book.take(packet)


def without_direct(heard_by: dict[RadioId, RadioHeard]) -> dict[RadioId, RadioHeard]:
    return {radio: replace(found, direct_at=None) for radio, found in heard_by.items()}


CUB_ON_MERCURY = "OH2CUB>APZNEO::OH2GBA   :DTR/RTS through my virtual COM ports does not work{09}"
CUB_GATED_ON_PACKET = "OH7JHF-1>APRS,OH2RCH-3*:}OH2CUB>APZNEO,TCPIP,OH7JHF-1*::OH2GBA   :DTR/RTS through my virtual COM ports does not work{09}"
POSITION = "=6006.27N/02439.01E-NeoAPRS"


def test_r1_the_reply_to_oh2cub_goes_on_mercury_where_he_was_heard_not_on_packet_where_an_igate_relayed_him() -> None:
    for me in ("OH2GBA", ""):
        rig = station(me=me)
        take(
            rig,
            heard(CUB_ON_MERCURY, MERCURY, at(11, 3, 18)),
            heard(CUB_GATED_ON_PACKET, PACKET, at(11, 3, 27)),
        )
        cub = rig.book.get("OH2CUB")
        assert cub is not None and cub.heard_on(PACKET).count == 1 and cub.heard_on(PACKET).direct_at is None
        assert radio_for(rig, "OH2CUB", at(11, 10, 31)) == MERCURY, me or "by tier 1 alone"
        assert (cub.reply_radio, cub.reply_at) == ((MERCURY, at(11, 3, 18)) if me else (None, None))
    assert messagerule.message_radio(None, without_direct(cub.heard_by), rig.config.radios, at(11, 10, 31)) == PACKET, (
        "what 0.30.0 chose: the local radio, which had a copy of him"
    )


def test_r1_within_the_reply_window_mercury_wins_even_after_he_was_heard_direct_on_packet_later() -> None:
    rig = station()
    take(
        rig,
        heard(CUB_ON_MERCURY, MERCURY, at(11, 3, 18)),
        heard("OH2CUB>APZNEO:" + POSITION, PACKET, at(11, 5)),
    )
    assert radio_for(rig, "OH2CUB", at(11, 10, 31)) == MERCURY, "the reply rule before local first"
    assert radio_for(rig, "OH2CUB", at(11, 33, 19)) == PACKET, "after 30 minutes local first decides"


async def test_r2_a_call_never_heard_goes_on_the_radio_the_window_chose(tmp_path: Path) -> None:
    rig = station()
    assert radio_for(rig, "HG7WHD", at(11, 18, 13)) == PACKET, "what 0.30.0 did with no choice: the first box"
    assert rig.registry.choose("HG7WHD", MERCURY) and radio_for(rig, "HG7WHD", at(11, 18, 13)) == MERCURY
    e, page = await with_page(tmp_path, settings={"hf/enabled": "true", "hf/profile": "dummy-hf"})
    await page.send({"cmd": "station_radio", "call": "HG7WHD", "radio": MERCURY})
    await page.until(lambda: page.topics["call_routes"].get("HG7WHD", {}).get("radio_now") == MERCURY)
    await page.send({"cmd": "send_message", "to": "HG7WHD", "text": "Hello via HF"})
    await page.until(
        lambda: any(
            row["to_call"] == "HG7WHD" and row["radio_now"] == MERCURY for row in page.topics["messages"].values()
        )
    )


def test_c1_heard_direct_on_packet_three_hours_ago_and_on_mercury_forty_minutes_ago_goes_on_packet() -> None:
    """The documented rule: local first among the radios that heard the station direct lately."""
    rig = station()
    take(
        rig,
        heard("OH2CUB>APZNEO:" + POSITION, PACKET, at(8, 10)),
        heard("OH2CUB>APZNEO::OH2GBA   :hello{01}", MERCURY, at(10, 30)),
    )
    assert radio_for(rig, "OH2CUB", at(11, 10)) == PACKET


def test_c2_a_copy_relayed_onto_packet_by_another_stations_digipeater_gives_packet_no_direct_hearing() -> None:
    rig = station()
    take(
        rig,
        heard("OH2CUB>APZNEO:" + POSITION, MERCURY, at(10, 0)),
        heard("OH2CUB>APZNEO,OH2XYZ-14*:" + POSITION, PACKET, at(10, 1)),
    )
    assert radio_for(rig, "OH2CUB", at(10, 40)) == MERCURY


def test_c3_a_station_heard_only_through_an_igate_on_packet_goes_on_packet_not_on_the_first_sender() -> None:
    rig = station(packet_first=False)
    take(rig, heard("OH7JHF-1>APRS,OH2RCH-3*:}OH2NET>APRS,TCPIP,OH7JHF-1*:" + POSITION, PACKET, at(10, 0)))
    assert rig.registry.senders()[0].id == MERCURY
    assert radio_for(rig, "OH2NET", at(10, 5)) == PACKET, "tier 2: the radio that carries the iGate"


def test_c4_a_station_of_0_30_0_chooses_as_before_until_it_is_heard_direct_again() -> None:
    rig = station()
    rig.book.seed(
        [
            Station(
                "OH2CUB",
                first_heard=at(10, 0),
                last_heard=at(11, 3, 27),
                heard_by={PACKET: RadioHeard(1, at(11, 3, 27)), MERCURY: RadioHeard(3, at(11, 3, 18))},
            )
        ]
    )
    assert radio_for(rig, "OH2CUB", at(11, 10)) == PACKET, "migrated rows have no direct time: today's rule"
    take(rig, heard("OH2CUB>APZNEO:" + POSITION, MERCURY, at(11, 12)))
    assert radio_for(rig, "OH2CUB", at(11, 13)) == MERCURY


def test_c5_a_third_party_copy_leaves_the_route_a_message_takes_on_packet_and_the_way_back_on_mercury() -> None:
    rig = station()
    take(
        rig,
        heard("OH2CUB>APZNEO,OH2RCH-2*,WIDE2-1:" + POSITION, PACKET, at(10, 0)),
        heard("OH2CUB>APZNEO:" + POSITION, MERCURY, at(10, 30)),
    )
    cub = rig.book.get("OH2CUB")
    assert cub is not None
    own = cub.routes_on(PACKET)
    assert own is not None and own.best() == Route(("OH2RCH-2",), "OH2RCH-2", False)
    take(rig, heard(CUB_GATED_ON_PACKET, PACKET, at(11, 3, 27)))
    assert own.best() == Route(("OH2RCH-2",), "OH2RCH-2", False), (
        "the path of a message on Packet is still by the station's own route"
    )
    assert cub.heard_on(MERCURY).last_path == () and cub.heard_on(PACKET).direct_at is None
