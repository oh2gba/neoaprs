"""Tests for the beacon of one radio (neoaprs/services/beacon.py) and its frames: the frame byte for
byte and the timer (first delay, interval, skipping while disconnected, interval changes).
"""

import logging
from dataclasses import replace
from datetime import timedelta

import pytest

from neoaprs import TOCALL, ax25
from neoaprs.aprsparse import parse
from neoaprs.aprsposition import parse_position
from neoaprs.config import RECEIVE_ONLY, Config
from neoaprs.packet import Position, Status
from neoaprs.radiospec import FM_ID, HF_ID
from neoaprs.services.beacon import Beacon, BeaconError, phg_text, uncompressed_position
from neoaprs.services.beaconframe import BeaconFrames
from neoaprs.source import Source
from tests.support.rig import ServiceRig
from tests.support.clock import FixedClock
from tests.support.env import idle_for, ON_AIR, until
from tests.test_beaconframe import radio_of


def antenna(power: int | None, height: int = 0, gain: int = 0, direction: str = "omni") -> dict[str, object]:
    """Radio 1's antenna, as the changes of a Rig."""
    own = {
        "power_w": "" if power is None else str(power),
        "antenna_height_m": str(height),
        "antenna_gain_db": str(gain),
        "antenna_direction": direction,
    }
    return {"radios": tuple(replace(s, settings={**s.settings, **own}) if s.id == FM_ID else s for s in ON_AIR.radios)}


class Rig(ServiceRig):
    def __init__(self, **changes: object) -> None:
        # (on: the defaults are a beacon that is off)
        super().__init__(**{"beacon_interval_min": 30, **changes})
        # (radio 1 of the settings, its frames on the stub)
        self.radio = radio_of(self.config, FM_ID, self.tnc)
        self.frames = BeaconFrames(lambda: self.config, None, self.clock)
        self.beacon = Beacon(
            self.radio,
            lambda: self.config,
            self.clock,
            first_delay_sec=30.0,
            tick_sec=0.01,
            retry_sec=5.0,
            frames=self.frames,
        )

    def frame(self) -> ax25.Frame:
        """Our position on the radio, as the one maker makes it."""
        return self.frames.position(self.radio)

    def status(self, text: str) -> ax25.Frame | None:
        return self.frames.status(text, self.radio)


# ---- the frame -----------------------------------------------------------------------------------


def test_the_default_beacon_is_the_uncompressed_position_with_the_comment_to_the_experimental_tocall_by_way_of_wide() -> (
    None
):
    frame = Rig().frame()
    assert frame.info == b"=6010.20N/02456.40E-NeoAPRS"
    assert (str(frame.destination), str(frame.source), frame.path_text, frame.is_ui) == (
        "APZNEO",
        "OH2GBA",
        "WIDE1-1,WIDE2-1",
        True,
    )
    assert frame.tnc2() == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:=6010.20N/02456.40E-NeoAPRS"
    assert ax25.decode(ax25.encode(frame)) == frame, "it is a frame that goes over the air and comes back"


@pytest.mark.parametrize(
    "comment", ["144/430 MHz dual", "PHG2360 digi", "RNG0025 fill-in", "DFS2132 beam", "123/456", "PHG2360"]
)
@pytest.mark.parametrize("power", [None, 25])
def test_a_comment_that_starts_like_a_data_extension_gets_a_blank_before_it_so_that_every_receiver_reads_it_as_the_comment(
    comment: str, power: int | None
) -> None:
    frame = Rig(station_comment=comment, **antenna(power, 10, 3)).frame()
    decoded = parse(frame.info, "OH2GBA", "APZNEO", FixedClock()())
    assert isinstance(decoded, Position) and decoded.comment.strip() == comment
    assert decoded.course_deg is None and decoded.speed_kmh is None
    assert (
        (decoded.extensions is None)
        if power is None
        else (
            decoded.extensions is not None
            and decoded.extensions.phg is not None
            and decoded.extensions.range_km is None
            and decoded.extensions.dfs is None
        )
    )
    assert frame.info.endswith(b" " + comment.encode())


def test_a_comment_that_starts_like_nothing_special_is_sent_as_it_is() -> None:
    assert Rig(station_comment="144.390 MHz").frame().info == b"=6010.20N/02456.40E-144.390 MHz"


def test_a_stored_destination_compressed_or_dao_is_ignored_and_the_tocall_is_the_codes() -> None:
    stored = Config.from_data(
        {**ON_AIR.to_data(), "beacon/destination": "APRS", "beacon/compressed": "true", "beacon/dao": "true"}
    )
    assert stored == ON_AIR and TOCALL == "APZNEO"
    frame = BeaconFrames(lambda: stored, None, FixedClock()).position(radio_of(stored, FM_ID))
    assert frame.tnc2() == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:=6010.20N/02456.40E-NeoAPRS"


