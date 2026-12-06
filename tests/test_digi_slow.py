"""The fill-in digipeater on a slow radio (Mercury) through the Digipeater on stub lines and a held
clock (neoaprs/services/digipeater.py, passrows.py, passlimits.py): a repeat waits a random pause of
whole frame-times, is dropped when another station's copy is heard, gives way to a pair's crossing
and shares the radio's budget with the pairs.
"""

import logging
from datetime import datetime
from dataclasses import replace

import pytest

from neoaprs.coded import Reason
from neoaprs.mercury import FRAME_SEC
from neoaprs.packet import DuplicateKey, Packet, duplicate_key
from neoaprs.pairsetting import PairSpec
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.services.passlimits import REPEAT_SLOTS, SLOW_HANDOVER_SEC, SLOW_PASS_MAX, SLOW_REPEAT_MAX
from tests.test_digipeater import frame, hf_rig, ticks
from tests.test_pass_rows import msg

BUSY = Reason("the channel is busy", "radio.channel_busy")
PAIR = PairSpec(FM_ID, HF_ID, True)


def heard(packet: Packet) -> tuple[DuplicateKey, datetime]:
    return duplicate_key(packet.source, packet.destination, packet.info), packet.heard_at


@pytest.mark.parametrize("slot", range(1, REPEAT_SLOTS + 1))
def test_the_pause_falls_on_whole_frame_times_from_one_to_seven_drawn_from_the_seam(slot: int) -> None:
    rig = hf_rig(slot=slot)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, slot * FRAME_SEC - 0.1)
    assert rig.hf.sent == []
    ticks(rig, 0.1)
    assert rig.hf.lines() == ["OH2XYZ>APRS,OH2GBA*:!6010.20N/02456.40E-test"]


def test_the_daemons_draw_gives_every_slot_and_no_other_pause() -> None:
    rig = hf_rig(slot=None)
    pauses = set()
    for n in range(200):
        packet = rig.hear(frame("", info=f">{n}".encode()), radio_id=HF_ID)
        pauses.add(rig.digi.pause_sec(("OH2GBA", 0), *heard(packet)))
    assert pauses == {k * FRAME_SEC for k in range(1, REPEAT_SLOTS + 1)}


def test_two_digipeaters_with_different_calls_draw_apart_for_one_packet_and_each_the_same_again() -> None:
    one, two = hf_rig(slot=None), hf_rig(slot=None, station_call="OH2ABC")
    packets = [one.hear(frame("", info=f">{n}".encode()), radio_id=HF_ID) for n in range(140)]
    first = [one.digi.pause_sec(("OH2GBA", 0), *heard(p)) for p in packets]
    second = [two.digi.pause_sec(("OH2ABC", 0), *heard(p)) for p in packets]
    same = sum(a == b for a, b in zip(first, second, strict=True))
    assert 5 <= same <= 40, "they agree about one time in seven, as two draws apart do"
    assert first == [one.digi.pause_sec(("OH2GBA", 0), *heard(p)) for p in packets], "the seed alone decides"
    assert first[0] != second[0]


def test_a_retry_of_a_packet_heard_later_draws_anew() -> None:
    rig = hf_rig(slot=None)
    draws = set()
    for _ in range(20):
        draws.add(rig.digi.pause_sec(("OH2GBA", 0), *heard(rig.hear(frame("", info=b">same"), radio_id=HF_ID))))
        rig.clock.advance(32)
    assert len(draws) > 1


def test_a_waiting_repeat_survives_the_packet_that_started_it_and_goes_after_its_pause_on_a_clear_channel() -> None:
    rig = hf_rig(slot=3)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    rig.digi.passer.tick()
    ticks(rig, 3 * FRAME_SEC - 0.1)
    assert rig.hf.sent == [] and rig.hf.stats.digipeat_held == 0
    ticks(rig, 0.1)
    assert len(rig.hf.sent) == 1 and rig.hf.stats.digipeated == 1 and rig.hf.stats.digipeated_at == rig.clock()


