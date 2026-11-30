"""A digipeater's kind (neoaprs/digikind.py, the station book and the station row): fill-in or wide, from its
own position's symbol and comment and from what it was heard to do with a path, the latter first and wide
once seen; kept with the station across a restart."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from neoaprs import aprsparse
from neoaprs.digikind import FILLIN, WIDE, beacon_kind, heard_kind
from neoaprs.packet import IS
from neoaprs.packetlog import PacketLog, station_of, station_row
from neoaprs.station import Station
from neoaprs.stationbook import DIGIS_KEPT, StationBook
from neoaprs.store import DB_NAME
from neoaprs.web.views import station_row as wire_row
from tests.support.clock import FixedClock
from tests.support.storedb import store_at
from tests.test_stationbook import T0, packet, position


# ---- its own beacon


@pytest.mark.parametrize(
    "table,comment,kind",
    [
        ("1", "", FILLIN),
        ("S", "", WIDE),
        ("W", "", WIDE),
        ("L", "", WIDE),
        ("S", "fill-in", WIDE),
        ("/", "Fill-in digi on the roof", FILLIN),
        ("\\", "fillin, WIDE1-1 only", FILLIN),
        ("/", "Fill-in WIDE1-1, use WIDE1-1,WIDE2-1", FILLIN),
        ("/", "WIDE1-1 digi", FILLIN),
        ("/", "W1 digi", FILLIN),
        ("/", "Wide area digipeater, also WIDE1-1", WIDE),
        ("/", "WIDEn-N digi", WIDE),
        ("/", "WIDE2-2 on the hill", WIDE),
        ("I", "APRS IGATE and DIGI", None),
        ("/", "digipeater", None),
        ("/", "W1AW", None),
    ],
)
def test_a_digipeater_symbol_says_its_kind_by_its_overlay_else_by_its_words(
    table: str, comment: str, kind: str | None
) -> None:
    assert beacon_kind(table, "#", comment) == kind


def test_another_symbol_says_no_kind_whatever_its_words() -> None:
    assert beacon_kind("/", "-", "fill-in WIDE1-1") is None
    assert beacon_kind("1", "&", "") is None, "an overlay on another symbol"
    assert beacon_kind("", "", "") is None


def test_a_beacon_of_the_capture_with_overlay_s_is_a_wide_digipeater() -> None:
    """W1JMA-10's position as an AnyTone heard it: `S#` and PHG."""
    decoded = aprsparse.parse(b"!4118.56NS07327.56W#PHG7240APRS IGATE and DIGI ", "W1JMA-10", "APDW18", T0)
    assert beacon_kind(decoded.symbol_table, decoded.symbol_code, decoded.comment) == WIDE  # type: ignore[union-attr]


# ---- what it was heard to do


@pytest.mark.parametrize(
    "path,found",
    [
        (("OH2RCH-2*", "WIDE2-1"), ("OH2RCH-2", FILLIN)),
        (("OH2RCH-2*", "WIDE1*", "WIDE2-1"), ("OH2RCH-2", FILLIN)),
        (("OH2RCH-2*", "WIDE2*"), ("OH2RCH-2", WIDE)),
        (("KB2KDC-1*", "KD2CIF-1*", "WIDE2*"), ("KD2CIF-1", WIDE)),
        (("OH2AAA-1*", "OH2RCH-2*"), ("OH2RCH-2", WIDE)),
        (("OH2AAA-1*", "OH2RCH-2*", "WIDE2-1"), ("OH2RCH-2", WIDE)),
        (("WIDE1*", "OH2RCH-2*"), ("OH2RCH-2", WIDE)),
        (("OH2RCH-2*", "TCPIP*", "qAR", "OH2GW"), None),
        (("OH2RCH-2*",), None),
        (("WIDE1-1", "WIDE2-1"), None),
        (("WIDE1*", "WIDE2-1"), None),
        (("OH2RCH-2*", "WIDE2-1*"), None),
        (("OH2RCH-2*", "RELAY*"), None),
        ((), None),
    ],
)
def test_the_digipeater_heard_and_what_it_did_come_from_the_path(
    path: tuple[str, ...], found: tuple[str, str] | None
) -> None:
    assert heard_kind(path) == found


# ---- the station book


def book_with(*calls: str) -> StationBook:
    book = StationBook(clock=lambda: T0)
    for call in calls:
        book.take(packet(position(), source=call, path=()))
    return book


