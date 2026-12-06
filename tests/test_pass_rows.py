"""The rows between two radios of a pair (neoaprs/services/passrows.py) through the Digipeater on
stub lines and a held clock: a packet whose first unused hop is the pair's call goes out once on the
other radio, marked used.
"""

import logging
from dataclasses import replace
from datetime import timedelta

import pytest

from neoaprs import ax25
from neoaprs.coded import Reason
from neoaprs.pairsetting import PairSpec
from neoaprs.radiospec import RadioSpec
from neoaprs.radiotype import FM_ID, HF_ID, RadioId
from neoaprs.services.passback import PASS_BACK_SEC
from neoaprs.services.passlimits import SLOW_HANDOVER_SEC
from neoaprs.source import Source
from neoaprs.tncwatchdog import PassCount
from tests.test_digipeater import Rig, frame
from tests.support.logs import warnings_in

PAIR = PairSpec(FM_ID, HF_ID, True)


def msg(n: int = 12, to: str = "OH2GAX") -> bytes:
    return f":{to:<9}:Hello {n}{{{n}".encode()


def pair_rig(*pairs: PairSpec, fill_in: bool = False, **changes: object) -> Rig:
    """Radio 1 (FM, Kenwood) and radio 2 (Mercury) with the pairs given (the gateway 1 and 2 when
    none), the FM fill-in on or off; the station is OH2GBA."""
    rig = Rig(**changes)
    rig.set(digi_enabled=fill_in, pairs=pairs or (PAIR,))
    return rig


def spec(id: RadioId, kind: str, type: str, **settings: str) -> RadioSpec:
    return RadioSpec(id, kind, type, "", True, id, settings=settings)  # type: ignore[arg-type]


def own_rig(specs: tuple[RadioSpec, ...], *pairs: PairSpec, **changes: object) -> Rig:
    """The radios of the test's own make, with the pairs given."""
    rig = Rig(specs, **changes)
    rig.config = replace(rig.config, radios=specs, pairs=pairs)
    return rig


THREE = (spec(1, "fm", "kenwood-tnc2"), spec(2, "hf", "mercury"), spec(3, "lora", "lora-tcp"))


def test_a_request_on_fm_gives_one_frame_on_hf_with_the_call_marked_used_and_none_on_fm() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2RCH-2*,OH2GBA,WIDE1-1", info=msg()))
    assert rig.hf.lines() == [f"OH2XYZ>APRS,OH2RCH-2,OH2GBA*,WIDE1-1:{msg().decode()}"] and rig.tnc.sent == []
    [sent] = rig.hf.sent
    assert [hop.repeated for hop in sent.path] == [True, True, False], (
        "the hops before keep their marks, the ones after stay unused"
    )
    assert rig.hf.stats.digipeated == 1 and rig.hf.stats.passed == {FM_ID: PassCount(sent=1, sent_at=rig.clock())}


def test_the_same_request_twice_within_thirty_seconds_gives_one_frame_and_after_them_two() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=msg()))
    rig.clock.advance(29)
    rig.hear(frame("OH2GBA", info=msg()))
    assert len(rig.hf.sent) == 1
    rig.clock.advance(31)
    rig.hear(frame("OH2GBA", info=msg()))
    assert len(rig.hf.sent) == 2


def test_a_copy_without_the_request_does_not_hold_back_a_later_copy_that_asks() -> None:
    rig = pair_rig()
    rig.hear(frame("WIDE1-1,WIDE2-1", info=msg()))
    rig.hear(frame("OH2RCH*,OH2GBA", info=msg()))
    assert rig.hf.lines() == [f"OH2XYZ>APRS,OH2RCH,OH2GBA*:{msg().decode()}"]


def test_with_the_fill_in_on_a_request_after_wide1_1_gives_one_frame_on_each_radio() -> None:
    rig = pair_rig(fill_in=True)
    rig.hear(frame("WIDE1-1,OH2GBA", info=msg()))
    assert rig.tnc.lines() == [f"OH2XYZ>APRS,OH2GBA*,OH2GBA:{msg().decode()}"]
    assert rig.hf.lines() == [f"OH2XYZ>APRS,OH2GBA,OH2GBA*:{msg().decode()}"]


