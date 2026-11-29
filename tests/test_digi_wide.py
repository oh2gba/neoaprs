"""The digipeater's choice on stub lines and a held clock (neoaprs/services/digipeater.py,
repeatpath.py): what a Wide digipeater answers and how it writes the path, what it traps, what
neither kind answers; the Fill-in's wait; the filters through the digipeater and a gateway, with the
entries and the log lines they make.
"""

import logging
from dataclasses import replace

import pytest

from neoaprs.mercury import FRAME_SEC
from neoaprs.policy import DIGI_DUPLICATE_SEC, FILL_IN_WAIT_SEC, REPEAT_POSITION_SEC
from neoaprs.radiotype import FM_ID, HF_ID
from tests.test_digipeater import INFO, MSG, Rig, frame, hf_rig, ticks
from tests.test_pass_rows import PAIR

# six hops used, as heard and as TNC2 text writes them (the last used one starred)
USED6 = ",".join(f"OH2AA-{n}*" for n in range(1, 7))
USED6_TEXT = ",".join(f"OH2AA-{n}" for n in range(1, 7))


def with_mode(rig: Rig, mode: str, radio: int = FM_ID) -> Rig:
    rig.set(
        radios=tuple(
            replace(r, settings={**r.settings, "digipeat": mode}) if r.id == radio else r for r in rig.config.radios
        )
    )
    return rig


def wide(**changes: object) -> Rig:
    return with_mode(Rig(**changes), "wide")


def wait(rig: Rig, seconds: float = FILL_IN_WAIT_SEC) -> None:
    rig.clock.advance(seconds)
    rig.digi.tick()


@pytest.mark.parametrize(
    ("path", "out"),
    [
        ("WIDE2-2", "OH2GBA*,WIDE2-1"),
        ("WIDE2-1", "OH2GBA*"),
        ("OH2RCH*,WIDE2-1", "OH2RCH,OH2GBA*"),
        ("WIDE1-1,WIDE2-2", "OH2GBA*,WIDE2-2"),
        ("OH2RCH*,WIDE2-2", "OH2RCH,OH2GBA*,WIDE2-1"),
        ("WIDE3-3", "OH2GBA*,WIDE3-2"),
        ("WIDE3-1", "OH2GBA*"),
        ("OH2GBA,WIDE2-1", "OH2GBA*,WIDE2-1"),
        ("WIDE2-2,NOGATE", "OH2GBA*,WIDE2-1,NOGATE"),
        (USED6 + ",WIDE2-2", USED6_TEXT + ",OH2GBA*,WIDE2-1"),
    ],
)
def test_wide_puts_our_call_before_a_wide_n_n_and_counts_it_down_and_takes_the_place_of_the_last(
    path: str, out: str
) -> None:
    rig = wide()
    rig.hear(frame(path))
    assert rig.lines() == [f"OH2XYZ>APRS,{out}:{INFO.decode()}"], "at once, with no wait"
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.reason, entry.path_out) == ("repeated", None, out)


def test_a_full_path_is_counted_down_without_our_call() -> None:
    rig = wide()
    rig.hear(frame(USED6 + ",OH2AA-7*,WIDE2-2"))
    assert rig.lines() == [f"OH2XYZ>APRS,{USED6_TEXT},OH2AA-7*,WIDE2-1:{INFO.decode()}"]
    [sent] = rig.tnc.sent
    assert len(sent.path) == 8 and not sent.path[-1].repeated


