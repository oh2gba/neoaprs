"""Tests for the single gate for packets from the internet (neoaprs/wiring.py,
`Services.hear_internet`): such a packet reaches only the packet log, station book, weather log and
the page. The test walks every signal and part that takes a packet, so a newly added part must be
classified, then feeds a whole daemon packets that would each make it transmit.
"""

import inspect
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from neoaprs import dummyline, wiring
from neoaprs.packet import GATEABLE, IS, VIAS, Packet
from neoaprs.wiring import ON_AIR_ONLY, SEEN_BY_ALL, AirOnly
from tests.support.air import from_internet, message_info, on_air, said
from tests.support.env import Env, idle_for, quick_start, until
from tests.support.fakeaprsis import fake_aprsis

POSITION = b"=6012.34N/02456.78E-from the internet"
SHOWN = {"igate/enabled": "true"}


def parts_of(e: Env) -> dict[str, Any]:
    return {name: value for name, value in vars(e.ctl).items() if not name.startswith("_")}


def owner(e: Env, handler: Any) -> str:
    """The name in `Services` of the part a handler of a signal belongs to ('wiring' for a function
    of the wiring itself)."""
    target = handler.handler if isinstance(handler, AirOnly) else handler
    part = getattr(target, "__self__", None)
    if part is None:
        assert target is wiring._log_packet, f"{target!r} is connected to a packet signal and is no part of the program"
        return "wiring"
    names = [name for name, value in parts_of(e).items() if value is part]
    assert len(names) == 1, f"{target!r} belongs to no single part of Services"
    return names[0]


def connected(e: Env, which: str) -> list[tuple[str, bool]]:
    signal = e.ctl.radio_packet if which == "radio" else e.ctl.internet_packet
    return [(owner(e, handler), isinstance(handler, AirOnly)) for handler in signal._handlers]


def test_every_radios_line_hands_its_packets_to_the_radios_signal_and_to_nothing_else(tmp_path: Path) -> None:
    """No part is connected to a radio's own line: what a line hears can reach a part only through
    `radio_packet`, whose handlers the next test holds to the two lists."""
    e = Env(tmp_path, radio=False)
    lines = [radio.line for radio in e.ctl.radios.all()]
    assert lines == [e.tnc, e.hf], "the radios of the registry are the two of the settings"
    for line in lines:
        assert (
            line.packet._handlers == [e.ctl.radio_packet.emit] and owner(e, line.packet._handlers[0]) == "radio_packet"
        )


def test_the_radios_signal_has_the_parts_of_the_two_lists_and_nothing_else_and_the_ones_that_act_are_behind_the_lock(
    tmp_path: Path,
) -> None:
    e = Env(tmp_path, radio=False)
    radio = connected(e, "radio")
    assert [name for name, locked in radio if not locked and name != "wiring"] == list(SEEN_BY_ALL)
    assert [name for name, locked in radio if locked] == list(ON_AIR_ONLY), "in this order: the digipeater last"
    assert radio[-1] == ("digipeater", True)


def test_the_signal_of_the_internet_has_the_log_the_book_and_the_weather_log_and_nothing_else(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False)
    assert connected(e, "internet") == [("wiring", False), *[(name, False) for name in SEEN_BY_ALL]]
    assert set(ON_AIR_ONLY).isdisjoint(name for name, _ in connected(e, "internet"))


def packet_takers(e: Env) -> dict[str, set[str]]:
    """For each part of the program, and the parts it holds (two levels down), the public methods
    that have a parameter that is a Packet."""
    found: dict[str, set[str]] = {}
    seen: set[int] = set()

    def walk(label: str, part: object, depth: int) -> None:
        if id(part) in seen or not type(part).__module__.startswith("neoaprs") or depth > 2:
            return
        seen.add(id(part))
        for name in dir(part):
            member = inspect.getattr_static(part, name, None)
            if name.startswith("_") or not inspect.isfunction(member):
                continue
            hints = inspect.signature(getattr(part, name)).parameters.values()
            if any(p.annotation is Packet or p.annotation == "Packet" for p in hints):
                found.setdefault(label, set()).add(name)
        for name, child in vars(part).items() if hasattr(part, "__dict__") else []:
            walk(f"{label}.{name}", child, depth + 1)

    for name, part in parts_of(e).items():
        walk(name, part, 0)
    return found


