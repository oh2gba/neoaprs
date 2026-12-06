"""The pure rules of passing a packet between two radios (neoaprs/crossrule.py): the request and its
step, what is never passed, the slow radios and the reply paths."""

from datetime import datetime, timezone

import pytest

from neoaprs import ax25
from neoaprs.crossrule import (
    back_path,
    came_by,
    cross,
    first_unused,
    message_id,
    not_to_pass,
    reply_path,
    retraced,
    shortened,
    slow_channel,
    spliced,
    way_back,
)
from neoaprs.packet import Packet
from neoaprs.radiotypes import TYPES
from neoaprs.tncmode import packet_of
from tests.support.air import ack_info, message_info, reject_info

PAIR = ("OH2GBA", 12)
STATION = "OH3ABC-9"
OURS = {("OH2GBA", 0), PAIR}
NOW = datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc)
POSITION = b"!6010.20N/02456.40E-test"


def frame(path: str, source: str = "OH2XYZ", info: bytes = POSITION, destination: str = "APRS") -> ax25.Frame:
    return ax25.Frame(
        ax25.Address.parse(destination),
        ax25.Address.parse(source),
        tuple(ax25.Address.parse(p) for p in path.split(",") if p),
        info=info,
    )


def packet_for(info: bytes, path: str = "OH2GBA-12", source: str = "OH2XYZ", dummy: bool = False) -> Packet:
    f = frame(path, source, info)
    return packet_of("in", ax25.encode(f), f, NOW, dummy=dummy)


def text_of(f: ax25.Frame | None) -> str | None:
    return None if f is None else f.path_text


def test_a_path_whose_first_unused_hop_is_the_pair_call_is_a_request_with_that_hop_marked_used() -> None:
    assert text_of(cross(frame("OH2GBA-12"), PAIR, OURS)) == "OH2GBA-12*"
    assert text_of(cross(frame("OH2GBA-12,WIDE2-1"), PAIR, OURS)) == "OH2GBA-12*,WIDE2-1"


def test_the_hop_is_marked_where_it_stands_after_used_hops_and_nothing_else_changes() -> None:
    f = frame("OH2RCH-2*,OH2GBA-12,WIDE2-1,OH2ABC-1")
    out = cross(f, PAIR, OURS)
    assert out is not None
    assert [str(a) for a in out.path] == ["OH2RCH-2*", "OH2GBA-12*", "WIDE2-1", "OH2ABC-1"]
    assert (out.source, out.destination, out.info, out.control, out.pid) == (
        f.source,
        f.destination,
        f.info,
        f.control,
        f.pid,
    )


@pytest.mark.parametrize(
    "path",
    [
        "WIDE1-1",
        "WIDE1-1,WIDE2-1",
        "OH2GBA",
        "OH2GBA-11",
        "OH2GBA-13",
        "OH2RCH-2*",
        "",
        "OH2GBA-12*",
    ],
)
def test_a_path_without_the_call_unused_is_no_request(path: str) -> None:
    assert cross(frame(path), PAIR, OURS) is None


def test_the_call_further_on_crosses_and_the_hops_before_it_are_marked_used() -> None:
    out = cross(frame("WIDE2-2,OH2GBA-12,RFONLY"), PAIR, OURS)
    assert out is not None
    assert [str(a) for a in out.path] == ["WIDE2-2*", "OH2GBA-12*", "RFONLY"]


def test_the_ssid_of_the_call_must_match_exactly() -> None:
    assert cross(frame("OH2GBA-12"), ("OH2GBA", 11), OURS) is None
    assert text_of(cross(frame("OH2GBA-11"), ("OH2GBA", 11), OURS)) == "OH2GBA-11*"


def test_a_source_that_is_one_of_our_calls_is_never_passed() -> None:
    assert cross(frame("OH2GBA-12", source="OH2GBA"), PAIR, OURS) is None
    assert cross(frame("OH2GBA-12", source="OH2GBA-12"), PAIR, OURS) is None
    assert cross(frame("OH2GBA-12", source="OH2GBA-1"), PAIR, OURS) is not None


