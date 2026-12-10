"""The Fill-in's wait on a fast radio (neoaprs/services/digipeater.py) on stub lines and a held clock: what is
checked again when the wait is over, what ends a wait, and what the digipeater's log says of each packet."""

from dataclasses import replace
from datetime import timedelta

from neoaprs.policy import FILL_IN_WAIT_SEC
from neoaprs.radiospec import RadioSpec
from neoaprs.radiotype import FM_ID, HF_ID
from tests.test_digi_wide import wait
from tests.test_digipeater import INFO, Rig, frame


def two_fill_ins() -> Rig:
    """Radio 1 and radio 2, both of a fast kind, each with a Fill-in that waits."""
    specs = tuple(
        RadioSpec(radio, "fm", "kiss", "", True, radio, settings={"digipeat": "fillin"}) for radio in (FM_ID, HF_ID)
    )
    return Rig(specs, wait_sec=FILL_IN_WAIT_SEC)


def test_a_tick_in_the_same_instant_as_the_packet_keeps_its_wait() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1"))
    rig.digi.tick()
    assert rig.digi.waiting() == 1
    wait(rig)
    assert len(rig.tnc.sent) == 1


def test_a_wait_dropped_for_the_clock_going_back_leaves_the_one_due_in_the_same_tick() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1", info=b">one"))
    rig.clock.advance(-3600)
    rig.hear(frame("WIDE1-1", source="OH2ABC", info=b">two"))
    wait(rig)
    assert [f.info for f in rig.tnc.sent] == [b">two"] and rig.digi.waiting() == 0


def test_a_second_position_of_a_station_heard_during_the_wait_is_held_when_its_wait_is_over() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1", info=INFO + b" one"))
    rig.clock.advance(1)
    rig.hear(frame("WIDE1-1", info=INFO + b" two"))
    wait(rig, FILL_IN_WAIT_SEC - 1)
    assert [f.info for f in rig.tnc.sent] == [INFO + b" one"]
    wait(rig, 1)
    assert [f.info for f in rig.tnc.sent] == [INFO + b" one"], "the filters are asked again after the wait"
    entries = rig.digi.digi_log.entries()
    assert [(e.kind, e.at) for e in entries] == [
        ("repeated", rig.clock() - timedelta(seconds=1)),
        ("filtered", rig.clock()),
    ]
    assert entries[1].reason is not None and entries[1].heard_on == entries[1].sent_on == FM_ID
    assert entries[1].path_in == "WIDE1-1"


def test_nothing_waiting_goes_once_the_station_may_not_transmit() -> None:
    rig = two_fill_ins()
    rig.hear(frame("WIDE1-1"))
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    assert rig.digi.waiting() == 2
    rig.set(station_transmit=False)
    wait(rig)
    assert rig.tnc.sent == [] and rig.hf.sent == [] and rig.digi.waiting() == 0


def test_a_radio_removed_or_set_to_wide_during_the_wait_sends_nothing_and_the_next_wait_still_goes() -> None:
    for change in ("removed", "wide"):
        rig = two_fill_ins()
        rig.hear(frame("WIDE1-1"))
        rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
        if change == "removed":
            rig.radios.radios = [r for r in rig.radios.radios if r.id != FM_ID]
        else:
            [first] = [r for r in rig.radios.radios if r.id == FM_ID]
            first.spec = replace(first.spec, settings={"digipeat": "wide"})
        wait(rig)
        assert rig.tnc.sent == [] and len(rig.hf.sent) == 1, change


def test_a_fill_in_after_its_wait_sends_the_bytes_of_the_heard_frame_with_its_path_changed() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    wait(rig)
    [sent] = rig.tnc.sent
    assert rig.tnc.raw == [rig.tnc.raw[0]] and rig.tnc.raw[0].endswith(INFO)
    [entry] = rig.digi.digi_log.entries()
    assert (entry.at, entry.heard_on, entry.sent_on) == (rig.clock(), FM_ID, FM_ID)
    assert (entry.path_in, entry.path_out) == ("WIDE1-1,WIDE2-1", sent.path_text)


def test_a_copy_heard_again_is_told_with_its_radio_and_the_time_it_was_heard() -> None:
    rig = Rig(wait_sec=FILL_IN_WAIT_SEC)
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    rig.clock.advance(2)
    rig.hear(frame("OH2RCH-2*,WIDE2-1"))
    heard_at = rig.clock()
    wait(rig)
    [entry] = rig.digi.digi_log.entries()
    assert (entry.reason, entry.at, entry.heard_on, entry.sent_on) == ("heard_again", heard_at, FM_ID, FM_ID)


def test_a_packet_whose_text_cannot_be_read_is_held_as_unreadable() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1", info=b"!garbage"))
    assert rig.tnc.sent == []
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.reason) == ("filtered", "unreadable")
