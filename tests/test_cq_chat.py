"""The CQ chat of each radio that can send (neoaprs/services/messaging.py, inbox.py): a line heard on a
radio to CQ, ALL or QST is kept as an overheard row with its radio, once however many digipeaters
repeat it, and never goes to the message board; a line of ours goes out once on the radio named, by its
path, and keeps that radio; a radio's chat is emptied alone; Delete all leaves only the email gateway."""

from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs.bulletin import BulletinRecord
from neoaprs.bulletinlog import BulletinLog
from neoaprs.message import EMAIL_GATEWAY, MessagingError
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.services.bulletins import Bulletins
from tests.support.storedb import log_at
from tests.test_messaging import Rig, started_rig, with_hf


@pytest.fixture
async def rig(tmp_path: Path) -> Rig:
    return await started_rig(tmp_path)


@pytest.mark.parametrize("group", ["CQ", "ALL", "QST", "cq"])
async def test_a_line_heard_to_a_group_is_kept_with_its_radio_and_never_goes_to_the_board(rig: Rig, group: str) -> None:
    rig.m.on_packet(replace(rig.heard("OH2AAA", group, "QRV on 144.800"), radio_id=FM_ID))
    await rig.settled()
    [record] = rig.m.records()
    assert (record.state, record.to_call, record.radio_id, record.text) == (
        "overheard",
        group.upper(),
        FM_ID,
        "QRV on 144.800",
    )
    assert rig.board == [] and rig.tnc.sent == [], "not the board's, never acked"


async def test_a_copy_through_a_digipeater_is_the_same_line(rig: Rig) -> None:
    rig.m.on_packet(replace(rig.heard("OH2AAA", "CQ", "anyone?", path=("WIDE1-1",)), radio_id=FM_ID))
    rig.m.on_packet(replace(rig.heard("OH2AAA", "CQ", "anyone?", path=("OH2RCH-1*", "WIDE2-1")), radio_id=FM_ID))
    await rig.settled()
    assert [r.text for r in rig.m.records()] == ["anyone?"]


async def test_a_line_of_ours_to_cq_goes_once_on_the_radio_named_and_keeps_it(rig: Rig) -> None:
    hf = with_hf(rig, rig.radios)
    record = await rig.m.send("CQ", "CQ CQ de OH2GBA", radio=HF_ID)
    assert record.radio_id == HF_ID and record.msg_id is None and record.attempts_max == 1
    assert record.state == "unconfirmed", "sent once, nobody acks it"
    assert [f.info for f in hf.sent] == [b":CQ       :CQ CQ de OH2GBA"] and rig.tnc.sent == []
    await rig.settled()
    [kept] = await rig.log.recent()
    assert kept.radio_id == HF_ID


async def test_a_radio_is_named_only_for_a_line_to_a_group_and_must_be_one_that_sends(rig: Rig) -> None:
    with pytest.raises(MessagingError, match="only for a line to CQ"):
        await rig.m.send("OH2AAA", "hi", radio=FM_ID)
    with pytest.raises(MessagingError):
        await rig.m.send("CQ", "hi", radio=HF_ID)
    assert rig.m.records() == []


async def test_a_line_to_cq_is_refused_while_the_station_is_rx_only(rig: Rig) -> None:
    rig.config = replace(rig.config, station_transmit=False)
    with pytest.raises(MessagingError) as refused:
        await rig.m.send("CQ", "anyone?", radio=FM_ID)
    assert refused.value.code == "transmit.off"
    assert rig.m.records() == [] and rig.tnc.sent == []


async def test_emptying_a_radios_cq_chat_leaves_the_other_radios_and_the_conversations(rig: Rig) -> None:
    with_hf(rig, rig.radios)
    rig.m.on_packet(replace(rig.heard("OH2AAA", "CQ", "on one"), radio_id=FM_ID))
    rig.m.on_packet(replace(rig.heard("OH2BBB", "QST", "on two"), radio_id=HF_ID))
    rig.m.on_packet(replace(rig.heard("OH2CCC", "OH2GBA", "to us", "1"), radio_id=FM_ID))
    await rig.m.send("ALL", "ours on one", radio=FM_ID)
    await rig.settled()
    assert await rig.m.delete_group(FM_ID) == 2
    assert sorted(r.text for r in rig.m.records()) == ["on two", "to us"]
    await rig.settled()
    assert [r.text for r in await rig.log.recent(overheard=True)] == ["on two"]
    assert await rig.m.delete_group(FM_ID) == 0, "an empty chat is no error"


async def test_delete_all_removes_every_message_but_the_email_gateways_and_cancels_what_is_being_sent(
    rig: Rig,
) -> None:
    rig.m.on_packet(replace(rig.heard("OH2AAA", "CQ", "a CQ"), radio_id=FM_ID))
    rig.m.on_packet(rig.heard("OH2AAA", "OH2BBB", "overheard"))
    rig.m.on_packet(rig.heard("OH2CCC", "OH2GBA", "to us", "1"))
    await rig.m.send("OH2CCC", "ours, being sent")
    await rig.m.send(EMAIL_GATEWAY, "someone@example.org hello")
    await rig.settled()
    rig.removed.clear()
    assert await rig.m.delete_all() == 4
    assert [r.to_call for r in rig.m.records()] == [EMAIL_GATEWAY]
    assert any(r.state == "cancelled" and r.text == "ours, being sent" for r in rig.changed)
    await rig.settled()
    assert [r.to_call for r in await rig.log.recent()] == [EMAIL_GATEWAY]
    assert await rig.log.recent(overheard=True) == []


async def test_the_board_lets_go_of_the_group_lines_it_kept_before_and_takes_no_new_one(tmp_path: Path) -> None:
    log, _, clock = await log_at(tmp_path, BulletinLog)
    at = clock()
    for slot in ("CQ", "BLN1"):
        log.save(BulletinRecord("OH2AAA", slot, "", "group" if slot == "CQ" else "bulletin", "text", at, at))
    assert log.db is not None
    await log.db.barrier()
    board = Bulletins(log, clock)
    await board.start()
    assert [r.slot for r in board.records()] == ["BLN1"]
    assert [r.slot for r in await log.all()] == ["BLN1"]


async def test_sending_a_line_to_cq_again_is_refused_while_its_radio_is_gone(rig: Rig) -> None:
    with_hf(rig, rig.radios)
    record = await rig.m.send("CQ", "CQ CQ de OH2GBA", radio=HF_ID)
    rig.radios.on.discard(HF_ID)
    with pytest.raises(MessagingError):
        rig.m.retry(record.id)
    assert rig.tnc.sent == []


async def test_a_line_to_cq_is_told_by_the_number_it_is_kept_under(rig: Rig) -> None:
    told: list[int] = []
    rig.m.inbox._group = lambda record: told.append(record.id)
    rig.m.on_packet(replace(rig.heard("OH2AAA", "CQ", "anyone?"), radio_id=FM_ID))
    await rig.settled()
    [record] = rig.m.records()
    assert told == [record.id] and record.id > 0
