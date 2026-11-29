"""Since when a radio is on its band (neoaprs/station.py `BandSince`) and the gateways' way back after a band
change (neoaprs/services/passback.py, passrows.py): what came on a radio before its dial left that band is
not answered the way it came."""

from datetime import datetime, timedelta

from neoaprs.radiotype import FM_ID, HF_ID, RadioId
from neoaprs.services.digipeater import Digipeater
from neoaprs.services.passback import PassedMessages, Ways
from neoaprs.station import BandSince
from neoaprs.tnc2line import frame_of
from tests.support.clock import FixedClock
from tests.test_digipeater import Rig, frame
from tests.test_pass_rows import ACK, pair_rig, passed_from_hf
from tests.test_pass_way_back import MESSAGE, REPLY
from tests.test_pass_way_back import pair_rig as way_rig
from tests.test_pass_back import passed

WAY_BACK = "HG7WHD>APZNEO,OH2GBA-15*,OH2RCH-2,OH2RDK-7::OH2DPN   :ACK :){08}BX"
NO_WAY_BACK = "HG7WHD>APZNEO,OH2GBA-15*,WIDE2-1::OH2DPN   :ACK :){08}BX"


def test_the_band_since_changes_only_when_the_band_string_changes() -> None:
    clock, bands = FixedClock(), BandSince()
    start = clock.now
    assert bands.note(1, None, start) is None, "an unknown dial says nothing"
    assert bands.note(1, "20m", start) is None, "the first band seen: since as far back as is known"
    assert bands.note(1, "20m", start + timedelta(seconds=60)) is None
    assert bands.note(1, "40m", start + timedelta(seconds=120)) == start + timedelta(seconds=120)
    assert bands.note(1, None, start + timedelta(seconds=180)) == start + timedelta(seconds=120)
    assert bands.note(1, "40m", start + timedelta(seconds=240)) == start + timedelta(seconds=120)
    assert bands.note(1, "20m", start + timedelta(seconds=300)) == start + timedelta(seconds=300)
    assert bands.note(2, "20m", start + timedelta(seconds=300)) is None, "each radio its own"


def test_a_way_or_a_passed_message_from_before_the_band_change_of_the_radio_it_came_on_holds_no_more() -> None:
    now = FixedClock().now
    later = now + timedelta(seconds=10)
    ways, book = Ways(), PassedMessages()
    ways.note("OH2DPN", 1, 2, ("OH2RCH-2",), now)
    book.note(passed(now))  # heard on radio 1, sent on radio 2

    def changed(radio: RadioId) -> datetime | None:
        return later if radio == 1 else None

    assert ways.way("OH2DPN", 1, 2, later, lambda radio: None) == ("OH2RCH-2",)
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, later, take=False, since=lambda radio: now) is not None
    assert ways.way("OH2DPN", 1, 2, later, changed) is None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, later, since=changed) is None


def banded(rig: Rig, bands: dict[RadioId, str]) -> Rig:
    rig.digi = Digipeater(rig.radios, lambda: rig.config, rig.clock, band=bands.get)
    return rig


def test_a_reply_goes_back_the_way_the_message_came_only_while_its_radio_is_on_that_band() -> None:
    bands = {FM_ID: "145000000 Hz", HF_ID: "20m"}
    rig = banded(way_rig(), bands)
    rig.hear(frame_of(MESSAGE))
    rig.clock.advance(26)
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    bands[HF_ID] = "40m"  # the far radio's band changes nothing
    rig.clock.advance(31)
    rig.hear(frame_of(REPLY.replace(b"{08}", b"{09}")), radio_id=HF_ID)
    bands[FM_ID] = "433000000 Hz"
    rig.clock.advance(31)
    rig.hear(frame_of(REPLY.replace(b"{08}", b"{10}")), radio_id=HF_ID)
    assert rig.tnc.lines() == [WAY_BACK, WAY_BACK.replace("{08}", "{09}"), NO_WAY_BACK.replace("{08}", "{10}")]


def test_an_ack_goes_back_to_the_radio_the_message_came_on_only_while_it_is_on_that_band() -> None:
    bands = {FM_ID: "145000000 Hz", HF_ID: "20m"}
    rig = banded(pair_rig(), bands)
    passed_from_hf(rig)
    bands[FM_ID] = "433000000 Hz"  # the radio the ack is heard on: nothing changes
    rig.hear(frame("", source="OH2GAX", info=ACK))
    assert len(rig.hf.sent) == 1

    rig = banded(pair_rig(), bands)
    passed_from_hf(rig)
    bands[HF_ID] = "40m"
    rig.hear(frame("", source="OH2GAX", info=ACK))
    assert rig.hf.sent == []
