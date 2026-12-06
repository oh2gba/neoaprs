"""A slow radio's digipeater is on or off (LoRa, Packet on HF; services/digipeater.py, passrows.py): on, it
repeats WIDE1-1 and our call after the slow pause, never a WIDEn-N hop even with a Wide stored, nor a frame
the radio does not carry whole. The daemon refuses Wide there; Packet at 1200 baud keeps it. Packet on HF
goes by WIDE1-1 when its path is left empty."""

from dataclasses import replace

import pytest

from neoaprs.config import Config
from neoaprs.configradios import path_text
from neoaprs.mercury import FRAME_SEC
from neoaprs.radioedits import with_settings
from neoaprs.radiospec import RadioError, RadioSpec
from neoaprs.services.passoffer import digipeat_mode
from neoaprs.services.radioset import path_on
from neoaprs.web.confighandlers import with_radio_values
from tests.support.env import ON_AIR
from tests.support.seamshapes import LiveShape
from tests.support.stubtnc import StubTnc
from tests.test_digipeater import Rig, Slot, frame, ticks

SLOW = {
    "lora": RadioSpec(3, "lora", "lora-tcp", "", True, 3, settings={"tcp_host": "lora.local"}),
    "sound card 300": RadioSpec(4, "fm", "direwolf-300", "", True, 4),
    "tnc on hf": RadioSpec(5, "fm", "kiss", "", True, 5, settings={"on_hf": "true"}),
}


def rig_of(spec: RadioSpec, choice: str) -> Rig:
    mine = RadioSpec(spec.id, spec.kind, spec.type, "", True, spec.id, settings={**spec.settings, "digipeat": choice})
    rig = Rig(specs=(mine,))
    rig.digi.draws = Slot(2)
    return rig


@pytest.mark.parametrize("name", list(SLOW))
@pytest.mark.parametrize("choice", ["fillin", "wide"])
def test_on_it_repeats_wide1_1_and_our_call_after_the_slow_pause(name: str, choice: str) -> None:
    rig = rig_of(SLOW[name], choice)
    line = rig.line(SLOW[name].id)
    rig.hear(frame("WIDE1-1"), radio_id=SLOW[name].id)
    ticks(rig, 2 * FRAME_SEC - 0.1)
    assert line.sent == [], "the random pause of a slow radio, not at once"
    ticks(rig, 0.1)
    rig.clock.advance(60)
    rig.hear(frame("OH2GBA", source="OH3ABC", info=b">to us"), radio_id=SLOW[name].id)
    ticks(rig, 2 * FRAME_SEC)
    assert line.lines() == ["OH2XYZ>APRS,OH2GBA*:!6010.20N/02456.40E-test", "OH3ABC>APRS,OH2GBA*:>to us"]
    assert digipeat_mode(rig.radios.radios[0]) == "fillin"


@pytest.mark.parametrize("name", list(SLOW))
@pytest.mark.parametrize("choice", ["fillin", "wide"])
def test_on_it_never_repeats_a_wide_hop(name: str, choice: str) -> None:
    rig = rig_of(SLOW[name], choice)
    for path in ("WIDE2-1", "WIDE2-2", "WIDE1-1*,WIDE2-1"):
        rig.hear(frame(path, info=f">{path}".encode()), radio_id=SLOW[name].id)
        ticks(rig, 10 * FRAME_SEC)
    assert rig.line(SLOW[name].id).sent == []


@pytest.mark.parametrize("name", list(SLOW))
def test_off_it_repeats_nothing(name: str) -> None:
    rig = rig_of(SLOW[name], "off")
    rig.hear(frame("WIDE1-1"), radio_id=SLOW[name].id)
    ticks(rig, 10 * FRAME_SEC)
    assert rig.line(SLOW[name].id).sent == [] and rig.digi.rows() == ()


def test_a_frame_lora_does_not_carry_whole_is_not_repeated_and_is_counted_held() -> None:
    rig = rig_of(SLOW["lora"], "fillin")
    line = rig.line(SLOW["lora"].id)
    rig.hear(frame("WIDE1-1", info=b">" + b"x" * 240), radio_id=SLOW["lora"].id)
    ticks(rig, 10 * FRAME_SEC)
    assert line.sent == [] and line.stats.digipeat_held == 1
    rig.clock.advance(60)
    rig.hear(frame("WIDE1-1", source="OH3ABC", info=b">" + b"x" * 200), radio_id=SLOW["lora"].id)
    ticks(rig, 10 * FRAME_SEC)
    assert len(line.sent) == 1, "a frame within the board's limits goes"


def test_packet_at_1200_baud_keeps_its_wide() -> None:
    rig = rig_of(RadioSpec(6, "fm", "kiss", "", True, 6), "wide")
    rig.hear(frame("WIDE2-1"), radio_id=6)
    assert rig.line(6).lines() == ["OH2XYZ>APRS,OH2GBA*:!6010.20N/02456.40E-test"]


MERCURY = RadioSpec(2, "hf", "mercury", "", True, 2)


@pytest.mark.parametrize("spec", [*SLOW.values(), MERCURY], ids=[*SLOW, "mercury"])
def test_the_daemon_refuses_wide_on_a_radio_that_is_on_or_off(spec: RadioSpec) -> None:
    with pytest.raises(RadioError) as refused:
        Config.check_radio(spec, "digipeat", "wide")
    assert (refused.value.code, refused.value.params) == (
        "setting.not_among",
        {"value": "wide", "choices": "off, fillin"},
    )
    assert [Config.check_radio(spec, "digipeat", word) for word in ("fillin", "off")] == ["fillin", "off"]


def test_packet_at_1200_baud_takes_wide() -> None:
    assert Config.check_radio(RadioSpec(6, "fm", "kiss", "", True, 6), "digipeat", "wide") == "wide"


@pytest.mark.parametrize("spec", [SLOW["sound card 300"], SLOW["tnc on hf"]], ids=["sound card 300", "tnc on hf"])
def test_packet_on_hf_goes_by_wide1_1_when_its_path_is_left_empty(spec: RadioSpec) -> None:
    config = replace(ON_AIR, radios=(spec,))
    assert path_text((spec,), spec.id) == "WIDE1-1" and config.path_calls(spec.id) == ("WIDE1-1",)
    assert path_on(LiveShape(spec, (spec,), StubTnc()), config, None) == ("WIDE1-1",)  # type: ignore[arg-type]
    typed = replace(spec, settings={**spec.settings, "path": "WIDE2-1"})
    assert path_text((typed,), spec.id) == "WIDE2-1", "a path of its own is its own"


def test_packet_at_1200_baud_goes_by_the_symbols_path_when_its_path_is_left_empty() -> None:
    spec = RadioSpec(6, "fm", "kiss", "", True, 6)
    config = replace(ON_AIR, radios=(spec,))
    assert path_text((spec,), 6) == "" and config.path_calls(6) == tuple(config.default_path.split(","))


def test_a_batch_that_unticks_on_hf_may_choose_wide_in_the_same_batch() -> None:
    spec = SLOW["tnc on hf"]
    config = replace(ON_AIR, radios=(spec,))
    batch = {"digipeat": "wide", "on_hf": "false"}
    assert with_settings(config, spec.id, batch).settings["digipeat"] == "wide"
    flat = with_radio_values(config, {f"radio/{spec.id}/{key}": text for key, text in batch.items()})
    assert flat.radio(spec.id).settings["digipeat"] == "wide"  # type: ignore[union-attr]
    with pytest.raises(RadioError):
        with_settings(config, spec.id, {"digipeat": "wide"})
