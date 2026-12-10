"""The gateway's rows (neoaprs/services/passrows.py) through the Digipeater on stub lines and a held clock: what
is never passed and how it is told, and a frame that waits for the slow radio while that radio hears it."""

import pytest

from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiotype import FM_ID, HF_ID
from tests.test_digi_slow import PAIR
from tests.test_digipeater import frame, hf_rig, ticks
from tests.test_pass_rows import msg, pair_rig


def test_a_packet_from_the_internet_that_asks_for_the_gateway_is_told_and_not_passed() -> None:
    rig = pair_rig()
    rig.hear(frame("TCPIP*,OH2GBA", info=msg()))
    assert rig.hf.sent == [] and rig.tnc.sent == []
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.reason, entry.gateway) == ("filtered", "internet", "OH2GBA")
    assert (entry.at, entry.heard_on, entry.sent_on, entry.path_in) == (rig.clock(), FM_ID, HF_ID, "TCPIP*,OH2GBA")
    assert rig.hf.stats.passed[FM_ID].held == 1


def test_our_own_packet_heard_asking_for_the_gateway_is_not_passed_and_not_told() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", source="OH2GBA", info=msg()))
    assert rig.hf.sent == [] and rig.digi.digi_log.entries() == []


def test_a_pass_waiting_for_the_slow_radio_is_dropped_and_told_when_that_radio_hears_it() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=msg(1)))
    rig.hear(frame("OH2GBA", info=msg(2)))
    assert len(rig.hf.sent) == 1, "the second waits: a frame was handed to the slow radio a moment ago"
    rig.clock.advance(1)
    rig.hear(frame("OH2RCH*", info=msg(2)), radio_id=HF_ID)
    rig.clock.advance(1)
    rig.digi.passer.tick()
    assert len(rig.hf.sent) == 1
    last = rig.digi.digi_log.entries()[-1]
    assert (last.kind, last.reason, last.at, last.sent_on) == ("filtered", "heard_again", rig.clock(), HF_ID)
    assert rig.hf.stats.passed[FM_ID].held == 0, "another station's copy did its job"


@pytest.mark.parametrize(
    ("info", "reason"),
    [
        (b"}OH2AB>APRS,TCPIP,OH2GBA*:>hello", "internet"),
        (b"?APRS?", "query"),
        (b":OH2GBA   :for the station{3", "for_us"),
        (b":OH7ZZZ   :?APRSP", "query"),
        (b"!garbage", "unreadable"),
    ],
)
def test_what_the_gateway_never_passes_is_told_with_its_reason(info: bytes, reason: str) -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=info))
    assert rig.hf.sent == []
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.reason, entry.heard_on, entry.sent_on) == ("filtered", reason, FM_ID, HF_ID)


def test_the_same_request_is_a_duplicate_until_thirty_seconds_have_passed_and_says_its_age() -> None:
    rig = pair_rig()
    rig.hear(frame("OH2GBA", info=msg()))
    rig.clock.advance(DIGI_DUPLICATE_SEC - 1)
    rig.hear(frame("OH2GBA", info=msg()))
    assert len(rig.hf.sent) == 1
    [_, duplicate] = rig.digi.digi_log.entries()
    assert (duplicate.reason, duplicate.params) == ("duplicate", (("sec", DIGI_DUPLICATE_SEC - 1),))
    rig.clock.advance(1)
    rig.hear(frame("OH2GBA", info=msg()))
    assert len(rig.hf.sent) == 2


def test_a_repeat_displaced_by_a_crossing_is_told_at_the_time_of_the_crossing() -> None:
    rig = hf_rig(PAIR, slot=5)
    rig.hear(frame("WIDE1-1", info=b">repeat me"), radio_id=HF_ID)
    rig.clock.advance(1)
    rig.hear(frame("OH2GBA", source="OH3ABC", info=msg()))
    [displaced] = [e for e in rig.digi.digi_log.entries() if e.reason == "displaced"]
    assert (displaced.at, displaced.heard_on, displaced.sent_on) == (rig.clock(), HF_ID, HF_ID)


def test_a_repeat_dropped_for_another_stations_copy_is_told_on_its_radio_at_the_time_the_copy_was_heard() -> None:
    rig = hf_rig(slot=7)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    ticks(rig, 2)
    copy = rig.hear(frame("OH2RCH*"), radio_id=HF_ID)
    ticks(rig, 1)
    [entry] = [e for e in rig.digi.digi_log.entries() if e.reason == "heard_again"]
    assert (entry.at, entry.heard_on, entry.sent_on) == (copy.heard_at, HF_ID, HF_ID)