def test_a_path_that_shows_the_pair_call_used_already_is_not_passed_again() -> None:
    assert cross(frame("OH2GBA-12*,OH2GBA-12"), PAIR, OURS) is None
    assert cross(frame("OH2GBA-12*,OH2GBA-13"), ("OH2GBA", 13), OURS) is not None


def test_a_path_with_tcpip_or_tcpxx_anywhere_is_not_passed() -> None:
    assert cross(frame("OH2GBA-12,TCPIP"), PAIR, OURS) is None
    assert cross(frame("TCPXX*,OH2GBA-12"), PAIR, OURS) is None


def test_a_frame_that_is_not_a_ui_frame_is_no_request() -> None:
    f = frame("OH2GBA-12")
    assert cross(ax25.Frame(f.destination, f.source, f.path, control=0x01, info=f.info), PAIR, OURS) is None


def test_the_first_unused_hop_is_found_wherever_it_stands() -> None:
    assert first_unused(frame("A*,B*,C,D*")) == 2
    assert first_unused(frame("A*,B*")) is None
    assert first_unused(frame("")) is None


def test_the_bytes_sent_again_are_the_heard_ones_with_only_the_path_changed() -> None:
    heard = frame("OH2GBA-12,WIDE2-1")
    raw = ax25.encode(heard)
    out = cross(heard, PAIR, OURS)
    assert out is not None
    assert spliced(raw, heard, out) == ax25.encode(out)
    assert spliced(raw, heard, out)[: 2 * ax25.ADDRESS_LEN] == raw[: 2 * ax25.ADDRESS_LEN]


def test_a_third_party_packet_is_never_passed_a_dummy_radios_too() -> None:
    info = b"}OH2XYZ>APRS,TCPIP,OH7JHF-1*::OH2ABC   :hi{12"
    assert not_to_pass(packet_for(info, source="OH7JHF-1"), {"OH2GBA"}, False)
    assert not_to_pass(packet_for(info, source="OH7JHF-1", dummy=True), {"OH2GBA"}, False)


def test_a_general_query_is_never_passed() -> None:
    assert not_to_pass(packet_for(b"?APRS?"), {"OH2GBA"}, False)
    assert not_to_pass(packet_for(b"?IGATE?"), {"OH2GBA"}, True)


def test_a_message_to_one_of_our_calls_is_never_passed_whatever_it_is() -> None:
    ours = {"OH2GBA", "OH2GBA-12"}
    assert not_to_pass(packet_for(message_info("OH2GBA", "hi", "1")), ours, False)
    assert not_to_pass(packet_for(message_info("OH2GBA-12", "hi", "1")), ours, False)
    assert not_to_pass(packet_for(ack_info("OH2GBA-12", "1")), ours, False)
    assert not_to_pass(packet_for(reject_info("OH2GBA", "1")), ours, False)
    assert not_to_pass(packet_for(message_info("OH2GBA-12", "?APRSP")), ours, False)


def test_a_message_to_another_station_and_a_position_are_passed() -> None:
    ours = {"OH2GBA", "OH2GBA-12"}
    assert not not_to_pass(packet_for(message_info("OH2ABC-9", "hi", "1")), ours, True)
    assert not not_to_pass(packet_for(ack_info("OH2ABC-9", "1")), ours, True)
    assert not not_to_pass(packet_for(POSITION), ours, True)


def test_a_directed_query_is_refused_onto_a_slow_radio_and_passes_onto_any_other() -> None:
    query = packet_for(message_info("OH2ABC-9", "?APRSP"))
    assert not_to_pass(query, {"OH2GBA"}, True)
    assert not not_to_pass(query, {"OH2GBA"}, False)


def test_the_id_of_a_message_to_a_station_is_what_an_ack_can_answer() -> None:
    assert message_id(packet_for(message_info("OH2ABC-9", "hi", "17"))) == "17"
    assert message_id(packet_for(message_info("OH2ABC-9", "hi"))) is None
    assert message_id(packet_for(ack_info("OH2ABC-9", "17"))) is None
    assert message_id(packet_for(reject_info("OH2ABC-9", "17"))) is None
    assert message_id(packet_for(message_info("OH2ABC-9", "PARM.a,b", "17"))) is None
    assert message_id(packet_for(message_info("BLN1", "storm", "17"))) is None
    assert message_id(packet_for(message_info("CQ", "hello", "17"))) is None
    assert message_id(packet_for(POSITION)) is None


