"""The gateway plan's cases for part C, one door for everything a radio sends: the HF timing on the test
air's HF side (tests/support/hfsim.py, the daemon's own door and busy hold on one clock), the ack
allowance and the order on a Packet radio with whole stations."""

from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
import math
import random
import time
from typing import Any

import pytest

from neoaprs import ax25, kiss
from neoaprs.mercury import BUSY_HOLD_MAX_SEC, FRAME_SEC
from neoaprs.message import FIRST_WAIT_SEC
from neoaprs.txdoor import TxDoor, key_of, kind_of
from neoaprs.policy import ACK_SLOW_BUCKET, ACK_SLOW_BUCKET_EVERY_SEC
from neoaprs.services.acks import AckBudget
from neoaprs.radiospec import HF_ID
from tests.support.env import Env, idle_for, until
from tests.support.hfsim import HfSim
from tests.support.mercuryworld import World


def test_t12_three_stations_ready_while_a_fourth_transmits_none_starts_before_it_ends_and_never_two_together() -> None:
    for seed in range(100):
        sim = HfSim(["A", "B", "C"], seed=seed)
        sim.transmit("D")
        for name in "ABC":
            sim.put(name, f"{name}1", "message")
        sim.run(40)
        ours = [s for s in sim.sent if s.station != "D"]
        assert len(ours) == 3, f"seed {seed}: every frame went"
        assert all(s.start >= FRAME_SEC for s in ours), f"seed {seed}: none starts before the fourth ends"
        assert sim.collisions() == 0, f"seed {seed}"
        starts = sorted(s.start for s in ours)
        assert all(b - a >= FRAME_SEC for a, b in zip(starts, starts[1:])), f"seed {seed}: one after the other"


def test_t13_an_ack_a_beacon_a_status_and_a_message_due_at_once_ack_first_a_gap_after_each_and_another_gets_in() -> (
    None
):
    sim = HfSim(["A", "B"], seed=3)
    for item, kind in (("beacon", "beacon"), ("status", "beacon"), ("message", "message"), ("ack", "ack")):
        sim.put("A", item, kind)
    sim.run(1)
    sim.put("B", "theirs", "message")
    sim.run(80)
    mine = sim.of("A")
    assert [s.item for s in mine][0] == "ack" and len(mine) == 4
    assert [s.item for s in mine][1] == "message", "then the message attempt, then beacon and status"
    for before, after in zip(mine, mine[1:]):
        assert after.start - before.end >= FRAME_SEC, "a listening gap of a frame-time after each of our own"
    [theirs] = sim.of("B")
    assert mine[0].end <= theirs.start and theirs.end <= mine[-1].start, "another station's frame gets in between"
    assert sim.collisions() == 0


def test_t14_a_lasting_carrier_holds_a_frame_twelve_seconds_at_most_and_nothing_is_stranded() -> None:
    sim = HfSim(["A"], seed=1)
    sim.carrier(0.0, 300.0)
    sim.run(0.5)
    sim.put("A", "message", "message")
    sim.put("A", "beacon", "beacon")
    sim.run(60)
    sent = sim.of("A")
    assert [s.item for s in sent] == ["message", "beacon"], "nothing is stranded"
    assert BUSY_HOLD_MAX_SEC <= sent[0].start <= BUSY_HOLD_MAX_SEC + 2 * FRAME_SEC


@pytest.mark.skip(reason="to be written after the study of a filter by shape and an earlier word from the modem (C2)")
def test_t19_a_weak_signal_the_detector_does_not_see_is_on_the_air_when_our_frame_becomes_due() -> None:
    raise AssertionError


class Counted(AckBudget):
    taken = 0

    def take(self, now: datetime, reserve: int) -> bool:
        took = super().take(now, reserve)
        self.taken += took
        return took

    def give_back(self, now: datetime) -> None:
        super().give_back(now)
        self.taken -= 1


