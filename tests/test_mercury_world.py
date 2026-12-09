"""Two and three NeoAPRS stations on one HF frequency with the fake Mercury
(tests/support/mercuryworld.py): the whole exchange with its timing, a frame at a time on a channel
nobody listens to before keying.
"""

import asyncio
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from neoaprs import ax25
from neoaprs.message import FINAL_WAIT_SEC, FIRST_WAIT_SEC, retry_pause
from neoaprs.radiotypes.common import HF_LIMITS as HF
from tests.support.env import Env, idle_for, until
from tests.support.fakeaprsis import FakeAprsIs
from tests.support.mercuryworld import World


def sent_by(world: World, call: str) -> list[ax25.Frame]:
    """The frames the air carried from this station, as the receivers got them."""
    return [ax25.decode(payload) for sender, _, payload in world.air.delivered if sender is world[call].hf_radio]


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_a_beacon_of_one_station_reaches_the_other_two_after_one_frame_on_the_air_and_nobody_else_hears_it_twice(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.2)
    await w.add("OH2A")
    await w.add("OH2B", lat=61.5, lon=23.8)
    await w.add("OH2C-10", lat=60.4, lon=22.3)
    await w.start()
    for call in ("OH2B", "OH2C-10"):
        assert not [p for p in await w[call].packets() if p.source == "OH2A"]
    assert w["OH2A"].beacon_2.send_now()
    await w.until(lambda: len(w.air.delivered) == 2)
    assert {receiver for _, receiver, _ in w.air.delivered} == {w["OH2B"].hf_radio, w["OH2C-10"].hf_radio}
    for call in ("OH2B", "OH2C-10"):
        await w.until(lambda call=call: w[call].ctl.stationbook.get("OH2A") is not None)  # type: ignore[misc]
        heard = w[call].ctl.stationbook.get("OH2A")
        assert (
            heard is not None
            and heard.lat is not None
            and abs(heard.lat - 60.17) < 0.01
            and heard.heard_rf == 1
            and heard.heard_is == 0
        )
    frame = sent_by(w, "OH2A")[0]
    assert (
        frame.path_text == "WIDE1-1"
        and frame.info.startswith(b"=6010.20N/02456.40E-")
        and len(ax25.encode(frame)) <= 123
    )
    assert w.air.collisions == 0 and w.air.truncated == []
    assert w["OH2A"].mercury.frames_keyed == 1 and w["OH2B"].mercury.frames_keyed == 0


