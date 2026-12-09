"""Send now (services/messagewaits.py, the command `message_send_now`): the next attempt of one message made at
once, skipping the line behind another message to the station and the retry wait. It counts as an attempt, waits
for a busy or keyed channel and for the radio's pace, lapses unused after 30 s, and is refused where it would make
no frame or come too soon."""

import logging
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs import ax25
from neoaprs.clock import utc
from neoaprs.emailrule import INTERNET
from neoaprs.mercurychannel import CHANNEL_BUSY, TRANSMITTING
from neoaprs.message import MessageRecord, MessagingError
from neoaprs.messagelog import MessageLog
from neoaprs.radiotype import HF_ID
from neoaprs.services.messagewaits import SEND_NOW_LAPSE_SEC, SEND_NOW_SEC
from neoaprs.services.pace import SPACING_SEC
from neoaprs.source import Source
from tests.support.clock import FixedClock
from tests.support.env import Env, until
from tests.support.fakeaprsis import fake_aprsis
from tests.support.storedb import log_at
from tests.support.stubtnc import StubTnc
from tests.test_messaging import Rig, with_hf


async def on_air(tmp_path: Path, clock: FixedClock | None = None) -> tuple[Rig, StubTnc]:
    """Messaging with the radios' pace of 10 s on an FM radio (1) and a Mercury radio (2) that HG7WHD is reached on."""
    log, _, held = await log_at(tmp_path, MessageLog)
    rig = Rig(log, clock or held, spacing_sec=SPACING_SEC, hf_enabled=True)
    hf = with_hf(rig, rig.radios)
    rig.radios.hf_stations = ("HG7WHD",)
    await rig.prefs.load()
    await rig.m.start()
    return rig, hf


def refused(do: Callable[[], object]) -> str:
    with pytest.raises(MessagingError) as e:
        do()
    return e.value.code


async def made(rig: Rig, number: int, attempts: int) -> None:
    """The clock moves 5 s at a time until the message has made its attempts (a retry on Mercury waits a pause of its own)."""
    for _ in range(100):
        if rig.state(number).attempts >= attempts:
            return
        await rig.pass_time(5)
    raise AssertionError(f"message {number} did not make {attempts} attempts")


def texts(line: StubTnc) -> list[str]:
    return [frame.info.decode().split(":", 2)[2] for frame in line.sent]


async def test_a_queued_second_message_goes_at_once_and_its_first_attempt_counts(tmp_path: Path) -> None:
    rig, _ = await on_air(tmp_path)
    first = await rig.m.send("OH2RDG", "one")
    second = await rig.m.send("OH2RDG", "two")
    await rig.pass_time(12)
    assert rig.m.queued(rig.state(second.id)) and texts(rig.tnc) == ["one{01}"]
    after = rig.m.waits.send_now(second.id)
    assert texts(rig.tnc) == ["one{01}", "two{02}"] and (after.attempts, after.state) == (1, "sending")
    assert not rig.m.queued(after) and rig.state(first.id).attempts == 1, "the first goes on as it was"
    await rig.pass_time(12)
    assert len(rig.tnc.sent) == 2, "once: no other attempt before its wait"


async def test_a_message_between_attempts_goes_at_once_and_its_next_wait_starts_from_there(tmp_path: Path) -> None:
    rig, _ = await on_air(tmp_path)
    first = await rig.m.send("OH2RDG", "one")
    await rig.pass_time(12)
    assert rig.m.waits.send_now(first.id).attempts == 2 and len(rig.tnc.sent) == 2
    await rig.pass_time(31)
    assert len(rig.tnc.sent) == 2, "the wait after the second attempt is 32 s from the press"
    await rig.pass_time(2)
    assert rig.state(first.id).attempts == 3 and len(rig.tnc.sent) == 3