@pytest.mark.parametrize(
    "path", ["WIDE1-1", "WIDE2-2", "WIDE1-1,WIDE2-1", "OH2GBA-12", "OH2GBA-11", "OH2GBA*", "OH2GBA*,WIDE2-1", ""]
)
def test_a_path_that_does_not_name_the_pair_call_unused_crosses_nowhere(path: str) -> None:
    rig = pair_rig(fill_in=True)
    rig.hear(frame(path, info=msg()))
    assert rig.hf.sent == [] and rig.hf.stats.passed == {}


def test_a_packet_already_heard_on_hf_is_not_passed_onto_it() -> None:
    rig = pair_rig()
    rig.hear(frame("", info=msg()), radio_id=HF_ID)
    rig.hear(frame("OH2GBA", info=msg()))
    assert rig.hf.sent == [] and rig.hf.stats.passed == {}, "a duplicate counts nothing"


def test_a_request_heard_on_a_radio_outside_the_pair_is_none() -> None:
    rig = own_rig(THREE, PAIR)
    rig.hear(frame("OH2GBA", info=msg()), radio_id=3)
    assert rig.line(1).sent == rig.line(2).sent == rig.line(3).sent == []


def test_of_two_pairs_on_in_the_settings_only_the_first_is_the_gateway() -> None:
    rig = own_rig(THREE, PAIR, PairSpec(1, 3, True))
    rig.hear(frame("OH2GBA", info=msg(1)))
    rig.hear(frame("OH2GBA", source="OH3ABC", info=msg(2)), radio_id=3)
    assert [f.info for f in rig.line(2).sent] == [msg(1)] and rig.line(3).sent == rig.line(1).sent == []


def test_a_frame_too_long_for_hf_is_not_sent_and_is_counted_too_long() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=b">" + bytes(range(0x80, 0xEE))))  # (134 bytes, 129 packed: Mercury carries 123)
    assert rig.hf.sent == [] and rig.hf.stats.passed == {FM_ID: PassCount(too_long=1)} and rig.hf.stats.digipeated == 0


def test_a_dummy_radio_and_a_real_one_pass_nothing_even_with_a_stored_pair() -> None:
    rig = own_rig((spec(1, "fm", "kenwood-tnc2"), spec(2, "hf", "dummy-hf")), PAIR)
    rig.hear(frame("OH2GBA", info=msg()))
    rig.hear(frame("OH2GBA", info=msg(13)), radio_id=2, dummy=True)
    assert rig.line(1).sent == rig.line(2).sent == []


def test_two_dummy_radios_pass_a_dummy_packet() -> None:
    rig = own_rig((spec(1, "fm", "dummy"), spec(2, "hf", "dummy-hf")), PAIR)
    rig.hear(frame("OH2GBA", info=msg()), dummy=True)
    assert len(rig.line(2).sent) == 1


def test_receive_only_passes_nothing_and_counts_nothing() -> None:
    rig = pair_rig(station_transmit=False)
    rig.hear(frame("OH2GBA", info=msg()))
    rig.hear(frame("OH2GBA", info=msg(13)), radio_id=HF_ID)
    assert rig.tnc.sent == rig.hf.sent == [] and rig.hf.stats.passed == rig.stats.passed == {}


def test_heard_on_two_radios_at_once_the_request_goes_out_once() -> None:
    rig = own_rig(THREE, PAIR)
    rig.hear(frame("OH2GBA", info=msg()))
    rig.clock.advance(0.5)
    rig.hear(frame("OH2GBA", info=msg()), radio_id=3)
    assert len(rig.line(2).sent) == 1, "only the pair's other radio"
    rig = own_rig(THREE, PairSpec(1, 3, True))
    rig.hear(frame("OH2GBA", info=msg()))
    rig.clock.advance(0.5)
    rig.hear(frame("OH2GBA", info=msg()), radio_id=3)
    assert len(rig.line(3).sent) == 1 and rig.line(1).sent == [], "FM heard it itself"


