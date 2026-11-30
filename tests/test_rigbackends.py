"""The four ways a radio's control reaches the rig (neoaprs/rigbackends.py) and what the control makes of them:
the key command of each model, flrig without a radio, the operator's rigctld, the mode warning, and our own
rigctld as a process of its own: one that cannot listen, one that dies while keyed, the no-devices switch."""

from pathlib import Path

import pytest

from neoaprs import rigkeyer
from neoaprs.direwolfmodem import DirewolfModem
from neoaprs.rigbackends import FlrigRig, OtherRigctld, OwnRig
from neoaprs.riglink import RigSilent
from neoaprs.rigcontrol import NO_ANSWER, RigControl, RigSpec, mode_warns
from neoaprs.rigfollow import MARKER_FILE
from neoaprs.rigkeyer import RigKeyer
from neoaprs.rigmodels import DUMMY, Line, models
from neoaprs.rigptt import RigRefused
from tests.support import fakerig
from tests.support.env import remember_stop, until, until_started
from tests.support.fakerig import Behaviour, FakeFlrig, FakeRigctld, end_left
from tests.test_no_devices import under_the_switch as under_the_switch
from tests.test_rigcontrol import CAT, StubProgram

PLAIN, DATA = 1040, 2037  # FTDX-101D (PTT type RIG), TS-590SG (RIG_MICDATA)


@pytest.fixture(autouse=True)
def _quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rigkeyer, "RETRY_SEC", (0.02, 0.05))
    monkeypatch.setattr(rigkeyer, "STOP_SEC", 0.5)
    remember_stop(end_left)


@pytest.mark.parametrize(
    ("model", "line", "down"),
    [(PLAIN, "", "T 1"), (DATA, "", "T 3"), (DATA, "rts", "T 1"), (DATA, "dtr", "T 1")],
    ids=["plain", "data", "rts-of-the-cat-port", "dtr-of-the-cat-port"],
)
async def test_the_key_command_is_t_1_t_3_for_a_model_that_keys_data_and_t_1_for_a_line_of_the_cat_port(
    tmp_path: Path, model: int, line: Line, down: str
) -> None:
    assert models()[PLAIN].ptt_data is False and models()[DATA].ptt_data is True
    fake = await FakeRigctld(pathname=CAT).start()
    rig = OwnRig(3, models()[model], CAT, None, line, tmp_path, lambda: False, program=StubProgram(fake))  # type: ignore[arg-type]
    remember_stop(rig.close)
    await rig.open()
    ptt = rig.ptt()
    await until(lambda: rig.link.port)
    await ptt.set(True)
    await ptt.set(False)
    assert [text for text in fake.heard() if text.startswith("T")] == [down, "T 0"]


async def test_flrig_without_a_radio_gives_no_reading_though_it_answers_a_made_up_frequency() -> None:
    fake = await FakeFlrig(online=False).start()
    rig = FlrigRig("127.0.0.1", fake.port)
    with pytest.raises(RigSilent, match="no radio"):
        await rig.read()
    assert [c[0] for c in fake.calls] == ["rig.get_xcvr"], "its 14070000 and USB are never asked"
    control = RigControl(
        RigSpec(3, "flrig", host="127.0.0.1", port=fake.port), Path(), lambda: None, bool, bool, backend=rig
    )
    assert await control.test() == NO_ANSWER and control.reading is None
    with pytest.raises(RigRefused):
        await rig.set_freq(7_054_100)
    fake.online = True
    reading = await control.test()
    assert not isinstance(reading, str) and (reading.hz, reading.mode) == (14_105_000, "DATA-U")
    await rig.set_freq(7_054_100)
    assert fake.vfo_hz == 7_054_100


async def test_the_operators_rigctld_keeps_the_frequency_of_an_empty_mode_and_a_refused_set_is_said() -> None:
    fake = await FakeRigctld(behaviour=Behaviour.EMPTY_MODE).start()
    rig = OtherRigctld("127.0.0.1", fake.port)
    reading = await rig.read()
    assert (reading.hz, reading.mode) == (14_074_000, "")
    await rig.set_freq(7_054_100)
    assert fake.hz == 7_054_100 and "\\get_conf rig_pathname" not in fake.heard(), "its CAT port is its own"
    fake.behaviour = Behaviour.REFUSES
    with pytest.raises(RigRefused, match="RPRT -1"):
        await rig.set_freq(14_107_000)


# The modes of flrig's radio files (github.com/w1hkj/flrig, master 915d98c5, src/rigs/): the FTX-1 has none there.
FLRIG_MODES = {
    "FTdx101D": "LSB USB CW-U FM AM RTTY-L CW-L DATA-L RTTY-U DATA-FM FM-N DATA-U AM-N PKT DATA-FMN",
    "FT710": "LSB USB CW-U FM AM RTTY-L CW-L DATA-L RTTY-U DATA-FM FM-N DATA-U AM-N PSK DATA-FMN",
    "IC7300": "LSB USB AM FM CW CW-R RTTY RTTY-R LSB-D USB-D AM-D FM-D",
    "TS590S": "LSB USB CW FM AM FSK CW-R FSK-R LSB-D USB-D FM-D AM-D",
    "TS590SG": "LSB USB CW FM AM FSK CW-R FSK-R LSB-D USB-D FM-D AM-D",
}
FLRIG_RIGHT = {  # (keyed by a line, keyed by the control)
    "FTdx101D": ({"USB", "DATA-U"}, {"DATA-U"}),
    "FT710": ({"USB", "DATA-U"}, {"DATA-U"}),
    "IC7300": ({"USB", "USB-D"}, {"USB-D"}),
    "TS590S": ({"USB", "USB-D"}, {"USB-D"}),
    "TS590SG": ({"USB", "USB-D"}, {"USB-D"}),
}


