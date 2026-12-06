"""The status report (neoaprs/services/rigstatus.py) on stub radios, the station's frame maker, a
dial the test turns and a held clock: the first report after the first poll, nothing inside the interval,
the same status each interval.
"""

import logging
from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs import ax25
from neoaprs.config import RECEIVE_ONLY
from neoaprs.radiodial import Dial
from neoaprs.radiospec import FM_ID, HF_ID, RadioId
from neoaprs.rigctld import RigError, read_rig
from neoaprs.services.beacon import Beacon
from neoaprs.services.beaconframe import BeaconFrames
from neoaprs.services.radioset import NO_RADIO
from neoaprs.services.rigstatus import RigStatus, clipped, freq_text, no_dial
from neoaprs.source import Source
from tests.support.rig import ServiceRig
from tests.support.air import on_air
from tests.support.env import Env, remember_stop, until
from tests.support.fakes import rigctld
from tests.support.seamshapes import RegistryShape
from tests.support.stubtnc import StubTnc
from tests.test_beaconframe import radio_of

FIRST = "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211200zQRV 14.074 MHz USB"


class Turned:
    """The dial of every radio, as its control reads it while `on`; none while not."""

    def __init__(self, hz: int = 14074000, mode: str = "USB") -> None:
        self.hz, self.mode, self.on = hz, mode, True

    def __call__(self, radio: RadioId) -> Dial | None:
        return Dial(self.hz, self.mode, False, "rig") if self.on else None


class Rig(ServiceRig):
    def __init__(self, dial: Turned | None, **changes: object) -> None:
        # The beacon is on: no status goes out while it is off
        super().__init__(**{"beacon_interval_min": 30, **({"status_source": "rig"} if dial else {}), **changes})
        self.dial = dial
        # Radio 2's line: the HF radio, off unless the changes switch it on
        self.hf = StubTnc(max_frame=123)
        self.radios = RegistryShape([radio_of(self.config, FM_ID, self.tnc), radio_of(self.config, HF_ID, self.hf)])
        self.frames = BeaconFrames(lambda: self.config, None, self.clock)
        self.status = RigStatus(
            self.radios,
            lambda: self.config,
            self.frames,
            self.clock,
            poll_sec=0.01,
            dial=dial if dial is not None else no_dial,
        )
        remember_stop(self.status.stop)


# ---- the radio -----------------------------------------------------------------------------------


async def test_the_first_status_goes_out_after_the_first_poll_with_the_frequency_and_the_mode() -> None:
    rig = Rig(Turned())
    assert rig.status.rig_state == "on" and rig.status.last_text == "" and rig.status.last_sent_at is None
    await rig.status.poll()
    assert rig.tnc.lines() == [FIRST]
    assert (
        rig.status.rig_state == "on"
        and rig.status.last_text == "QRV 14.074 MHz USB"
        and rig.status.last_sent_at == rig.clock()
    )
    assert ax25.decode(ax25.encode(rig.tnc.sent[0])) == rig.tnc.sent[0] and rig.tnc.sent[0].is_ui


async def test_a_changed_frequency_inside_the_interval_sends_nothing() -> None:
    dial = Turned()
    rig = Rig(dial)
    await rig.status.poll()
    dial.hz = 7074000
    rig.clock.advance(29 * 60 + 59)
    await rig.status.poll()
    assert rig.tnc.lines() == [FIRST]


async def test_after_the_interval_a_changed_frequency_or_mode_sends() -> None:
    dial = Turned()
    rig = Rig(dial)
    await rig.status.poll()
    dial.hz = 7074000
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert rig.tnc.lines() == [FIRST, "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211230zQRV 7.074 MHz USB"]
    dial.mode = "CW"  # (the mode alone is a change too)
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert rig.tnc.lines()[-1] == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211300zQRV 7.074 MHz CW"


async def test_after_the_interval_the_same_status_goes_out_again_and_a_dial_that_moved_inside_it_makes_no_difference() -> (
    None
):
    dial = Turned()
    rig = Rig(dial)
    await rig.status.poll()
    rig.clock.advance(3 * 3600)
    await rig.status.poll()
    assert rig.tnc.lines() == [FIRST, FIRST.replace("211200z", "211500z")]
    dial.hz = 14075000
    await rig.status.poll()
    assert len(rig.tnc.sent) == 2, "the interval counts from the report that went out"
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert rig.tnc.lines()[-1].endswith("QRV 14.075 MHz USB") and len(rig.tnc.sent) == 3


