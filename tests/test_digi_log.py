"""The list of what the station repeated or passed (neoaprs/digilog.py) as the digipeater and the
pairs write it, and its topic `digi_log` through the page socket."""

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


def test_what_is_held_or_dropped_is_no_entry() -> None:
    rig = hf_rig(slot=1)
    rig.hear(frame("WIDE1-1", info=b">" + b"x" * 100), radio_id=HF_ID)
    rig.hear(frame("WIDE1-1", info=b">one"), radio_id=HF_ID)
    ticks(rig, 1)
    rig.hear(frame("OH2RCH*", info=b">one"), radio_id=HF_ID)
    ticks(rig, 10)
    assert rig.digi.digi_log.entries() == []


def test_fifty_one_entries_keep_the_newest_fifty_and_the_signal_names_the_new_and_the_dropped() -> None:
    clock, ring, told = FixedClock(), DigiLog(), []
    ring.changed.connect(told.append)
    for n in range(DIGI_LOG_MAX + 1):
        ring.add(clock(), "repeated", 1, 1, f"OH3AB{n}", "WIDE1-1", "OH2GBA*")
    assert DIGI_LOG_MAX == 50 and [e.id for e in ring.entries()] == list(range(2, 52))
    assert told[0] == [1] and told[-1] == [51, 1]
    assert ring.entry(1) is None and ring.entry(51) == ring.entries()[-1]


def test_an_entry_is_a_row_of_its_model() -> None:
    ring = DigiLog()
    entry = ring.add(FixedClock()(), "passed", 1, 2, "OH3ABC-9", "", "OH2GBA-12*")
    assert DigiLogRow.of(entry) == {
        "at": "2026-10-21T12:00:00Z",
        "kind": "passed",
        "heard_on": 1,
        "sent_on": 2,
        "source": "OH3ABC-9",
        "path_in": "",
        "path_out": "OH2GBA-12*",
    }
    DigiLogRow.model_validate(DigiLogRow.of(entry))


async def test_a_page_is_told_each_repeat_as_a_set_of_its_row(tmp_path: Path) -> None:
    e = Env(tmp_path, web=True, settings={"digi/enabled": "true"})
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