def test_a_waiting_repeat_waits_for_a_busy_channel_and_goes_when_it_clears() -> None:
    rig = hf_rig(slot=1)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    rig.hf.held = BUSY
    ticks(rig, 10)
    assert rig.hf.sent == []
    rig.hf.held = ""
    ticks(rig, 0.1)
    assert len(rig.hf.sent) == 1 and rig.hf.stats.digipeat_held == 0


def test_a_waiting_repeat_is_dropped_uncounted_when_another_stations_copy_is_heard_during_the_wait() -> None:
    rig = hf_rig(slot=7)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, 2)
    rig.hear(frame("OH2RCH*"), radio_id=HF_ID)
    ticks(rig, 7 * FRAME_SEC)
    assert rig.hf.sent == [] and rig.hf.stats.digipeat_held == 0 and rig.hf.stats.digipeated == 0


def test_a_copy_heard_at_the_very_moment_of_the_offer_does_not_drop_the_repeat() -> None:
    rig = hf_rig(slot=2)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, 2 * FRAME_SEC)
    assert len(rig.hf.sent) == 1


def test_a_repeat_not_sent_within_thirty_seconds_of_hearing_is_dropped_and_counted_held(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = hf_rig(slot=1)
    rig.hf.held = BUSY
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, DIGI_DUPLICATE_SEC + 0.5, step=0.5)
    rig.hf.held = ""
    ticks(rig, 1)
    assert rig.hf.sent == [] and rig.hf.stats.digipeat_held == 1 and rig.hf.stats.passed == {}
    assert "not repeated on Mercury: OH2XYZ's position: the radio was keyed or busy for too long" in caplog.text


def test_a_pairs_crossing_displaces_a_waiting_repeat_which_is_counted_held() -> None:
    rig = hf_rig(PAIR, slot=5)
    rig.hear(frame("WIDE1-1", info=b">repeat me"), radio_id=HF_ID)
    rig.hear(frame("OH2GBA", source="OH3ABC", info=msg()))
    assert rig.hf.lines() == [f"OH3ABC>APRS,OH2GBA*:{msg().decode()}"]
    assert rig.hf.stats.digipeat_held == 1 and rig.hf.stats.passed[FM_ID].sent == 1
    ticks(rig, 5 * FRAME_SEC + 1)
    assert not any(b"repeat me" in f.info for f in rig.hf.sent)


def test_a_repeat_offered_while_a_crossing_waits_is_held_busy_and_the_crossing_goes() -> None:
    rig = hf_rig(PAIR, slot=1)
    rig.hf.held = BUSY
    rig.hear(frame("OH2GBA", source="OH3ABC", info=msg()))
    rig.hear(frame("WIDE1-1", info=b">repeat me"), radio_id=HF_ID)
    assert rig.hf.stats.digipeat_held == 1
    rig.hf.held = ""
    ticks(rig, 10)
    assert [f.info for f in rig.hf.sent] == [msg()]


def test_a_second_repeat_while_one_waits_is_held_busy() -> None:
    rig = hf_rig(slot=2)
    rig.hear(frame("WIDE1-1", info=b">one"), radio_id=HF_ID)
    rig.hear(frame("WIDE1-1", info=b">two"), radio_id=HF_ID)
    ticks(rig, 10)
    assert [f.info for f in rig.hf.sent] == [b">one"] and rig.hf.stats.digipeat_held == 1


def test_a_frame_time_lies_between_a_frame_of_ours_and_a_repeat() -> None:
    rig = hf_rig(slot=1)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, 2)
    rig.hear(frame("", source="OH2GBA", info=b">our status"), "out", radio_id=HF_ID)
    ticks(rig, SLOW_HANDOVER_SEC - 0.1)
    assert rig.hf.sent == []
    ticks(rig, 0.1)
    assert len(rig.hf.sent) == 1