async def test_the_interval_is_the_setting_and_counts_from_the_status_that_went_out() -> None:
    dial = Turned()
    rig = Rig(dial, status_interval_min=5)
    await rig.status.poll()
    dial.hz = 7074000
    rig.clock.advance(299)
    await rig.status.poll()
    assert len(rig.tnc.sent) == 1
    rig.clock.advance(1)
    await rig.status.poll()
    assert len(rig.tnc.sent) == 2


async def test_a_clock_set_back_after_a_status_went_out_while_it_was_ahead_waits_no_longer_than_the_interval() -> None:
    rig = Rig(Turned())
    await rig.status.poll()
    rig.clock.step(24 * 3600)  # (the network time was wrong ahead by a day)
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert len(rig.tnc.sent) == 2
    rig.clock.step(-24 * 3600)  # (and is put right)
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert len(rig.tnc.sent) == 3


async def test_a_radio_without_a_dial_sends_the_template_without_frequency_and_mode() -> None:
    dial = Turned()
    dial.on = False
    rig = Rig(dial, status_template="QRV {freq} {mode} here")
    await rig.status.poll()
    assert rig.status.rig_state == "off" and rig.tnc.lines() == ["OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211200zQRV here"]
    dial.on = True
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert rig.status.rig_state == "on" and rig.tnc.lines()[-1].endswith(">211230zQRV 14.074 MHz USB here")


async def test_a_reading_without_a_mode_leaves_no_double_space() -> None:
    rig = Rig(Turned(14074000, ""), status_template="{mode} QRV {freq}")
    await rig.status.poll()
    assert rig.tnc.sent[0].info == b">211200zQRV 14.074 MHz"


async def test_the_template_is_filled_in_and_cut_to_the_55_characters() -> None:
    rig = Rig(Turned(145500000, "FM"), status_template="{mode} on {freq}, OK")
    await rig.status.poll()
    assert rig.tnc.sent[0].info == b">211200zFM on 145.500 MHz, OK"
    assert (
        freq_text(14074500) == "14.075 MHz"
        and freq_text(1296000000) == "1296.000 MHz"
        and freq_text(7000) == "0.007 MHz"
    )
    assert clipped("x" * 70) == "x" * 55 and clipped("abc", 2) == "ab"


async def test_what_a_radio_names_its_mode_with_is_made_printable_ascii_without_the_tnc_switch_characters() -> None:
    assert clipped("PKT|USB~å") == "PKT?USB??"
    rig = Rig(Turned(145500000, "PKT~FM"))
    await rig.status.poll()
    assert rig.tnc.sent[0].info == b">211200zQRV 145.500 MHz PKT?FM"