async def test_a_message_is_acked_within_one_frame_each_way_and_the_first_wait_of_the_schedule_covers_it(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a, b = await w.add("OH2A"), await w.add("OH2B", lat=61.5, lon=23.8)
    await w.start()
    loop_time = asyncio.get_running_loop().time
    started = loop_time()
    record = await a.ctl.messaging.send("OH2B", "Moi Pekka, kuuluuko?")
    assert record.state == "sending", "the attempt is counted when it leaves the door"
    await w.until(lambda: a.ctl.messaging.get(record.id).state == "acked")  # type: ignore[union-attr]
    took = loop_time() - started
    assert len(w.air.delivered) == 2, "the message one way, the ack the other"
    message, ack = (ax25.decode(p) for _, _, p in w.air.delivered)
    assert message.info == b":OH2B     :Moi Pekka, kuuluuko?{01}" and ack.info == b":OH2A     :ack01}"
    assert 2 * w.air.frame_sec <= took and a.ctl.messaging.get(record.id).attempts == 1, (
        "two frames on the air at least, and never a retry: on the air the ack of a first attempt comes in about 10 s, a third of the first wait of 32 s (docs/mercury.md)"
    )  # type: ignore[union-attr]
    # B acks at once and keeps the message as it is told: on a slow runner the ack can come first
    await w.until(lambda: any(m.direction == "in" for m in b.ctl.messaging.records()))
    received = [m for m in b.ctl.messaging.records() if m.direction == "in"]
    assert len(received) == 1 and received[0].text == "Moi Pekka, kuuluuko?"
    assert w.air.collisions == 0 and a.mercury.frames_keyed == 1 and b.mercury.frames_keyed == 1


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_two_stations_that_key_at_the_same_moment_lose_both_frames_and_the_retry_goes_through(
    tmp_path: Path,
) -> None:
    # Without the busy detector the second station does not wait: the collision Mercury allows
    w = World(tmp_path, frame_sec=0.3, busy_detect=False)
    a, b = await w.add("OH2A"), await w.add("OH2B", lat=61.5, lon=23.8)
    await w.start()
    # Each door draws a wait of up to two frame-times after its line came up; once that is over both key at once
    await idle_for(3 * w.air.frame_sec)
    record = await a.ctl.messaging.send("OH2B", "first try")
    assert b.beacon_2.send_now(), "B keys while A's frame is on the air"
    await w.until(lambda: w.air.collisions == 2 and not w.air.transmitting)  # (both frames are lost)
    assert (
        w.air.delivered == []
        and a.ctl.messaging.get(record.id).state == "sending"
        and a.ctl.messaging.get(record.id).attempts == 1
    )  # type: ignore[union-attr]
    await idle_for(0.2)
    assert a.ctl.messaging.get(record.id).attempts == 1, "the retry waits for its time, nothing goes out before"  # type: ignore[union-attr]
    await w.settled("OH2A")
    w.pass_time(FIRST_WAIT_SEC + HF.retry_jitter_sec + 1)  # (past the longest pause of a retry on HF)
    await w.until(lambda: a.ctl.messaging.get(record.id).state == "acked", 15.0)  # type: ignore[union-attr]
    assert a.ctl.messaging.get(record.id).attempts == 2 and w.air.collisions == 2 and len(w.air.delivered) == 2  # type: ignore[union-attr]


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_our_frames_wait_while_a_frame_is_on_the_air_and_while_the_channel_is_busy_and_go_one_at_a_time(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.5)
    a, b = await w.add("OH2A"), await w.add("OH2B", lat=61.5, lon=23.8)
    await w.start()
    # B is on the air: A's modem hears BUSY ON
    assert b.beacon_2.send_now()
    await w.until(lambda: a.mercury.busy)
    assert not a.hf.usable and a.hf.why_unusable() == "the channel is busy" and not a.beacon_2.send_now()
    assert a.beacon_2.problem == "the channel is busy"
    record = await a.ctl.messaging.send("OH2B", "waits for the channel")
    assert record.attempts == 0 and record.state == "sending", "the attempt waits, none is used up"
    await w.until(lambda: a.ctl.messaging.get(record.id).attempts == 1)  # type: ignore[union-attr]
    assert not a.mercury.busy, "it went when the channel was clear"
    # The modem says PTT ON on its control port a moment after the frame was handed to it
    await w.until(lambda: a.mercury.keyed)
    assert not a.hf.usable and a.hf.why_unusable() == "the radio is transmitting"
    assert not a.beacon_2.send_now() and a.beacon_2.problem == "the radio is transmitting"
    await w.until(lambda: a.ctl.messaging.get(record.id).state == "acked")  # type: ignore[union-attr]
    assert w.air.collisions == 0 and len(w.air.delivered) == 3
    assert a.hf.describe().startswith("Mercury DATAC3, listening")


async def test_a_station_that_gates_puts_what_it_hears_over_mercury_on_aprs_is_and_nothing_comes_back(
    tmp_path: Path,
) -> None:
    server = FakeAprsIs()
    await server.start()
    try:
        w = World(tmp_path, frame_sec=0.1)
        await w.add("OH2A")
        gate = await w.add(
            "OH2C-10",
            lat=60.4,
            lon=22.3,
            **{"igate/enabled": "true", "igate/server": server.address, "igate/gate": "true"},
        )
        await w.start()
        await until(lambda: gate.ctl.igate.state in ("connected", "listening"))
        assert w["OH2A"].beacon_2.send_now()
        await until(lambda: any(line.startswith("OH2A>") for line in server.packets))
        [line] = [line for line in server.packets if line.startswith("OH2A>")]
        assert ",qAO,OH2C-10:" in line, "gated as heard on the radio, by this gate"
        assert len(w.air.delivered) == 1, "nothing from the internet went to the radio"
    finally:
        await server.stop()


async def test_over_the_air_every_frame_goes_by_mercurys_path_whole_whatever_the_fm_path_says_and_the_longest_message_fits(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.1)
    a, b = (
        await w.add(
            "OH2A",
            **{
                "beacon/path": "WIDE1-1,WIDE2-1,WIDE3-1,WIDE4-1,WIDE5-1,WIDE6-1,WIDE7-1",
                "station/comment": "A comment as long as the settings allow, 43",
            },
        ),
        await w.add("OH2B", lat=61.5, lon=23.8),
    )
    await w.start()
    record = await a.ctl.messaging.send("OH2B", "x" * 67)
    await w.until(lambda: a.ctl.messaging.get(record.id).state == "acked")  # type: ignore[union-attr]
    message = ax25.decode(w.air.delivered[0][2])
    assert message.path_text == "WIDE1-1" and len(ax25.encode(message)) == 105, (
        "the longest message, 67 characters with its number, is 105 bytes by WIDE1-1: under the frame with room to spare"
    )
    assert a.beacon_2.send_now()
    await w.until(lambda: len(w.air.delivered) == 3)
    beacon = sent_by(w, "OH2A")[-1]
    assert (
        beacon.path_text == "WIDE1-1"
        and beacon.info.endswith(b"A comment as long as the settings allow, 43")
        and len(ax25.encode(beacon)) == 86
    ), "by Mercury's path, whole; the FM radio's path setting is its own and kept"
    assert w.air.truncated == [] and a.ctl.config.beacon_path_calls[0] == "WIDE1-1"
    # B decodes the beacon a moment after the air delivered it
    await w.until(
        lambda: (
            (heard := b.ctl.stationbook.get("OH2A")) is not None
            and heard.last_comment.startswith("A comment as long as")
        )
    )
    heard = b.ctl.stationbook.get("OH2A")
    assert heard is not None and heard.lat is not None


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_the_beacon_of_the_hf_radio_goes_out_at_the_one_interval_with_the_random_pause(tmp_path: Path) -> None:
    w = World(tmp_path, frame_sec=0.1)
    a = await w.add("OH2A", **{"beacon/interval_min": "30"})
    await w.add("OH2B", lat=61.5, lon=23.8)
    a.beacon_2.jitter = lambda most: 120.0
    await w.start()
    assert a.beacon_2.interval_min == 30 and a.ctl.config.beacon_interval_min == 30 and a.beacon.interval_min == 30, (
        "one interval for both; the FM radio is off here"
    )
    # The first beacon of a run comes 30 s after the start and its pause
    w.pass_time(31)
    await idle_for(0.3)
    assert w.air.delivered == [], "the 30 s have passed but the pause has not"
    w.pass_time(120)
    await w.until(lambda: len(w.air.delivered) == 1)
    first = sent_by(w, "OH2A")[0]
    assert first.path_text == "WIDE1-1" and first.info.startswith(b"=6010.20N/02456.40E-"), (
        "the home position, by Mercury's path"
    )
    slot = a.beacon_2._started + timedelta(seconds=30)  # type: ignore[operator]
    assert a.beacon_2.next_due == slot + timedelta(minutes=30, seconds=120), "the next slot counts from the first's"
    w.pass_time(30 * 60 - 30)
    await idle_for(0.3)
    assert len(w.air.delivered) == 1, "the interval has passed but the pause has not"
    w.pass_time(30)
    await w.until(lambda: len(w.air.delivered) == 2)


async def test_a_changed_beacon_interval_is_planned_by_the_hf_radios_beacon_at_once_and_not_at_the_next_start(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.1)
    a = await w.add("OH2A", **{"beacon/interval_min": "0"})
    await w.start()
    assert a.beacon_2.next_due is None, "Off"
    await a.ctl.change_config(lambda c: replace(c, beacon_interval_min=60))
    assert a.beacon_2.next_due is not None and a.beacon_2.interval_min == 60
    await a.ctl.change_config(lambda c: replace(c, beacon_interval_min=0))
    assert a.beacon_2.next_due is None, "Off again"


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_an_ack_lost_on_its_way_back_is_sent_again_for_the_retry_and_the_message_is_kept_once(
    tmp_path: Path,
) -> None:
    """The far station hears the message and acks it, but the sender does not hear the ack (its
    radio is keyed at that moment: a keyed station hears nothing); the sender tries again after the
    first wait, 32 s, the far station acks the copy again (a copy that comes 30 s or more after the
    last ack is acked again) and keeps the message once."""
    w = World(tmp_path, frame_sec=0.1)
    a, b = await w.add("OH2A"), await w.add("OH2B", lat=61.5, lon=23.8)
    await w.start()
    record = await a.ctl.messaging.send("OH2B", "lost ack")
    # The message reached B; B keeps it a moment later, after its ack is made: on a slow runner the
    # ack could be on the air before
    await w.until(lambda: len(w.air.delivered) == 1)
    assert a.hf_radio is not None
    # A's radio keyed by hand: it hears nothing of B's ack
    a.hf_radio.keyed = True
    # B's ack went into the void
    await w.until(lambda: b.mercury.frames_keyed == 1 and not w.air.transmitting)
    a.hf_radio.keyed = False
    await idle_for(0.2)
    assert (
        a.ctl.messaging.get(record.id).state == "sending"
        and a.ctl.messaging.get(record.id).attempts == 1
        and len(w.air.delivered) == 1
    )  # type: ignore[union-attr]
    await w.settled("OH2A")
    w.pass_time(FIRST_WAIT_SEC + HF.retry_jitter_sec + 1)  # (past the longest pause of a retry on HF)
    await w.until(lambda: a.ctl.messaging.get(record.id).state == "acked", 15.0)  # type: ignore[union-attr]
    assert a.ctl.messaging.get(record.id).attempts == 2 and b.mercury.frames_keyed == 2, "the copy was acked again"  # type: ignore[union-attr]
    # (B keeps a message a moment after its ack is made)
    await w.until(lambda: any(m.direction == "in" for m in b.ctl.messaging.records()))
    assert [m.text for m in b.ctl.messaging.records() if m.direction == "in"] == ["lost ack"], "kept once"
    assert w.air.collisions == 0


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_a_station_that_never_acks_gets_the_four_attempts_of_the_schedule_each_a_whole_frame_and_the_message_fails(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.1)
    a = await w.add("OH2A")
    await w.add("OH2B", lat=61.5, lon=23.8)
    await w.start()
    # Nobody of that name on the air
    record = await a.ctl.messaging.send("OH2Z", "anybody there?")
    # The attempts at 0, 32, 64 and 128 s: schedule_sec, each retry after HF's pause of its own
    for n, wait in enumerate((32, 32, 64), 2):
        await w.until(lambda n=n: len(w.air.delivered) == n - 1, 15.0)  # type: ignore[misc]  # the attempt is on the air
        # And the radio is free again, which the clock must not move before: `settled` says why
        await w.settled("OH2A")
        pause = retry_pause(a.ctl.messaging.get(record.id), HF.retry_jitter_sec).total_seconds()  # type: ignore[arg-type]
        assert 0 <= pause <= HF.retry_jitter_sec
        w.pass_time(wait + pause - 2)
        await idle_for(0.15)
        assert a.ctl.messaging.get(record.id).attempts == n - 1, f"attempt {n} waits its {wait} s"  # type: ignore[union-attr]
        w.pass_time(3)
        await w.until(lambda n=n: a.ctl.messaging.get(record.id).attempts == n, 15.0)  # type: ignore[misc, union-attr]
    await w.until(lambda: len(w.air.delivered) == 4, 15.0)
    await w.settled("OH2A")
    assert a.ctl.messaging.get(record.id).state == "sending" and a.ctl.messaging.get(record.id).attempts_max == 4  # type: ignore[union-attr]
    w.pass_time(FINAL_WAIT_SEC + 1)
    await w.until(lambda: a.ctl.messaging.get(record.id).state == "failed", 15.0)  # type: ignore[union-attr]
    frames = sent_by(w, "OH2A")
    assert (
        len(frames) == 4
        and all(f.path_text == "WIDE1-1" and len(ax25.encode(f)) <= 123 for f in frames)
        and len({f.info for f in frames}) == 1
    ), "the same frame four times, by the radio's path and whole"
    assert a.mercury.frames_keyed == 4 and w.air.collisions == 0


@pytest.mark.slow("runs made-up Mercury modems on the loopback with real time on the air")
async def test_a_daemon_started_again_with_a_message_on_its_way_goes_on_from_its_database_and_the_message_is_acked(
    tmp_path: Path,
) -> None:
    """The sender's daemon stops right after its first attempt (the ack that comes meanwhile is
    lost: nobody is listening) and starts again on the same data folder and the same radio: the
    message is still `sending` with one attempt made, the retry falls due on the schedule, and the
    far station acks the copy."""
    w = World(tmp_path, frame_sec=0.1)
    a, b = await w.add("OH2A"), await w.add("OH2B", lat=61.5, lon=23.8)
    await w.start()
    record = await a.ctl.messaging.send("OH2B", "across a restart")
    await w.until(lambda: len(w.air.delivered) == 1)
    first_sent = a.ctl.messaging.get(record.id).last_attempt_at  # type: ignore[union-attr]
    assert a.hf_radio is not None
    # Nothing reaches A from here: it is going down
    a.hf_radio.keyed = True
    # B's ack goes out while A is down
    await a.stop()
    await w.until(lambda: b.mercury.frames_keyed == 1 and not w.air.transmitting)
    a.hf_radio.keyed = False
    again = Env(a.dir, radio=False, hf=a.hf_radio, settings=a.settings, clock=a.now)
    w.stations["OH2A"] = again
    await again.start()
    kept = again.ctl.messaging.get(record.id)
    assert kept is not None and kept.state == "sending" and kept.attempts == 1 and kept.last_attempt_at == first_sent, (
        "the message as the database kept it"
    )
    await w.settled("OH2A")
    w.pass_time(FIRST_WAIT_SEC + retry_pause(kept, HF.retry_jitter_sec).total_seconds() + 1)
    await w.until(lambda: again.ctl.messaging.get(record.id).state == "acked", 15.0)  # type: ignore[union-attr]
    assert (
        again.ctl.messaging.get(record.id).attempts == 2 and len(w.air.delivered) == 3 and b.mercury.frames_keyed == 2
    ), "the retry and its ack, after the first attempt (the first ack reached nobody)"  # type: ignore[union-attr]
    assert [m.text for m in b.ctl.messaging.records() if m.direction == "in"] == ["across a restart"]