def test_two_repeats_take_their_two_slots_a_third_is_held_and_messages_still_cross() -> None:
    rig = hf_rig(PAIR, slot=1)
    for n in range(SLOW_REPEAT_MAX + 1):
        rig.hear(frame("WIDE1-1", source=f"OH3AB{n}", info=b">r"), radio_id=HF_ID)
        ticks(rig, 2 * FRAME_SEC)
    assert len(rig.hf.sent) == SLOW_REPEAT_MAX and rig.hf.stats.digipeat_held == 1
    for n in range(SLOW_PASS_MAX - SLOW_REPEAT_MAX + 1):
        rig.hear(frame("OH2GBA", source=f"OH3PA{n}", info=msg(n)))
        ticks(rig, 2 * FRAME_SEC)
    assert len({f.info for f in rig.hf.sent if b"Hello" in f.info}) == 3, "each message crossed"
    assert rig.hf.stats.passed[FM_ID].held == 0, "a message is never held by the budget"


def test_three_acks_of_one_station_in_five_minutes_all_go() -> None:
    rig = hf_rig(PAIR)
    for n in range(3):
        rig.hear(frame("OH2GBA", source="OH3ABC", info=f":OH2GAX   :ack{n}".encode()))
        ticks(rig, 2 * FRAME_SEC)
    assert len(rig.hf.sent) == 3 and rig.hf.stats.passed[FM_ID].held == 0


def test_a_repeat_adds_nothing_to_the_pairs_counts() -> None:
    rig = hf_rig(PAIR, slot=1)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, FRAME_SEC)
    assert rig.hf.stats.digipeated == 1 and rig.hf.stats.passed == {} and rig.stats.passed == {}


def test_a_repeat_is_logged_as_the_fill_in_logs_one(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = hf_rig(slot=1)
    rig.hear(frame("WIDE1-1,WIDE2-1"), radio_id=HF_ID)
    ticks(rig, FRAME_SEC)
    assert "digipeated OH2XYZ>APRS: the path WIDE1-1,WIDE2-1 is sent as OH2GBA*,WIDE2-1" in caplog.text


def test_a_frame_that_names_the_pairs_call_after_wide1_1_crosses_at_once_and_is_not_repeated() -> None:
    rig = hf_rig(PAIR, slot=2)
    rig.hear(frame("WIDE1-1,OH2GBA", info=msg()), radio_id=HF_ID)
    assert rig.tnc.lines() == [f"OH2XYZ>APRS,WIDE1-1,OH2GBA*:{msg().decode()}"]
    ticks(rig, 2 * FRAME_SEC)
    assert rig.hf.sent == [] and rig.hf.stats.digipeat_held == 0
    assert rig.stats.passed[HF_ID].sent == 1 and rig.hf.stats.passed == {}


def test_a_frame_too_long_for_mercury_is_never_repeated_and_counted_held() -> None:
    rig = hf_rig(slot=1)
    rig.hear(
        frame("WIDE1-1", info=b">" + bytes(range(0x80, 0xEE))), radio_id=HF_ID
    )  # (134 bytes, 129 packed: Mercury carries 123)
    ticks(rig, 10)
    assert rig.hf.sent == [] and rig.hf.stats.digipeat_held == 1


def test_a_frame_that_fills_mercurys_payload_is_repeated_as_long_as_it_came() -> None:
    rig = hf_rig(slot=1)
    heard = rig.hear(frame("WIDE1-1", info=b">" + b"x" * 99), radio_id=HF_ID)
    ticks(rig, FRAME_SEC)
    assert len(heard.raw) == 123 and [len(raw) for raw in rig.hf.raw] == [123]


def test_with_the_tick_off_during_the_wait_the_repeat_is_dropped_uncounted() -> None:
    rig = hf_rig(slot=2)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    rig.set(radios=tuple(replace(r, settings={**r.settings, "digipeat": "off"}) for r in rig.config.radios))
    ticks(rig, 10)
    assert rig.hf.sent == [] and rig.hf.stats.digipeat_held == 0


def test_receive_only_during_the_wait_sends_nothing() -> None:
    rig = hf_rig(slot=2)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    rig.set(station_transmit=False)
    ticks(rig, 10)
    assert rig.hf.sent == []