@pytest.mark.parametrize("hold", [CHANNEL_BUSY, TRANSMITTING], ids=["busy", "keyed"])
async def test_on_a_busy_or_keyed_mercury_radio_it_waits_for_the_clear(tmp_path: Path, hold: str) -> None:
    rig, hf = await on_air(tmp_path)
    first = await rig.m.send("HG7WHD", "one")
    await rig.pass_time(12)
    hf.held = hold
    after = rig.m.waits.send_now(first.id)
    await rig.pass_time(3)
    assert after.attempts == 1 and len(hf.sent) == 1, "never over another station or our own frame"
    hf.held = ""
    await rig.pass_time(1)
    assert rig.state(first.id).attempts == 2 and len(hf.sent) == 2


async def test_receive_only_a_radio_that_cannot_send_and_a_message_with_nothing_left_give_not_waiting(
    tmp_path: Path,
) -> None:
    rig, hf = await on_air(tmp_path)
    first = await rig.m.send("HG7WHD", "one")
    await rig.pass_time(12)
    send_now = lambda: rig.m.waits.send_now(first.id)  # noqa: E731
    rig.set(station_transmit=False)
    assert refused(send_now) == "message.not_waiting", "receive only"
    rig.set(station_transmit=True)
    hf.state = Source.State.STOPPED
    assert refused(send_now) == "message.not_waiting", "the modem is not running"
    hf.state = Source.State.CONNECTED
    rig.radios.on.discard(HF_ID)
    rig.radios.hf_stations = ()
    rig.tnc.state = Source.State.STOPPED
    assert refused(send_now) == "message.not_waiting", "its radio off, the other not running"
    assert len(hf.sent) == 1 and rig.tnc.sent == []
    rig.radios.on.add(HF_ID)
    rig.radios.hf_stations = ("HG7WHD",)
    rig.m.cancel(first.id)
    assert refused(send_now) == "message.not_waiting", "cancelled"
    assert refused(lambda: rig.m.waits.send_now(99)) == "failed"
    rig.m.put(replace(rig.state(first.id), state="sending", attempts=4))
    assert refused(send_now) == "message.not_waiting", "all its attempts made, only the answer is waited for"


async def test_within_ten_seconds_of_a_press_or_inside_the_pace_gives_too_soon(tmp_path: Path) -> None:
    rig, _ = await on_air(tmp_path)
    first = await rig.m.send("OH2RDG", "one")
    await rig.pass_time(SPACING_SEC - 1)
    assert refused(lambda: rig.m.waits.send_now(first.id)) == "message.too_soon", "its last attempt is in the pace"
    await rig.pass_time(1)
    rig.m.waits.send_now(first.id)
    await rig.pass_time(SEND_NOW_SEC - 1)
    assert refused(lambda: rig.m.waits.send_now(first.id)) == "message.too_soon"
    await rig.pass_time(1)
    assert rig.m.waits.send_now(first.id).attempts == 3 and len(rig.tnc.sent) == 3


async def test_a_press_whose_attempt_failed_neither_blocks_the_next_press_nor_stays_live(tmp_path: Path) -> None:
    rig, _ = await on_air(tmp_path)
    first = await rig.m.send("OH2RDG", "one")
    await rig.pass_time(SPACING_SEC)
    rig.tnc.takes = False
    assert rig.m.waits.send_now(first.id).attempts == 1, "the write failed"
    assert not rig.m.waits.now_once(rig.state(first.id)), "nothing waits on the press"
    rig.tnc.takes = True
    assert rig.m.waits.send_now(first.id).attempts == 2, "pressed again at once, it goes"


