"""A radio's dial (neoaprs/radiodial.py): the order of its sources, what each says, and the plain strings of
its band and its MHz."""

from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs.config import DEFAULTS
from neoaprs.radiodial import Dial, Dials, band_key, band_of, control_of, dial_of, mhz_text, dial_read_key
from neoaprs.radiospec import HF_ID, RadioSpec
from neoaprs.rigbackends import DummyRig, RigReading
from neoaprs.rigcontrol import RigControl, RigSpec
from neoaprs.services.memory import Remembered
from neoaprs.web.radioview import rig_row
from tests.support.clock import FixedClock
from tests.support.radioconfig import radio, with_radio

TYPED = 28_180_000


def control(tmp_path: Path, hz: int | None = None, mode: str = "PKTUSB", state: str = "answers") -> RigControl:
    made = RigControl(
        RigSpec(HF_ID, "dummy"),
        tmp_path,
        lambda: None,
        lambda: True,
        lambda: False,
        backend=DummyRig(HF_ID, 7_000_000),
    )
    if hz is not None or state != "starting":
        made.reading = RigReading(hz, mode, 0.0)
    made.state = state  # type: ignore[assignment]
    return made


def mercury(dial: int | None = TYPED) -> RadioSpec:
    return radio(HF_ID, "mercury", True, **({"dial": dial} if dial is not None else {}))


def test_a_reading_of_a_control_that_answers_is_the_dial_and_is_not_stale(tmp_path: Path) -> None:
    assert dial_of(mercury(), control(tmp_path, 14_107_030, "PKTUSB")) == Dial(14_107_030, "PKTUSB", False, "rig")


def test_a_control_that_is_silent_keeps_its_last_reading_as_a_stale_dial_over_the_typed_one(tmp_path: Path) -> None:
    assert dial_of(mercury(), control(tmp_path, 14_107_030, "USB", "silent")) == Dial(14_107_030, "USB", True, "rig")


def test_a_control_without_a_reading_takes_the_remembered_one_else_the_typed_dial(tmp_path: Path) -> None:
    starting = control(tmp_path, state="starting")
    assert dial_of(mercury(), starting, remembered=7_054_100) == Dial(7_054_100, "", True, "rig")
    assert dial_of(mercury(), starting) == Dial(TYPED, "USB", True, "typed")
    no_radio = control(tmp_path, None, "", "answers")  # flrig without a radio: a reading with no frequency
    assert dial_of(mercury(), no_radio) == Dial(TYPED, "USB", True, "typed")


def test_a_radio_without_a_control_is_on_its_typed_dial_and_without_either_has_none(tmp_path: Path) -> None:
    assert dial_of(mercury(), None) == Dial(TYPED, "USB", True, "typed")
    assert dial_of(mercury(None), None) is None
    assert dial_of(mercury(None), None, remembered=7_054_100) is None, "a remembered reading is a control's"
    assert dial_of(radio(1, "kiss", True), None) is None, "a type without a dial"
    assert dial_of(RadioSpec(9, "fm", "from-a-newer-program", "", True, 9), None) is None


def test_a_sound_card_radio_on_packet_has_a_dial_only_from_its_control(tmp_path: Path) -> None:
    assert dial_of(radio(1, "direwolf", True), None) is None
    assert dial_of(radio(1, "direwolf", True), control(tmp_path, 144_800_000, "FM")) == Dial(
        144_800_000, "FM", False, "rig"
    )


def test_the_dials_of_the_station_follow_the_settings_in_force_and_the_running_controls(tmp_path: Path) -> None:
    config = with_radio(with_radio(DEFAULTS, HF_ID, "mercury", True, dial=TYPED), 3, "direwolf-300", True)
    gone = replace(radio(4, "mercury", True, dial=TYPED), removed_at=FixedClock().now)
    config = replace(config, radios=(*config.radios, gone))
    running = {3: control(tmp_path, 10_147_300, "USB")}
    dials = Dials(lambda: config, running.get)
    assert dials.on(HF_ID) == Dial(TYPED, "USB", True, "typed")
    assert dials.on(3) == Dial(10_147_300, "USB", False, "rig")
    assert dials.on(4) is None and dials.on(99) is None
    assert (dials.band(HF_ID), dials.band(3), dials.band(99)) == ("10m", "30m", None)


