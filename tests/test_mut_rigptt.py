"""flrig's dial and mode as neoaprs/rigptt.py reads and sets them, against the fake flrig: what a reading refuses,
that a set is not written once the radio went on the air, and how a refusal counts."""

import pytest

from neoaprs.rigptt import Flrig, RigBusy, RigRefused, flrig_mode
from tests.support.fakerig import FakeFlrig


async def flrig(**changes: object) -> tuple[FakeFlrig, Flrig]:
    fake = await FakeFlrig(**changes).start()  # type: ignore[arg-type]
    return fake, Flrig("127.0.0.1", fake.port)


@pytest.mark.parametrize("dial", [0, -5])
async def test_a_dial_of_zero_or_below_is_refused_with_what_flrig_gave(dial: int) -> None:
    _, rig = await flrig(vfo_hz=dial)
    with pytest.raises(RigRefused) as refused:
        await rig.frequency()
    assert str(refused.value) == f"flrig gave {str(dial)!r} for the frequency"


async def test_a_dial_of_one_hertz_is_read() -> None:
    _, rig = await flrig(vfo_hz=1)
    assert await rig.frequency() == 1


async def test_a_dial_that_is_no_number_is_refused_with_its_first_forty_characters() -> None:
    _, rig = await flrig(vfo_hz="x" * 50)
    with pytest.raises(RigRefused) as refused:
        await rig.frequency()
    assert str(refused.value) == f"flrig gave {'x' * 40!r} for the frequency"


async def test_an_empty_mode_is_read_as_empty() -> None:
    _, rig = await flrig(rig_mode="")
    assert await rig.mode() == ""


@pytest.mark.parametrize("step", ["set_mode", "set_frequency"])
async def test_a_set_is_not_written_once_the_radio_is_on_the_air_and_counts_as_answered(step: str) -> None:
    fake, rig = await flrig()
    before = (fake.rig_mode, fake.vfo_hz)
    with pytest.raises(RigBusy) as busy:
        if step == "set_mode":
            await rig.set_mode("USB", unless=lambda: True)
        else:
            await rig.set_frequency(7_054_100, unless=lambda: True)
    assert busy.value.answered and str(busy.value) == "the radio is on the air"
    assert (fake.rig_mode, fake.vfo_hz) == before
    assert not [call for call in fake.calls if call[0] in ("rig.set_mode", "rig.set_verify_frequency")]


async def test_a_set_mode_is_asked_just_before_it_is_written() -> None:
    fake, rig = await flrig()
    asked: list[str] = []

    def unless() -> bool:
        asked.append(fake.calls[-1][0] if fake.calls else "")
        return len(asked) > 1  # the radio keys after the list of modes was read

    with pytest.raises(RigBusy):
        await rig.set_mode("USB", unless=unless)
    assert asked == ["", "rig.get_modes"] and fake.rig_mode == "DATA-U"


async def test_a_mode_the_radio_lacks_and_a_dial_flrig_did_not_set_are_refusals_flrig_answered() -> None:
    _, rig = await flrig(modes=("LSB", "USB"))
    with pytest.raises(RigRefused) as refused:
        await rig.set_mode("PKTFM")
    assert refused.value.answered and str(refused.value).endswith(": the radio has no mode for PKTFM")
    _, offline = await flrig(online=False)
    with pytest.raises(RigRefused) as refused:
        await offline.set_frequency(7_054_100)
    assert refused.value.answered and str(refused.value) == "flrig did not set the frequency 7054100"


def test_a_mode_with_no_list_of_names_is_looked_for_under_its_own_name() -> None:
    assert flrig_mode("CW", ["LSB", "cw "]) == "cw "
    assert flrig_mode("CW", ["LSB", "USB"]) == ""
