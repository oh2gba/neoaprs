"""The dial of PSK Reporter's reports (neoaprs/services/pskreporter.py with neoaprs/radiodial.py), sent to a
stand-in on the loopback on a clock the test holds: each report carries the dial its radio was on when the
station was heard, a turn of the dial keeps what waits, and only a radio that stops reporting drops it."""

import random
from collections.abc import AsyncIterator
from dataclasses import replace

import pytest

from neoaprs import ax25
from neoaprs.config import DEFAULTS, Config
from neoaprs.packet import Packet
from neoaprs.radiodial import Dial
from neoaprs.radiospec import FM_ID, HF_ID, RadioSpec
from neoaprs.reading import Reading
from neoaprs.services.pskreporter import PskReporter
from neoaprs.tnc2line import frame_of
from neoaprs.tncmode import packet_of
from tests.support.clock import FixedClock
from tests.support.env import idle_for, until
from tests.support.pskstandin import PskStandIn
from tests.support.radioconfig import with_radio

HOME = (60.17, 24.94)
QUIET_SEC = 0.1  # the reporter looks every 5 ms here: twenty of its looks
TYPED = 28_180_000


def settings(report: bool = True, dial: str = str(TYPED), **radio: object) -> Config:
    config = with_radio(
        replace(DEFAULTS, station_call="OH2GBA-10"), HF_ID, "mercury", True, psk_report=report, dial=dial, **radio
    )
    return with_radio(config, FM_ID, "kiss", True)


class Station:
    """A reporter whose radio's dial is what the test turns it to (`hz`), as a control that answers would say."""

    def __init__(self, standin: PskStandIn | None, config: Config | None = None) -> None:
        self.clock = FixedClock()
        self.config = config or settings()
        self.hz: int | None = 14_107_030
        self.service = PskReporter(
            lambda: self.config,
            lambda: HOME,
            lambda call: None,
            self.clock,
            environ={"NEOAPRS_PSKREPORTER": standin.target} if standin is not None else {},
            rng=random.Random(7),
            dial=self.dial,
        )
        self.service.tick_sec = 0.005

    def dial(self, spec: RadioSpec) -> Dial | None:
        return None if self.hz is None or spec.id != HF_ID else Dial(self.hz, "PKTUSB", False, "rig")

    def hear(self, call: str, radio: int = HF_ID) -> Packet:
        frame = frame_of(f"{call}>APRS:!6010.20N/02456.40E-".encode("latin-1"))
        packet = packet_of("in", ax25.encode(frame), frame, self.clock(), reading=Reading(3.0), radio_id=radio)
        self.service.on_packet(packet)
        return packet

    def frequencies(self) -> list[tuple[str, int]]:
        return [(w.report.call, w.report.frequency_hz) for w in self.service.queue]


@pytest.fixture
async def standin() -> AsyncIterator[PskStandIn]:
    made = await PskStandIn().start()
    yield made
    made.close()


async def test_a_report_carries_the_dial_the_radio_was_on_when_heard_exactly_and_a_turn_keeps_what_waits(
    standin: PskStandIn,
) -> None:
    station = Station(standin)
    await station.service.start()
    try:
        station.hear("OH2ABC")
        station.hz = 7_054_130  # turned by hand
        station.hear("OH2DEF")
        station.hz = 14_107_090  # back on 20 m, a little higher
        station.hear("OH2GHI")
        assert station.frequencies() == [("OH2ABC", 14_107_030), ("OH2DEF", 7_054_130), ("OH2GHI", 14_107_090)]
        station.clock.advance(331)
        await until(lambda: standin.datagrams)
    finally:
        await station.service.stop()
    [datagram] = standin.datagrams
    assert [(s["senderCallsign"], s["frequency"]) for s in datagram.senders] == [
        ("OH2ABC", 14_107_030),
        ("OH2DEF", 7_054_130),
        ("OH2GHI", 14_107_090),
    ]