async def test_a_refused_press_is_no_line_of_the_log_at_info(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    rig, _ = await on_air(tmp_path)
    first = await rig.m.send("OH2RDG", "one")
    caplog.set_level(logging.INFO, logger="neoaprs")
    caplog.clear()
    assert refused(lambda: rig.m.waits.send_now(first.id)) == "message.too_soon"
    rig.set(station_transmit=False)
    assert refused(lambda: rig.m.waits.send_now(first.id)) == "message.not_waiting"
    assert [r.getMessage() for r in caplog.records if r.levelno >= logging.INFO] == []


async def test_a_press_lapses_after_thirty_seconds_so_a_radio_back_much_later_does_not_send(tmp_path: Path) -> None:
    rig, hf = await on_air(tmp_path)
    first = await rig.m.send("HG7WHD", "one")
    second = await rig.m.send("HG7WHD", "two")
    await rig.pass_time(12)
    hf.held = CHANNEL_BUSY
    rig.m.waits.send_now(second.id)
    told: list[int] = []
    rig.m.changed.connect(lambda record: told.append(record.id))
    hf.held, hf.state = "", Source.State.STOPPED
    await rig.pass_time(SEND_NOW_LAPSE_SEC + 1)
    assert second.id in told, "the row is told again when the press lapses"
    hf.state = Source.State.CONNECTED
    await rig.pass_time(1)
    assert texts(hf) == ["one{01}"] and rig.m.queued(rig.state(second.id)), "back in the line"
    assert rig.state(first.id).attempts == 1


async def test_a_press_on_a_channel_busy_for_a_whole_busy_hold_still_sends_when_it_clears(tmp_path: Path) -> None:
    rig, hf = await on_air(tmp_path)
    await rig.m.send("HG7WHD", "one")
    second = await rig.m.send("HG7WHD", "two")
    await rig.pass_time(12)
    hf.held = CHANNEL_BUSY
    rig.m.waits.send_now(second.id)
    await rig.pass_time(12)
    assert texts(hf) == ["one{01}"], "nothing over the busy channel"
    hf.held = ""
    await rig.pass_time(1)
    assert texts(hf)[-1] == "two{02}" and rig.state(second.id).attempts == 1


async def test_a_press_on_a_channel_busy_for_longer_than_thirty_seconds_lapses(tmp_path: Path) -> None:
    rig, hf = await on_air(tmp_path)
    first = await rig.m.send("HG7WHD", "one")
    second = await rig.m.send("HG7WHD", "two")
    await rig.pass_time(12)
    hf.held = CHANNEL_BUSY
    rig.m.waits.send_now(second.id)
    told: list[int] = []
    rig.m.changed.connect(lambda record: told.append(record.id))
    await rig.pass_time(SEND_NOW_LAPSE_SEC - 1)
    assert second.id not in told and rig.m.waits.now_once(rig.state(second.id)), "still pressed"
    await rig.pass_time(2)
    assert second.id in told and not rig.m.waits.now_once(rig.state(second.id)), "lapsed"
    hf.held = ""
    await rig.pass_time(1)
    assert "two{02}" not in texts(hf) and rig.m.queued(rig.state(second.id)), "back in the line"
    assert rig.state(first.id).state == "sending"


@pytest.mark.slow("five minutes of the clock on Mercury, the ticker looking every 5 s")
async def test_the_owner_of_29_november_sends_his_second_message_to_hg7whd_without_cancelling_the_first(
    tmp_path: Path,
) -> None:
    """12:02:22 to 12:06:57 of the station log: message 1031 to HG7WHD had made 3 attempts on Mercury, 1033 had
    waited behind it for two minutes at 0 attempts. The channel was busy at the press and clear 2 s later."""
    clock = FixedClock(utc(2026, 11, 29, 12, 2, 22))
    rig, hf = await on_air(tmp_path, clock)
    first = await rig.m.send("HG7WHD", "test")
    await made(rig, first.id, 2)
    second = await rig.m.send("HG7WHD", "test 2 OK?")
    await made(rig, first.id, 3)
    await rig.pass_time(30)
    assert rig.m.queued(rig.state(second.id)) and len(hf.sent) == 3
    hf.held = CHANNEL_BUSY
    rig.m.waits.send_now(second.id)
    await rig.pass_time(2)
    hf.held = ""
    await rig.pass_time(1)
    assert texts(hf)[-1] == "test 2 OK?{02}" and rig.state(second.id).attempts == 1
    assert (rig.state(first.id).state, rig.state(first.id).attempts) == ("sending", 3), "nothing was cancelled"


@pytest.mark.slow("presses for a minute of the clock, the ticker looking at each second")
async def test_a_held_key_on_every_waiting_message_makes_no_burst_and_no_more_than_one_attempt_a_press(
    tmp_path: Path,
) -> None:
    rig, _ = await on_air(tmp_path)
    records = [await rig.m.send("OH2RDG", f"m{n}") for n in range(4)]
    sent_at: list[float] = [0.0]
    codes: set[str] = set()
    for second in range(1, 61):
        for _ in range(5):
            for record in records:
                try:
                    rig.m.waits.send_now(record.id)
                except MessagingError as e:
                    codes.add(e.code)
        while len(sent_at) < len(rig.tnc.sent):
            sent_at.append(second - 1)
        await rig.pass_time(1)
    gaps = [b - a for a, b in zip(sent_at, sent_at[1:], strict=False)]
    assert gaps and min(gaps) >= SPACING_SEC, "the pace between frames holds"
    assert len(rig.tnc.sent) <= 1 + 60 / SPACING_SEC and "message.too_soon" in codes
    assert codes <= {"message.too_soon", "message.not_waiting"}, "(not waiting: the first ran out of attempts)"
    assert all(rig.state(r.id).attempts <= 1 + 60 / SEND_NOW_SEC for r in records), "one attempt a press at most"


# ---- the whole daemon --------------------------------------------------------------------------


def frames_out(e: Env) -> list[bytes]:
    out: list[bytes] = []
    e.ctl.radio_packet.connect(lambda p: out.append(ax25.decode(p.raw).info) if p.direction == "out" else None)
    return out


@pytest.mark.slow("runs a daemon with a Dummy Mercury radio through its loop")
async def test_over_the_socket_send_now_on_a_busy_dummy_mercury_radio_waits_for_the_clear_and_answers_by_the_row(
    tmp_path: Path,
) -> None:
    clock = FixedClock()
    e = Env(
        tmp_path,
        clock=clock,
        radio=False,
        web=True,
        settings={"fm/enabled": "false", "hf/enabled": "true", "hf/profile": "dummy-hf", "messages/alert": "false"},
    )
    # (no program: the Dummy Mercury radio works without its speaker)
    e.mercury._finder = lambda: None
    e.ctl.messaging.tick_sec = 0.01
    # (the door waits a frame time of 0.2 s, not the air's 3.8 s; the busy channel still holds it)
    e.hf.door.frame_sec = 0.2
    out = frames_out(e)
    await e.start(connected=False)
    await until(lambda: e.hf.usable)
    page = await e.ws()
    await page.until(lambda: "messages" in page.topics)
    await page.send({"cmd": "send_message", "to": "HG7WHD", "text": "one"})
    await until(lambda: len(out) == 1)
    await until(lambda: e.hf.usable)
    clock.advance(12)
    # (a Dummy Mercury radio has no channel of its own: its line is held as a Mercury modem holds it)
    e.hf._held = lambda: CHANNEL_BUSY  # type: ignore[method-assign]
    await until(lambda: not e.hf.usable)
    await page.send({"cmd": "message_send_now", "id": 1})
    rows = len(page.of("patch", "messages"))
    await page.until(lambda: len(page.of("patch", "messages")) > rows)
    assert len(out) == 1 and not page.of("error"), "it waits for the clear, and the row answers"
    e.hf._held = lambda: ""  # type: ignore[method-assign]
    await until(lambda: len(out) == 2)
    await page.until(lambda: page.topics["messages"]["1"]["attempts"] == 2)
    await page.send({"cmd": "message_send_now", "id": 1})
    error = await page.expect("error")
    assert (error["cmd"], error["code"]) == ("message_send_now", "message.too_soon")
    await e.stop()


async def test_a_message_over_the_internet_connection_is_refused(tmp_path: Path) -> None:
    server = await fake_aprsis()
    e = Env(
        tmp_path,
        web=True,
        settings={
            "igate/enabled": "true",
            "igate/gate": "true",
            "igate/server": server.address,
            "email/radio": str(INTERNET),
        },
    )
    e.ctl.messaging.tick_sec, e.ctl.messaging.pace.spacing_sec = 0.02, 0.0
    await e.start()
    await e.until_usable()
    await until(lambda: e.ctl.igate.state == "connected")
    record: MessageRecord = await e.ctl.messaging.send("OTA", "CHASE OH-0001")
    page = await e.ws()
    await page.send({"cmd": "message_send_now", "id": record.id})
    error = await page.expect("error")
    assert (error["cmd"], error["code"]) == ("message_send_now", "message.not_waiting")
    await e.stop()
