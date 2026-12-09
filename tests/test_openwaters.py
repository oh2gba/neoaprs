"""Open Waters AIS's messages (neoaprs/openwaters.py): the box round the map's circle, fitted to the
service's area, the subscription, and what a message of the stream says."""

import json
import math
from datetime import UTC, datetime

import pytest

from neoaprs.aisdecode import AisPosition, AisStatic
from neoaprs.geo import distance_km
from neoaprs.openwaters import (
    AREA_LIMIT,
    UPSTREAMS,
    Heard,
    Refused,
    Welcome,
    area,
    boxes,
    fitted,
    read_message,
    subscription,
)
from tests.support.fakeopenwaters import event, position, static

NOW = datetime(2026, 12, 9, 12, 0, 30, tzinfo=UTC)
AT = "2026-12-09T12:00:00.123456789Z"
AT_TIME = datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)


def test_the_box_holds_the_circle_and_is_rounded_outward_to_a_tenth() -> None:
    ((south, west), (north, east)), *more = boxes(60.17, 24.94, 300)
    assert not more
    for lat, lon in ((south, 24.94), (north, 24.94), (60.17, west), (60.17, east)):
        assert distance_km(60.17, 24.94, lat, lon) >= 300
    assert all(round(edge * 10) == edge * 10 for edge in (south, north, west, east))
    assert (south, north) == (57.4, 62.9)
    assert distance_km(60.17, 24.94, 62.9, 24.94) < 310


def test_a_small_move_keeps_the_box() -> None:
    assert boxes(60.17, 24.94, 100) == boxes(60.171, 24.941, 100)


def test_a_circle_over_the_antimeridian_is_two_boxes_and_one_near_a_pole_goes_round() -> None:
    east, west = boxes(-17.0, 179.5, 300)
    assert east[1][1] == 180.0 and west[0][1] == -180.0
    assert east[0][1] < 179.5 and west[1][1] > -180.0
    assert boxes(89.5, 0.0, 300) == (((round(89.5 - 300 / 111.195 - 0.05, 1), -180.0), (90.0, 180.0)),)


@pytest.mark.parametrize(("lat", "lon"), [(28.1, -15.4), (60.17, 24.94), (69.6, 18.9)])
def test_a_300_km_circle_up_to_the_arctic_fits_the_anonymous_area_as_it_is(lat: float, lon: float) -> None:
    assert area(boxes(lat, lon, 300)) <= AREA_LIMIT
    assert fitted(lat, lon, 300, AREA_LIMIT) == boxes(lat, lon, 300)


def test_further_north_the_box_is_made_for_a_smaller_circle_that_fits_the_area() -> None:
    whole = boxes(78.2, 15.6, 300)
    assert area(whole) > AREA_LIMIT
    found = fitted(78.2, 15.6, 300, AREA_LIMIT)
    assert area(found) <= AREA_LIMIT and found != whole
    ((south, west), (north, east)), *_ = found
    assert south < 78.2 < north and west < 15.6 < east
    assert fitted(78.2, 15.6, 300, 400.0) == whole, "a larger limit takes the whole box"


def test_the_subscription_has_the_boxes_as_min_lat_min_lon_max_lat_max_lon() -> None:
    sent = json.loads(subscription(boxes(28.1, -15.4, 300)))
    assert sent["type"] == "subscribe" and set(sent) == {"type", "bbox"}
    [[south, west, north, east]] = sent["bbox"]
    assert south < 28.1 < north and west < -15.4 < east


def test_a_position_report_is_a_position_with_its_time_and_upstream() -> None:
    found = read_message(json.dumps(position(230111000, 60.1, 24.9, AT, sog=9.5, cog=80.2, heading=79)), NOW)
    assert found == Heard(AisPosition(230111000, 60.1, 24.9, AT_TIME, 9.5, 80.2, 79), "digitraffic")


def test_the_upstream_is_one_whose_credit_is_owed_or_none() -> None:
    def upstream(source: str) -> object:
        found = read_message(json.dumps(position(1, 60.1, 24.9, AT, source=source)), NOW)
        return found.upstream if isinstance(found, Heard) else "?"

    assert [upstream(name) for name in UPSTREAMS] == list(UPSTREAMS)
    assert upstream("station:ed25519:rHt0A5mXq5nLBd") is None
    assert upstream("somewhere-new") is None