def test_the_frame_follows_the_settings() -> None:
    frame = Rig(
        station_call="OH2GBA-9",
        beacon_path="DIRECT",
        station_symbol_table="\\",
        station_symbol_code=">",
        station_comment="",
    ).frame()
    assert frame.tnc2() == "OH2GBA-9>APZNEO:=6010.20N\\02456.40E>"
    assert Rig(beacon_path="WIDE2-2").frame().path_text == "WIDE2-2"


@pytest.mark.parametrize(
    ("table", "code", "path"),
    [
        ("/", "-", "WIDE2-2"),
        ("/", "_", "WIDE2-2"),
        ("\\", "#", "WIDE2-2"),
        ("/", "r", "WIDE2-2"),
        ("/", ">", "WIDE2-2"),
        ("/", "b", "WIDE2-2"),
        ("/", "k", "WIDE2-2"),
        ("/", "[", "WIDE2-2"),
        ("\\", "s", "WIDE2-2"),
        ("E", ">", "WIDE2-2"),
    ],
)
def test_an_empty_path_is_the_default_path_whatever_the_symbol_for_the_beacon_and_the_status(
    table: str, code: str, path: str
) -> None:
    rig = Rig(beacon_path="", station_symbol_table=table, station_symbol_code=code)
    assert rig.frame().path_text == path
    status = rig.status("QRV")
    assert status is not None and status.path_text == path
    assert (
        Rig(beacon_path="WIDE2-1", station_symbol_table=table, station_symbol_code=code).frame().path_text == "WIDE2-1"
    ), "a path that is set is the owner's"


def test_an_empty_path_sends_a_fixed_station_and_a_mobile_one_by_wide2_2() -> None:
    assert Rig(beacon_path="", station_symbol_table="/", station_symbol_code="-").frame().path_text == "WIDE2-2"
    assert Rig(beacon_path="", station_symbol_table="/", station_symbol_code=">").frame().path_text == "WIDE2-2"


@pytest.mark.parametrize(
    "lat, lon, text",
    [
        (60.17, 24.94, b"6010.20N/02456.40E-"),
        (-33.8688, 151.2093, b"3352.13S/15112.56E-"),
        (0.0, 0.0, b"0000.00N/00000.00E-"),
        (90.0, -180.0, b"9000.00N/18000.00W-"),
        (-90.0, 180.0, b"9000.00S/18000.00E-"),
        (59.999999, 24.999999, b"6000.00N/02500.00E-"),
        (60.1699999, 24.9400001, b"6010.20N/02456.40E-"),
        (-0.00001, -0.00001, b"0000.00N/00000.00E-"),
        (60.005, 5.0, b"6000.30N/00500.00E-"),
        (-0.5, -0.0083333, b"0030.00S/00000.50W-"),
    ],
)
def test_the_position_is_rounded_to_the_hundredth_of_a_minute_and_never_ambiguous(
    lat: float, lon: float, text: bytes
) -> None:
    assert uncompressed_position(lat, lon, "/", "-") == text
    assert len(text) == 19 and b" " not in text


def test_the_uncompressed_position_reads_back_in_the_parser_within_a_hundredth_of_a_minute() -> None:
    for lat, lon in ((60.17, 24.94), (-33.8688, 151.2093), (0.0123, -0.0456), (89.99, 179.99)):
        info = Rig(station_lat=lat, station_lon=lon).frame().info
        position = parse_position(info[1:], FixedClock()(), messaging=True)
        assert position.lat == pytest.approx(lat, abs=1 / 6000 / 2 + 1e-9) and position.lon == pytest.approx(
            lon, abs=1 / 6000 / 2 + 1e-9
        )
        assert (
            position.ambiguity == 0 and position.messaging and not position.compressed and position.comment == "NeoAPRS"
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"station_comment": "x" * 44},
        {"station_comment": "åäö"},
        {"beacon_path": "WIDE1-1,BAD CALL"},
        {"beacon_path": ",".join(["WIDE1-1"] * 9)},
        {"station_lat": 91.0},
        {"station_lon": -181.0},
        {"station_symbol_table": "!!"},
        {"station_symbol_code": " "},
    ],
)
def test_settings_that_make_no_frame_are_an_error_and_nothing_is_sent(
    changes: dict[str, object], caplog: pytest.LogCaptureFixture
) -> None:
    rig = Rig(**changes)
    with pytest.raises(BeaconError):
        rig.frame()
    caplog.set_level(logging.WARNING, "neoaprs.beacon")
    assert not rig.beacon.send_now()
    assert rig.tnc.sent == [] and rig.beacon.last_sent is None and "no beacon" in rig.beacon.problem
    assert any("no beacon sent" in r.getMessage() for r in caplog.records)
    assert not [r for r in caplog.records if r.name == "neoaprs.radiospec"], (
        "a path the settings check refuses stops the frame (a hand-made Config holds one); it is not put by the default"
    )