def message_frame(source: str, path: str, to: str, text: str, ident: str) -> bytes:
    return ax25.encode(
        ax25.Frame(
            ax25.Address.parse("APZNEO"),
            ax25.Address.parse(source),
            tuple(ax25.Address.parse(p) for p in path.split(",") if p),
            info=f":{to:<9}:{text}{{{ident}".encode(),
        )
    )


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
async def test_t16_seven_copies_heard_while_the_ack_waits_for_a_busy_channel_one_ack_and_one_place_of_the_allowance(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.2)
    b = await w.add("OK1BB")
    await w.start()
    radio = b.hf_radio
    assert radio is not None
    radio.say_control("BUSY ON")
    await until(lambda: b.mercury.busy)
    start = b.now()
    budget = b.ctl.messaging.acks._budgets[HF_ID] = Counted(ACK_SLOW_BUCKET, ACK_SLOW_BUCKET_EVERY_SEC)
    # Seven copies within the minute an ack may wait; the one 31 s after the first is acked again
    for n, at in enumerate((0, 15, 31, 45, 50, 55, 59)):
        b.now.set(start + timedelta(seconds=at))  # type: ignore[attr-defined]
        path = "" if n == 0 else f"OK1D{n}*"
        radio.feed(kiss.encode(message_frame("OK1AA", path, "OK1BB", "Moi", "1")))
        await until(lambda n=n: b.hf.stats.packets >= n + 1)  # type: ignore[misc]
    radio.say_control("BUSY OFF")
    await until(lambda: any(b":ack1" in p for p in radio.frames_in))
    await idle_for(0.5)
    assert sum(1 for p in radio.frames_in if b":ack1" in p) == 1, "one ack goes out"
    assert budget.taken == 1, "the allowance lost one place"


async def test_t24_an_ack_a_beacon_and_a_message_attempt_due_at_once_on_a_packet_radio_the_ack_first_all_at_once(
    tmp_path: Path,
) -> None:
    e = Env(tmp_path, settings={"station/call": "OH2AA", "beacon/path": "WIDE2-2"})
    await e.start()
    await e.until_usable()
    assert e.radio is not None
    await e.radio.said(0, timeout_sec=0.1)
    tnc = e.tnc
    beacon = e.beacon.frame()
    message = ax25.decode(message_frame("OH2AA", "WIDE2-2", "OH2BB", "Moi", "01"))
    ack = ax25.Frame(beacon.destination, beacon.source, beacon.path, info=b":OH2BB    :ack07")
    assert tnc.send_frame(beacon) and tnc.send_frame(message) and tnc.send_frame(ack)
    decoder = kiss.KissDecoder()
    frames: list[bytes] = []
    while len(frames) < 3:
        frames += [f.payload for f in decoder.feed(await e.radio.said(1)) if f.command == 0]
    infos = [ax25.decode(p).info for p in frames]
    assert infos[0] == b":OH2BB    :ack07", "the ack leaves first"
    assert infos[1:] == [message.info, beacon.info], "then the message attempt, then the beacon, handed at once"


class LongestWait(random.Random):
    def uniform(self, a: float, b: float) -> float:
        return b


def shut(door: TxDoor[Any]) -> None:
    """Hold the door as though a frame of our own were still on the air: nothing in it goes until `opened`."""
    door._ours_until = math.inf


