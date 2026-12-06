"""The path is set on the radio: a Mercury radio has one too (WIDE1-1 by default), and what no longer fits its
frame with the path is cut, never dropped in silence; a Mercury radio's routes stay out of the station's whole.
"""

from dataclasses import replace

import pytest

from neoaprs import airpack, ax25
from neoaprs.radiospec import FM_ID, HF_ID, RadioSpec
from neoaprs.radiotypes import recommended_path
from neoaprs.services.beaconframe import BeaconError, BeaconFrames
from neoaprs.stationbook import carries_path
from tests.support.clock import FixedClock
from tests.support.seamshapes import frozen_air
from tests.test_beaconframe import BOTH, radio_of

EIGHT = "OH2A-1,OH2B-2,OH2C-3,OH2D-4,OH2E-5,OH2F-6,OH2G-7,OH2H-8"


def mercury_path(path: str) -> RadioSpec:
    hf = BOTH.radio(HF_ID)
    assert hf is not None
    return replace(hf, settings={**hf.settings, "path": path})


def test_a_mercury_radio_has_a_path_whose_default_is_wide1_1() -> None:
    assert recommended_path("hf", True) == "WIDE1-1"
    frames = BeaconFrames(lambda: BOTH, None, FixedClock())
    assert frames.position(radio_of(BOTH, HF_ID)).path_text == "WIDE1-1"
    custom = replace(BOTH, radios=tuple(mercury_path("OH2RCH-2") if s.id == HF_ID else s for s in BOTH.radios))
    assert BeaconFrames(lambda: custom, None, FixedClock()).position(radio_of(custom, HF_ID)).path_text == "OH2RCH-2"


def test_a_status_too_long_for_mercury_plain_with_its_path_goes_whole_packed(caplog: pytest.LogCaptureFixture) -> None:
    config = replace(BOTH, radios=tuple(mercury_path(EIGHT) if s.id == HF_ID else s for s in BOTH.radios))
    frames = BeaconFrames(lambda: config, None, FixedClock())
    text = "QRV on 7.054 USB with Mercury, sked board, ask me"
    first = frames.status(text, radio_of(config, HF_ID))
    assert first is not None and first.path_text == EIGHT and first.info[8:].decode() == text
    raw = ax25.encode(first)
    assert airpack.air_size(raw, first) <= 123 < len(raw), "too long plain, whole packed"
    assert not [r for r in caplog.records if "its text is cut" in r.getMessage()]


def test_a_status_none_of_whose_text_fits_is_refused_with_its_code() -> None:
    config = replace(BOTH, radios=tuple(mercury_path(EIGHT) if s.id == HF_ID else s for s in BOTH.radios))
    frames = BeaconFrames(lambda: config, None, FixedClock())
    air = frozen_air(mercury_path(EIGHT))
    radio = replace(air, limits=replace(air.limits, max_text=8))
    with pytest.raises(BeaconError) as refused:
        frames.status("QRV", radio)
    assert refused.value.code == "status.too_long_for_radio"


def test_a_mercury_radios_routes_stay_out_of_the_stations_whole() -> None:
    assert carries_path(BOTH.radios, FM_ID) and not carries_path(BOTH.radios, HF_ID)
