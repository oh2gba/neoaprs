"""A Packet radio on VHF/UHF or on HF: the band is chosen with the type (Add radio, the box's Radio
type), stored as the radio's `on_hf`, which a radio of 0.42.2 with the tick On HF already has."""

import lzma
import sqlite3
from pathlib import Path

import pytest

from neoaprs import radioedits
from neoaprs.config import DEFAULTS, Config
from neoaprs.radioedits import changed_radio, new_radio, put
from neoaprs.radiospec import FM_ID, RadioError, RadioSpec
from neoaprs.radiotypes.common import FM_LIMITS, SLOW_PACKET_LIMITS
from neoaprs.store import DB_NAME
from tests.support.storedb import store_at
from tests.test_radios_wire import added, refused, started

RELEASES = Path(__file__).resolve().parent / "fixtures" / "releases"


@pytest.fixture(autouse=True)
def _every_type_carried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(radioedits, "unavailable_types", lambda: ())


@pytest.mark.parametrize(("ticked", "limits"), [("true", SLOW_PACKET_LIMITS), ("false", FM_LIMITS), (None, FM_LIMITS)])
async def test_a_radio_of_0_42_2_with_the_tick_on_hf_stays_on_hf_and_one_without_it_on_vhf_uhf(
    ticked: str | None, limits: object, tmp_path: Path
) -> None:
    path = tmp_path / DB_NAME
    path.write_bytes(lzma.decompress((RELEASES / "v0.42.2.sqlite.xz").read_bytes()))
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT type FROM radio WHERE id = 1").fetchone() == ("kenwood-tnc2",)
        if ticked is not None:
            db.execute("INSERT INTO radio_setting (radio_id, key, value) VALUES (1, 'on_hf', ?)", (ticked,))
    db.close()
    store = await store_at(path)
    radio = {r.id: r for r in await store.radios()}[1]
    assert (radio.slowed, radio.rtype.limits) == (ticked == "true", limits), radio


def test_a_tnc_added_on_hf_is_slowed_and_one_added_on_vhf_uhf_stores_nothing() -> None:
    hf, vhf = new_radio(DEFAULTS, "kiss", slowed=True), new_radio(DEFAULTS, "kiss")
    assert (dict(hf.settings), hf.slowed, hf.rtype.limits) == ({"on_hf": "true"}, True, SLOW_PACKET_LIMITS)
    assert (dict(vhf.settings), vhf.slowed) == ({}, False)


@pytest.mark.parametrize("type", ["direwolf", "direwolf-300", "tnc-text", "mercury", "lora-tcp", "dummy"])
def test_a_type_without_the_choice_of_band_is_never_added_on_hf(type: str) -> None:
    with pytest.raises(RadioError, match=f"the type {type} does not run on HF") as refused:
        new_radio(DEFAULTS, type, slowed=True)
    assert refused.value.code == "failed"


def on(type: str, **settings: str) -> Config:
    return put(DEFAULTS, RadioSpec(FM_ID, "fm", type, "", True, 1, settings={"port": "/dev/ttyUSB0", **settings}))


def test_the_band_is_changed_with_the_type_or_alone_and_a_type_without_it_keeps_its_own() -> None:
    config = on("kiss", on_hf="true")
    assert changed_radio(config, FM_ID, {"on_hf": False}).slowed is False
    moved = changed_radio(config, FM_ID, {"type": "kantronics", "on_hf": True})
    assert (moved.type, moved.settings["on_hf"], moved.slowed) == ("kantronics", "true", True)
    back = changed_radio(on("direwolf-300", on_hf="true"), FM_ID, {"type": "kiss", "on_hf": False})
    assert (back.settings["on_hf"], back.slowed) == ("false", False), "a value kept from before is set anew"
    sound = changed_radio(config, FM_ID, {"type": "direwolf-300", "on_hf": False})
    assert sound.type == "direwolf-300" and sound.rtype.limits == SLOW_PACKET_LIMITS, "the 300 type is HF by itself"
    with pytest.raises(RadioError, match="the type tnc-text does not run on HF"):
        changed_radio(config, FM_ID, {"type": "tnc-text", "on_hf": True})
    with pytest.raises(RadioError, match="radio/1/on_hf: true or false"):
        changed_radio(config, FM_ID, {"on_hf": "yes"})


@pytest.mark.slow("runs a daemon with its radios and services through its loop")
async def test_the_page_adds_a_tnc_on_hf_and_moves_it_to_vhf_uhf_and_back(tmp_path: Path) -> None:
    e, page = await started(tmp_path)
    before = len(page.of("radio_added"))
    await page.send({"cmd": "radio_add", "type": "kiss", "on_hf": True})
    await page.until(lambda: len(page.of("radio_added")) > before)
    id = int(page.of("radio_added")[-1]["id"])
    await page.until(lambda: str(id) in page.topics["radios"])
    assert page.topics["radios"][str(id)]["limits"]["slow"] is True
    assert e.ctl.config.radio(id).settings["on_hf"] == "true"  # type: ignore[union-attr]
    assert dict((await e.ctl.store.radios())[-1].settings) == {"on_hf": "true"}, "stored with the radio"
    await page.send({"cmd": "radio_change", "radio": id, "on_hf": False})
    await page.until(lambda: page.topics["radios"][str(id)]["limits"]["slow"] is False)
    await page.send({"cmd": "radio_change", "radio": id, "type": "kantronics", "on_hf": True})
    await page.until(
        lambda: (
            page.topics["radios"][str(id)]["type"] == "kantronics" and page.topics["radios"][str(id)]["limits"]["slow"]
        )
    )
    vhf = await added(page, "kiss")
    assert page.topics["radios"][str(vhf)]["limits"]["slow"] is False
    error = await refused(page, {"cmd": "radio_add", "type": "tnc-text", "on_hf": True})
    assert (error["cmd"], error["code"]) == ("radio_add", "failed")
    await e.stop()