def test_not_available_speed_course_and_heading_are_none() -> None:
    found = read_message(json.dumps(position(230111000, 60.1, 24.9, AT, sog=102.3, cog=360.0, heading=511)), NOW)
    assert isinstance(found, Heard) and isinstance(found.report, AisPosition)
    assert (found.report.sog_kn, found.report.cog_deg, found.report.heading_deg) == (None, None, None)


def test_a_class_b_report_is_a_position_too() -> None:
    found = read_message(json.dumps(position(230222000, 60.2, 25.0, AT, kind="StandardClassBPositionReport")), NOW)
    assert isinstance(found, Heard) and isinstance(found.report, AisPosition) and found.report.mmsi == 230222000


def test_static_data_gives_the_name_type_and_destination_without_padding() -> None:
    found = read_message(json.dumps(static(230111000, "AURA", 70, "ROSTOCK", AT)), NOW)
    assert isinstance(found, Heard) and found.report == AisStatic(230111000, "AURA", 70, "ROSTOCK")


def test_a_class_b_static_report_gives_its_name_or_its_type() -> None:
    body = {"ReportA": {"Valid": True, "Name": "SEA LARK@@@"}, "ReportB": {"Valid": False}}
    found = read_message(json.dumps(event(230222000, "StaticDataReport", body, AT, "aishub", 60.0, 25.0)), NOW)
    assert found == Heard(AisStatic(230222000, "SEA LARK", None, ""), "aishub")


def test_a_time_far_ahead_of_ours_or_unreadable_is_now() -> None:
    ahead = read_message(json.dumps(position(1, 60.1, 24.9, "2026-12-09T13:00:00Z")), NOW)
    broken = read_message(json.dumps(position(1, 60.1, 24.9, "yesterday")), NOW)
    assert isinstance(ahead, Heard) and isinstance(ahead.report, AisPosition) and ahead.report.at == NOW
    assert isinstance(broken, Heard) and isinstance(broken.report, AisPosition) and broken.report.at == NOW


def test_the_welcome_gives_the_area_and_an_error_its_words() -> None:
    welcome = {"type": "welcome", "role": "anonymous", "limits": {"conns": 2, "rate": 20, "area": 100}}
    assert read_message(json.dumps(welcome), NOW) == Welcome(100.0)
    assert read_message(b'{"type": "welcome", "limits": {"area": 0}}', NOW) == Welcome(AREA_LIMIT)
    assert read_message(b'{"type": "welcome"}', NOW) == Welcome(AREA_LIMIT)
    error = b'{"type": "error", "error": "bbox not allowed for this key"}'
    assert read_message(error, NOW) == Refused("bbox not allowed for this key")


def test_anything_else_is_skipped() -> None:
    for text in (b"", b"[]", b"{", b'{"type": "ack", "n": 2}', b'{"type": "key"}'):
        assert read_message(text, NOW) is None
    base = event(1, "BaseStationReport", {}, AT, "aishub", 60.0, 25.0)
    assert read_message(json.dumps(base), NOW) is None
    assert read_message(json.dumps(position(230111000, 91.0, 24.9, AT)), NOW) is None
    assert read_message(json.dumps(position(0, 60.1, 24.9, AT)), NOW) is None


@pytest.mark.parametrize("lat", [78.2, 85.0, 86.5])
def test_far_north_the_box_still_holds_the_whole_circle(lat: float) -> None:
    found = boxes(lat, 15.6, 300)
    for bearing in range(0, 360, 2):
        b = math.radians(bearing)
        d = 300 / 6371.0
        la = math.asin(
            math.sin(math.radians(lat)) * math.cos(d) + math.cos(math.radians(lat)) * math.sin(d) * math.cos(b)
        )
        lo = math.radians(15.6) + math.atan2(
            math.sin(b) * math.sin(d) * math.cos(math.radians(lat)),
            math.cos(d) - math.sin(math.radians(lat)) * math.sin(la),
        )
        edge_lat, edge_lon = math.degrees(la), (math.degrees(lo) + 180) % 360 - 180
        assert any(s <= edge_lat <= n and w <= edge_lon <= e for (s, w), (n, e) in found), (bearing, edge_lat, edge_lon)