def test_our_own_packet_and_our_passed_frame_heard_back_are_not_passed() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", source="OH2GBA", info=b">our status"))
    rig.hear(frame("OH2GBA", source="OH2GBA", info=b">a pair call"))
    rig.hear(frame("OH2GBA*", info=msg()), radio_id=HF_ID)  # (one of ours heard back)
    rig.hear(frame("OH2GBA*,OH2GBA", info=msg(13)), radio_id=HF_ID)  # (and one that would name it again)
    assert rig.tnc.sent == rig.hf.sent == []


def test_a_pair_whose_radio_is_off_passes_nothing_and_keeps_its_setting() -> None:
    rig = pair_rig()
    radios = rig.config.radios
    rig.set(radios=tuple(replace(r, enabled=r.id != FM_ID) for r in radios))
    rig.hear(frame("OH2GBA", info=msg()))
    assert rig.hf.sent == [] and rig.config.pairs == (PAIR,)
    rig.set(radios=radios)
    rig.hear(frame("OH2GBA", info=msg()))
    assert len(rig.hf.sent) == 1


def test_a_packet_with_no_radio_is_no_request() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=msg()), radio_id=None)
    assert rig.tnc.sent == rig.hf.sent == []


@pytest.mark.parametrize(("station", "path"), [("OH2GBA-7", "OH2GBA"), ("OH2GBA", "OH2GBA-7"), ("", "OH2GBA")])
def test_only_the_station_call_exactly_ssid_and_all_crosses(station: str, path: str) -> None:
    rig = pair_rig(station_call=station)
    rig.hear(frame(path, info=msg()))
    assert rig.hf.sent == []


def test_a_request_on_hf_gives_one_frame_on_fm() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", source="OH3ABC-9", info=msg()), radio_id=HF_ID)
    assert rig.tnc.lines() == [f"OH3ABC-9>APRS,OH2GBA*:{msg().decode()}"] and rig.hf.sent == []
    assert rig.stats.passed == {HF_ID: PassCount(sent=1, sent_at=rig.clock())} and rig.stats.digipeated == 1


def test_our_call_twice_crosses_once_and_the_second_stays_unused() -> None:
    fast = (spec(1, "fm", "kenwood-tnc2"), spec(2, "fm", "kiss"))
    rig = own_rig(fast, PairSpec(1, 2, True))
    rig.hear(frame("OH2GBA,OH2GBA,WIDE2-1", info=msg()))
    assert rig.line(2).lines() == [f"OH2XYZ>APRS,OH2GBA*,OH2GBA,WIDE2-1:{msg().decode()}"] and rig.line(1).sent == []
    assert rig.line(2).stats.passed == {1: PassCount(sent=1, sent_at=rig.clock())}, "counted by the radio it came from"


def band(*ends: tuple[Rig, RadioId]) -> None:
    """The radios `ends` on one channel: a frame one sends is heard by each of the others."""
    for rig, id in ends:
        line = rig.line(id)
        took = line.send_frame

        def send(f: ax25.Frame, raw: bytes | None = None, rig: Rig = rig, took: object = took) -> bool:
            done = bool(took(f, raw))  # type: ignore[operator]
            for other, other_id in ends:
                if other is not rig:
                    other.hear(f, "in", other_id)
            return done

        line.send_frame = send  # type: ignore[method-assign]


@pytest.mark.parametrize("both_hear_it", [True, False])
def test_two_gateways_that_name_each_other_in_turn_send_one_frame_each_at_most_then_nothing(both_hear_it: bool) -> None:
    g1, g2 = pair_rig(), pair_rig(station_call="OH1XYZ")
    g2.clock = g1.clock
    band((g1, FM_ID), (g2, FM_ID))
    band((g1, HF_ID), (g2, HF_ID))
    heard = frame(",".join(["OH2GBA", "OH1XYZ"] * 4), source="OH3ABC", info=msg())
    if both_hear_it:
        g2.hear(heard)
    g1.hear(heard)
    sent = [len(g.line(id).sent) for g in (g1, g2) for id in (FM_ID, HF_ID)]
    assert sent == ([0, 0, 0, 1] if both_hear_it else [0, 1, 1, 0]), (
        "G2, named further on, crosses first when it hears the original; else G1 onto HF, then G2 onto its FM"
    )
    g1.clock.advance(60)
    assert [len(g.line(id).sent) for g in (g1, g2) for id in (FM_ID, HF_ID)] == sent