@pytest.mark.parametrize("rtype", TYPES, ids=lambda t: t.key)
def test_the_slow_channels_are_the_types_that_pause_before_a_retry(rtype) -> None:
    assert slow_channel(rtype.limits) == (rtype.kind in ("hf", "lora") or rtype.band == "hf")


def test_the_sound_card_and_the_fm_types_are_fast_and_mercury_is_slow() -> None:
    by_key = {t.key: t for t in TYPES}
    assert not slow_channel(by_key["kiss"].limits)
    assert not slow_channel(by_key["dummy"].limits)
    assert slow_channel(by_key["mercury"].limits)
    assert slow_channel(by_key["dummy-hf"].limits)
    assert [t.key for t in TYPES if t.driver == "direwolf" and slow_channel(t.limits)] == ["direwolf-300"]


@pytest.mark.parametrize(
    "last, reply",
    [
        (("OH2GBA-12*",), ("OH2GBA-12",)),
        (("OH2RCH-2*", "OH2GBA-12*"), ("OH2GBA-12", "OH2RCH-2")),
        (("WIDE1*", "OH2GBA-12*"), ("OH2GBA-12", "WIDE2-1")),
        (("OH2GBA*", "OH2GBA-12*"), ("OH2GBA-12", "OH2GBA")),
        (("OH2GBA-2*", "OH2GBA-12*"), ("OH2GBA-12", "OH2GBA-2")),
        (("OH2RCH-2*", "OH2GBA*", "OH2GBA-12*"), ("OH2GBA-12", "OH2GBA", "OH2RCH-2")),
        (("OH2GBA*", "OH2RCH-2*", "OH2GBA-12*"), ("OH2GBA-12", "OH2RCH-2", "OH2GBA")),
        ((), ()),
        (("WIDE1*",), ()),
        (("OH2RCH-2*", "WIDE2-1*"), ()),
        (("OH2GBA-12*", "OH2ABC-3"), ("OH2GBA-12",)),
        (("OH2RCH-2", "OH2GBA-12*"), ("OH2GBA-12", "OH2RCH-2")),
        (("OH2GBA", "OH2GBA-12*"), ("OH2GBA-12", "OH2GBA")),
        (("WIDE1", "OH2GBA-12*"), ("OH2GBA-12", "WIDE2-1")),
        (("OH2RDK-7", "OH2RCH-2", "OH2GBA-15*", "RFONLY"), ("OH2GBA-15", "OH2RCH-2", "OH2RDK-7")),
        (("OH2RCH-2*", "OH2ABC-1*", "OH2GBA-12*"), ("OH2GBA-12", "WIDE2-1")),
    ],
)
def test_the_reply_path_goes_back_through_the_gateway_and_the_digipeaters_the_packet_came_by(
    last: tuple[str, ...], reply: tuple[str, ...]
) -> None:
    assert reply_path(last, {"OH2ABC", "OH2ABC-1"}, STATION) == reply


def test_after_two_pair_calls_in_turn_the_reply_crosses_both_again() -> None:
    assert reply_path(("OH2GBA-11*", "OH2GBA-12*"), {"OH2ABC"}, STATION) == ("OH2GBA-12", "OH2GBA-11")


def test_a_last_used_hop_that_is_one_of_our_own_calls_gives_no_reply_path() -> None:
    assert reply_path(("OH2RCH-2*", "OH2ABC-1*"), {"OH2ABC", "OH2ABC-1"}, STATION) == ()