# what takes a packet, by where it is in Services; a part added later that takes one is not in this
# table and fails the test below until it is put in it, with a test of its own in
# tests/test_internet_services.py
TAKERS = {
    # SEEN_BY_ALL
    "packetlog": {"append"},
    "stationbook": {"take"},
    "weatherlog": {"take"},
    # ON_AIR_ONLY: messaging and what it hands the packet to
    # (from_internet: only a listed service's message or ack to us, while it carries ours; the inbox decides)
    "messaging": {"on_packet", "echoed", "from_internet"},
    "messaging.inbox": {"on_packet"},
    "messaging.delivery": {"heard"},
    "queries": {"on_packet"},
    "qruask": {"on_packet", "answers"},
    "generalask": {"on_packet"},
    "ownobjects": {"on_packet"},
    "igate": {"on_packet"},
    "pskreporter": {"on_packet"},
    "digipeater": {"on_packet"},
    # (the rows between two radios and a slow radio's repeats, handed the packet by the digipeater)
    "digipeater.passer": {"on_packet", "sent_on", "offer_repeat"},
    # (the gateway's messages, acks and retries, handed a packet by the passer once it is of the air)
    "digipeater.passer.relay": {"heard", "back", "again", "way_back"},
    # (the filters and the repeating log, handed a packet only once it asked for the digipeater or a gateway)
    "digipeater.filters": {"check", "sent"},
    "digipeater.teller": {"repeated", "passed", "filtered"},
    # (handed a message by the inbox)
    "qru": {"heard"},
    "bulletins": {"heard"},
    # (the choice of the radio to answer a packet on, neoaprs/radioregistry.py: it sends nothing
    # itself, and is asked only for a packet of the air)
    "radios": {"for_packet"},
}


def test_every_part_that_takes_a_packet_is_known_and_the_ones_that_act_refuse_what_is_from_the_internet(
    tmp_path: Path,
) -> None:
    e = Env(tmp_path, radio=False)
    found = packet_takers(e)
    assert found == TAKERS, (
        "a part takes a packet that this test does not know: the gate must say who sees an internet packet"
    )
    assert set(TAKERS) - set(SEEN_BY_ALL) >= set(ON_AIR_ONLY)
    for part in TAKERS:
        for method in TAKERS[part]:
            if part in SEEN_BY_ALL:
                continue
            source = inspect.getsource(getattr(_resolve(e, part), method))
            assert (
                "on_air" in source
                or "GATEABLE" in source
                or "inbox.on_packet" in source
                or "self.delivery.heard" in source
            ), f"{part}.{method} does not look at Packet.on_air or GATEABLE"


def _resolve(e: Env, label: str) -> Any:
    first, *rest = label.split(".")
    part = getattr(e.ctl, first)
    for name in rest:
        part = getattr(part, name)
    return part


def test_the_connection_to_aprs_is_has_one_outlet_for_what_it_reads_and_it_is_the_gate(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False)
    assert e.ctl.aprsis.heard._handlers == [e.ctl.hear_internet], (
        "what the connection reads goes to the one gate and to nothing else"
    )
    assert all(
        owner(e, h) != "aprsis"
        for h in [*e.ctl.radio_packet._handlers, *e.tnc.packet._handlers, *e.hf.packet._handlers]
    ), "(and nothing of the connection is connected to the radios' signal, or to a radio's line)"
    readers = [
        (name, value) for name, value in vars(e.ctl.aprsis).items() if hasattr(value, "emit") and name != "heard"
    ]
    assert [name for name, _ in readers] == ["state_changed", "changed", "written"], (
        "the connection's other signals carry no packet"
    )
    assert e.ctl.aprsis.written._handlers == [e.ctl.igate.written], "what it wrote goes to the list of sent lines alone"
    taken = packet_takers(e)
    assert "aprsis" not in taken, (
        "(no method of the connection takes a packet: it only makes them, from the lines of the server)"
    )