def test_a_station_seen_only_replacing_wide1_1_is_a_fill_in_and_wide_once_seen_stays() -> None:
    book = book_with("OH2RCH-2")
    told: list[str] = []
    book.changed.connect(lambda s: told.append(s.call))
    book.take(packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2-1")))
    assert book.get("OH2RCH-2").digi == FILLIN and "OH2RCH-2" in told  # type: ignore[union-attr]
    book.take(packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2*")))
    assert book.get("OH2RCH-2").digi == WIDE  # type: ignore[union-attr]
    book.take(packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2-1")))
    assert book.get("OH2RCH-2").digi == WIDE, "wide once seen"  # type: ignore[union-attr]


def test_what_it_was_heard_to_do_beats_what_its_beacon_says() -> None:
    book = StationBook(clock=lambda: T0)
    book.take(packet(position(symbol_table="S", symbol_code="#"), source="OH2RCH-2", path=()))
    station = book.get("OH2RCH-2")
    assert station is not None and station.digi == WIDE, "its beacon"
    book.take(packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2-1")))
    assert station.digi == FILLIN


def test_a_station_no_digipeater_or_unknown_has_none_and_the_internet_says_nothing() -> None:
    book = book_with("OH2RCH-2", "OH2AAA")
    internet = packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2*", "qAR", "OH2GW"))
    book.take(replace(internet, via=IS))
    assert book.get("OH2RCH-2").digi is None and book.get("OH2AAA").digi is None  # type: ignore[union-attr]


def test_a_digipeater_heard_before_its_own_packet_has_its_kind_when_that_comes() -> None:
    book = StationBook(clock=lambda: T0)
    book.take(packet(position(), source="OH2AAA-9", path=("OH2AAA-1*", "OH2RCH-2*")))
    assert book.get("OH2RCH-2") is None
    book.take(packet(position(), source="OH2RCH-2", path=()))
    assert book.get("OH2RCH-2").digi == WIDE  # type: ignore[union-attr]


def test_the_digipeaters_waiting_for_their_own_packet_are_few() -> None:
    book = StationBook(clock=lambda: T0)
    for n in range(DIGIS_KEPT + 1):
        book.take(packet(position(), source="OH2AAA-9", path=(f"OH{n}A*", "WIDE2*")))
    book.take(packet(position(), source="OH0A", path=()))
    book.take(packet(position(), source=f"OH{DIGIS_KEPT}A", path=()))
    assert book.get("OH0A").digi is None and book.get(f"OH{DIGIS_KEPT}A").digi == WIDE  # type: ignore[union-attr]


def test_our_own_station_is_never_marked() -> None:
    book = StationBook(clock=lambda: T0)
    book.set_me("OH2GBA", 60.17, 24.94)
    book.take(packet(position(), source="OH2AAA-9", path=("OH2GBA*", "WIDE2*")))
    assert book.me is not None and book.me.digi_heard is None


def test_the_stored_packets_give_the_kind_at_the_start() -> None:
    book = book_with("OH2RCH-2")
    station = book.get("OH2RCH-2")
    assert station is not None
    fresh = StationBook(clock=lambda: T0)
    fresh.seed([Station("OH2RCH-2", first_heard=T0, last_heard=T0)])
    fresh.seed_details([packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2*"), at=T0 + timedelta(1))])
    assert fresh.get("OH2RCH-2").digi == WIDE  # type: ignore[union-attr]


# ---- kept and told


def test_the_kind_heard_is_kept_with_the_station_and_read_back() -> None:
    station = Station("OH2RCH-2", first_heard=T0, last_heard=T0, digi_heard=WIDE)
    assert station_of(station_row(station)).digi_heard == WIDE
    assert station_of(station_row(Station("OH2AAA", first_heard=T0, last_heard=T0))).digi_heard is None


def test_the_station_row_says_digi() -> None:
    book = book_with("OH2RCH-2", "OH2AAA")
    book.take(packet(position(), source="OH2AAA-9", path=("OH2RCH-2*", "WIDE2-1")))
    rows = {call: wire_row(book, book.get(call)) for call in ("OH2RCH-2", "OH2AAA")}  # type: ignore[arg-type]
    assert rows["OH2RCH-2"]["digi"] == "fillin" and rows["OH2AAA"]["digi"] is None


async def test_the_kind_survives_a_restart_of_the_store(tmp_path: Path) -> None:
    path = tmp_path / DB_NAME
    store = await store_at(path)
    log = PacketLog(store.db, FixedClock())
    log.save_station(Station("OH2RCH-2", first_heard=T0, last_heard=T0, digi_heard=FILLIN))
    await log.stations()  # written
    await store.db.close()
    again = await store_at(path)
    assert [s.digi for s in await PacketLog(again.db, FixedClock()).stations()] == [FILLIN]