def test_a_way_back_longer_than_a_path_may_be_with_rfonly_falls_back_to_the_gateway_and_one_wide_hop() -> None:
    came = tuple(f"OH2RC{n}-2*" for n in range(6))
    assert reply_path((*came, "OH2GBA-12*"), {"OH2ABC"}, STATION) == (
        "OH2GBA-12",
        *(f"OH2RC{n}-2" for n in reversed(range(6))),
    )
    longer = (*came, "OH2RC6-2*", "OH2GBA-12*")
    assert reply_path(longer, {"OH2ABC"}, STATION) == ("OH2GBA-12", "WIDE2-1"), "eight hops leave no room for RFONLY"


@pytest.mark.parametrize(
    "path, short",
    [
        (("OH2GBA-15", "OH2RCH-2", "OH2RDK-7"), ("OH2GBA-15", "WIDE2-1")),
        (("OH2GBA-15", "OH2RCH-2", "OH2RDK-7", "RFONLY"), ("OH2GBA-15", "WIDE2-1", "RFONLY")),
        (("OH2GBA-15", "OH2RCH-2", "WIDE2-1"), ("OH2GBA-15", "WIDE2-1")),
        (("OH2GBA-15", "OH2RCH-2"), None),
        (("OH2GBA-15", "WIDE2-1", "RFONLY"), None),
        (("OH2GBA-15",), None),
        ((), None),
    ],
)
def test_a_reply_path_of_more_than_two_hops_has_the_gateway_and_one_wide_hop_as_its_shorter_form(
    path: tuple[str, ...], short: tuple[str, ...] | None
) -> None:
    assert shortened(path) == short


def test_the_hops_used_stay_the_call_is_marked_used_and_the_unused_are_dropped() -> None:
    path = frame("WIDE1*,OH2RCH-2*,WIDE2-1,OH2ABC-1").path
    assert [str(a) for a in back_path(path, PAIR)] == ["WIDE1*", "OH2RCH-2*", "OH2GBA-12*"]
    assert [str(a) for a in back_path(frame("WIDE1-1,WIDE2-1").path, PAIR)] == ["OH2GBA-12*"]


def test_a_gateway_that_is_no_call_gives_no_reply_path() -> None:
    assert reply_path(("OH2RCH-2*", "OH2GBA-99*"), {"OH2ABC"}, STATION) == ()


def test_the_way_a_frame_came_is_its_hops_before_the_first_unused_one() -> None:
    assert came_by(frame("OH2RDK-7*,OH2RCH-2*,OH2GBA-12,RFONLY")) == ("OH2RDK-7", "OH2RCH-2")
    assert came_by(frame("OH2GBA-12,WIDE2-1")) == ()
    assert came_by(frame("OH2RCH-2*")) == ("OH2RCH-2",), "every hop used"


@pytest.mark.parametrize(
    "path, sent",
    [
        ("OH2GBA-12*,WIDE2-1,RFONLY", "OH2GBA-12*,OH2RCH-2,OH2RDK-7,RFONLY"),
        ("OH2GBA-12*", "OH2GBA-12*,OH2RCH-2,OH2RDK-7"),
        ("OH2RCH-9*,OH2GBA-12*,WIDE1-1,WIDE2-2", "OH2RCH-9,OH2GBA-12*,OH2RCH-2,OH2RDK-7"),
        ("WIDE2-1,RFONLY", "OH2RCH-2,OH2RDK-7,RFONLY"),
        ("OH2GBA-12*,OH2RCH-3", None),
        ("OH2GBA-12*,WIDE2-1,OH2RCH-3", None),
    ],
)
def test_the_unused_aliases_after_the_last_used_hop_are_replaced_by_the_way_back(path: str, sent: str | None) -> None:
    out = retraced(frame(path), ("OH2RDK-7", "OH2RCH-2"), {"OH2GBA"}, STATION)
    assert (None if out is None else out.path_text) == sent
    if out is not None:
        assert [hop.repeated for hop in out.path[path.count("*") :]] == [False] * (len(out.path) - path.count("*"))