def test_the_counts_are_the_target_radios_by_direction_and_every_change_is_told() -> None:
    rig = pair_rig()
    told: list[RadioId] = []
    rig.digi.counted.connect(told.append)
    rig.hear(frame("OH2GBA", info=msg(1)))
    rig.hear(frame("OH2GBA", source="OH3ABC", info=msg(2)), radio_id=HF_ID)
    rig.clock.advance(1)
    rig.hear(frame("OH2GBA", source="OH3ABD", info=msg(3)), radio_id=HF_ID)
    rig.hear(frame("OH2GBA", info=b">" + bytes(range(0x80, 0xEE))))
    assert rig.hf.stats.passed == {FM_ID: PassCount(sent=1, sent_at=rig.clock() - timedelta(seconds=1), too_long=1)}
    assert rig.stats.passed == {HF_ID: PassCount(sent=2, sent_at=rig.clock())}
    assert (rig.stats.digipeated, rig.hf.stats.digipeated) == (2, 1)
    assert told == [HF_ID, FM_ID, FM_ID, HF_ID], (
        "a frame too long changes no counter of the line and is told all the same"
    )


def test_a_passed_frame_and_each_held_one_are_told_at_info_by_the_gateway_and_never_as_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, "neoaprs.digipeater")
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=msg()))
    for n in range(2):
        rig.hear(frame("OH2GBA", source=f"OH3AB{n}", info=b">" + bytes(range(0x80, 0xEE + n))))
    infos = [r.getMessage() for r in caplog.records if r.levelno == logging.INFO]
    assert infos == [
        "passed OH2XYZ>APRS by the gateway OH2GBA from Packet to Mercury: the path OH2GBA is sent as OH2GBA*",
        "not passed by the gateway OH2GBA from Packet to Mercury: OH3AB0's status: it is too long for the radio:"
        " 129 bytes, the radio carries 123",
        "not passed by the gateway OH2GBA from Packet to Mercury: OH3AB1's status: it is too long for the radio:"
        " 130 bytes, the radio carries 123",
    ]
    assert not warnings_in(caplog)


async def test_the_digipeaters_timer_starts_and_stops_and_a_frame_that_waits_is_dropped() -> None:
    rig = pair_rig()
    await rig.digi.start()
    assert len(rig.digi.tasks) == 1
    rig.hear(frame("OH2GBA", info=msg(1)))
    rig.hear(frame("OH2GBA", info=msg(2), source="OH3ABC"))  # (waits out the gap after the first)
    await rig.digi.stop()
    assert len(rig.digi.tasks) == 0
    rig.clock.advance(SLOW_HANDOVER_SEC)
    rig.digi.passer.tick()
    assert len(rig.hf.sent) == 1 and rig.hf.stats.passed[FM_ID].held == 0


# ---- the ack of a message passed goes back once

ACK = b":OH3ABC-9 :ack12"


def passed_from_hf(rig: Rig) -> None:
    """OH3ABC-9 on HF messages a station on FM through the pair."""
    rig.hear(frame("OH2GBA", source="OH3ABC-9", info=b":OH2GAX   :Hi{12"), radio_id=HF_ID)
    assert len(rig.tnc.sent) == 1
    rig.clock.advance(5)


@pytest.mark.parametrize("fill_in", [False, True])
def test_a_kenwoods_ack_heard_on_fm_for_a_message_passed_from_hf_goes_back_on_hf_once(fill_in: bool) -> None:
    rig = pair_rig(fill_in=fill_in)
    passed_from_hf(rig)
    rig.hear(frame("WIDE1-1,WIDE2-1", source="OH2GAX", info=ACK))
    assert rig.hf.lines() == [f"OH2GAX>APRS,OH2GBA*:{ACK.decode()}"]
    assert len(rig.tnc.sent) == (2 if fill_in else 1), (
        "the fill-in's own copy on FM, which does not go back with its hop"
    )
    rig.clock.advance(31)
    rig.hear(frame("WIDE1-1,WIDE2-1", source="OH2GAX", info=ACK))
    assert len(rig.hf.sent) == 1, "a second copy, after the duplicate window, answers nothing"