async def test_a_static_status_that_is_too_long_or_not_ascii_makes_no_frame_and_is_told_once(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A value that did not come through the settings check, a hand-made Config
    rig = Rig(None, station_status="x" * 56)
    with caplog.at_level(logging.WARNING, logger="neoaprs.status"):
        await rig.status.poll()
        await rig.status.poll()
    assert (
        rig.tnc.sent == []
        and [r.getMessage() for r in caplog.records].count(
            "no status sent: the settings make no status: the status is 56 characters, more than the 55 that fit after its time"
        )
        == 1
    )


async def test_an_empty_template_sends_nothing() -> None:
    rig = Rig(Turned(), status_template="")
    await rig.status.poll()
    assert rig.tnc.sent == [] and rig.status.rig_state == "on"


# ---- the static text -----------------------------------------------------------------------------


async def test_the_static_text_goes_out_again_at_each_interval_and_never_inside_it() -> None:
    rig = Rig(None, station_status="QRV 145.500")
    await rig.status.poll()
    assert rig.status.rig_state == "unused" and rig.tnc.lines() == ["OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211200zQRV 145.500"]
    rig.clock.advance(29 * 60 + 59)
    await rig.status.poll()
    assert len(rig.tnc.sent) == 1, "the same text, inside the interval"
    rig.clock.advance(1)
    await rig.status.poll()
    assert rig.tnc.lines()[-1] == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211230zQRV 145.500" and len(rig.tnc.sent) == 2
    for _ in range(3):
        rig.clock.advance(30 * 60)
        await rig.status.poll()
    assert len(rig.tnc.sent) == 5
    rig.set(station_status="At the cottage")
    await rig.status.poll()
    assert len(rig.tnc.sent) == 5, "edited, but inside the interval"
    rig.clock.advance(30 * 60)
    await rig.status.poll()
    assert (
        rig.tnc.lines()[-1].endswith("At the cottage")
        and rig.status.last_text == "At the cottage"
        and len(rig.tnc.sent) == 6
    )


async def test_an_empty_static_text_sends_nothing() -> None:
    rig = Rig(None)
    await rig.status.poll()
    assert rig.tnc.sent == [] and rig.status.last_text == "" and rig.status.status_frame() is None


async def test_the_radio_is_used_while_the_source_is_the_radio_and_unused_for_the_text() -> None:
    rig = Rig(Turned(), station_status="static")
    await rig.status.poll()
    assert rig.status.rig_state == "on" and rig.status.last_text == "QRV 14.074 MHz USB"
    rig.set(status_source="text")
    assert rig.status.rig_state == "unused"


# ---- the beacon being off ------------------------------------------------------------------------


async def test_no_status_goes_out_while_the_beacon_is_off_and_the_held_back_one_goes_when_it_is_on(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    rig = Rig(Turned(), beacon_interval_min=0)
    for _ in range(3):
        await rig.status.poll()
        rig.clock.advance(3 * 3600)
    assert (
        rig.tnc.sent == []
        and rig.status.last_text == ""
        and rig.status.last_sent_at is None
        and rig.status.rig_state == "on"
    )
    assert rig.tnc.sent == [] and not [r for r in caplog.records if "no status sent" in r.getMessage()], (
        "it is not a fault, so the log does not say it"
    )
    rig.set(beacon_interval_min=30)
    await rig.status.poll()
    assert (
        rig.tnc.lines() == [FIRST.replace("211200z", rig.clock().strftime("%d%H%M") + "z")]
        and rig.status.last_text == "QRV 14.074 MHz USB"
    )


async def test_send_now_still_sends_while_the_beacon_is_off_for_a_text_and_the_poll_does_not() -> None:
    rig = Rig(None, station_status="QRV 145.500", status_source="text", beacon_interval_min=0)
    await rig.status.poll()
    assert rig.tnc.sent == []
    assert await rig.status.send_now() == "" and len(rig.tnc.sent) == 1
    rig.set(beacon_interval_min=60)
    assert await rig.status.send_now() == "" and len(rig.tnc.sent) == 2


async def test_a_status_that_is_off_or_transmitting_off_is_told_before_the_beacon_being_off() -> None:
    assert (
        await Rig(None, station_status="QRV", status_source="off", beacon_interval_min=0).status.send_now()
        == "the status is off"
    )
    assert (
        await Rig(
            None, station_status="QRV", status_source="text", beacon_interval_min=0, station_transmit=False
        ).status.send_now()
        == RECEIVE_ONLY
    )


async def test_aprss_still_answers_while_the_beacon_is_off() -> None:
    rig = Rig(None, station_status="QRV 145.500", status_source="text")
    await rig.status.poll()
    rig.set(beacon_interval_min=0)
    frame = rig.status.status_frame()
    assert frame is not None and frame.tnc2().endswith("QRV 145.500")


# ---- the Tnc -------------------------------------------------------------------------------------


async def test_a_status_waits_while_the_radio_is_silent_and_is_sent_when_it_answers(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.status")
    rig = Rig(Turned())
    rig.tnc.state = Source.State.SILENT
    await rig.status.poll()
    await rig.status.poll()
    assert rig.tnc.sent == [] and rig.status.last_sent_at is None
    assert len([r for r in caplog.records if "the radio is silent: the status waits" in r.getMessage()]) == 1
    rig.tnc.state = Source.State.CONNECTED
    await rig.status.poll()
    assert rig.tnc.lines() == [FIRST]


async def test_a_status_waits_for_the_tnc_and_is_sent_at_the_next_poll_that_finds_it_there(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.status")
    dial = Turned()
    rig = Rig(dial)
    rig.tnc.state = Source.State.WAITING
    await rig.status.poll()
    await rig.status.poll()
    assert rig.tnc.sent == [] and rig.status.last_sent_at is None
    assert len([r for r in caplog.records if "TNC is not connected" in r.getMessage()]) == 1
    rig.tnc.state = Source.State.CONNECTED
    await rig.status.poll()
    assert rig.tnc.lines() == [FIRST]
    rig.tnc.takes = False
    rig.clock.advance(3600)
    dial.hz = 7074000
    await rig.status.poll()
    assert len(rig.tnc.sent) == 1 and rig.status.last_sent_at != rig.clock(), (
        "a frame the Tnc would not take is not counted as sent"
    )
    rig.tnc.takes = True
    await rig.status.poll()
    assert rig.tnc.sent[-1].info.endswith(b"QRV 7.074 MHz USB") and len(rig.tnc.sent) == 2


async def test_settings_that_make_no_frame_send_nothing_and_do_not_stop_the_timer() -> None:
    rig = Rig(Turned(), station_call="TOOLONGCALL")
    await rig.status.start()
    await until(lambda: rig.status.rig_state == "on")
    assert rig.tnc.sent == []
    rig.set(station_call="OH2GBA")
    await until(lambda: len(rig.tnc.sent) == 1)
    await rig.status.stop()


# ---- the radio it goes on ------------------------------------------------------------------------


async def test_the_status_goes_on_the_one_radio_that_is_on_the_hf_one_while_the_fm_one_is_off_and_by_its_path() -> None:
    rig = Rig(None, station_status="QRV 145.500", fm_enabled=False, hf_enabled=True)
    await rig.status.poll()
    assert rig.tnc.sent == [] and rig.hf.lines() == ["OH2GBA>APZNEO,WIDE1-1:>211200zQRV 145.500"], (
        "HF goes by its own path, WIDE1-1 by default"
    )
    on_fm = rig.status.status_frame(rig.radios.get(FM_ID))
    assert on_fm is not None and on_fm.tnc2() == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211200zQRV 145.500", (
        "?APRSS heard on the FM radio is answered for it"
    )


async def test_with_no_radio_no_status_goes_and_the_log_says_so_once(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, "neoaprs.status")
    rig = Rig(None, station_status="QRV", fm_enabled=False)
    await rig.status.poll()
    await rig.status.poll()
    assert (
        await rig.status.send_now() == NO_RADIO
        and rig.tnc.sent == rig.hf.sent == []
        and rig.status.last_sent_at is None
    )
    assert [r.getMessage() for r in caplog.records] == [f"no status sent: {NO_RADIO}"]


async def test_the_old_call_with_a_line_and_a_beacon_sends_the_same_on_that_line_and_takes_the_beacons_maker() -> None:
    rig = Rig(None, station_status="QRV 145.500")
    beacon = Beacon(rig.tnc, lambda: rig.config, rig.clock)
    # The call of before the round: a line and a beacon
    old = RigStatus(rig.tnc, lambda: rig.config, beacon, rig.clock)
    assert old.frames is beacon.frames
    await old.poll()
    await rig.status.poll()
    assert rig.tnc.lines() == ["OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211200zQRV 145.500"] * 2


# ---- ?APRSS and the timer ------------------------------------------------------------------------


async def test_aprss_answers_with_the_text_last_sent_stamped_with_the_time_of_the_answer() -> None:
    dial = Turned()
    rig = Rig(dial)
    assert rig.status.status_frame() is None
    await rig.status.poll()
    dial.hz = 7074000
    rig.clock.advance(120)
    frame = rig.status.status_frame()
    assert frame is not None and frame.tnc2() == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211202zQRV 14.074 MHz USB", (
        "the text last sent, not the dial now"
    )


async def test_the_timer_polls_by_itself_and_stops() -> None:
    rig = Rig(Turned())
    await rig.status.start()
    await rig.status.start()  # (a second start does nothing)
    await until(lambda: rig.tnc.sent != [])
    assert rig.tnc.lines() == [FIRST]
    await rig.status.stop()


async def test_the_daemon_tells_the_page_the_status_and_the_state_of_the_radio(tmp_path: Path) -> None:
    e = Env(tmp_path, web=True)
    e.ctl.rigstatus.poll_sec = 0.02
    await e.start()
    # A frame heard: the TNC is in KISS mode and takes frames
    e.feed(on_air("OH2ABC", b">hello"))
    await until(lambda: e.tnc.stats.packets == 1)
    page = await e.ws()
    first = await page.expect("status")
    assert first["station_status"] == "" and first["rig_state"] == "unused"
    assert await e.ctl.save_config(replace(e.ctl.config, status_source="rig", beacon_interval_min=30))
    await until(lambda: e.ctl.rigstatus.last_text == "QRV")
    await page.send({"cmd": "status"})
    await page.until(lambda: page.of("status")[-1]["station_status"] == "QRV")
    assert page.of("status")[-1]["rig_state"] == "off", "the radio it goes on has no frequency"
    await e.stop()


async def test_read_rig_says_what_is_wrong_in_words() -> None:
    rigd = await rigctld(hz=14074000, mode="USB")
    reading = await read_rig("127.0.0.1", rigd.port, 1.0)
    assert (reading.hz, reading.mode) == (14074000, "USB")
    rigd.radio_on = False
    with pytest.raises(RigError, match="RPRT -5"):
        await read_rig("127.0.0.1", rigd.port, 1.0)
    rigd.responder = lambda line: b""
    with pytest.raises(RigError, match="no answer in time"):
        await read_rig("127.0.0.1", rigd.port, 0.2)