def test_control_of_finds_the_control_of_a_running_radio_and_nothing_else(tmp_path: Path) -> None:
    made = control(tmp_path)

    class Driver:
        control = made

    class Running:
        driver = Driver()

    assert control_of(Running()) is made
    assert control_of(None) is None and control_of(object()) is None


@pytest.mark.parametrize(
    ("hz", "band"),
    [
        (14_107_000, "20m"),
        (14_350_000, "20m"),
        (7_054_100, "40m"),
        (144_800_000, "145000000 Hz"),
        (144_499_999, "144000000 Hz"),
        (1_000, "0 Hz"),
    ],
)
def test_the_band_of_a_dial_is_its_band_else_the_dial_to_the_mhz_never_a_judgement(hz: int, band: str) -> None:
    assert band_key(hz) == band
    assert band_of(144_800_000) == "144800000 Hz", "PSK Reporter's band of a dial outside the bands is the dial"


def test_mhz_text_rounds_half_up_to_its_places() -> None:
    assert [mhz_text(hz) for hz in (14_107_030, 14_107_500, 7_054_499, 144_800_000)] == [
        "14.107",
        "14.108",
        "7.054",
        "144.800",
    ]
    assert (mhz_text(14_107_030, 4), mhz_text(14_107_060, 4), mhz_text(14_600_000, 0)) == ("14.1070", "14.1071", "15")


def test_the_radio_row_shows_the_dial_dial_of_gives_and_stale_for_anything_but_a_reading_that_answers(
    tmp_path: Path,
) -> None:
    def row(spec: RadioSpec, made: RigControl) -> tuple[object, object, object]:
        found = rig_row(spec, made)
        assert found is not None
        return found["hz"], found["stale"], found["mode"]

    assert row(mercury(), control(tmp_path, 14_107_030, "PKTUSB")) == (14_107_030, False, "PKTUSB")
    assert row(mercury(), control(tmp_path, 14_107_030, "USB", "silent")) == (14_107_030, True, "USB")
    assert row(mercury(), control(tmp_path, state="starting")) == (TYPED, True, "")
    assert row(mercury(None), control(tmp_path, state="starting")) == (None, True, "")
    assert rig_row(mercury(), None) is None


class Kept:
    def __init__(self, rows: dict[str, str]) -> None:
        self.rows = rows

    async def setting(self, key: str) -> str | None:
        return self.rows.get(key)

    async def put_settings(self, data: dict[str, str]) -> bool:
        self.rows.update(data)
        return True


async def test_the_last_dial_a_control_read_is_kept_across_a_restart_and_shown_stale_until_it_answers(
    tmp_path: Path,
) -> None:
    config = with_radio(DEFAULTS, HF_ID, "mercury", True, dial=TYPED)
    kept = Kept({dial_read_key(HF_ID): "14107030", dial_read_key(5): "not a dial"})
    running: dict[int, RigControl] = {HF_ID: control(tmp_path, state="starting")}
    remembered = Remembered(kept)
    dials = Dials(lambda: config, running.get, remembered)
    await dials.start()
    assert dials.on(HF_ID) == Dial(14_107_030, "", True, "rig")
    assert dials.remembered(5) is None
    found = rig_row(mercury(), running[HF_ID], dials.remembered(HF_ID))
    assert found is not None and (found["hz"], found["stale"]) == (14_107_030, True)

    running[HF_ID] = control(tmp_path, 7_054_100, "PKTUSB", "silent")
    dials.noted(HF_ID)
    assert dials.remembered(HF_ID) == 14_107_030, "a reading of a control that does not answer now is not kept"
    running[HF_ID] = control(tmp_path, 7_054_100, "PKTUSB")
    dials.noted(HF_ID)
    dials.noted(HF_ID)
    await remembered.flush()
    assert kept.rows[dial_read_key(HF_ID)] == "7054100" and dials.remembered(HF_ID) == 7_054_100
    del running[HF_ID]
    dials.noted(HF_ID)
    assert dials.on(HF_ID) == Dial(TYPED, "USB", True, "typed"), "a radio without a control is on its typed dial"