async def test_a_dial_beyond_four_bytes_is_left_out_logged_once_and_the_other_reports_still_go(
    standin: PskStandIn, caplog: pytest.LogCaptureFixture
) -> None:
    station = Station(standin)
    await station.service.start()
    try:
        station.hz = 10_368_100_000
        station.hear("OH2ABC")
        station.hear("OH2DEF")
        station.hz = 14_107_030
        station.hear("OH2GHI")
        assert station.frequencies() == [("OH2GHI", 14_107_030)]
        station.clock.advance(331)
        await until(lambda: standin.datagrams)
    finally:
        await station.service.stop()
    assert [s["senderCallsign"] for s in standin.datagrams[0].senders] == ["OH2GHI"] and not station.service.queue
    assert caplog.text.count("beyond what PSK Reporter takes") == 1


def test_a_call_heard_again_on_another_band_after_a_turn_is_reported_again_and_on_the_same_band_is_not() -> None:
    station = Station(None)
    station.hear("OH2ABC")
    station.hz = 14_107_500
    station.hear("OH2ABC")
    station.hz = 7_054_130
    station.hear("OH2ABC")
    assert station.frequencies() == [("OH2ABC", 14_107_030), ("OH2ABC", 7_054_130)]


def test_a_radio_whose_dial_is_unknown_reports_nothing_until_its_dial_is_known() -> None:
    station = Station(None)
    station.hz = None
    station.hear("OH2ABC")
    assert station.frequencies() == []
    station.hz = 10_147_300
    station.hear("OH2ABC")
    assert station.frequencies() == [("OH2ABC", 10_147_300)]


@pytest.mark.parametrize(
    ("after", "kept"),
    [
        (settings(dial=""), True),
        (settings(dial="7054100"), True),
        (settings(report=False), False),
        (with_radio(settings(), HF_ID, enabled=False), False),
        (replace(settings(), radios=tuple(s for s in settings().radios if s.id != HF_ID)), False),
    ],
    ids=["the typed dial emptied", "the typed dial changed", "the tick off", "the radio off", "the radio removed"],
)
async def test_a_waiting_report_is_dropped_only_when_its_radio_stops_reporting(
    standin: PskStandIn, after: Config, kept: bool
) -> None:
    station = Station(standin)
    await station.service.start()
    try:
        station.hear("OH2ABC")
        station.config = after
        station.service.settings_changed(after)
        assert bool(station.service.queue) is kept
        station.clock.advance(331)
        if kept:
            await until(lambda: standin.datagrams)
        else:
            await idle_for(QUIET_SEC)
    finally:
        await station.service.stop()
    assert [(s["senderCallsign"], s["frequency"]) for s in standin.senders] == (
        [("OH2ABC", 14_107_030)] if kept else []
    )


def test_without_a_control_the_typed_dial_is_reported_and_the_support_file_says_the_dial_and_its_source() -> None:
    plain = PskReporter(lambda: settings(), lambda: HOME, lambda call: None, FixedClock(), environ={})
    frame = frame_of(b"OH2ABC>APRS:!6010.20N/02456.40E-")
    plain.on_packet(packet_of("in", ax25.encode(frame), frame, FixedClock()(), radio_id=HF_ID))
    assert [w.report.frequency_hz for w in plain.queue] == [TYPED]
    assert plain.state(HF_ID) | {"psk_last_sent": None} == {
        "psk_reports_sent": 0,
        "psk_last_sent": None,
        "psk_dial_hz": TYPED,
        "psk_dial_source": "typed",
    }
    station = Station(None)
    assert (station.service.state(HF_ID)["psk_dial_hz"], station.service.state(HF_ID)["psk_dial_source"]) == (
        14_107_030,
        "rig",
    )
    station.hz = None
    assert station.service.state(HF_ID)["psk_dial_hz"] is None
    assert station.service.state(99)["psk_dial_source"] is None


def test_a_dial_outside_the_bands_that_drifts_is_still_one_band_for_the_once_per_call() -> None:
    station = Station(None)
    station.hz = 4_625_000
    station.hear("OH2ABC")
    station.hz = 4_625_010
    station.hear("OH2ABC")
    station.hz = 4_900_000
    station.hear("OH2ABC")
    assert station.frequencies() == [("OH2ABC", 4_625_000), ("OH2ABC", 4_900_000)]