# ---- the PHG extension ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "power, height, gain, direction, text",
    [
        # a small station: 2 W (p 1.4 -> 1), 3 m = 9.8 ft (h 0), 2 dB, omni
        (2, 3, 2, "omni", "PHG1020"),
        # 25 W (5), 12 m = 39.4 ft (h 2), 3 dB, 360 degrees north (8)
        (25, 12, 3, "N", "PHG5238"),
        # the specification's example: 25 W, 20 ft, 3 dB, 90 degrees east
        (25, 6, 3, "E", "PHG5132"),
        (0, 0, 0, "omni", "PHG0000"),
        (9999, 9999, 9, "NW", "PHG9997"),
        (81, 100, 0, "NE", "PHG9501"),
        (80, 100, 0, "SW", "PHG9505"),
    ],
)
def test_the_phg_extension_is_power_height_gain_and_directivity(
    power: int, height: int, gain: int, direction: str, text: str
) -> None:
    assert phg_text(power, height, gain, direction) == text


@pytest.mark.parametrize(
    "watts, code",
    [
        (0, 0),
        (1, 1),
        (2, 1),
        (3, 2),
        (4, 2),
        (6, 2),
        (7, 3),
        (9, 3),
        (16, 4),
        (25, 5),
        (36, 6),
        (49, 7),
        (64, 8),
        (81, 9),
        (100, 9),
        (9999, 9),
    ],
)
def test_the_power_code_is_the_square_root_of_the_watts_rounded(watts: int, code: int) -> None:
    assert phg_text(watts, 0, 0, "omni") == f"PHG{code}000"


@pytest.mark.parametrize(
    "feet, code",
    [
        (10, 0),
        (14, 0),
        (15, 1),
        (20, 1),
        (28, 1),
        (30, 2),
        (40, 2),
        (80, 3),
        (160, 4),
        (320, 5),
        (640, 6),
        (1280, 7),
        (2560, 8),
        (5120, 9),
        (100000, 9),
    ],
)
def test_the_height_code_is_the_logarithm_of_the_height_in_tens_of_feet_rounded(feet: int, code: int) -> None:
    assert phg_text(1, round(feet / 3.2808, 3), 0, "omni")[4] == str(code)


def test_the_directivity_digit_runs_clockwise_from_omni_through_north_east_to_north() -> None:
    assert [phg_text(1, 0, 0, d)[-1] for d in ("omni", "NE", "E", "SE", "S", "SW", "W", "NW", "N")] == list("012345678")


def test_the_beacon_has_the_phg_right_after_the_symbol_and_before_the_comment() -> None:
    frame = Rig(**antenna(2, 3, 2)).frame()
    assert frame.info == b"=6010.20N/02456.40E-PHG1020NeoAPRS"
    assert frame.tnc2() == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:=6010.20N/02456.40E-PHG1020NeoAPRS"
    assert Rig(station_comment="", **antenna(25, 12, 3, "N")).frame().info == b"=6010.20N/02456.40E-PHG5238"
    assert ax25.decode(ax25.encode(frame)) == frame


def test_without_a_power_there_is_no_phg_whatever_the_rest_says() -> None:
    plain = Rig().frame()
    assert plain.info == b"=6010.20N/02456.40E-NeoAPRS"
    assert Rig(**antenna(None, 30, 9, "S")).frame() == plain
    assert Rig(**antenna(0)).frame().info == b"=6010.20N/02456.40E-PHG0000NeoAPRS", (
        "a power of 0 is a power: only an empty one means no PHG"
    )


def test_the_phg_is_read_back_by_the_parser_as_the_extension_and_not_the_comment() -> None:
    info = Rig(**antenna(25, 6, 3, "E")).frame().info
    position = parse_position(info[1:], FixedClock()(), messaging=True)
    assert (position.lat, position.lon) == pytest.approx((60.17, 24.94), abs=1e-4) and position.comment == "NeoAPRS"
    assert position.extensions is not None and position.extensions.phg is not None
    assert (
        position.extensions.phg.power_w,
        position.extensions.phg.gain_db,
        position.extensions.phg.direction_deg,
    ) == (25, 3, 90)


@pytest.mark.parametrize("changes", [{}, antenna(5)])
def test_the_comment_may_be_43_characters_and_no_more_with_the_phg_only_up_to_36(changes: dict[str, object]) -> None:
    assert b"PHG" in Rig(station_comment="x" * 36, **changes).frame().info or not changes
    assert Rig(station_comment="x" * 43, **changes).frame().info.endswith(b"-" + b"x" * 43)
    with pytest.raises(BeaconError, match=r"station/comment: 44 characters is more than the 43 allowed"):
        Rig(station_comment="x" * 44, **changes).frame()


