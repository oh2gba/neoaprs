"""The ack of a message that came through a digipeater or an iGate waits until the copies of the message
are over (neoaprs/services/acks.py, inbox.py, policy.ACK_SETTLE_SEC): a further copy starts the wait
again, ACK_SETTLE_MAX_SEC bounds it, and one ack goes for all the copies. A message heard direct, and
one on a slow radio, is acked at once."""

import random
from dataclasses import replace
from pathlib import Path

from neoaprs.messagelog import MessageLog
from neoaprs.packet import Packet, ThirdParty
from neoaprs.policy import ACK_SETTLE_MAX_SEC, ACK_SETTLE_RANDOM_SEC, ACK_SETTLE_SEC
from neoaprs.radiotypes import type_of
from neoaprs.services.acks import ACK_HOLD_MAX_SEC
from neoaprs.source import Source
from tests.support.storedb import log_at
from tests.support.stubtnc import StubTnc
from tests.test_messaging import Rig, started_rig

ACK = "OH2GBA>APZNEO,WIDE1-1,WIDE2-1::OH2RDG   :ack12"


class Draws(random.Random):
    """The random part of the wait is always `part` of its most."""

    def __init__(self, part: float) -> None:
        super().__init__()
        self.part = part

    def uniform(self, a: float, b: float) -> float:
        return a + (b - a) * self.part


async def rig_with(tmp_path: Path, part: float = 1.0, tnc: StubTnc | None = None) -> Rig:
    if tnc is None:
        rig = await started_rig(tmp_path)
    else:
        log, _, clock = await log_at(tmp_path, MessageLog)
        rig = Rig(log, clock, tnc)
        await rig.start()
    rig.m.acks.draws = Draws(part)
    return rig


VIA_DIGI = ("WIDE1*", "OH2RCH-2*", "WIDE2-2")


def message(rig: Rig, text: str = "Moi!") -> Packet:
    """The message 12 of OH2RDG as heard through OH2RCH-2."""
    return rig.heard("OH2RDG", "OH2GBA", text, "12", path=VIA_DIGI)


async def test_the_ack_of_a_message_heard_through_a_digipeater_goes_out_after_the_wait_and_its_random_part(
    tmp_path: Path,
) -> None:
    rig = await rig_with(tmp_path, part=0.5)
    rig.m.on_packet(message(rig))
    await rig.pass_time(ACK_SETTLE_SEC + ACK_SETTLE_RANDOM_SEC / 2 - 0.5)
    assert rig.tnc.sent == []
    await rig.pass_time(0.5)
    assert rig.tnc.lines() == [ACK]


async def test_a_message_heard_direct_is_acked_at_once(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path)
    rig.m.on_packet(replace(message(rig), path=("WIDE1-1", "WIDE2-1")))
    assert rig.tnc.lines() == [ACK]


async def test_each_further_copy_starts_the_wait_again_and_all_the_copies_get_one_ack(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path, part=0.0)
    rig.m.on_packet(message(rig))
    await rig.pass_time(3)
    rig.m.on_packet(replace(message(rig), path=("WIDE1*", "OH2RCH-2*", "OH2RCH-3*")))
    await rig.pass_time(ACK_SETTLE_SEC - 1)
    assert rig.tnc.sent == [], "the second copy came 3 s after the first: the wait runs from it"
    await rig.pass_time(1)
    await rig.pass_time(20)
    assert rig.tnc.lines() == [ACK]


async def test_copies_that_keep_coming_hold_the_ack_no_longer_than_the_most(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path, part=1.0)
    rig.m.on_packet(message(rig))
    for _ in range(int(ACK_SETTLE_MAX_SEC) - 1):
        await rig.pass_time(1)
        rig.m.on_packet(message(rig))
    assert rig.tnc.sent == []
    await rig.pass_time(1)
    assert rig.tnc.lines() == [ACK]


async def test_a_message_an_igate_put_on_the_air_waits_too(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path)
    gated = replace(
        message(rig),
        source="OH7JHF-1",
        path=(),
        third_party=ThirdParty("OH2RDG", "APRS", ("TCPIP", "OH7JHF-1*")),
        via="rf-gated",
    )
    rig.m.on_packet(gated)
    assert rig.tnc.sent == []
    await rig.pass_time(ACK_SETTLE_SEC + ACK_SETTLE_RANDOM_SEC)
    assert rig.tnc.lines() == [ACK]


async def test_a_numbered_query_through_a_digipeater_waits_and_so_does_the_ack_of_a_retry_after_thirty_seconds(
    tmp_path: Path,
) -> None:
    rig = await rig_with(tmp_path)
    rig.m.on_packet(rig.heard("OH2RDG", "OH2GBA", "?APRSP", "07", path=VIA_DIGI))
    assert rig.tnc.sent == []
    await rig.pass_time(ACK_SETTLE_SEC + ACK_SETTLE_RANDOM_SEC)
    assert [line.rsplit(":", 1)[1] for line in rig.tnc.lines()] == ["ack07"]
    await rig.pass_time(30)
    rig.m.on_packet(message(rig))
    rig.m.on_packet(rig.heard("OH2RDG", "OH2GBA", "?APRSP", "07", path=VIA_DIGI))
    assert len(rig.tnc.sent) == 1
    await rig.pass_time(ACK_SETTLE_SEC + ACK_SETTLE_RANDOM_SEC)
    assert sorted(line.rsplit(":", 1)[1] for line in rig.tnc.lines()) == ["ack07", "ack07", "ack12"]


async def test_on_a_slow_radio_the_ack_goes_at_once(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path, tnc=StubTnc(rtype=type_of("mercury"), max_frame=123))
    rig.m.on_packet(message(rig))
    assert [line.rsplit(":", 1)[1] for line in rig.tnc.lines()] == ["ack12"]


async def test_an_ack_that_fell_due_while_no_radio_could_send_is_dropped_not_sent_long_after(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path)
    rig.m.on_packet(message(rig))
    await rig.radio(Source.State.WAITING)
    await rig.pass_time(ACK_SETTLE_MAX_SEC + ACK_HOLD_MAX_SEC + 1)
    await rig.radio(Source.State.CONNECTED)
    await rig.pass_time(1)
    assert rig.tnc.sent == [] and rig.m.acks.settling == {}


async def test_a_copy_heard_direct_while_the_ack_waits_lets_it_go_at_once(tmp_path: Path) -> None:
    rig = await rig_with(tmp_path, part=1.0)
    rig.m.on_packet(message(rig))
    await rig.pass_time(1)
    rig.m.on_packet(replace(message(rig), path=()))
    await rig.pass_time(0)
    assert len(rig.tnc.sent) == 1, "a station heard direct is acked as one heard direct is"
