"""An answer due while the radio is keyed or its channel is busy waits for the radio and goes out then
(neoaprs/services/answers.py): every query, in its order, and not for ever.
"""

import logging

import pytest

from neoaprs.mercurychannel import CHANNEL_BUSY, TRANSMITTING
from neoaprs.services import answers
from neoaprs.source import Source
from tests.support.env import idle_for, until
from tests.test_queries import Rig, general


@pytest.fixture(autouse=True)
def quick_looks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(answers, "ANSWER_HOLD_LOOK_SEC", 0.01)


def held_rig(why: object = CHANNEL_BUSY, **kwargs: object) -> Rig:
    rig = Rig(**kwargs)  # type: ignore[arg-type]
    rig.status_text = "QRV 145.500"
    rig.hear_direct("OH2ABC")
    rig.tnc.held = why  # type: ignore[assignment]
    return rig


@pytest.mark.parametrize("why", [CHANNEL_BUSY, TRANSMITTING])
@pytest.mark.parametrize("query", ["?APRSP", "?APRSS", "?APRSD", "?APRST", "?PING?"])
async def test_a_directed_query_heard_on_a_held_radio_is_answered_when_the_radio_is_free(
    query: str, why: object, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.queries")
    free = Rig()
    free.status_text = "QRV 145.500"
    free.hear_direct("OH2ABC")
    free.ask("OH2RDG", query)
    assert len(free.tnc.sent) == 1
    rig = held_rig(why)
    rig.ask("OH2RDG", query)
    await idle_for(0.05)
    assert rig.tnc.sent == [] and any(f"the answer to OH2RDG waits: {why}" in r.getMessage() for r in caplog.records)
    rig.tnc.held = ""
    await until(lambda: rig.tnc.sent)
    await idle_for(0.05)
    assert rig.tnc.lines() == free.tnc.lines()


@pytest.mark.parametrize("why", [CHANNEL_BUSY, TRANSMITTING])
async def test_who_is_around_is_answered_with_position_then_status_when_the_held_radio_is_free(why: object) -> None:
    rig = held_rig(why, delay=0.02)
    general(rig)
    await idle_for(0.1)
    assert rig.tnc.sent == []
    rig.tnc.held = ""
    await until(lambda: len(rig.tnc.sent) == 2)
    assert [f.info for f in rig.tnc.sent] == [rig.beacon.frame().info, b">211200zQRV 145.500"]


async def test_a_channel_that_is_busy_now_and_then_still_gets_the_whole_answer_in_its_order() -> None:
    rig = held_rig(delay=0.02)
    general(rig)
    rig.ask("OH2XYZ", "?APRST")
    for _ in range(5):
        await idle_for(0.03)
        rig.tnc.held = "" if rig.tnc.held else CHANNEL_BUSY  # type: ignore[assignment]
    rig.tnc.held = ""
    await until(lambda: len(rig.tnc.sent) == 3)
    assert [f.info[:1] for f in rig.tnc.sent] == [b":", b"=", b">"]


async def test_an_answer_is_given_up_when_the_radio_stays_held_too_long(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(answers, "ANSWER_HOLD_MAX_SEC", 0.05)
    caplog.set_level(logging.WARNING, "neoaprs.queries")
    rig = held_rig()
    rig.ask("OH2RDG", "?APRSP")
    await until(lambda: any("is not answered: the channel is busy" in r.getMessage() for r in caplog.records))
    rig.tnc.held = ""
    await idle_for(0.05)
    assert rig.tnc.sent == []


async def test_a_radio_that_is_away_does_not_hold_the_answer() -> None:
    rig = held_rig()
    rig.tnc.state = Source.State.WAITING
    rig.ask("OH2RDG", "?APRSP")
    rig.tnc.state = Source.State.CONNECTED
    rig.tnc.held = ""
    await idle_for(0.05)
    assert rig.tnc.sent == []


async def test_a_held_answer_is_not_sent_when_the_queries_stop() -> None:
    rig = held_rig()
    rig.ask("OH2RDG", "?APRSP")
    await rig.q.stop()
    rig.tnc.held = ""
    await idle_for(0.05)
    assert rig.tnc.sent == []


def test_the_answer_waits_two_minutes_at_most() -> None:
    assert answers.ANSWER_HOLD_MAX_SEC == 120.0
