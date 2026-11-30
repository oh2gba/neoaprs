"""The ack budget of each radio (neoaprs/services/acks.py): a flood of messages with new ids is acked
only up to the radio's bucket, a slow radio's far smaller; a station we wrote to keeps the last ack."""

import logging
from datetime import datetime, timedelta, timezone

import pytest

from neoaprs.config import Config
from neoaprs.interlock import Interlock
from neoaprs.policy import ACK_BUCKET, ACK_BUCKET_EVERY_SEC, ACK_RESERVE, ACK_SLOW_BUCKET, ACK_SLOW_BUCKET_EVERY_SEC
from neoaprs.radiotypes import type_of
from neoaprs.services.acks import Acks
from neoaprs.services.common import our_frame

from tests.support.stubtnc import StubTnc
from tests.test_messaging import LineAir, StubPick

START = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now


def acks_on(tnc: StubTnc, clock: Clock, written_to: tuple[str, ...] = ()) -> Acks:
    config = Config.from_data({"station/call": "OH2GBA"})
    pick = StubPick([LineAir(tnc, lambda: config)])
    return Acks(
        lambda: pick,  # type: ignore[arg-type, return-value]
        Interlock(lambda: config),
        lambda info, to, radio: our_frame(config, (), info),
        clock,
        lambda call: call in written_to,
    )


def flood(acks: Acks, count: int, start: int = 0) -> None:
    for n in range(start, start + count):
        acks.send(f"OH{n % 10}FLD", f"{n:05d}")


def test_a_flood_of_new_messages_is_acked_up_to_the_bucket_then_one_more_per_interval(
    caplog: pytest.LogCaptureFixture,
) -> None:
    clock, tnc = Clock(), StubTnc()
    acks = acks_on(tnc, clock)
    with caplog.at_level(logging.WARNING, logger="neoaprs.messaging"):
        flood(acks, 100)
    assert len(tnc.sent) == ACK_BUCKET - ACK_RESERVE
    told = [r for r in caplog.records if "ack budget" in r.getMessage()]
    assert len(told) == 1, "one line a minute, not one an ack"
    clock.now += timedelta(seconds=ACK_BUCKET_EVERY_SEC)
    flood(acks, 5, 100)
    assert len(tnc.sent) == ACK_BUCKET - ACK_RESERVE + 1


def test_a_slow_radio_acks_far_fewer() -> None:
    clock, tnc = Clock(), StubTnc(rtype=type_of("mercury"), max_frame=123)
    acks = acks_on(tnc, clock)
    flood(acks, 100)
    assert len(tnc.sent) == ACK_SLOW_BUCKET - ACK_RESERVE < ACK_BUCKET - ACK_RESERVE
    clock.now += timedelta(seconds=ACK_SLOW_BUCKET_EVERY_SEC)
    flood(acks, 5, 100)
    assert len(tnc.sent) == ACK_SLOW_BUCKET - ACK_RESERVE + 1


def test_a_station_we_wrote_to_is_acked_when_strangers_have_used_the_rest() -> None:
    clock, tnc = Clock(), StubTnc()
    acks = acks_on(tnc, clock, written_to=("OH2FRI",))
    flood(acks, 100)
    acks.send("OH2FRI", "1")
    assert len(tnc.sent) == ACK_BUCKET and tnc.sent[-1].info.startswith(b":OH2FRI")


def test_a_clock_stepped_back_does_not_empty_the_bucket() -> None:
    clock, tnc = Clock(), StubTnc()
    acks = acks_on(tnc, clock)
    flood(acks, 100)
    clock.now -= timedelta(hours=1)
    acks.send("OH2NEW", "1")
    assert len(tnc.sent) == ACK_BUCKET - ACK_RESERVE + 1
