"""The mode a frequency choice also sets (`radio/<id>/rig_mode`, neoaprs/rigcontrol.py): what goes to our own
rigctld, the operator's rigctld and flrig after the frequency, never while the radio is on the air, again on the
present frequency; a refused mode, a dial the mode moved, the setting's values and the warning it changes."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest

from neoaprs import radioedits
from neoaprs.coded import CodedError
from neoaprs.rigbackends import DummyRig, FlrigRig, OtherRigctld, RigBackend
from neoaprs.rigchecks import settled
from neoaprs.rigcontrol import (
    AFTER_KEY_SEC,
    ANSWER_ROOM_SEC,
    CONFIRM_SEC,
    KEYED_POLL_SEC,
    RETUNE_WAIT_SEC,
    RETUNING,
    RigControl,
    RigSpec,
    mode_warns,
    rig_mode_of,
)
from neoaprs.rigptt import Unless, flrig_mode, never
from neoaprs.rigsetting import RIG_MODES, rig_mode_setting
from neoaprs.radiospec import RadioError
from neoaprs.radiotypes import BY_KEY
from tests.support.env import remember_stop, until
from tests.support.fakerig import Behaviour, FakeFlrig, FakeRigctld
from tests.support.virtualtime import virtual_time
from tests.test_rigbackends import FLRIG_MODES
from tests.test_rigcontrol import Air, controlled, now
from tests.support.fakedriver import spec
from tests.test_rigsettings import mercury, refused, saved, station

CHOSEN = 14_107_000


@pytest.fixture(autouse=True)
async def _virtual() -> AsyncIterator[None]:
    async with virtual_time():
        yield


def sets(fake: FakeRigctld) -> list[str]:
    return [text for text in fake.heard() if text[:1] in ("F", "M")]


async def run(spec: RigSpec, backend: RigBackend, idle: Callable[[], bool] = lambda: True) -> RigControl:
    control = RigControl(spec, Path(), lambda: None, idle, lambda: not idle(), backend=backend)
    remember_stop(control.stop)
    await control.start()
    await until(lambda: control.state == "answers")
    return control


# ---- what goes to the rig


async def test_our_rigctld_is_given_the_mode_after_the_frequency_and_the_choice_is_confirmed(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, rig_mode="USB")
    assert await control.set_dial(CHOSEN, "PKTUSB") == ""
    assert await control.settled() == CHOSEN
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1"], "the passband stays the operator's"
    assert fake.rig_mode == "PKTUSB" and fake.passband == 3000 and control.holds() == ""


async def test_without_a_mode_only_the_frequency_goes(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, rig_mode="USB")
    await control.set_dial(CHOSEN)
    assert await control.settled() == CHOSEN
    assert sets(fake) == [f"F {CHOSEN}"] and fake.rig_mode == "USB"


async def test_the_present_frequency_chosen_again_puts_the_mode_back(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, rig_mode="LSB")
    assert control.reading is not None and control.reading.hz == fake.hz
    await control.set_dial(fake.hz, "PKTUSB")
    assert await control.settled() == 14_074_000
    assert sets(fake) == ["F 14074000", "M PKTUSB -1"] and fake.rig_mode == "PKTUSB"


async def test_the_operators_rigctld_is_given_the_mode_on_a_connection_of_its_own() -> None:
    fake = await FakeRigctld(rig_mode="USB").start()
    control = await run(RigSpec(3, "rigctld", host="127.0.0.1", port=fake.port), OtherRigctld("127.0.0.1", fake.port))
    await control.set_dial(CHOSEN, "PKTUSB")
    assert await control.settled() == CHOSEN
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1"] and fake.rig_mode == "PKTUSB"
    (connection,) = {line.connection for line in fake.lines if line.text == "M PKTUSB -1"}
    assert fake.heard(connection) == ["M PKTUSB -1"]
    assert "\\get_conf rig_pathname" not in fake.heard()


@pytest.mark.parametrize(
    ("radio", "wanted", "name"),
    [
        ("FTdx101D", "PKTUSB", "DATA-U"),
        ("IC7300", "PKTUSB", "USB-D"),
        ("TS590SG", "PKTLSB", "LSB-D"),
        ("FT710", "FM", "FM"),
    ],
)
async def test_flrig_is_given_the_radios_own_name_of_the_mode(radio: str, wanted: str, name: str) -> None:
    fake = await FakeFlrig(rig_mode="USB", modes=tuple(FLRIG_MODES[radio].split())).start()
    control = await run(RigSpec(3, "flrig", host="127.0.0.1", port=fake.port), FlrigRig("127.0.0.1", fake.port))
    await control.set_dial(CHOSEN, wanted)
    assert await control.settled() == CHOSEN
    calls = [(method, params) for method, params, _ in fake.calls if method.startswith("rig.set")]
    assert calls == [("rig.set_verify_frequency", (float(CHOSEN),)), ("rig.set_mode", (name,))]
    assert fake.rig_mode == name and not control.mode_warns(wanted)


async def test_a_radio_flrig_lists_no_such_mode_for_keeps_its_mode_and_the_frequency_is_chosen(
    caplog: pytest.LogCaptureFixture,
) -> None:
    fake = await FakeFlrig(rig_mode="USB", modes=("LSB", "USB", "CW", "AM")).start()
    control = await run(RigSpec(3, "flrig", host="127.0.0.1", port=fake.port), FlrigRig("127.0.0.1", fake.port))
    with caplog.at_level(logging.INFO, "neoaprs.rig"):
        await control.set_dial(CHOSEN, "PKTUSB")
        assert await control.settled() == CHOSEN
    assert "rig.set_mode" not in fake.asked and fake.rig_mode == "USB" and control.mode_warns("PKTUSB")
    (line,) = [r.getMessage() for r in caplog.records if "did not set the mode" in r.getMessage()]
    assert "radio 3" in line and "no mode for PKTUSB" in line


async def test_the_dummy_takes_the_mode_and_reports_it() -> None:
    control = await run(RigSpec(3, "dummy"), DummyRig(3, 7_054_100))
    await control.set_dial(CHOSEN, "FM")
    assert await control.settled() == CHOSEN
    assert control.reading is not None and (control.reading.hz, control.reading.mode) == (CHOSEN, "FM")


# ---- the rules of the air


async def test_the_mode_waits_while_the_radio_is_on_the_air_between_the_frequency_and_it(tmp_path: Path) -> None:
    air = Air()
    fake, control, _, _ = await controlled(tmp_path, air=air)
    holding = True

    def idle() -> bool:
        return not (holding and f"F {CHOSEN}" in fake.heard())  # a frame handed over just after the frequency

    control._idle = idle
    await control.set_dial(CHOSEN, "USB")
    await until(lambda: f"F {CHOSEN}" in fake.heard())
    await asyncio.sleep(10.0)
    assert sets(fake) == [f"F {CHOSEN}"] and control.holds() == RETUNING, "new frames wait for the mode too"
    holding = False
    assert await control.settled() == CHOSEN
    assert sets(fake) == [f"F {CHOSEN}", "M USB -1"] and control.holds() == ""


async def test_neither_goes_while_the_radio_is_not_idle_and_the_choice_is_dropped_after_thirty_seconds(
    tmp_path: Path,
) -> None:
    air = Air()
    air.idle = False
    fake, control, _, _ = await controlled(tmp_path, air=air)
    await control.set_dial(CHOSEN, "PKTUSB")
    assert await asyncio.wait_for(control.settled(), RETUNE_WAIT_SEC + 5.0) is None
    assert sets(fake) == [] and control.holds() == ""


async def test_a_mode_still_held_off_the_air_is_left_out_within_thirty_seconds_and_the_frequency_stays(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    fake, control, _, _ = await controlled(tmp_path)
    control._idle = lambda: f"F {CHOSEN}" not in fake.heard()
    chosen = now()
    with caplog.at_level(logging.INFO, "neoaprs.rig"):
        await control.set_dial(CHOSEN, "PKTUSB")
        await until(lambda: not control.retuning, RETUNE_WAIT_SEC + 5.0)
    held = now() - chosen
    assert RETUNE_WAIT_SEC - ANSWER_ROOM_SEC - 0.5 <= held <= RETUNE_WAIT_SEC and sets(fake) == [f"F {CHOSEN}"]
    assert await control.settled() == CHOSEN and control.pending_hz is None and control.holds() == ""
    assert any("no time was left within 30 s for the mode PKTUSB" in r.getMessage() for r in caplog.records)


async def test_new_frames_never_wait_longer_than_thirty_seconds_for_the_mode_step(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, rig_mode="USB", mode_shift=1_500)
    # a frame is handed over just after the mode, and the radio stays busy until late in the 30 s
    control._idle = lambda: not ("M PKTUSB -1" in fake.heard() and now() < busy_until)
    chosen = now()
    busy_until = chosen + RETUNE_WAIT_SEC - 2.0
    await control.set_dial(CHOSEN, "PKTUSB")
    await until(lambda: not control.retuning, RETUNE_WAIT_SEC + 15.0)
    assert now() - chosen <= RETUNE_WAIT_SEC, "the hold ends within the 30 s of the choice"
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1"], "no room was left for the second F"
    assert await control.settled() == CHOSEN + 1_500, "the reader's next reading: the radio's dial wins"


async def test_a_key_up_during_the_wait_after_the_mode_puts_the_read_a_second_after_it(tmp_path: Path) -> None:
    air = Air()
    fake, control, _, _ = await controlled(tmp_path, air=air, rig_mode="USB", mode_shift=1_500)
    keyed: list[tuple[float, float]] = []

    def on_air() -> bool:
        heard = [line.at for line in fake.lines if line.text == "M PKTUSB -1"]
        on = bool(heard) and heard[0] + 0.3 <= now() < heard[0] + 2.0
        if on and (not keyed or keyed[-1][1] < now() - 0.2):
            keyed.append((now(), now()))
        elif on:
            keyed[-1] = (keyed[-1][0], now())
        return on

    control._keyed_by_rig = on_air
    control._idle = lambda: not on_air()
    await control.set_dial(CHOSEN, "PKTUSB")
    assert await control.settled() == CHOSEN
    (m_at,) = [line.at for line in fake.lines if line.text == "M PKTUSB -1"]
    after = [line.at for line in fake.lines if line.text == "f" and line.at > m_at]
    assert after and after[0] >= m_at + 2.0 + AFTER_KEY_SEC - KEYED_POLL_SEC, "a second after the key-up"
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1", f"F {CHOSEN}"]


async def test_a_stop_during_the_mode_step_leaves_nothing_pending_and_sends_no_more(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path)
    control._idle = lambda: f"F {CHOSEN}" not in fake.heard()
    await control.set_dial(CHOSEN, "PKTUSB")
    await until(lambda: f"F {CHOSEN}" in fake.heard())
    await control.stop()
    assert (control.retuning, control.pending_hz, control.settled().result()) == (False, None, None)
    await asyncio.sleep(RETUNE_WAIT_SEC)
    assert sets(fake) == [f"F {CHOSEN}"]


class ModeBreaks(DummyRig):
    async def set_mode(self, mode: str, unless: Unless = never) -> None:
        raise ValueError("an answer over the reader's limit")


@pytest.mark.expects_errors
async def test_an_error_no_program_gives_in_the_mode_step_ends_the_hold() -> None:
    control = await run(RigSpec(3, "dummy"), ModeBreaks(3, 7_054_100))
    await control.set_dial(CHOSEN, "FM")
    assert await control.settled() is None
    assert (control.retuning, control.pending_hz, control.holds()) == (False, None, "")
    assert await control.set_dial(CHOSEN) == "" and await control.settled() == CHOSEN


# ---- what the rig answers


async def test_a_refused_mode_leaves_the_frequency_chosen_and_is_logged_once(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    fake, control, _, _ = await controlled(
        tmp_path, rig_mode="USB", behaviour=Behaviour.REFUSES, refused=frozenset({"M"}), refuse_code=-11
    )
    with caplog.at_level(logging.INFO, "neoaprs.rig"):
        await control.set_dial(CHOSEN, "PKTUSB")
        assert await control.settled() == CHOSEN
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1"], "asked once, never again"
    (line,) = [r for r in caplog.records if "did not set the mode PKTUSB" in r.getMessage()]
    assert line.levelno == logging.INFO and "radio 3" in line.getMessage() and "RPRT -11" in line.getMessage()
    assert control.holds() == "" and control.mode_warns("PKTUSB")


async def test_a_dial_the_mode_moved_is_set_once_more(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, rig_mode="USB", mode_shift=1_500)
    await control.set_dial(CHOSEN, "PKTUSB")
    assert await control.settled() == CHOSEN
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1", f"F {CHOSEN}"] and fake.hz == CHOSEN
    (m_at,) = [line.at for line in fake.lines if line.text.startswith("M")]
    assert [line.at for line in fake.lines if line.text == "f" and line.at > m_at][0] >= m_at + CONFIRM_SEC


async def test_a_dial_that_never_lands_is_set_twice_and_no_more(tmp_path: Path) -> None:
    fake, control, _, _ = await controlled(tmp_path, rig_mode="USB", lands_on=CHOSEN + 200)
    await control.set_dial(CHOSEN, "PKTUSB")
    assert await control.settled() == CHOSEN + 200, "the rig's own value wins"
    await asyncio.sleep(10.0)
    assert sets(fake) == [f"F {CHOSEN}", "M PKTUSB -1", f"F {CHOSEN}"]


# ---- the setting


def test_the_mode_setting_is_empty_or_one_of_six_modes() -> None:
    assert RIG_MODES == ("USB", "PKTUSB", "LSB", "PKTLSB", "FM", "PKTFM")
    assert rig_mode_setting("") == "" and rig_mode_setting(" pktusb ") == "PKTUSB"
    for wrong in ("CW", "AM", "DATA-U", "USB-D", "PKTUSB -1", "M"):
        with pytest.raises(CodedError) as found:
            rig_mode_setting(wrong)
        assert found.value.code == "setting.not_among", wrong
    assert saved(mercury(rig="flrig"), rig_mode="pktlsb")["rig_mode"] == "PKTLSB"
    with pytest.raises(RadioError) as refused:
        radioedits.with_settings(station(mercury(rig="flrig")), 2, {"rig_mode": "CW"})
    assert refused.value.code == "setting.not_among"


def test_every_type_with_a_dial_has_the_mode_and_a_station_without_it_leaves_the_mode_alone() -> None:
    for key, rtype in BY_KEY.items():
        assert (rtype.field("rig_mode") is not None) == rtype.can.dial, key
    assert rig_mode_of(mercury()) == "" and rig_mode_of(mercury(rig_mode="FM")) == "FM"
    assert rig_mode_of(mercury(rig_mode="nonsense")) == "", "a stored value no longer valid leaves the mode alone"


def test_a_control_taken_away_forgets_the_mode_and_another_keeps_it() -> None:
    radio = mercury(rig="flrig", rig_mode="PKTUSB")
    assert saved(radio, rig="")["rig_mode"] == ""
    assert saved(radio, rig="rigctld")["rig_mode"] == "PKTUSB"
    assert settled(radio, radio) is radio


def test_a_mode_without_a_control_is_refused_as_a_cat_port_without_a_model_is() -> None:
    found = refused(mercury(), rig_mode="FM")
    assert found.code == "setting.rig_mode_without_control" and "radio/2/rig_mode" in str(found)
    assert saved(mercury(), rig="flrig", rig_mode="FM")["rig_mode"] == "FM", "together with a control"
    assert saved(mercury(), rig_mode="")["rig_mode"] == ""
    dummy = spec(3, "hf", type="dummy-hf")
    assert radioedits.with_settings(station(dummy), 3, {"rig_mode": "FM"}).settings["rig_mode"] == "FM"


# ---- the warning


def test_with_a_mode_set_the_warning_compares_with_that_mode_as_the_program_names_it() -> None:
    for kind in ("hamlib", "rigctld", "dummy"):
        assert not mode_warns("USB", kind, True, False, "USB"), kind  # type: ignore[arg-type]
        assert mode_warns("PKTUSB", kind, False, False, "USB"), kind  # type: ignore[arg-type]
    assert not mode_warns("DATA-U", "flrig", True, False, "PKTUSB") and not mode_warns(
        "usb-d", "flrig", True, False, "PKTUSB"
    )
    assert mode_warns("USB", "flrig", False, False, "PKTUSB") and not mode_warns("", "flrig", False, False, "FM")
    assert flrig_mode("PKTFM", FLRIG_MODES["IC7300"].split()) == "FM-D"
    assert flrig_mode("PKTFM", ["USB", "LSB"]) == ""
    assert flrig_mode("FM", ["LSB", "USB", "AM", "NFM", "FM-W"]) == "NFM", "a rig with only narrow or wide FM"
    assert flrig_mode("FM", ["FM-N", "FM"]) == "FM", "the exact name first"
    assert flrig_mode("USB", ["LSB-N", "USB-N"]) == "USB-N"
    assert not mode_warns("FM-N", "flrig", False, False, "FM") and mode_warns("AM", "flrig", False, False, "FM")