def opened(door: TxDoor[Any]) -> None:
    door._ours_until = -math.inf


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
async def test_frames_waiting_in_the_door_do_not_go_once_transmit_is_switched_off(tmp_path: Path) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OK1AA")
    await w.start()
    radio = a.hf_radio
    assert radio is not None
    a.hf.door.frame_sec = 30.0
    a.hf.door._draws = LongestWait()
    assert a.hf.send_frame(a.beacon_2.frame())
    assert len(a.hf.door) == 1, "it waits for its turn"
    assert await a.ctl.save_config(replace(a.ctl.config, station_transmit=False))
    await until(lambda: len(a.hf.door) == 0)
    a.hf.door.frame_sec = 0.2
    await idle_for(1.0)
    assert radio.frames_in == [], "nothing that waited goes on the air"


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
async def test_a_message_waiting_in_the_door_past_its_retry_goes_once_and_counts_one_attempt_when_it_goes(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OK1AA")
    await w.start()
    radio = a.hf_radio
    assert radio is not None
    assert a.beacon_2.send_now()
    await until(lambda: len(radio.frames_in) == 1)
    await w.settled("OK1AA")
    shut(a.hf.door)
    record = await a.ctl.messaging.send("OK1BB", "Moi")
    assert len(a.hf.door) == 1
    assert a.ctl.messaging.get(record.id).attempts == 0, "not counted while it waits"  # type: ignore[union-attr]
    a.now.advance(FIRST_WAIT_SEC + 60)  # type: ignore[attr-defined]
    await idle_for(0.5)
    assert len(a.hf.door) == 1, "the retry due meanwhile is no second copy"
    assert a.ctl.messaging.get(record.id).attempts == 0  # type: ignore[union-attr]
    opened(a.hf.door)
    await until(lambda: len(radio.frames_in) == 2)
    await idle_for(0.5)
    assert sum(b":OK1BB    :Moi{" in p for p in radio.frames_in) == 1
    sent = a.ctl.messaging.get(record.id)
    assert sent is not None and sent.attempts == 1 and sent.last_attempt_at == a.now()


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
async def test_a_newer_report_of_ours_replaces_the_waiting_one_of_its_kind_and_name(tmp_path: Path) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OK1AA")
    await w.start()
    radio = a.hf_radio
    assert radio is not None
    assert a.beacon_2.send_now()
    await until(lambda: len(radio.frames_in) == 1)
    await w.settled("OK1AA")
    a.hf.door.frame_sec = 30.0
    beacon = a.beacon_2.frame()

    def ours(info: bytes) -> ax25.Frame:
        return ax25.Frame(beacon.destination, beacon.source, (), info=info)

    for info in (
        b"=6010.20N/02456.40E-old place",
        b"=6011.00N/02457.00E-new place",
        b";LEADER   *111111z6010.20N/02456.40E>",
        b";OTHER    *111111z6010.20N/02456.40E>",
        b";LEADER   *111111z6011.00N/02457.00E>",
        b">QRV",
        b">QRT",
    ):
        assert a.hf.send_frame(ours(info))
    waiting = sorted(one.frame.info for one in a.hf.door.items())
    assert waiting == [
        b";LEADER   *111111z6011.00N/02457.00E>",
        b";OTHER    *111111z6010.20N/02456.40E>",
        b"=6011.00N/02457.00E-new place",
        b">QRT",
    ]


def test_a_newer_copy_of_a_message_replaces_the_waiting_one_and_an_ack_never_does() -> None:
    door: TxDoor[bytes] = TxDoor(FRAME_SEC, True, random.Random(1))
    for info in (
        b":OK1BB    :Moi{01",
        b":OK1BB    :Moi{01}AB",
        b":OK1BB    :Hei{02",
        b":OK1BB    :ack07",
        b":OK1BB    :ack07",
    ):
        door.put(info, kind_of(False, info), 0.0, key_of("OK1AA", info))
    assert sorted(door.items()) == [
        b":OK1BB    :Hei{02",
        b":OK1BB    :Moi{01}AB",
        b":OK1BB    :ack07",
        b":OK1BB    :ack07",
    ]


@pytest.mark.parametrize(
    ("info", "kind"),
    [
        (b":OH2BB    :ack12", "ack"),
        (b":OH2BB    :rej12", "ack"),
        (b":OH2BB    :Rejoice, all is well{12", "message"),
        (b":OH2BB    :acknowledged{07", "message"),
        (b":OH2BB    :acknowledged", "answer"),
    ],
)
def test_an_ack_is_told_by_the_message_parser_and_not_by_its_first_letters(info: bytes, kind: str) -> None:
    assert kind_of(False, info) == kind


def test_each_general_query_of_ours_waits_in_its_own_place() -> None:
    assert len({key_of("OH2AA", query) for query in (b"?APRS?", b"?IGATE?", b"?WX?")}) == 3
    assert key_of("OH2AA", b":OH2BB    :Rejoice{12") == ("OH2AA", b"OH2BB    {12")


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
async def test_a_frame_that_waited_for_a_line_since_closed_is_told_as_not_sent(tmp_path: Path) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OK1AA")
    await w.start()
    radio = a.hf_radio
    assert radio is not None
    unsent: list[tuple[ax25.Frame, bool]] = []
    a.hf.unsent.connect(lambda frame, stale: unsent.append((frame, stale)))
    assert a.beacon_2.send_now()
    await until(lambda: len(radio.frames_in) == 1)
    await w.settled("OK1AA")
    shut(a.hf.door)
    beacon = a.beacon_2.frame()
    assert a.hf.send_frame(beacon)
    await a.hf.reopen_port()
    opened(a.hf.door)
    await until(lambda: len(a.hf.door) == 0)
    assert unsent == [(beacon, False)]
    assert len(radio.frames_in) == 1


async def waiting_message(tmp_path: Path) -> tuple[Env, Any, int]:
    """A station whose message to OK1BB waits in its shut HF door."""
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OK1AA")
    await w.start()
    radio = a.hf_radio
    assert radio is not None
    assert a.beacon_2.send_now()
    await until(lambda: len(radio.frames_in) == 1)
    await w.settled("OK1AA")
    shut(a.hf.door)
    record = await a.ctl.messaging.send("OK1BB", "Moi")
    assert len(a.hf.door) == 1
    return a, radio, record.id


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
@pytest.mark.parametrize("how", ["cancel", "delete", "ack"])
async def test_a_message_cancelled_deleted_or_acked_while_its_copy_waits_in_the_door_is_not_sent(
    tmp_path: Path, how: str
) -> None:
    a, radio, number = await waiting_message(tmp_path)
    if how == "cancel":
        a.ctl.messaging.cancel(number)
    elif how == "delete":
        await a.ctl.messaging.delete(number)
    else:
        msg_id = a.ctl.messaging.get(number).msg_id  # type: ignore[union-attr]
        radio.feed(kiss.encode(ack_frame("OK1BB", "OK1AA", msg_id)))
        await until(lambda: a.ctl.messaging.get(number).state == "acked")  # type: ignore[union-attr]
    assert len(a.hf.door) == 0
    opened(a.hf.door)
    await idle_for(0.5)
    assert not any(b":OK1BB    :Moi{" in p for p in radio.frames_in)


@pytest.mark.slow("runs a made-up Mercury modem on the loopback")
async def test_a_message_copy_dropped_from_the_door_as_stale_is_no_attempt_and_goes_later(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    a, radio, number = await waiting_message(tmp_path)
    assert a.hf.door.take(time.monotonic() + 61, False) is None
    assert len(a.hf.door) == 0
    record = a.ctl.messaging.get(number)
    assert record is not None and record.attempts == 0 and record.state == "sending"
    assert "sent on" not in caplog.text
    a.now.advance(FIRST_WAIT_SEC)  # type: ignore[attr-defined]
    await until(lambda: len(a.hf.door) == 1)
    opened(a.hf.door)
    await until(lambda: any(b":OK1BB    :Moi{" in p for p in radio.frames_in))
    await until(lambda: a.ctl.messaging.get(number).attempts == 1)  # type: ignore[union-attr]
    assert sum(b":OK1BB    :Moi{" in p for p in radio.frames_in) == 1


def ack_frame(source: str, to: str, msg_id: str | None) -> bytes:
    return ax25.encode(
        ax25.Frame(
            ax25.Address.parse("APZNEO"),
            ax25.Address.parse(source),
            (),
            info=f":{to:<9}:ack{msg_id}".encode(),
        )
    )
