"""The gateway plan's cases for part B, the gateway (aprs-reference/gateway-plan.md), on the test air from
every seat: the 2 m station, the gateway and the HF stations are whole NeoAPRS stations."""

from pathlib import Path

import pytest

from neoaprs.radiospec import FM_ID, HF_ID
from neoaprs.services import passrows
from tests.support.planair import (
    GW,
    HF,
    HF2,
    RCH,
    RDG,
    TWO,
    acks,
    attempts,
    exchange_typed,
    gateway_air,
    messages,
    path,
    received,
    state,
)

SLOW = pytest.mark.slow("runs whole stations and made-up Mercury modems on the test air")


def lose_first(s: object, sender: str, receiver: str, what: bytes) -> None:
    """The first HF frame from `sender` to `receiver` that holds `what` is lost."""
    w = s.w  # type: ignore[attr-defined]
    lost: list[bool] = []
    before = w.air.lose

    def lose(a: object, b: object, payload: bytes) -> bool:
        if not lost and w._hf_name(a) == sender and w._hf_name(b) == receiver and what in payload:
            lost.append(True)
            before(a, b, payload)
            w.hf_log[-1].outcome = "lost"
            return True
        return before(a, b, payload)

    w.air.lose = lose


def gw_held(s: object) -> int:
    gw = s.gw  # type: ignore[attr-defined]
    return sum(
        count.held
        for radio in (FM_ID, HF_ID)
        for count in gw.ctl.radios.get(radio).stats.passed.values()  # type: ignore[union-attr]
    )


@pytest.mark.xfail(strict=True, reason="needs part B")
@SLOW
async def test_t9_the_far_sides_ack_lost_once_the_gateways_own_retry_delivers_and_the_sender_sent_once(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    await exchange_typed(s)
    lose_first(s, HF, GW, b":ack")
    record = await s.two.ctl.messaging.send(HF, "Toinen")
    assert await s.w.run(120, stop=lambda: state(s.two, record) == "acked")
    assert attempts(s.two, record) == [f"{RDG},{RCH},{GW}"], "the sender sent once"
    sent = [f for f in messages(s.w.hf_sent_by(GW), HF) if b"Toinen" in f.info]
    assert len(sent) == 2, "the pass and the gateway's own retry"


@pytest.mark.xfail(strict=True, reason="needs part B")
@SLOW
async def test_t10_the_senders_copy_arrives_before_the_gateways_retry_is_due_no_retry_of_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(passrows, "GATEWAY_RETRY_SEC", 45.0)
    s = await gateway_air(tmp_path)
    await exchange_typed(s)
    lose_first(s, HF, GW, b":ack")
    record = await s.two.ctl.messaging.send(HF, "Toinen")
    assert await s.w.run(200, stop=lambda: state(s.two, record) == "acked")
    assert len(attempts(s.two, record)) == 2
    sent = [f for f in messages(s.w.hf_sent_by(GW), HF) if b"Toinen" in f.info]
    assert len(sent) == 2, "the pass and the pass of the sender's copy, no retry of the gateway's own"
    await s.w.run(60)
    assert len([f for f in messages(s.w.hf_sent_by(GW), HF) if b"Toinen" in f.info]) == 2


@pytest.mark.xfail(strict=True, reason="needs part B")
@SLOW
async def test_t11_the_ack_came_back_and_the_senders_late_copy_gets_the_kept_ack_again_and_nothing_goes_on_hf(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    await exchange_typed(s)
    s.w.packet.cut(RDG, TWO)  # the ack passed to 2 m is lost
    acks_before = len(acks(s.w.packet_sent_by(GW), TWO))
    record = await s.two.ctl.messaging.send(HF, "Toinen")
    await s.w.run(10)
    s.w.link(RDG, TWO)
    hf_before = len(s.w.hf_sent_by(GW))
    assert await s.w.run(120, stop=lambda: state(s.two, record) == "acked")
    assert len(attempts(s.two, record)) == 2, "acked at the first retry"
    assert len(s.w.hf_sent_by(GW)) == hf_before, "nothing on the slow side"
    assert len(acks(s.w.packet_sent_by(GW), TWO)) - acks_before == 2, "the ack, and the kept ack given again"


@pytest.mark.xfail(strict=True, reason="needs part B")
@SLOW
async def test_t20_a_chat_of_three_across_the_gateway_at_the_pace_of_that_evening_nothing_refused(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path, hf2=True)
    assert s.hf2 is not None
    await exchange_typed(s)
    await s.hf2.ctl.prefbook.set_path(TWO, f"{GW},{RCH},{RDG}", HF_ID)
    held = gw_held(s)
    chat = [(s.two, HF), (s.hf, TWO), (s.hf2, TWO), (s.two, HF2), (s.hf, TWO)]
    records = []
    for e, to in chat:
        records.append((e, await e.ctl.messaging.send(to, f"Viesti {len(records) + 1}")))
        await s.w.run(48)
    assert await s.w.run(120, stop=lambda: all(state(e, r) == "acked" for e, r in records))
    assert all(len(attempts(e, r)) == 1 for e, r in records), "each crossed at its first attempt"
    assert gw_held(s) == held, "nothing refused by the allowance"


@pytest.mark.xfail(strict=True, reason="needs part B")
@SLOW
async def test_t21_the_ack_passed_to_hf_lost_the_kept_ack_is_given_again_at_the_senders_first_retry(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    await s.hf.ctl.prefbook.set_path(TWO, f"{GW},{RCH},{RDG}", HF_ID)
    lose_first(s, GW, HF, b":ack")
    record = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(120, stop=lambda: state(s.hf, record) == "acked")
    assert len(attempts(s.hf, record)) == 2, "acked at the first retry"
    assert len(acks(s.w.hf_sent_by(GW), HF)) == 2, "the ack, and the kept ack given again"
    assert received(s.two, HF) == ["Moi"]


@pytest.mark.xfail(strict=True, reason="needs part B")
@SLOW
async def test_t22_an_ack_with_rfonly_goes_back_through_the_gateway_with_rfonly(tmp_path: Path) -> None:
    s = await gateway_air(tmp_path)
    await s.hf.ctl.prefbook.set_path(TWO, f"{GW},{RCH},{RDG}", HF_ID)
    await s.two.ctl.prefbook.set_path(HF, "WIDE2-2,RFONLY")
    record = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(120, stop=lambda: state(s.hf, record) == "acked")
    [ack] = acks(s.w.hf_sent_by(GW), HF)
    assert path(ack).endswith("RFONLY")