@pytest.mark.parametrize("comment", ["a|b", "a~b", "Hyvää", "tab\t"])
def test_the_frame_is_refused_for_a_comment_that_is_not_printable_ascii_without_the_switch_characters(
    comment: str,
) -> None:
    with pytest.raises(BeaconError, match="station/comment"):
        Rig(station_comment=comment).frame()


def test_a_beacon_that_cannot_be_built_is_not_sent_and_says_why(caplog: pytest.LogCaptureFixture) -> None:
    # (a hand-made Config: the settings check would have refused it)
    rig = Rig(station_comment="x" * 44)
    with caplog.at_level(logging.WARNING, logger="neoaprs.beacon"):
        assert not rig.beacon.send_now()
    assert (
        rig.tnc.sent == []
        and "44 characters is more than the 43 allowed" in rig.beacon.problem
        and any("no beacon sent" in r.getMessage() for r in caplog.records)
    )


def test_a_frame_with_an_information_field_over_256_bytes_is_refused() -> None:
    rig = Rig()
    with pytest.raises(BeaconError, match="more than the 256"):
        rig.frames.frame_for(rig.radio, b"=" + b"x" * 256)
    assert len(rig.frames.frame_for(rig.radio, b"=" + b"x" * 255).info) == 256


# ---- on request ----------------------------------------------------------------------------------


def test_send_now_sends_the_frame_and_notes_when_and_why() -> None:
    rig = Rig()
    assert rig.beacon.send_now() and rig.tnc.sent == [rig.frame()] == [rig.beacon.frame()], (
        "the maker's frame, on the beacon's radio"
    )
    assert (rig.beacon.last_sent, rig.beacon.last_reason, rig.beacon.problem) == (rig.clock(), "request", "")
    rig.clock.advance(90)
    assert (
        rig.beacon.send_now("interval")
        and len(rig.tnc.sent) == 2
        and (rig.beacon.last_sent, rig.beacon.last_reason) == (rig.clock(), "interval")
    )


def test_send_now_while_the_tnc_is_not_connected_sends_nothing_and_says_why() -> None:
    for state in (Source.State.WAITING, Source.State.CONNECTING, Source.State.STOPPED):
        rig = Rig()
        rig.tnc.state = state
        assert not rig.beacon.send_now()
        assert rig.tnc.sent == [] and rig.beacon.last_sent is None and "not connected" in rig.beacon.problem


def test_send_now_when_the_tnc_will_not_take_the_frame_is_false_and_notes_nothing() -> None:
    rig = Rig()
    rig.tnc.takes = False
    assert not rig.beacon.send_now() and rig.beacon.last_sent is None and "did not take" in rig.beacon.problem
    rig.tnc.takes = True
    assert rig.beacon.send_now() and rig.beacon.problem == ""


# ---- the status frame (when it is sent is services/rigstatus.py) ---------------------------------


def test_the_status_frame_is_the_text_with_the_day_hour_and_minute_in_utc_by_the_destination_and_path_of_the_beacon() -> (
    None
):
    rig = Rig()
    frame = rig.status("On the road, QRV 145.500")
    assert (
        frame is not None
        and frame.tnc2() == "OH2GBA>APZNEO,WIDE1-1,WIDE2-1:>211200zOn the road, QRV 145.500"
        and frame.is_ui
    )
    assert ax25.decode(ax25.encode(frame)) == frame
    rig.clock.advance(86400 * 3 + 3600 * 12 + 60 * 7)
    # (the old name of the maker's status, for the callers that ask the beacon)
    again = rig.beacon.status_frame("On the road, QRV 145.500")
    assert again is not None and again.info == b">250007zOn the road, QRV 145.500", "day 25, 00:07"
    assert isinstance(parse(again.info, "OH2GBA", "APZNEO", rig.clock()), Status)


def test_the_status_text_is_ascii_of_at_most_55_characters_and_an_empty_status_makes_no_frame() -> None:
    assert Rig().status("") is None
    frame = Rig().status("Hello " + "x" * 49)
    assert frame is not None and len(frame.info) == 1 + 7 + 55
    decoded = parse(frame.info, "OH2GBA", "APZNEO", FixedClock()())
    assert isinstance(decoded, Status) and decoded.text == "Hello " + "x" * 49 and decoded.timestamp is not None
    for text, why in (("x" * 56, "56 characters"), ("a|b", "'|'"), ("a~b", "'~'"), ("Hyvää päivää", "ASCII")):
        with pytest.raises(BeaconError, match=why):
            Rig().status(text)


def test_the_beacon_sends_no_status_report_after_itself_whatever_station_status_says() -> None:
    rig = Rig(station_status="QRV")
    assert rig.beacon.send_now()
    rig.clock.advance(1800)
    assert rig.beacon.send_now("interval")
    assert [f.info[:1] for f in rig.tnc.sent] == [b"=", b"="]