def test_the_mode_warns_outside_the_modes_that_send_the_sound_card_by_how_the_radio_is_keyed() -> None:
    data = {"PKTUSB", "USBD1", "USBD2", "USBD3", "ISBUSB"}
    for kind in ("hamlib", "rigctld"):
        for mode in (*data, "USB", "LSB", "CW", "FM", "PKTLSB", "AM"):
            by_line = mode_warns(mode, kind, by_control=False, data=False)  # type: ignore[arg-type]
            by_t3 = mode_warns(mode, kind, by_control=True, data=True)  # type: ignore[arg-type]
            by_t1 = mode_warns(mode, kind, by_control=True, data=False)  # type: ignore[arg-type]
            assert by_line == by_t3 == (mode not in {*data, "USB"}), mode
            assert by_t1 == (mode not in data), mode
    assert not mode_warns("", "hamlib", True, False) and not mode_warns("LSB", "dummy", True, False)
    for radio, modes in FLRIG_MODES.items():
        by_line, by_control = FLRIG_RIGHT[radio]
        names = modes.split()
        assert {m for m in names if not mode_warns(m, "flrig", False, False)} == by_line, radio
        assert {m for m in names if not mode_warns(m, "flrig", True, False)} == by_control, radio
    assert not mode_warns("usb-d", "flrig", True, False) and mode_warns("DIGL", "flrig", False, False)


def test_a_frame_handed_to_direwolf_and_not_yet_keyed_keeps_the_radio_from_changing_frequency(tmp_path: Path) -> None:
    modem = DirewolfModem(tmp_path, holder=3)
    assert not modem.on_air()
    modem._handed = 1
    assert modem.on_air()
    modem._keyed_upto = 1
    modem.keyed = True
    assert modem.on_air()


# ---- our own rigctld as a process


def own(tmp_path: Path, command: list[str], model: int = DUMMY) -> tuple[RigControl, OwnRig]:
    rig = OwnRig(
        3, models()[model], CAT, None, "", tmp_path, lambda: (tmp_path / MARKER_FILE).exists(), finder=lambda: command
    )
    control = RigControl(
        RigSpec(3, "hamlib", model, CAT, by_control=True), tmp_path, lambda: None, bool, bool, backend=rig
    )
    remember_stop(control.stop)
    return control, rig


async def test_a_rigctld_that_cannot_listen_on_three_ports_leaves_the_radio_silent(tmp_path: Path) -> None:
    control, _ = own(tmp_path, fakerig.program(exit_status=fakerig.BIND_FAILED))
    await control.start()
    await until_started(lambda: len(fakerig.runs(tmp_path)) >= 3 and control.state == "silent")
    assert control.reading is None


async def test_under_the_no_devices_switch_a_model_but_the_dummy_is_never_started_and_the_radio_is_silent(
    tmp_path: Path, under_the_switch: None
) -> None:
    control, rig = own(tmp_path, fakerig.program(), model=PLAIN)
    await control.start()
    await until(lambda: rig.refused and control.state == "silent")
    assert fakerig.runs(tmp_path) == []


@pytest.mark.slow("starts rigctld twice as a process of its own")
@pytest.mark.expects_errors
async def test_a_rigctld_that_dies_while_keyed_is_started_again_at_once_and_the_key_up_goes_through_the_new_one(
    tmp_path: Path,
) -> None:
    control, rig = own(tmp_path, fakerig.program(Behaviour.EXITS))
    await control.start()
    await until_started(lambda: control.state == "answers")
    first = rig.program.pid
    keyer = RigKeyer(control.ptt(), lambda: None, marker=tmp_path / MARKER_FILE)
    remember_stop(keyer.stop)
    remember_stop(end_left)  # after the keyer's stop: a key-up it still asks for is ended
    keyer.start()
    keyer.key(True, 30.0)  # rigctld takes the T 1 and dies without an answer: the radio is keyed
    await until_started(lambda: (tmp_path / fakerig.PTT_FILE).is_file() and len(fakerig.runs(tmp_path)) == 2)
    keyer.key(False)
    await until_started(lambda: (tmp_path / fakerig.PTT_FILE).read_text() == "0" and not keyer.maybe_keyed)
    # (the process that read a line: on Windows the child of the launcher the daemon started, so not its pid)
    heard = fakerig.heard(tmp_path)
    (keyed_by,) = [pid for pid, text in heard if text == "T 1"]
    keyed_up_by = {pid for pid, text in heard if text == "T 0"}
    assert keyed_up_by and keyed_by not in keyed_up_by, "the key-up went through the new run"
    assert rig.program.pid not in (None, first)
    assert rig.backoff.index == 0, "the restart did not wait for the back-off: a key-up was owed"
    assert not (tmp_path / MARKER_FILE).exists()