def test_a_frame_held_by_a_limit_is_told_as_counted_with_the_target() -> None:
    rig = pair_rig()
    told: list[RadioId] = []
    rig.digi.counted.connect(told.append)
    for n in range(2):
        rig.hear(frame("OH2GBA", info=f">status {n}".encode()))
        rig.clock.advance(SLOW_HANDOVER_SEC)
    assert len(rig.hf.sent) == 1 and rig.hf.stats.passed[FM_ID].held == 1
    assert told == [HF_ID, HF_ID], "the second status of the station is held by the floor and told all the same"


def test_a_pair_that_is_set_after_the_packet_passes_nothing_before_and_the_next_one_after() -> None:
    rig = own_rig(THREE, PAIR)
    rig.hear(frame("OH2GBA", info=msg(1)))
    assert rig.line(3).sent == [] and rig.line(3).stats.passed == {}, "radio 3 has no pair yet"
    rig.config = replace(rig.config, pairs=(replace(PAIR, enabled=False), PairSpec(1, 3, True)))
    rig.clock.advance(31)
    rig.hear(frame("OH2GBA", info=msg(1)))
    assert len(rig.line(3).sent) == 1 and len(rig.line(2).sent) == 1


def test_an_hf_radio_changed_to_receive_only_while_running_gets_nothing_more() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=msg(1)))
    assert len(rig.hf.sent) == 1
    rig.set(radios=tuple(replace(r, type="tnc-text") if r.id == HF_ID else r for r in rig.config.radios))
    rig.clock.advance(31)
    rig.hear(frame("OH2GBA", info=msg(1)))
    assert len(rig.hf.sent) == 1


def test_our_frame_heard_back_on_a_third_radio_passes_nothing_while_its_next_hop_is_no_pair_call() -> None:
    rig = own_rig(THREE, PAIR, PairSpec(1, 3, True))
    rig.hear(frame("OH2GBA*", info=msg()), radio_id=3)
    rig.hear(frame("OH2GBA*,WIDE1-1", source="OH2XYZ", info=msg(2)), radio_id=3)
    assert [rig.line(i).sent for i in (1, 2, 3)] == [[], [], []]


def test_an_ack_heard_with_no_path_goes_back_with_the_pair_call_as_the_only_hop() -> None:
    rig = pair_rig()
    passed_from_hf(rig)
    rig.hear(frame("", source="OH2GAX", info=ACK))
    assert rig.hf.lines() == [f"OH2GAX>APRS,OH2GBA*:{ACK.decode()}"]


def test_an_ack_for_another_id_or_after_ten_minutes_goes_nowhere() -> None:
    rig = pair_rig()
    passed_from_hf(rig)
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=b":OH3ABC-9 :ack13"))
    rig.clock.advance(PASS_BACK_SEC)
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=ACK))
    assert rig.hf.sent == []


def test_the_ack_back_keeps_the_used_hops_and_drops_the_unused_ones() -> None:
    rig = pair_rig()
    passed_from_hf(rig)
    rig.hear(frame("OH2RCH-2*,WIDE2-1", source="OH2GAX", info=ACK))
    assert rig.hf.lines() == [f"OH2GAX>APRS,OH2RCH-2,OH2GBA*:{ACK.decode()}"]


def test_messages_and_an_ack_back_are_never_refused_by_the_budget_of_hf() -> None:
    rig = pair_rig()
    passed_from_hf(rig)
    for n in range(4):
        rig.hear(frame("OH2GBA", source=f"OH3AB{n}", info=msg(n)))
        rig.clock.advance(SLOW_HANDOVER_SEC)
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=ACK))
    assert len(rig.hf.sent) == 5 and rig.hf.stats.passed.get(FM_ID, PassCount()).held == 0


def test_an_ack_whose_path_would_have_more_than_eight_hops_back_sends_nothing_and_raises_nothing_and_a_later_copy_goes_back() -> (
    None
):
    rig = pair_rig()
    passed_from_hf(rig)
    rig.hear(frame(",".join(f"OH2RC{n}*" for n in range(8)), source="OH2GAX", info=ACK))
    assert rig.hf.sent == [] and rig.hf.stats.passed == {}
    rig.clock.advance(31)
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=ACK))
    assert rig.hf.lines() == [f"OH2GAX>APRS,OH2GBA*:{ACK.decode()}"], (
        "the copy refused leaves the message for the next copy of the ack"
    )