def test_settings_that_make_no_frame_make_no_status_frame() -> None:
    with pytest.raises(BeaconError):
        Rig(station_call="TOOLONGCALL").status("QRV")


# ---- the timer -----------------------------------------------------------------------------------


async def quiet(rig: Rig, ticks: int = 8) -> None:
    await idle_for(rig.beacon.tick_sec * ticks)


async def test_the_first_beacon_is_thirty_seconds_after_the_start_and_then_one_every_interval() -> None:
    rig = Rig(beacon_interval_min=2)
    await rig.beacon.start()
    try:
        started = rig.clock()
        assert rig.beacon.next_due == started + timedelta(seconds=30)
        rig.clock.advance(29)
        await quiet(rig)
        assert rig.tnc.sent == []
        rig.clock.advance(1)
        await until(lambda: len(rig.tnc.sent) == 1)
        assert (rig.beacon.last_sent, rig.beacon.last_reason) == (
            rig.clock(),
            "interval",
        ) and rig.beacon.next_due == rig.clock() + timedelta(minutes=2)
        rig.clock.advance(119)
        await quiet(rig)
        assert len(rig.tnc.sent) == 1
        rig.clock.advance(1)
        await until(lambda: len(rig.tnc.sent) == 2)
        await quiet(rig)
        assert len(rig.tnc.sent) == 2, "one beacon for one interval, however late the tick"
    finally:
        await rig.beacon.stop()


async def test_a_clock_set_back_three_hours_after_a_beacon_brings_the_next_one_at_once_not_three_hours_late() -> None:
    rig = Rig(beacon_interval_min=20)
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        await until(lambda: len(rig.tnc.sent) == 1)
        rig.clock.advance(30)
        rig.clock.step(-3 * 3600)
        await until(lambda: len(rig.tnc.sent) == 2)
        assert rig.beacon.next_due == rig.clock() + timedelta(minutes=20)
        rig.clock.advance(60)
        await quiet(rig)
        assert len(rig.tnc.sent) == 2, "then one an interval again"
    finally:
        await rig.beacon.stop()


async def test_a_beacon_on_request_moves_the_next_one_an_interval_on() -> None:
    rig = Rig(beacon_interval_min=10)
    await rig.beacon.start()
    try:
        rig.clock.advance(100)
        assert rig.beacon.send_now()
        assert rig.beacon.next_due == rig.clock() + timedelta(minutes=10)
        rig.clock.advance(599)
        await quiet(rig)
        assert len(rig.tnc.sent) == 1
    finally:
        await rig.beacon.stop()