def test_a_way_back_is_cut_at_a_hop_of_ours_and_never_makes_a_path_longer_than_eight() -> None:
    out = retraced(frame("OH2GBA-12*,WIDE2-1"), ("OH2RDK-7", "OH2GBA-3", "OH2RCH-2"), {"OH2GBA-3"}, STATION)
    assert out is not None and out.path_text == "OH2GBA-12*,OH2RCH-2,WIDE2-1"
    seven = tuple(f"OH2RC{n}-2" for n in range(7))
    assert retraced(frame("OH2GBA-12*,NOGATE"), seven, set(), STATION) is None
    assert retraced(frame("OH2GBA-12*"), seven, set(), STATION) is not None


@pytest.mark.parametrize(
    "came, back",
    [
        (("OH2DPN-1",), ()),
        (("OH2DPN-1", "OH2RCH-2"), ("OH2RCH-2",)),
        (("OH2DPN", "OH2RCH-2"), ("OH2RCH-2", "OH2DPN")),
        (("OH2RCH-2", "OH2RDK-7", "OH2RCH-2"), ("OH2RCH-2", "OH2RDK-7")),
        (("OH2RDK-7", "OH2RCH-2", "OH2RCH-2"), ("OH2RCH-2", "OH2RDK-7")),
        (("OH2RCH-2", "OH2DPN-1", "OH2RCH-2"), ("OH2RCH-2",)),
    ],
    ids=["itself-alone", "itself-first", "no-ssid-a-digipeater", "repeated-apart", "repeated-in-turn", "both"],
)
def test_the_station_answered_is_never_a_hop_of_its_way_back_and_a_digipeater_is_on_it_once(
    came: tuple[str, ...], back: tuple[str, ...]
) -> None:
    assert way_back(came, {"OH2GBA"}, "OH2DPN-1") == back


def test_a_call_without_an_ssid_is_on_the_way_back_at_both_ends_of_a_gateway_by_the_station_call() -> None:
    assert reply_path(("OH2RDG*", "OH2RCH-2*", "OH2GBA*"), {"HG7WHD"}, "OH2GAX-2") == ("OH2GBA", "OH2RCH-2", "OH2RDG")
    out = retraced(frame("OH2GBA*,WIDE2-1"), ("OH2RDG", "OH2RCH-2"), {"OH2GBA"}, "OH2GAX-2")
    assert out is not None and out.path_text == "OH2GBA*,OH2RCH-2,OH2RDG"


def test_a_fill_in_digipeater_that_marks_its_own_call_used_is_answered_by_the_gateway_alone() -> None:
    assert reply_path(("OH2DPN-1*", "OH2GBA-15*"), {"OH2ABC"}, "OH2DPN-1") == ("OH2GBA-15",)
    out = retraced(frame("OH2GBA-12*,WIDE2-1"), ("OH2DPN-1", "OH2RCH-2", "OH2RCH-2"), {"OH2GBA"}, "OH2DPN-1")
    assert out is not None and out.path_text == "OH2GBA-12*,OH2RCH-2"


def test_neither_the_sender_nor_the_addressee_is_a_hop_of_a_way_back_or_a_reply_path() -> None:
    assert reply_path(("HG7WHD*",), {"OH2GBA"}, "HG7WHD") == (), "the station itself is no gateway to it"
    reply = ax25.Frame(
        ax25.Address("APZNEO"),
        ax25.Address("HG7WHD"),
        (ax25.Address("OH2GBA", 0, True), ax25.Address("WIDE2", 1)),
        info=b":OH2GAX-2 :yo{2",
    )
    out = retraced(reply, ("HG7WHD",), {"OH2GBA"}, "OH2GAX-2")
    assert out is not None and out.path_text == "OH2GBA*", "the sender of the reply is not its own hop"


@pytest.mark.parametrize("word", ["ID", "HAM", "CITY", "SS", "UHF", "LOCAL", "SGATE", "DIRECT", "K1", "N1", "CQ", "V1"])
def test_an_old_alias_or_a_word_is_no_digipeater_on_a_way_back_or_a_gateway(word: str) -> None:
    assert reply_path(("OH2RDG*", f"{word}*"), {"OH2GBA"}, STATION) == ()
    assert way_back(("OH2RDG", word), {"OH2GBA"}, STATION) == ("WIDE2-1",)
