"""The list of what the digipeater and the gateways dealt with (neoaprs/digilog.py): what they
repeated, passed or left unsent, and its topic `digi_log` through the page socket."""

from pathlib import Path

from neoaprs.digilog import DIGI_LOG_MAX, DigiLog
from neoaprs.mercury import FRAME_SEC
from neoaprs.pairsetting import PairSpec
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.web.digiwire import DigiLogRow
from tests.support.air import on_air, said
from tests.support.clock import FixedClock
from tests.support.env import Env
from tests.test_digipeater import INFO, Rig, frame, hf_rig, ticks
from tests.test_pass_rows import msg


def test_a_repeat_on_packet_is_one_entry_heard_and_sent_on_its_radio() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    [entry] = rig.digi.digi_log.entries()
    assert (entry.id, entry.at, entry.kind, entry.heard_on, entry.sent_on) == (1, rig.clock(), "repeated", FM_ID, FM_ID)
    assert (entry.source, entry.path_in, entry.path_out) == ("OH2XYZ", "WIDE1-1,WIDE2-1", "OH2GBA*,WIDE2-1")


def test_a_repeat_on_mercury_is_one_entry_when_it_is_sent_and_none_while_it_waits() -> None:
    rig = hf_rig(slot=2)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    assert rig.digi.digi_log.entries() == []
    ticks(rig, 2 * FRAME_SEC)
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.heard_on, entry.sent_on, entry.path_in, entry.path_out) == (
        "repeated",
        HF_ID,
        HF_ID,
        "WIDE1-1",
        "OH2GBA*",
    )


def test_a_pass_is_one_entry_from_the_radio_heard_on_to_the_other() -> None:
    rig = hf_rig(PairSpec(FM_ID, HF_ID, True, 12))
    rig.hear(frame("OH2RCH-2*,OH2GBA-12", source="OH3ABC", info=msg()))
    [entry] = rig.digi.digi_log.entries()
    assert (entry.kind, entry.heard_on, entry.sent_on, entry.source) == ("passed", FM_ID, HF_ID, "OH3ABC")
    assert (entry.path_in, entry.path_out) == ("OH2RCH-2*,OH2GBA-12", "OH2RCH-2,OH2GBA-12*")


def test_what_is_held_or_dropped_is_an_entry_with_the_reason_as_a_code_and_its_values() -> None:
    rig = hf_rig(slot=1)
    rig.hear(frame("WIDE1-1", info=b">" + b"x" * 100), radio_id=HF_ID)
    rig.hear(frame("WIDE1-1", source="OH2ABC", info=b">one"), radio_id=HF_ID)
    ticks(rig, 1)
    rig.hear(frame("OH2RCH*", source="OH2ABC", info=b">one"), radio_id=HF_ID)
    ticks(rig, 10)
    assert [(e.kind, e.source, e.what, e.reason, e.params, e.path_out) for e in rig.digi.digi_log.entries()] == [
        ("filtered", "OH2XYZ", "status", "too_long", (("bytes", 124), ("most", 123)), ""),
        ("filtered", "OH2ABC", "status", "heard_again", (), ""),
    ]


def test_a_packet_that_asks_for_nothing_of_ours_and_our_own_are_no_entry() -> None:
    rig = Rig()
    rig.hear(frame("WIDE2-1", info=b">not for a fill-in"))
    rig.hear(frame("OH2RCH-2", info=b">for another"))
    rig.hear(frame("WIDE1-1", source="OH2GBA", info=b">ours"))
    rig.hear(frame("OH2GBA*,WIDE1-1", source="OH2ABC", info=b">through us"))
    assert rig.digi.digi_log.entries() == []


def test_two_hundred_and_one_entries_keep_the_newest_two_hundred_and_the_signal_names_the_new_and_the_dropped() -> None:
    clock, ring, told = FixedClock(), DigiLog(), []
    ring.changed.connect(told.append)
    for n in range(DIGI_LOG_MAX + 1):
        ring.add(clock(), "repeated", 1, 1, f"OH3AB{n}", "WIDE1-1", "OH2GBA*")
    assert DIGI_LOG_MAX == 200 and [e.id for e in ring.entries()] == list(range(2, 202))
    assert told[0] == [1] and told[-1] == [201, 1]
    assert ring.entry(1) is None and ring.entry(201) == ring.entries()[-1]


def test_an_entry_is_a_row_of_its_model() -> None:
    ring = DigiLog()
    entry = ring.add(FixedClock()(), "passed", 1, 2, "OH3ABC-9", "", "OH2GBA-12*", what="message", gateway="OH2GBA-12")
    assert DigiLogRow.of(entry) == {
        "at": "2026-10-21T12:00:00Z",
        "kind": "passed",
        "heard_on": 1,
        "sent_on": 2,
        "source": "OH3ABC-9",
        "path_in": "",
        "path_out": "OH2GBA-12*",
        "what": "message",
        "gateway": "OH2GBA-12",
        "reason": None,
        "params": {},
    }
    DigiLogRow.model_validate(DigiLogRow.of(entry))
    held = ring.add(
        FixedClock()(),
        "filtered",
        1,
        1,
        "OH3ABC-9",
        "WIDE1-1",
        "",
        what="position",
        reason="position_still",
        params=(("min", 7), ("every", 15), ("m", 100)),
    )
    row = DigiLogRow.of(held)
    assert (row["kind"], row["path_out"], row["gateway"], row["reason"], row["params"]) == (
        "filtered",
        "",
        "",
        "position_still",
        {"min": 7, "every": 15, "m": 100},
    )
    DigiLogRow.model_validate(row)


async def test_a_page_is_told_each_repeat_as_a_set_of_its_row(tmp_path: Path) -> None:
    e = Env(tmp_path, web=True, settings={"digi/enabled": "wide"})
    await e.start()
    page = await e.ws()
    first = await page.expect("state", "digi_log")
    assert first["value"] == {}
    e.feed(on_air("OH2XYZ", INFO, path="WIDE1-1,WIDE2-1"))
    await said(e)
    await page.until(lambda: len(page.topics["digi_log"]) == 1)
    row = page.topics["digi_log"]["1"]
    assert (row["kind"], row["heard_on"], row["sent_on"], row["source"], row["path_out"]) == (
        "repeated",
        1,
        1,
        "OH2XYZ",
        "OH2GBA*,WIDE2-1",
    )
    await e.stop()