async def test_a_dial_turned_by_hand_is_written_once_a_minute_and_the_last_when_the_radio_goes_silent_or_stops(
    tmp_path: Path,
) -> None:
    config = with_radio(DEFAULTS, HF_ID, "mercury", True, rig="hamlib:1040", rig_port="/dev/ttyUSB0")
    kept = Kept({})
    clock = FixedClock()
    running: dict[int, RigControl] = {}
    dials = Dials(lambda: config, running.get, Remembered(kept), clock)
    await dials.start()
    writes: list[str] = []
    real_put = kept.put_settings

    async def put(data: dict[str, str]) -> bool:
        writes.extend(data.values())
        return await real_put(data)

    kept.put_settings = put  # type: ignore[method-assign]
    for n in range(30):  # a knob turned for a minute, read every two seconds
        running[HF_ID] = control(tmp_path, 7_054_000 + n * 100)
        dials.noted(HF_ID)
        clock.advance(seconds=2)
    await dials.stop()
    assert writes[0] == "7054000" and len(writes) <= 3, writes
    assert kept.rows[dial_read_key(HF_ID)] == "7056900", "the last at the stop"
    writes.clear()
    running[HF_ID] = control(tmp_path, 7_060_000)
    dials.noted(HF_ID)
    running[HF_ID] = control(tmp_path, 7_060_000, state="silent")
    dials.noted(HF_ID)
    await dials.stop()
    assert writes == ["7060000"], "written when the control went silent, and once"


async def test_the_dial_a_control_read_is_forgotten_when_the_radio_gets_another_control(tmp_path: Path) -> None:
    config = with_radio(DEFAULTS, HF_ID, "mercury", True, rig="hamlib:1040", rig_port="/dev/ttyUSB0")
    kept = Kept({dial_read_key(HF_ID): "14107030"})
    running: dict[int, RigControl] = {HF_ID: control(tmp_path, state="starting")}
    dials = Dials(lambda: config, running.get, Remembered(kept))
    await dials.start()
    dials.noted(HF_ID)
    assert dials.remembered(HF_ID) == 14_107_030
    config = with_radio(DEFAULTS, HF_ID, "mercury", True, rig="hamlib:1040", rig_port="/dev/ttyUSB1")
    dials.noted(HF_ID)
    await dials.stop()
    assert dials.remembered(HF_ID) is None and kept.rows[dial_read_key(HF_ID)] == ""
    assert dials.on(HF_ID) is None, "the other control's dial is not shown"


def test_since_when_a_radio_is_on_its_band_is_the_first_note_after_its_dial_changed_band(tmp_path: Path) -> None:
    config = with_radio(DEFAULTS, HF_ID, "mercury", True, rig="hamlib:1040", rig_port="/dev/ttyUSB0")
    clock = FixedClock()
    running = {HF_ID: control(tmp_path, 14_107_000)}
    dials = Dials(lambda: config, running.get, None, clock)
    dials.noted(HF_ID)
    assert dials.since(HF_ID) is None, "as far back as is known"
    clock.advance(seconds=60)
    running[HF_ID] = control(tmp_path, 14_074_000)
    dials.noted(HF_ID)
    assert dials.since(HF_ID) is None, "the same band"
    clock.advance(seconds=60)
    changed = clock()
    running[HF_ID] = control(tmp_path, 7_054_100)
    dials.noted(HF_ID)
    clock.advance(seconds=60)
    assert dials.since(HF_ID) == changed