@pytest.mark.parametrize(
    ("path", "hops"),
    [("WIDE4-4", 4), ("WIDE7-7", 7), ("WIDE5-2", 5), ("WIDE2-3", 3), ("WIDE1-2", 2), ("WIDE2-9", 9), ("WIDE3-15", 15)],
)
def test_a_wide_n_n_asking_too_many_hops_is_sent_on_once_with_our_call_and_used_up(
    path: str, hops: int, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = wide()
    rig.hear(frame(path + ",WIDE2-1"))
    assert rig.lines() == [f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{INFO.decode()}"]
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.reason, entry.params) == ("repeated", "trapped", (("hops", hops),))
    assert caplog.messages == [
        f"digipeated OH2XYZ>APRS: the path {path},WIDE2-1 is sent as OH2GBA*,WIDE2-1;"
        f" its path asked for {hops} hops: sent on once, the rest used up"
    ]


@pytest.mark.parametrize(
    "path",
    [
        "TRACE2-2",
        "TRACE1-1",
        "RELAY",
        "WIDE",
        "WIDE2",
        "SS2-2",
        "WIDE8-1",
        "WIDE0-1",
        "WIDE2-1*",
        "OH2RCH-2",
    ],
)
def test_neither_kind_answers_trace_relay_a_bare_wide_a_state_alias_or_a_hop_that_is_no_wide_n_n(path: str) -> None:
    for rig in (wide(), Rig()):
        rig.hear(frame(path))
        assert rig.tnc.sent == [] and rig.digi.digi_log.entries() == []


@pytest.mark.parametrize("path", ["WIDE2-2", "WIDE2-1", "OH2RCH*,WIDE2-1", "WIDE4-4", "WIDE2-9"])
def test_a_fill_in_answers_no_wide_n_n_but_wide1_1(path: str) -> None:
    rig = Rig()
    rig.hear(frame(path))
    assert rig.tnc.sent == [] and rig.digi.digi_log.entries() == []


def test_disabled_answers_nothing_not_even_our_call() -> None:
    rig = with_mode(Rig(), "off")
    rig.hear(frame("OH2GBA,WIDE1-1"))
    rig.hear(frame("WIDE1-1", source="OH2ABC"))
    assert rig.tnc.sent == [] and rig.digi.digi_log.entries() == []


def test_the_copy_of_a_wide_repeat_that_comes_back_is_not_repeated_again() -> None:
    rig = wide()
    rig.hear(frame("WIDE2-2", info=MSG))
    rig.clock.advance(DIGI_DUPLICATE_SEC + 10)  # (past the duplicate window)
    rig.hear(frame("OH2GBA*,OH2RCH-2*,WIDE2-1", info=MSG))
    rig.hear(frame("OH2RCH-2,OH2GBA*", info=MSG))
    assert len(rig.tnc.sent) == 1 and rig.digi.digi_log.entries()[1:] == []


# ---- the Fill-in's wait on a fast radio


def test_a_fill_in_waits_and_sends_when_nobody_repeated_the_packet() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    assert rig.tnc.sent == [] and rig.digi.waiting() == 1
    wait(rig, FILL_IN_WAIT_SEC - 1)
    assert rig.tnc.sent == []
    wait(rig, 1)
    assert rig.lines() == [f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{INFO.decode()}"] and rig.digi.waiting() == 0


def test_a_fill_in_drops_what_another_station_repeated_while_it_waited_and_counts_nothing_held() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    rig.clock.advance(2)
    rig.hear(frame("OH2RCH-2*,WIDE2-1"))
    wait(rig)
    assert rig.tnc.sent == [] and rig.stats.digipeat_held == 0
    assert [(e.kind, e.reason) for e in rig.digi.digi_log.entries()] == [("filtered", "heard_again")]


def test_the_sources_own_retry_does_not_cancel_the_fill_ins_wait() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    rig.clock.advance(2)
    rig.hear(frame("WIDE1-1,WIDE2-1"))  # (the same, heard direct again)
    wait(rig)
    assert len(rig.tnc.sent) == 1
    assert [(e.kind, e.reason) for e in rig.digi.digi_log.entries()] == [
        ("filtered", "duplicate"),
        ("repeated", None),
    ]


def test_a_fill_in_waiting_when_the_clock_goes_back_an_hour_is_dropped_and_the_next_goes() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1", info=b">one"))
    rig.clock.advance(-3600)
    rig.digi.tick()
    assert rig.digi.waiting() == 0 and rig.tnc.sent == [] and rig.stats.digipeat_held == 0
    rig.hear(frame("WIDE1-1", source="OH2ABC", info=b">two"))
    wait(rig)
    assert len(rig.tnc.sent) == 1


def test_wide_does_not_wait() -> None:
    rig = with_mode(Rig(wait_sec=FILL_IN_WAIT_SEC), "wide")
    rig.hear(frame("WIDE1-1"))
    assert len(rig.tnc.sent) == 1 and rig.digi.waiting() == 0


# ---- the filters through the digipeater and a gateway


def test_a_station_beaconing_every_minute_is_repeated_every_other_and_the_log_says_why(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = wide()
    sent = []
    for minute in range(6):
        info = b"!6010.%02dN/02456.40E>" % (20 + 10 * minute)  # (moving: about 185 m a minute)
        rig.hear(frame("WIDE1-1,WIDE2-1", info=info))
        sent.append(len(rig.tnc.sent))
        rig.clock.advance(60)
    assert sent == [1, 1, 2, 2, 3, 3] and rig.stats.digipeat_held == 3
    entry = rig.digi.digi_log.entries()[1]
    assert (entry.kind, entry.what, entry.reason, entry.params, entry.gateway) == (
        "filtered",
        "position",
        "position_soon",
        (("min", 1), ("every", 2)),
        "",
    )
    assert (
        "not repeated on Packet: OH2XYZ's position: its last position went on 1 min ago (2 min between positions)"
        in (caplog.messages)
    )


def test_a_packet_from_the_internet_that_asks_for_us_is_an_entry_and_counted_held() -> None:
    rig = wide()
    rig.hear(frame("TCPIP*,WIDE2-1"))
    assert rig.tnc.sent == [] and rig.stats.digipeat_held == 1
    assert [(e.kind, e.reason) for e in rig.digi.digi_log.entries()] == [("filtered", "internet")]


def test_a_gateway_passes_a_position_onto_a_slow_radio_once_in_five_minutes(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = hf_rig(PAIR)
    rig.hear(frame("OH2GBA-12", info=b"!6010.20N/02456.40E>"))
    rig.clock.advance(REPEAT_POSITION_SEC + 60)
    rig.hear(frame("OH2GBA-12", info=b"!6011.20N/02456.40E>"))
    assert len(rig.hf.sent) == 1 and rig.hf.stats.passed[FM_ID].held == 1
    entry = rig.digi.digi_log.entries()[-1]
    assert (entry.kind, entry.gateway, entry.heard_on, entry.sent_on, entry.reason, entry.params) == (
        "filtered",
        "OH2GBA-12",
        FM_ID,
        HF_ID,
        "position_soon",
        (("min", 3), ("every", 5)),
    )
    assert (
        "not passed by the gateway OH2GBA-12 from Packet to Mercury: OH2XYZ's position: its last position went on"
        " 3 min ago (5 min between positions)"
    ) in caplog.messages


def test_a_gateway_passes_a_message_and_then_the_senders_position_whatever_the_fifteen_minutes_say() -> None:
    rig = hf_rig(PAIR)
    rig.hear(frame("OH2GBA-12", info=b"!6010.20N/02456.40E>"), radio_id=HF_ID)
    rig.clock.advance(REPEAT_POSITION_SEC)
    rig.hear(frame("OH2GBA-12", info=b"!6010.20N/02456.40E>a"), radio_id=HF_ID)
    rig.hear(frame("OH2GBA-12", info=b":OH2GAX   :hello{7"), radio_id=HF_ID)
    rig.hear(frame("OH2GBA-12", info=b"!6010.20N/02456.40E>b"), radio_id=HF_ID)
    rig.hear(frame("OH2GBA-12", info=b"!6010.20N/02456.40E>c"), radio_id=HF_ID)
    assert [f.info[-2:] for f in rig.tnc.sent] == [b"E>", b"{7", b">b"], (
        "the position held before the message, the message, the position after it, and no more"
    )


# ---- a slow radio's repeat: the copies that drop it, the clock set back


def test_on_mercury_the_sources_own_retry_does_not_drop_the_waiting_repeat_and_another_stations_copy_does() -> None:
    rig = hf_rig(slot=3)
    rig.hear(frame("WIDE1-1", info=b">a"), radio_id=HF_ID)
    rig.clock.advance(1)
    rig.hear(frame("WIDE1-1", info=b">a"), radio_id=HF_ID)
    ticks(rig, 3 * FRAME_SEC)
    assert len(rig.hf.sent) == 1
    rig.hear(frame("WIDE1-1", source="OH2ABC", info=b">b"), radio_id=HF_ID)
    rig.clock.advance(1)
    rig.hear(frame("OH2RCH*", source="OH2ABC", info=b">b"), radio_id=HF_ID)
    ticks(rig, 3 * FRAME_SEC)
    assert len(rig.hf.sent) == 1 and rig.digi.digi_log.entries()[-1].reason == "heard_again"


def test_on_mercury_a_repeat_waiting_when_the_clock_goes_back_an_hour_is_dropped_and_holds_nothing_after_it() -> None:
    rig = hf_rig(slot=3)
    rig.hear(frame("WIDE1-1", info=b">a"), radio_id=HF_ID)
    rig.clock.advance(-3600)
    rig.digi.passer.tick()
    rig.hear(frame("WIDE1-1", source="OH2ABC", info=b">b"), radio_id=HF_ID)
    ticks(rig, 3 * FRAME_SEC + 1)
    assert [f.source.call for f in rig.hf.sent] == ["OH2ABC"] and rig.hf.stats.digipeat_held == 0


@pytest.mark.parametrize(("path", "sent"), [("WIDE2-2", 0), ("WIDE1-1", 1)])
def test_on_mercury_a_waiting_repeat_goes_only_while_the_choice_still_answers_its_hop(path: str, sent: int) -> None:
    rig = with_mode(hf_rig(slot=3), "wide", radio=HF_ID)
    rig.hear(frame(path), radio_id=HF_ID)
    ticks(rig, FRAME_SEC)
    with_mode(rig, "fillin", radio=HF_ID)
    ticks(rig, 3 * FRAME_SEC)
    assert len(rig.hf.sent) == sent, "a fill-in answers WIDE1-1, not WIDE2-2"
