"""Stations that run NeoAPRS (neoaprs/device.runs_neoaprs, the station book and the station row): known by the
destination call of their own packets, the inner one of a third-party packet; the newest packet that says
decides, an object is never one, our own station always is, and the mark is kept across a restart."""

from dataclasses import replace
from datetime import timedelta

from neoaprs import NEO_TOCALLS, TOCALL
from neoaprs.packet import ObjectReport, ThirdParty
from neoaprs.packetlog import station_of, station_row
from neoaprs.station import Station
from neoaprs.stationbook import StationBook
from neoaprs.web.views import station_row as wire_row
from tests.test_stationbook import T0, packet, position


def sent(destination: str, source: str = "OH2AAA-9", decoded: object = None, minutes: int = 0) -> object:
    return replace(
        packet(position() if decoded is None else decoded, source=source, at=T0 + timedelta(minutes=minutes)),
        destination=destination,
    )


def test_the_tocall_is_neoaprs_own_and_the_only_one_today() -> None:
    assert NEO_TOCALLS == (TOCALL,) == ("APZNEO",)


def test_a_station_whose_packets_carry_the_tocall_runs_neoaprs_and_another_does_not() -> None:
    book = StationBook(clock=lambda: T0)
    book.take(sent("APZNEO"))  # type: ignore[arg-type]
    book.take(sent("APDW18", source="OH2BBB"))  # type: ignore[arg-type]
    book.take(sent("APZNEO-0", source="OH2CCC"))  # type: ignore[arg-type]
    assert [book.get(c).neo for c in ("OH2AAA-9", "OH2BBB", "OH2CCC")] == [True, False, True]  # type: ignore[union-attr]


def test_the_newest_packet_decides_and_a_station_that_changes_program_loses_the_mark() -> None:
    book = StationBook(clock=lambda: T0)
    book.take(sent("APZNEO"))  # type: ignore[arg-type]
    book.take(sent("APDR16", minutes=1))  # type: ignore[arg-type]
    assert book.get("OH2AAA-9").neo is False  # type: ignore[union-attr]
    book.take(sent("APZNEO", minutes=2))  # type: ignore[arg-type]
    assert book.get("OH2AAA-9").neo is True  # type: ignore[union-attr]


def test_a_mic_e_position_says_nothing_its_destination_is_its_latitude() -> None:
    book = StationBook(clock=lambda: T0)
    book.take(sent("APZNEO"))  # type: ignore[arg-type]
    mic_e = replace(sent("S32U6T", minutes=1), info=b'`(_fn"Oj/]')  # type: ignore[type-var]
    book.take(mic_e)  # type: ignore[arg-type]
    assert book.get("OH2AAA-9").neo is True  # type: ignore[union-attr]


def test_for_a_third_party_packet_the_inner_destination_counts_not_the_igate_one() -> None:
    book = StationBook(clock=lambda: T0)
    inner = ThirdParty("OH2DDD", "APZNEO", ("TCPIP", "OH2GW*"))
    book.take(replace(sent("APDW18", source="OH2GW"), third_party=inner, via="rf-gated"))  # type: ignore[type-var,arg-type]
    assert book.get("OH2DDD").neo is True  # type: ignore[union-attr]
    outer = ThirdParty("OH2EEE", "APDR16", ())
    book.take(replace(sent("APZNEO", source="OH2GW2"), third_party=outer, via="rf-gated"))  # type: ignore[type-var,arg-type]
    assert book.get("OH2EEE").neo is False  # type: ignore[union-attr]


def test_an_object_is_never_neo_its_sender_is() -> None:
    book = StationBook(clock=lambda: T0)
    book.take(sent("APZNEO", decoded=ObjectReport("MARK", True, position())))  # type: ignore[arg-type]
    assert book.get("MARK").neo is False and book.get("OH2AAA-9").neo is True  # type: ignore[union-attr]


def test_our_own_station_is_neo_on_the_wire() -> None:
    book = StationBook(clock=lambda: T0)
    me = book.set_me("OH2GBA", 60.17, 24.94)
    book.take(sent("APDW18", source="OH2BBB"))  # type: ignore[arg-type]
    assert wire_row(book, me)["neo"] is True
    assert wire_row(book, book.get("OH2BBB"))["neo"] is False  # type: ignore[arg-type]


def test_the_mark_is_kept_with_the_station_and_found_again_from_the_stored_packets() -> None:
    assert station_of(station_row(Station("OH2AAA", first_heard=T0, last_heard=T0, neo=True))).neo is True
    assert station_of(station_row(Station("OH2AAA", first_heard=T0, last_heard=T0))).neo is False
    fresh = StationBook(clock=lambda: T0)
    fresh.seed([Station("OH2AAA-9", first_heard=T0, last_heard=T0)])
    fresh.seed_details([sent("APZNEO", minutes=1), sent("APDW18")])  # type: ignore[list-item]
    assert fresh.get("OH2AAA-9").neo is True, "newest first: the newest says NeoAPRS"  # type: ignore[union-attr]