async def test_a_beacon_due_while_the_radio_is_silent_waits_told_once_and_goes_out_on_the_first_tick_after_it_answers(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.beacon")
    rig = Rig(beacon_interval_min=5)
    rig.tnc.state = Source.State.SILENT
    await rig.beacon.start()
    try:
        started = rig.clock()
        rig.clock.advance(30)
        await quiet(rig)
        # (several intervals of outage: still one beacon, not a queue)
        rig.clock.advance(3 * 300)
        await quiet(rig)
        assert rig.tnc.sent == [] and rig.beacon.last_sent is None
        assert rig.beacon.next_due == started + timedelta(seconds=30), "left where it was, in the past"
        told = [r for r in caplog.records if "it goes out when the radio is back" in r.getMessage()]
        assert len(told) == 1 and "the radio is silent" in told[0].getMessage(), "told once per outage"
        assert not rig.beacon.send_now() and rig.beacon.problem == "the radio is silent"
        rig.tnc.state = Source.State.CONNECTED
        await until(lambda: len(rig.tnc.sent) == 1)
        await quiet(rig)
        assert len(rig.tnc.sent) == 1 and rig.beacon.last_reason == "interval"
        assert (rig.beacon.last_sent, rig.beacon.next_due) == (rig.clock(), rig.clock() + timedelta(minutes=5))
    finally:
        await rig.beacon.stop()


async def test_a_beacon_due_while_the_tnc_is_not_connected_goes_out_when_it_is_back_and_a_second_outage_is_told_again(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.beacon")
    rig = Rig(beacon_interval_min=5)
    rig.tnc.state = Source.State.WAITING
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        await quiet(rig)
        assert rig.tnc.sent == []
        rig.tnc.state = Source.State.CONNECTED
        await until(lambda: len(rig.tnc.sent) == 1)
        rig.tnc.state = Source.State.WAITING
        rig.clock.advance(300)
        await quiet(rig)
        assert len(rig.tnc.sent) == 1
        rig.tnc.state = Source.State.CONNECTED
        await until(lambda: len(rig.tnc.sent) == 2)
        told = [r for r in caplog.records if "it goes out when the radio is back" in r.getMessage()]
        assert len(told) == 2 and all(
            r.getMessage().startswith("the beacon of the Packet radio (radio 1) is due and the radio takes no frame (")
            and "not connected" in r.getMessage()
            for r in told
        ), "the line names its radio"
    finally:
        await rig.beacon.stop()


async def test_an_outage_shorter_than_the_interval_sends_nothing_extra() -> None:
    rig = Rig(beacon_interval_min=10)
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        await until(lambda: len(rig.tnc.sent) == 1)
        due = rig.beacon.next_due
        rig.tnc.state = Source.State.SILENT
        rig.clock.advance(240)
        await quiet(rig)
        rig.tnc.state = Source.State.CONNECTED
        await quiet(rig)
        assert len(rig.tnc.sent) == 1 and rig.beacon.next_due == due
        rig.clock.advance(360)
        await until(lambda: len(rig.tnc.sent) == 2)
    finally:
        await rig.beacon.stop()


async def test_a_frame_the_tnc_refuses_is_tried_again_after_retry_sec_and_goes_out_when_it_is_taken() -> None:
    rig = Rig(beacon_interval_min=5)
    # (the Tnc is settling after entering KISS)
    rig.tnc.takes = False
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        await until(lambda: rig.tnc.asked == 1)
        await quiet(rig)
        assert rig.tnc.asked == 1, "not asked again before retry_sec"
        rig.clock.advance(4.9)
        await quiet(rig)
        assert rig.tnc.asked == 1
        rig.tnc.takes = True
        rig.clock.advance(0.1)
        await until(lambda: len(rig.tnc.sent) == 1)
        assert rig.tnc.asked == 2 and (rig.beacon.last_sent, rig.beacon.next_due) == (
            rig.clock(),
            rig.clock() - timedelta(seconds=5) + timedelta(minutes=5),
        ), "the next counts from the slot the retried beacon belongs to, not from the retry"
        await quiet(rig)
        assert rig.tnc.asked == 2
    finally:
        await rig.beacon.stop()


async def test_a_refused_beacon_waiting_to_be_tried_again_is_tried_soon_after_the_clock_is_set_back() -> None:
    rig = Rig(beacon_interval_min=5)
    rig.tnc.takes = False
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        await until(lambda: rig.tnc.asked == 1)
        rig.clock.step(-3600)
        rig.tnc.takes = True
        rig.clock.advance(5)
        await until(lambda: len(rig.tnc.sent) == 1)
    finally:
        await rig.beacon.stop()


async def test_six_refusals_in_a_row_skip_the_interval_and_the_next_is_the_first_boundary_after_now(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.beacon")
    rig = Rig(beacon_interval_min=5)
    rig.tnc.takes = False
    await rig.beacon.start()
    try:
        started = rig.clock()
        rig.clock.advance(30)
        for n in range(1, 6):
            await until(lambda want=n: rig.tnc.asked == want)
            rig.clock.advance(5)
        await until(lambda: rig.tnc.asked == 6)
        await until(lambda: rig.beacon.next_due == started + timedelta(seconds=30 + 300))
        await quiet(rig)
        assert rig.tnc.asked == 6 and rig.tnc.sent == [] and rig.beacon.last_sent is None
        assert any("refused 6 times" in r.getMessage() and "skipped" in r.getMessage() for r in caplog.records)
        rig.tnc.takes = True
        rig.clock.advance(300)
        await until(lambda: len(rig.tnc.sent) == 1)
        assert rig.tnc.asked == 7, "the count starts again with the next interval"
    finally:
        await rig.beacon.stop()


async def test_with_the_interval_at_zero_nothing_is_sent_and_nothing_is_due() -> None:
    rig = Rig(beacon_interval_min=0)
    await rig.beacon.start()
    try:
        assert rig.beacon.next_due is None
        rig.clock.advance(7200)
        await quiet(rig)
        assert rig.tnc.sent == [] and rig.beacon.next_due is None
    finally:
        await rig.beacon.stop()


async def test_while_the_beacon_is_off_a_request_still_sends_and_the_timer_does_not(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING, "neoaprs.interlock")
    rig = Rig(beacon_interval_min=0)
    assert (
        rig.beacon.send_now()
        and len(rig.tnc.sent) == 1
        and rig.beacon.problem == ""
        and rig.beacon.last_sent is not None
    )
    assert not caplog.records, "the interlock is open, so it says nothing"
    assert rig.beacon.next_due is None, "no timer while it is off"


async def test_transmitting_off_is_told_before_the_beacon_being_off() -> None:
    rig = Rig(beacon_interval_min=0, station_transmit=False)
    assert not rig.beacon.send_now() and rig.beacon.problem == RECEIVE_ONLY


async def test_switching_the_beacon_off_stops_a_due_timer_and_switching_it_on_plans_from_then() -> None:
    rig = Rig(beacon_interval_min=10)
    await rig.beacon.start()
    try:
        assert rig.beacon.next_due == rig.clock() + timedelta(seconds=30)
        rig.set(beacon_interval_min=0)
        rig.beacon.settings_changed()
        rig.clock.advance(7200)
        await quiet(rig)
        assert rig.tnc.sent == [] and rig.beacon.next_due is None
        rig.set(beacon_interval_min=20)
        rig.beacon.settings_changed()
        await until(lambda: len(rig.tnc.sent) == 1)
    finally:
        await rig.beacon.stop()


async def test_a_new_interval_takes_effect_at_once_and_zero_stops_the_timer() -> None:
    rig = Rig(beacon_interval_min=10)
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        await until(lambda: len(rig.tnc.sent) == 1)
        sent_at = rig.clock()
        assert rig.beacon.next_due == sent_at + timedelta(minutes=10)
        rig.set(beacon_interval_min=3)
        rig.beacon.settings_changed()
        assert rig.beacon.next_due == sent_at + timedelta(minutes=3), "counted from the latest beacon"
        rig.clock.advance(120)
        rig.set(beacon_interval_min=1)
        rig.beacon.settings_changed()
        # (the minute since the last one has passed: due at once)
        await until(lambda: len(rig.tnc.sent) == 2)
        rig.set(beacon_interval_min=0)
        rig.beacon.settings_changed()
        assert rig.beacon.next_due is None
        rig.clock.advance(7200)
        await quiet(rig)
        assert len(rig.tnc.sent) == 2
        rig.set(beacon_interval_min=60)
        rig.beacon.settings_changed()
        assert rig.beacon.next_due == rig.beacon.last_sent + timedelta(minutes=60)  # type: ignore[operator]
    finally:
        await rig.beacon.stop()


async def test_the_beacon_that_was_never_sent_is_due_at_once_when_the_interval_is_first_set_late() -> None:
    rig = Rig()
    await rig.beacon.start()
    try:
        rig.clock.advance(3600)
        rig.set(beacon_interval_min=30)
        rig.beacon.settings_changed()
        await until(lambda: len(rig.tnc.sent) == 1)
    finally:
        await rig.beacon.stop()


async def test_a_setting_other_than_the_interval_leaves_the_time_of_the_next_beacon_alone() -> None:
    rig = Rig(beacon_interval_min=5)
    rig.tnc.state = Source.State.WAITING
    await rig.beacon.start()
    try:
        rig.clock.advance(30)
        # (the first one is due and waits for the TNC)
        await quiet(rig)
        due = rig.beacon.next_due
        rig.set(station_comment="mobile")
        rig.beacon.settings_changed()
        assert rig.beacon.next_due == due
        await quiet(rig)
        assert rig.tnc.sent == [], "saving the settings does not send a beacon"
        rig.tnc.state = Source.State.CONNECTED
        await until(lambda: len(rig.tnc.sent) == 1)
        assert rig.tnc.sent[0].info.endswith(b"mobile"), "the beacon is made when it is sent, from the settings then"
    finally:
        await rig.beacon.stop()


async def test_stop_ends_the_timer_and_start_again_counts_from_the_new_start() -> None:
    rig = Rig(beacon_interval_min=1)
    await rig.beacon.start()
    # (once more changes nothing)
    await rig.beacon.start()
    await rig.beacon.stop()
    assert rig.beacon.next_due is None
    rig.clock.advance(3600)
    await quiet(rig)
    assert rig.tnc.sent == []
    await rig.beacon.start()
    try:
        assert rig.beacon.next_due == rig.clock() + timedelta(seconds=30)
    finally:
        await rig.beacon.stop()


async def test_the_problem_of_a_beacon_goes_when_its_cause_goes_and_not_only_at_the_next_beacon() -> None:
    rig = Rig(station_transmit=False)
    assert not rig.beacon.send_now() and rig.beacon.problem == RECEIVE_ONLY
    rig.set(station_transmit=True)
    rig.beacon.settings_changed()
    assert rig.beacon.problem == "", "transmit is on again"
    rig.tnc.state = Source.State.WAITING
    assert not rig.beacon.send_now() and "not connected" in rig.beacon.problem
    await rig.beacon.start()
    try:
        assert rig.beacon.problem == "", "a start looks afresh"
        assert not rig.beacon.send_now() and "not connected" in rig.beacon.problem
        rig.tnc.state = Source.State.CONNECTED
        await until(lambda: rig.beacon.problem == "")
        assert rig.tnc.sent == [], "the radio came back, long before the beacon is due"
    finally:
        await rig.beacon.stop()


def test_a_problem_whose_cause_is_still_there_or_that_only_a_send_ends_stays_at_a_save_of_the_settings() -> None:
    rig = Rig(station_transmit=False)
    assert not rig.beacon.send_now()
    rig.beacon.settings_changed()
    assert rig.beacon.problem == RECEIVE_ONLY
    rig = Rig()
    rig.tnc.takes = False
    assert not rig.beacon.send_now() and "did not take" in rig.beacon.problem
    rig.beacon.settings_changed()
    assert "did not take" in rig.beacon.problem


def test_each_radio_beacons_its_own_antenna_and_the_igate_takes_the_first_with_a_power() -> None:
    own = {
        FM_ID: {"power_w": "25", "antenna_height_m": "12", "antenna_gain_db": "6"},
        HF_ID: {"power_w": "100", "antenna_height_m": "8", "antenna_direction": "E"},
    }
    config = replace(
        ON_AIR,
        radios=tuple(replace(s, enabled=True, settings={**s.settings, **own[s.id]}) for s in ON_AIR.radios),
    )
    frames = BeaconFrames(lambda: config, None, FixedClock())
    assert frames.position(radio_of(config, FM_ID)).info == b"=6010.20N/02456.40E-PHG5260NeoAPRS"
    assert frames.position(radio_of(config, HF_ID)).info == b"=6010.20N/02456.40E-PHG9102NeoAPRS", (
        "the HF radio's power, height and direction, not the VHF radio's"
    )
    assert frames.position_info() == b"=6010.20N/02456.40E-PHG5260NeoAPRS"
    without = replace(config, radios=(replace(config.radios[0], settings={}), config.radios[1]))
    assert BeaconFrames(lambda: without, None, FixedClock()).position_info().endswith(b"PHG9102NeoAPRS")
    assert config.comment_limit == 36 and without.comment_limit == 36
    assert replace(config, radios=tuple(replace(s, settings={}) for s in config.radios)).comment_limit == 43


def test_the_igate_position_takes_the_power_of_the_first_radio_that_is_on() -> None:
    own = {FM_ID: {"power_w": "50"}, HF_ID: {"power_w": "4"}}
    config = replace(
        ON_AIR,
        radios=tuple(replace(s, enabled=s.id == HF_ID, settings={**s.settings, **own[s.id]}) for s in ON_AIR.radios),
    )
    assert BeaconFrames(lambda: config, None, FixedClock()).position_info().endswith(b"PHG2000NeoAPRS"), (
        "the HF radio's 4 W, not the 50 W of the radio that is off"
    )
    none_on = replace(config, radios=tuple(replace(s, enabled=False) for s in config.radios))
    assert b"PHG" not in BeaconFrames(lambda: none_on, None, FixedClock()).position_info()


def test_a_stored_comment_too_long_for_the_phg_goes_without_it_and_is_told_once(
    caplog: pytest.LogCaptureFixture,
) -> None:
    config = replace(ON_AIR, station_comment="z" * 40, **antenna(25, 12))
    frames = BeaconFrames(lambda: config, None, FixedClock())
    with caplog.at_level(logging.WARNING, logger="neoaprs.beacon"):
        infos = [frames.position(radio_of(config, FM_ID)).info for _ in range(3)]
    assert infos == [b"=6010.20N/02456.40E-" + b"z" * 40] * 3, "the beacon goes, without PHG"
    assert [m for m in caplog.messages if "without its PHG" in m] == [
        "Packet: the beacon goes without its PHG: the comment has 40 characters, more than the 36 PHG allows"
    ]
    config = replace(config, station_comment="y" * 41)
    with caplog.at_level(logging.WARNING, logger="neoaprs.beacon"):
        frames.position(radio_of(config, FM_ID))
    assert len([m for m in caplog.messages if "without its PHG" in m]) == 2, "a changed comment is told again"


def test_a_receive_only_igate_with_a_power_and_a_comment_of_43_sends_no_phg_with_it() -> None:
    radios = tuple(
        replace(s, type="tnc-text", settings={**s.settings, "power_w": "25"}) if s.id == FM_ID else s
        for s in ON_AIR.radios
    )
    config = replace(ON_AIR, radios=radios, station_comment="z" * 43)
    assert config.comment_limit == 36, "the save is refused"
    info = BeaconFrames(lambda: config, None, FixedClock()).position_info()
    assert info.endswith(b"-" + b"z" * 43) and b"PHG" not in info
    short = replace(config, station_comment="NeoAPRS")
    assert BeaconFrames(lambda: short, None, FixedClock()).position_info().endswith(b"PHG5000NeoAPRS")


def test_a_wrong_stored_antenna_value_is_told_once_however_often_it_is_read(caplog: pytest.LogCaptureFixture) -> None:
    config = replace(ON_AIR, **antenna(25))
    config = replace(
        config,
        radios=tuple(
            replace(s, settings={**s.settings, "antenna_height_m": "tall"}) if s.id == FM_ID else s
            for s in config.radios
        ),
    )
    frames = BeaconFrames(lambda: config, None, FixedClock())
    with caplog.at_level(logging.WARNING, logger="neoaprs.radiospec"):
        for _ in range(3):
            frames.position(radio_of(config, FM_ID))
            assert config.comment_limit == 36
    assert len([m for m in caplog.messages if "antenna_height_m" in m]) == 1