def test_a_packet_from_the_internet_is_one_line_of_the_log_at_debug_and_one_of_the_radio_at_info(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    e = Env(tmp_path, radio=False)
    e.ctl.config = replace(e.ctl.config, igate_enabled=True)
    with caplog.at_level(logging.DEBUG, logger="neoaprs.packets"):
        packet = from_internet("OH2ABC", POSITION, e.now())
        e.ctl.hear_internet(packet)
        e.tnc.packet.emit(replace(packet, via="rf"))
    levels = [
        (r.levelno, r.getMessage().startswith("internet ")) for r in caplog.records if r.name == "neoaprs.packets"
    ]
    assert levels == [(logging.DEBUG, True), (logging.INFO, False)]


def test_hear_internet_takes_a_packet_from_the_internet_only(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False)
    e.ctl.config = replace(e.ctl.config, igate_enabled=True)
    taken: list[Packet] = []
    e.ctl.internet_packet.connect(taken.append)
    packet = from_internet("OH2ABC", POSITION, e.now())
    e.ctl.hear_internet(packet)
    assert taken == [packet] and packet.via == IS
    with pytest.raises(ValueError, match="only a packet received from the internet"):
        e.ctl.hear_internet(replace(packet, via="rf"))
    assert taken == [packet]


def test_hear_internet_keeps_nothing_while_the_internet_s_stations_are_not_shown(tmp_path: Path) -> None:
    e = Env(tmp_path, radio=False)
    e.ctl.config = replace(e.ctl.config, igate_enabled=False, igate_gate=True, station_call="OH2GBA")
    taken: list[Packet] = []
    e.ctl.internet_packet.connect(taken.append)
    e.ctl.hear_internet(from_internet("OH2ABC", POSITION, e.now()))
    e.ctl.hear_internet(from_internet("OH2ABC", message_info(e.ctl.config.station_call, "Moi!", "12"), e.now()))
    assert taken == [] and e.ctl.stationbook.get("OH2ABC") is None
    with pytest.raises(ValueError, match="only a packet received from the internet"):
        e.ctl.hear_internet(replace(from_internet("OH2ABC", POSITION, e.now()), via="rf"))


def test_a_packet_from_the_internet_that_is_handed_to_the_radios_signal_is_refused_by_every_part_that_acts(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    e = Env(tmp_path, radio=False)
    reached: list[str] = []
    for handler in e.ctl.radio_packet._handlers:
        if isinstance(handler, AirOnly):
            name = owner(e, handler)
            handler.handler = lambda packet, name=name: reached.append(name)  # type: ignore[misc]
    packet = from_internet("OH2ABC", POSITION, e.now())
    with caplog.at_level(logging.WARNING, logger="neoaprs.wiring"):
        # (through the line of either radio: both go by the one signal and its locks)
        e.tnc.packet.emit(packet)
        e.hf.packet.emit(packet)
    assert reached == [], "no part that acts saw it"
    assert [h.refused for h in e.ctl.radio_packet._handlers if isinstance(h, AirOnly)] == [2] * len(ON_AIR_ONLY)
    assert len([r for r in caplog.records if "from the internet was handed" in r.getMessage()]) == len(ON_AIR_ONLY), (
        "said once for each"
    )
    e.tnc.packet.emit(replace(packet, via="rf"))
    assert reached == list(ON_AIR_ONLY), "a packet of the radio reaches them, in order"
    assert e.ctl.stationbook.get("OH2ABC") is not None, "the book took both"


async def test_a_whole_daemon_handed_packets_from_the_internet_that_ask_for_everything_transmits_nothing_and_keeps_what_it_may(
    tmp_path: Path,
) -> None:
    server = await fake_aprsis(verified=False)
    e = Env(tmp_path, settings={"digi/enabled": "wide", **SHOWN, "igate/server": server.address})
    await e.start()
    await e.until_usable()
    now = e.now()
    ours = e.ctl.config.station_call
    asks = [
        # a message to us: kept and acked if it were heard
        from_internet("OH2RDG-7", message_info(ours, "Moi!", "12"), now),
        # a query to us: answered if it were heard
        from_internet("OH2RDG-7", message_info(ours, "?APRSP"), now),
        from_internet("OH2RDG-7", message_info(ours, "?APRSD"), now),
        from_internet("OH2RDG-7", b"?APRS?", now),  # the general query
        # a bulletin: the message board is for the radio
        from_internet("OH2RDG-7", message_info("BLN1", "Road closed"), now),
        from_internet("OH2RDG-7", message_info("QRU", "INFO"), now),
        # a packet to be repeated by the fill-in digipeater
        from_internet("OH2RDG-7", b"!6010.00N/02456.00E-repeat me", now, path="WIDE1-1,qAR,OH2RDK-1"),
    ]
    for packet in asks:
        e.ctl.hear_internet(packet)
    e.ctl.hear_internet(from_internet("N0WX", b"_10090556c220s004g005t077r000p000P000h50b09720", now))
    await e.settled()
    await idle_for(0.3)
    assert await e.heard(1, timeout_sec=0.3) == b"", "nothing was transmitted: no ack, no answer, no repeat"
    assert e.ctl.messaging.records() == [] and e.ctl.bulletins.records() == []
    assert len(e.ctl.digipeater._seen) == 0 and e.ctl.queries._general_until == {}
    book = e.ctl.stationbook.get("OH2RDG-7")
    assert book is not None and (
        book.heard_is,
        book.heard_rf,
        book.heard_rf_gated,
        book.internet_only,
        book.can_message,
    ) == (len(asks), 0, 0, True, False)
    assert len(await e.packets()) == len(asks) + 1 and {p.via for p in await e.packets()} == {IS}, (
        "the packet log kept them all, as from the internet"
    )
    assert await e.ctl.weatherlog.latest("N0WX") is not None, "the weather log took the observation"
    assert e.ctl.aloha.radius_km is None and e.ctl.stationbook.me is not None
    # the same packets on the radio are what they would have been: the control that shows the test
    # could see a transmission
    e.feed(on_air("OH2RDG-7", message_info(ours, "Moi!", "12"), path=""))
    [ack] = await said(e, 1)
    assert ack.info.startswith(b":OH2RDG-7 :ack12")
    await e.stop()


@pytest.mark.parametrize("gate", [True, False])
async def test_a_whole_daemon_whose_connection_reads_packets_that_ask_for_everything_transmits_nothing_and_keeps_what_it_may(
    tmp_path: Path, gate: bool
) -> None:
    server = await fake_aprsis(verified=gate)
    e = Env(
        tmp_path,
        settings={
            "digi/enabled": "wide",
            "igate/enabled": "true",
            "igate/gate": str(gate).lower(),
            "igate/server": server.address,
        },
    )
    await e.start()
    await e.until_usable()
    await until(lambda: e.ctl.igate.state == ("connected" if gate else "listening"))
    ours = e.ctl.config.station_call
    path = "TCPIP*,qAC,T2TEST"
    asks = [
        # a message to us: kept and acked if it were heard
        (message_info(ours, "Moi!", "12"), path),
        # a query to us: answered if it were heard
        (message_info(ours, "?APRSP"), path),
        (message_info(ours, "?APRSD"), path),
        (b"?APRS?", path),  # the general query
        # a bulletin: the message board is for the radio
        (message_info("BLN1", "Road closed"), path),
        (message_info("QRU", "INFO"), path),
        # a packet to be repeated by the fill-in digipeater
        (b"!6010.00N/02456.00E-repeat me", "WIDE1-1,qAR,OH2RDK-1"),
    ]
    for info, via in asks:
        server.send(f"OH2RDG-7>APRS,{via}:".encode() + info)
    server.send(b"N0WX>APRS,TCPIP*,qAC,T2TEST:_10090556c220s004g005t077r000p000P000h50b09720")
    await until(lambda: e.ctl.aprsis.read == len(asks) + 1)
    await e.settled()
    await idle_for(0.3)
    assert await e.heard(1, timeout_sec=0.3) == b"", "nothing was transmitted: no ack, no answer, no repeat"
    assert e.ctl.messaging.records() == [] and e.ctl.bulletins.records() == []
    assert len(e.ctl.digipeater._seen) == 0 and e.ctl.queries._general_until == {}
    book = e.ctl.stationbook.get("OH2RDG-7")
    assert book is not None and (book.heard_is, book.heard_rf, book.internet_only, book.can_message) == (
        len(asks),
        0,
        True,
        False,
    )
    assert {p.via for p in await e.packets()} == {IS}, "the packet log kept them all, as from the internet"
    assert await e.ctl.weatherlog.latest("N0WX") is not None
    assert e.ctl.igate.gated == 0 and not e.ctl.igate.dropped, "none of it reached the iGate"
    assert [line for line in server.packets if not line.startswith(f"{ours}>")] == [], (
        "and nothing of it went back to the server"
    )
    await e.stop()


async def test_the_page_is_told_the_packets_from_the_internet_and_the_stations_they_make(tmp_path: Path) -> None:
    server = await fake_aprsis()
    e = Env(
        tmp_path,
        web=True,
        settings={"igate/enabled": "true", "igate/server": server.address, "igate/gate": "true"},
    )
    await e.start()
    page = await e.ws()
    await page.until(lambda: "packets" in page.topics and "stations" in page.topics)
    e.ctl.hear_internet(from_internet("OH2ABC", POSITION, e.now()))
    await until(lambda: len(page.topics["packets"]) == 1 and "OH2ABC" in page.topics["stations"])
    [row] = page.topics["packets"].values()
    assert (row["via"], row["gate"], row["route"], row["path"], row["source"]) == (
        "is",
        "",
        "",
        ["TCPIP*", "qAC", "T2FINLAND"],
        "OH2ABC",
    )
    station = page.topics["stations"]["OH2ABC"]
    assert (
        station["heard_is"],
        station["heard_rf"],
        station["heard_rf_gated"],
        station["position_via"],
        station["can_message"],
        station["last_route"],
    ) == (1, 0, 0, "is", False, "")
    await e.stop()


async def test_a_restart_finds_the_stations_by_channel_and_the_routes_only_of_the_radio(tmp_path: Path) -> None:
    server = await fake_aprsis(verified=False)
    first = Env(tmp_path, settings={**SHOWN, "igate/server": server.address})
    await first.start()
    await first.play()
    first.ctl.hear_internet(from_internet("OH2RDG", b">also on the net", first.now()))
    first.ctl.hear_internet(from_internet("OH2NET", POSITION, first.now()))
    await first.settled()
    await first.stop()
    second = Env(tmp_path)
    await second.start()
    book = second.ctl.stationbook
    rdg, net = book.get("OH2RDG"), book.get("OH2NET")
    assert rdg is not None and net is not None
    assert (
        rdg.heard_rf,
        rdg.heard_is,
        rdg.internet_only,
        rdg.last_is_at is not None,
        rdg.last_rf_at is not None,
        rdg.position_via,
    ) == (1, 1, False, True, True, "rf")
    assert (
        net.heard_rf,
        net.heard_is,
        net.internet_only,
        net.position_via,
        net.can_message,
        net.deliveries.by_route,
        net.last_path,
    ) == (0, 1, True, "is", False, {}, ())
    assert rdg.deliveries.direct + sum(rdg.deliveries.by_route.values()) == 1, (
        "the routes were counted again from the packets of the radio; the one of the internet is none"
    )
    assert len([p for p in await second.packets() if p.via == IS]) == 2
    await second.stop()


async def test_the_dummy_radio_with_the_igate_on_marks_everything_dummy_works_for_messaging_and_puts_nothing_on_the_internet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dummyline, "TICK_SEC", 0.01)
    server = await fake_aprsis()
    settings = {
        "tnc/profile": "dummy",
        "station/lat": "60.2231",
        "station/lon": "24.7152",
        "igate/enabled": "true",
        "igate/server": server.address,
        "igate/gate": "true",
    }
    e = await quick_start(tmp_path, messaging=True, unpaced=True, radio=False, settings=settings)
    await until(lambda: e.ctl.igate.state == "connected")
    assert e.tnc.is_dummy and not hasattr(e.tnc, "dummy"), (
        "the profile is the one source of truth: the Tnc has no flag of its own"
    )
    ours = e.ctl.config.station_call
    record = await e.ctl.messaging.send("Q1ABC", "Hello")
    for _ in range(300):
        e.now.advance(2)  # type: ignore[attr-defined]
        await idle_for(0.02)
        answered = [r for r in e.ctl.messaging.records() if r.direction == "in" and r.from_call == "Q1ABC"]
        if len([x for x in e.ctl.stationbook.stations() if x.call != ours]) >= 8 and answered:
            break
    sent = e.ctl.messaging.get(record.id)
    assert sent is not None and sent.acked_at is not None, "the dummy station acknowledged the message"
    assert [r.text for r in answered] == ["Hello from the dummy radio"], "and answered it"
    stations = [s for s in e.ctl.stationbook.stations() if s.call != ours]
    sender = lambda s: s.reported_by if s.kind != "station" else s.call  # noqa: E731  (an object has a name of its own; its sender is a made-up Q-call)
    assert len(stations) >= 8 and all(
        sender(s).startswith("Q")
        and s.heard_dummy > 0
        and (s.heard_rf, s.heard_rf_gated, s.heard_is) == (0, 0, 0)
        and not s.internet_only
        for s in stations
    )
    assert all(s.position_via in (None, "dummy") for s in stations)
    packets = await e.packets()
    assert {p.via for p in packets} == {"dummy"} and {p.direction for p in packets} == {"in", "out"}, (
        "what the Dummy radio hears and what is sent to it are all its own"
    )
    assert all(p.via not in GATEABLE for p in packets)
    assert e.ctl.igate.gated == 0 and e.ctl.igate.dropped["not_air"] > 0, "every packet was counted as not from the air"
    await idle_for(0.2)
    assert server.packets == [], f"nothing of the Dummy radio, not even our position, reached APRS-IS: {server.packets}"
    await e.stop()
    again = Env(tmp_path, radio=False)
    await again.start(connected=False)
    back = again.ctl.stationbook.get("Q1ABC")
    assert back is not None and back.heard_dummy > 0 and back.heard_rf == 0
    await again.stop()


def test_what_may_be_gated_is_what_was_on_the_air_and_nothing_made_up_or_from_the_internet() -> None:
    assert GATEABLE == {"rf", "rf-gated"} and not GATEABLE & {"is", "dummy"}
    assert "is" in VIAS and "dummy" in VIAS and set(VIAS) - GATEABLE == {"is", "dummy"}
