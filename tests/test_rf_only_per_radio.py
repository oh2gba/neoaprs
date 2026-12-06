"""Radio only of a station is kept for each radio (item 184): a message and its ack carry RFONLY on the radio it is
ticked for and on no other, from the seats of the sender and of the station that answers, on the test air."""

from pathlib import Path

import pytest

from neoaprs.radiospec import FM_ID, HF_ID
from tests.support.planair import GW, HF, acks, gateway_air, messages, path, received, state
from tests.support.testair import AirWorld

SLOW = pytest.mark.slow("runs whole stations and made-up Mercury modems on the test air")


@SLOW
async def test_a_station_on_default_that_is_radio_only_sends_the_default_path_with_rfonly_and_its_ack_comes_so(
    tmp_path: Path,
) -> None:
    w = AirWorld(tmp_path)
    a = await w.add("OH2AA", fm=True, hf=False, **{"beacon/path": "WIDE2-2"})
    b = await w.add("OH2BB", 60.3, 25.1, fm=True, hf=False, **{"beacon/path": "WIDE2-2"})
    w.packet.digipeater("OH2DD")
    w.link("OH2AA", "OH2DD")
    w.link("OH2DD", "OH2BB")
    await w.start()
    await a.ctl.prefbook.set_rf_only("OH2BB", True, FM_ID)
    assert a.ctl.prefbook.path_on("OH2BB", FM_ID) is None, "the station is still on Default"
    record = await a.ctl.messaging.send("OH2BB", "Moi")
    assert await w.run(200, stop=lambda: state(a, record) == "acked")
    assert [path(f) for f in messages(w.packet_sent_by("OH2AA"), "OH2BB")][0] == "WIDE2-2,RFONLY"
    assert path(acks(w.packet_sent_by("OH2BB"), "OH2AA")[0]).endswith("RFONLY"), "B answers as it was asked"
    assert received(b, "OH2AA") == ["Moi"]
    await a.ctl.prefbook.set_rf_only("OH2BB", False, FM_ID)
    second = await a.ctl.messaging.send("OH2BB", "Toinen")
    assert await w.run(200, stop=lambda: state(a, second) == "acked")
    assert [path(f) for f in messages(w.packet_sent_by("OH2AA"), "OH2BB")][-1] == "WIDE2-2"


@SLOW
async def test_the_tick_of_one_radio_is_not_the_other_radios_from_the_seat_of_a_station_with_two(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    opening = await s.hf.ctl.messaging.send(GW, "Moi")
    assert await s.w.run(200, stop=lambda: state(s.hf, opening) == "acked")
    await s.gw.ctl.prefbook.set_rf_only(HF, True, FM_ID)
    first = await s.gw.ctl.messaging.send(HF, "Yksi")
    assert await s.w.run(200, stop=lambda: state(s.gw, first) == "acked")
    assert [path(f) for f in messages(s.w.hf_sent_by(GW), HF)] == [""], "ticked for the 2 m radio only: none here"
    await s.gw.ctl.prefbook.set_rf_only(HF, True, HF_ID)
    second = await s.gw.ctl.messaging.send(HF, "Kaksi")
    assert await s.w.run(200, stop=lambda: state(s.gw, second) == "acked")
    assert [path(f) for f in messages(s.w.hf_sent_by(GW), HF)][-1] == "RFONLY"
    assert received(s.hf, GW) == ["Yksi", "Kaksi"]