def test_an_ack_heard_while_the_way_back_is_down_leaves_the_message_for_a_later_copy_of_the_ack() -> None:
    rig = pair_rig()
    passed_from_hf(rig)
    rig.hf.state = Source.State.WAITING
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=ACK))
    rig.digi.passer.tick()
    assert rig.hf.sent == []
    rig.hf.state = Source.State.CONNECTED
    rig.clock.advance(31)
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=ACK))
    assert rig.hf.lines() == [f"OH2GAX>APRS,OH2GBA*:{ACK.decode()}"]


def test_an_ack_that_names_the_pair_call_goes_once_by_its_path() -> None:
    rig = pair_rig()
    passed_from_hf(rig)
    rig.hear(frame("OH2GBA", source="OH2GAX", info=ACK))
    rig.clock.advance(31)
    rig.hear(frame("WIDE1-1", source="OH2GAX", info=ACK))
    assert rig.hf.lines() == [f"OH2GAX>APRS,OH2GBA*:{ACK.decode()}"], "the request passed it, and its entry is used up"


@pytest.mark.expects_errors
def test_a_failing_handler_of_the_count_is_logged_by_the_signals_name_and_the_frame_still_goes(
    caplog: pytest.LogCaptureFixture,
) -> None:
    rig = pair_rig()
    told: list[RadioId] = []

    def fails(radio: RadioId) -> None:
        raise RuntimeError("boom")

    rig.digi.counted.connect(fails)
    rig.digi.counted.connect(told.append)
    rig.hear(frame("OH2GBA", info=msg()))
    assert len(rig.hf.sent) == 1 and told == [HF_ID]
    assert [r.getMessage() for r in caplog.records if r.name == "neoaprs.signal"] == [
        "a handler of signal digipeater.counted failed"
    ]


def test_on_a_radio_of_the_gateway_our_call_is_crossed_and_not_repeated_and_on_another_it_is_repeated() -> None:
    rig = pair_rig(fill_in=True)
    rig.hear(frame("OH2GBA,WIDE2-1", info=msg()))
    assert rig.tnc.sent == [] and rig.hf.lines() == [f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{msg().decode()}"]
    radios = (spec(1, "fm", "kenwood-tnc2"), spec(2, "hf", "mercury"), spec(3, "fm", "kiss", digipeat="fillin"))
    rig = own_rig(radios, PAIR)
    rig.hear(frame("OH2GBA,WIDE2-1", info=msg()), radio_id=3)
    assert rig.line(3).lines() == [f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{msg().decode()}"] and rig.line(2).sent == []


def test_with_the_gateway_off_the_digipeater_answers_our_call_as_without_one() -> None:
    rig = pair_rig(replace(PAIR, enabled=False), fill_in=True)
    rig.hear(frame("OH2GBA,WIDE2-1", info=msg()))
    assert rig.tnc.lines() == [f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{msg().decode()}"] and rig.hf.sent == []


@pytest.mark.parametrize("first_wait_sec", [0, 8])
def test_the_gateway_retry_of_a_pass_that_waited_goes_after_a_short_hold_of_its_own(first_wait_sec: int) -> None:
    keyed = Reason("the radio is transmitting", "radio.transmitting")
    rig = pair_rig()
    rig.hf.held = keyed if first_wait_sec else ""
    rig.hear(frame("OH2GBA", info=msg()))
    rig.clock.advance(first_wait_sec)
    rig.hf.held = ""
    rig.digi.passer.tick()
    assert len(rig.hf.sent) == 1
    rig.digi.passer.relay.left_door(HF_ID, rig.hf.sent[0].info, rig.clock())
    rig.clock.advance(25)
    rig.hf.held = keyed
    rig.digi.passer.tick()
    rig.clock.advance(2)
    rig.digi.passer.tick()
    rig.hf.held = ""
    rig.clock.advance(1)
    rig.digi.passer.tick()
    assert len(rig.hf.sent) == 2, "the retry waited 3 s, not its pass's wait as well"
