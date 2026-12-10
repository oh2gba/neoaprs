"""A radio's control on the wire (neoaprs/web/radioview.py `rig_row`, neoaprs/web/righandlers.py): the row the
page is told, the model list asked once, and the three commands over a real daemon's page socket, against the
Dummy Mercury's made-up dial and the scripted fake rigctld (tests/support/fakerig.py), with a hostile page."""

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import TypeAdapter

from neoaprs import hamlib, radioregistry, rigcontrol
from neoaprs.claims import Claims
from neoaprs.radiospec import RadioError, RadioSpec
from neoaprs.rigbackends import DummyRig, RigReading
from neoaprs.rigcontrol import DUMMY_HZ, RigControl, RigSpec
from neoaprs.rigmodels import DUMMY, STANDARD_SPEEDS, models
from neoaprs.web import righandlers
from neoaprs.web.protocol import MESSAGES, TopicValues
from neoaprs.web.radiowire import RadioRigTest
from neoaprs.web.radioview import radio_row
from neoaprs.web.tncwire import RadioRow, RigRow
from tests.support.fakerig import Behaviour, FakeRigctld
from tests.support.wireworld import FakeBeacon, FakeRadio, tnc_dummy_hf
from tests.support.wsclient import WsClient
from tests.test_radios_wire import added, refused, started

ROW = TypeAdapter(RigRow)
HF = RadioSpec(2, "hf", "dummy-hf", "", True, 2, settings={"dial": "7054100"})
PACKET = RadioSpec(3, "fm", "direwolf", "", True, 3, settings={"rig": "rigctld"})


@dataclass
class Driver:
    control: RigControl | None
    card: None = None


def control(spec: RadioSpec, kind: rigcontrol.Kind = "dummy", by_control: bool = False) -> RigControl:
    rig = RigSpec(spec.id, kind, by_control=by_control)
    return RigControl(rig, Path(), lambda: None, lambda: True, lambda: False, backend=DummyRig(spec.id, DUMMY_HZ))


def row_of(spec: RadioSpec, rig: RigControl | None) -> dict[str, Any] | None:
    radio = FakeRadio(tnc_dummy_hf(), FakeBeacon(), Driver(rig))  # type: ignore[arg-type]
    row = radio_row(spec, (spec,), radio, Claims())
    assert row is not None
    TypeAdapter(RadioRow).validate_json(json.dumps(row))
    return row["rig"]  # type: ignore[no-any-return]


# ---- the row


def test_a_radio_without_a_control_running_has_no_rig_row() -> None:
    assert row_of(HF, None) is None
    assert radio_row(HF, (HF,), None, Claims())["rig"] is None, "a radio that is not run"  # type: ignore[index]


def test_the_row_of_a_control_that_answers_is_its_reading_as_the_rig_says_it() -> None:
    rig = control(HF)
    rig.state, rig.reading = "answers", RigReading(14_107_030, "PKTUSB", 1.0)
    assert row_of(HF, rig) == {
        "kind": "dummy",
        "state": "answers",
        "hz": 14_107_030,
        "mode": "PKTUSB",
        "stale": False,
        "pending_hz": None,
        "mode_warns": False,
        "held": "",
        "dial": True,
    }
    assert list(ROW.validate_python(row_of(HF, rig)).model_dump()) == list(RigRow.model_fields)


def test_a_silent_control_keeps_its_last_reading_muted_and_one_not_yet_read_shows_the_operators_last_choice() -> None:
    rig = control(HF)
    rig.state, rig.reading = "silent", RigReading(14_107_000, "USB", 1.0)
    silent = row_of(HF, rig)
    assert silent is not None and (silent["state"], silent["hz"], silent["mode"], silent["stale"]) == (
        "silent",
        14_107_000,
        "USB",
        True,
    )
    starting = row_of(HF, control(HF))
    assert starting is not None and (starting["state"], starting["hz"], starting["mode"], starting["stale"]) == (
        "starting",
        7_054_100,
        "",
        True,
    )
    assert row_of(RadioSpec(2, "hf", "dummy-hf", "", True, 2), control(HF))["hz"] is None, "neither"  # type: ignore[index]


def test_a_choice_waiting_is_pending_and_holds_frames_while_it_retunes() -> None:
    rig = control(HF)
    rig.state, rig.reading = "answers", RigReading(14_107_000, "PKTUSB", 1.0)
    rig.pending_hz, rig.retuning = 7_054_100, True
    row = row_of(HF, rig)
    assert row is not None and (row["hz"], row["pending_hz"], row["held"]) == (14_107_000, 7_054_100, "retuning")
    rig.retuning = False
    row = row_of(HF, rig)
    assert row is not None and (row["pending_hz"], row["held"]) == (7_054_100, ""), "set, not yet confirmed"


def test_the_mode_warning_is_the_controls_and_never_a_judgement_of_the_frequency() -> None:
    keyed = control(HF, "rigctld", by_control=True)
    for mode, warns in (("PKTUSB", False), ("USB", True), ("LSB", True), ("", False)):
        keyed.state, keyed.reading = "answers", RigReading(1_000, mode, 1.0)
        row = row_of(HF, keyed)
        assert row is not None and row["mode_warns"] is warns, mode
        assert row["hz"] == 1_000, "a dial outside every band is reported as it is"


def test_a_radio_whose_frequency_is_not_chosen_per_session_has_a_control_but_no_dial() -> None:
    rig = control(PACKET, "rigctld")
    rig.state, rig.reading = "answers", RigReading(144_800_000, "FM", 1.0)
    row = row_of(PACKET, rig)
    assert row is not None and (row["dial"], row["hz"], row["mode_warns"]) == (False, 144_800_000, True)


# ---- the model list


def test_the_model_list_has_every_model_but_the_dummy_by_maker_and_model_with_what_the_page_offers() -> None:
    message = righandlers.rig_models(True)
    MESSAGES.validate_python(message)
    rows = {row["id"]: row for row in message["models"]}
    assert set(rows) == set(models()) - {DUMMY} and len(message["models"]) == len(rows)
    order = [(row["maker"].casefold(), row["model"].casefold()) for row in message["models"]]
    assert order == sorted(order)
    assert rows[1040]["model"].startswith("FTDX") and rows[1040]["maker"] == "Yaesu"
    assert rows[1040]["rts"] is False, "RTS is the FTDX101's handshake line"
    assert rows[1051]["rts"] is True and rows[1051]["untested"] is False, "Beta is tried"
    assert {id for id, row in rows.items() if row["untested"]} == {
        m.id for m in models().values() if m.status in ("Alpha", "Untested")
    } and rows[2058]["untested"]
    assert {id for id, row in rows.items() if not row["ptt"]} == {m.id for m in models().values() if not m.ptt} - {
        DUMMY
    }
    for id, row in rows.items():
        low, high = models()[id].speeds
        assert row["speeds"] == [s for s in STANDARD_SPEEDS if low <= s <= high], id


def test_without_a_carried_rigctld_the_list_has_no_model() -> None:
    message = righandlers.rig_models(False)
    assert message["models"] == [] and message["hamlib"]
    MESSAGES.validate_python(message)


def test_the_model_list_rides_on_no_topic_and_no_row() -> None:
    schema = json.dumps(TopicValues.model_json_schema())
    assert "RigModelRow" not in schema and '"speeds"' not in schema


# ---- over the page socket


async def rig_of(page: WsClient, id: int, condition: Any = lambda rig: rig is not None) -> dict[str, Any]:
    await page.until(lambda: condition(page.topics["radios"].get(str(id), {}).get("rig")))
    return page.topics["radios"][str(id)]["rig"]  # type: ignore[no-any-return]


async def asked_test(page: WsClient, id: int) -> dict[str, Any]:
    before = len(page.of("rig_test"))
    await page.send({"cmd": "radio_rig_test", "radio": id})
    await page.until(lambda: len(page.of("rig_test")) > before)
    return page.of("rig_test")[-1]


def carried(monkeypatch: pytest.MonkeyPatch) -> None:
    """An installation that carries Direwolf; the radio's modem finds none all the same."""
    monkeypatch.setitem(radioregistry.CARRIED, "direwolf", lambda: True)


def no_failure(page: WsClient) -> None:
    assert [e for e in page.of("error") if e["code"] == "failed"] == [], "no exception reached the dispatcher"


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_a_frequency_chosen_is_set_stored_as_the_last_choice_and_confirmed_by_the_reading(
    tmp_path: Path,
) -> None:
    e, page = await started(tmp_path)
    id = await added(page, "dummy-hf")
    rig = await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    assert (rig["kind"], rig["hz"], rig["mode"], rig["stale"], rig["dial"]) == (
        "dummy",
        DUMMY_HZ,
        "PKTUSB",
        False,
        True,
    )
    driver = e.ctl.radios.get(id).driver  # type: ignore[union-attr]
    running = driver.control
    await page.send({"cmd": "radio_dial", "radio": id, "hz": 14_107_000})
    rig = await rig_of(page, id, lambda rig: rig["hz"] == 14_107_000 and rig["pending_hz"] is None)
    # stored once the reading confirmed it, which the row says first
    await page.until(lambda: page.topics["config"]["radio_values"].get(f"radio/{id}/dial") == "14107000")
    assert e.ctl.config.radio(id).value("dial") == 14_107_000, "the operator's last choice"  # type: ignore[union-attr]
    assert driver.control is running, "a choice restarts nothing"
    assert page.of("error") == []
    await e.stop()


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_a_frequency_chosen_sets_the_mode_the_radios_settings_name_and_the_warning_follows_that_mode(
    tmp_path: Path,
) -> None:
    e, page = await started(tmp_path)
    id = await added(page, "dummy-hf")
    await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/rig_mode": "fm"}})
    await page.until(lambda: page.topics["config"]["radio_values"].get(f"radio/{id}/rig_mode") == "FM")
    rig = await rig_of(page, id, lambda rig: rig["mode_warns"])
    assert rig["mode"] == "PKTUSB", "not the mode a choice sets"
    current = rig["hz"]
    await page.send({"cmd": "radio_dial", "radio": id, "hz": current})
    rig = await rig_of(page, id, lambda rig: rig["mode"] == "FM" and rig["pending_hz"] is None)
    assert rig["hz"] == current and not rig["mode_warns"]
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/rig_mode": "CW"}})
    await page.until(lambda: any(e["code"] == "setting.not_among" for e in page.of("error")))
    assert page.topics["config"]["radio_values"][f"radio/{id}/rig_mode"] == "FM"
    await e.stop()


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_a_flood_of_choices_is_one_choice_and_the_rest_are_refused_busy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rigcontrol, "CONFIRM_SEC", 3600.0)  # the first choice stays unconfirmed
    e, page = await started(tmp_path)
    id = await added(page, "dummy-hf")
    await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    for n in range(40):
        await page.send({"cmd": "radio_dial", "radio": id, "hz": 7_000_000 + n})
    await page.until(lambda: len(page.of("error")) == 39)
    assert {(e["code"], e["params"]["radio"]) for e in page.of("error")} == {("dial.busy", id)}
    rig = await rig_of(page, id, lambda rig: rig["pending_hz"] is not None)
    assert 7_000_000 <= rig["pending_hz"] < 7_000_040
    assert e.ctl.config.radio(id).value("dial") is None, "stored once the radio confirms it"  # type: ignore[union-attr]
    await e.stop()


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_a_hostile_page_is_refused_with_codes_and_nothing_reaches_the_dispatcher_as_an_exception(
    tmp_path: Path,
) -> None:
    e, page = await started(tmp_path)
    id = await added(page, "dummy-hf")
    packet = await added(page, "dummy")
    await rig_of(page, id)
    for wrong in (0, -1, 10**13, 14.1, "14100000", True, None):
        assert (await refused(page, {"cmd": "radio_dial", "radio": id, "hz": wrong}))["code"] == "invalid", wrong
    for radio in ("1", 0, 1.5, None, [id]):
        for cmd in ({"cmd": "radio_dial", "hz": 14_100_000}, {"cmd": "radio_rig_test"}):
            assert (await refused(page, {**cmd, "radio": radio}))["code"] == "invalid", (cmd, radio)
    assert (await refused(page, {"cmd": "radio_dial", "radio": id}))["code"] == "invalid", "no frequency"
    assert (await refused(page, {"cmd": "rig_models", "radio": id}))["code"] == "invalid"
    for cmd in ({"cmd": "radio_dial", "hz": 14_100_000}, {"cmd": "radio_rig_test"}):
        unknown = await refused(page, {**cmd, "radio": 99})
        assert (unknown["code"], unknown["params"]) == ("radio.unknown", {"radio": 99})
        none = await refused(page, {**cmd, "radio": packet})
        assert (none["code"], none["params"]["radio"]) == ("dial.not_controlled", packet), "a radio without a control"
    await page.send({"cmd": "radio_change", "radio": id, "enabled": False})
    await page.until(lambda: page.topics["radios"][str(id)]["rig"] is None)
    for cmd in ({"cmd": "radio_dial", "hz": 14_100_000}, {"cmd": "radio_rig_test"}):
        off = await refused(page, {**cmd, "radio": id})
        assert (off["code"], off["params"]["radio"]) == ("radio.off", id)
    assert e.ctl.config.radio(id).value("dial") is None, "nothing refused is stored"  # type: ignore[union-attr]
    no_failure(page)
    await e.stop()


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_the_model_list_is_answered_to_the_page_that_asks_and_is_empty_without_a_carried_rigctld(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    e, page = await started(tmp_path)
    other = await e.ws()
    monkeypatch.setattr(righandlers, "finder", lambda: object())
    await page.send({"cmd": "rig_models"})
    answer = await page.expect("rig_models")
    assert len(answer["models"]) == len(models()) - 1
    monkeypatch.setattr(righandlers, "finder", lambda: None)
    await page.send({"cmd": "rig_models"})
    await page.until(lambda: len(page.of("rig_models")) == 2)
    assert page.of("rig_models")[-1]["models"] == []
    await other.quiet()
    assert other.of("rig_models") == [], "only the page that asked"
    await e.stop()


@pytest.mark.slow("runs a daemon with a radio whose control is the fake rigctld")
async def test_the_test_and_the_row_of_the_operators_rigctld_answering_warning_and_silent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    carried(monkeypatch)
    monkeypatch.setattr(rigcontrol, "READ_SEC", 0.3)  # the readings that see the new mode and the silence come soon
    fake = await FakeRigctld(close_after=0.2).start()
    e, page = await started(tmp_path)
    id = await added(page, "direwolf")
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/rig": f"rigctld:127.0.0.1:{fake.port}"}})
    rig = await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    assert (rig["kind"], rig["hz"], rig["mode"], rig["dial"], rig["mode_warns"]) == (
        "rigctld",
        14_074_000,
        "PKTUSB",
        False,
        False,
    )
    assert (await asked_test(page, id)) == {
        "type": "rig_test",
        "radio": id,
        "code": "radio.rig_answers",
        "hz": 14_074_000,
        "mode": "PKTUSB",
    }
    dial = await refused(page, {"cmd": "radio_dial", "radio": id, "hz": 144_800_000})
    assert dial["code"] == "dial.not_controlled", "a Packet radio's frequency is not chosen per session"
    fake.rig_mode = "LSB"
    await rig_of(page, id, lambda rig: rig["mode"] == "LSB" and rig["mode_warns"])
    fake.behaviour = Behaviour.RADIO_OFF
    assert (await asked_test(page, id))["code"] == "radio.rig_no_answer"
    rig = await rig_of(page, id, lambda rig: rig["state"] == "silent")
    assert (rig["hz"], rig["stale"]) == (14_074_000, True), "the last reading is kept, muted"
    no_failure(page)
    await e.stop()


@pytest.mark.slow("runs a daemon with a radio whose control is the fake rigctld")
async def test_tests_asked_at_once_share_one_question_to_the_radio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    carried(monkeypatch)
    fake = await FakeRigctld(behaviour=Behaviour.SLOW, delay=0.5).start()
    e, page = await started(tmp_path)
    id = await added(page, "direwolf")
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/rig": f"rigctld:127.0.0.1:{fake.port}"}})
    await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    asked = fake.heard().count("f")
    await asyncio.gather(*(page.send({"cmd": "radio_rig_test", "radio": id}) for _ in range(20)))
    await page.until(lambda: len(page.of("rig_test")) == 20)
    assert {m["code"] for m in page.of("rig_test")} == {"radio.rig_answers"}
    assert fake.heard().count("f") - asked < 5, "not one question for each test"
    no_failure(page)
    await e.stop()


class Saving:
    def __init__(self, fails: bool = False) -> None:
        self.saved: list[tuple[int, dict[str, str]]] = []
        self.fails = fails

    async def save_radio_settings(self, id: int, values: dict[str, str]) -> bool:
        if self.fails:
            raise RadioError("radio 2 is removed", "radio.unknown")
        self.saved.append((id, values))
        return True


@pytest.mark.parametrize("outcome", [14_106_900, None])
async def test_the_frequency_stored_as_the_last_choice_is_the_one_the_radio_confirmed_and_none_for_one_dropped(
    outcome: int | None,
) -> None:
    ctl = Saving()
    settled: asyncio.Future[int | None] = asyncio.get_running_loop().create_future()
    storing = asyncio.ensure_future(
        righandlers._store(SimpleNamespace(ctl=ctl), SimpleNamespace(id=2, name="HF"), settled)
    )  # type: ignore[arg-type]
    await asyncio.sleep(0.05)
    assert ctl.saved == [], "nothing is stored before the radio confirms it"
    settled.set_result(outcome)
    await storing
    assert ctl.saved == ([(2, {"dial": "14106900"})] if outcome else [])


async def test_a_radio_removed_before_its_frequency_is_confirmed_stores_nothing_and_raises_nothing() -> None:
    settled: asyncio.Future[int | None] = asyncio.get_running_loop().create_future()
    settled.set_result(14_107_000)
    await righandlers._store(SimpleNamespace(ctl=Saving(fails=True)), SimpleNamespace(id=2, name="HF"), settled)  # type: ignore[arg-type]


async def test_a_radio_on_the_air_is_not_asked_by_a_test_and_the_answer_says_so(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    on_air = [True]
    rig = RigControl(
        RigSpec(2, "dummy"), Path(), lambda: None, lambda: True, lambda: on_air[0], backend=DummyRig(2, DUMMY_HZ)
    )
    asked: list[int] = []
    real_read = rig.backend.read

    async def read() -> RigReading:
        asked.append(1)
        return await real_read()

    rig.backend.read = read  # type: ignore[method-assign]
    sent: list[dict[str, Any]] = []
    monkeypatch.setattr(righandlers, "controlled", lambda ctx, name, id: (SimpleNamespace(id=2), rig))
    ctx = SimpleNamespace(conn=SimpleNamespace(send=sent.append))
    await righandlers.radio_rig_test(ctx, RadioRigTest(cmd="radio_rig_test", radio=2))  # type: ignore[arg-type]
    assert sent[-1] == {"type": "rig_test", "radio": 2, "code": "radio.transmitting", "hz": None, "mode": ""}
    assert asked == []
    on_air[0] = False
    await righandlers.radio_rig_test(ctx, RadioRigTest(cmd="radio_rig_test", radio=2))  # type: ignore[arg-type]
    assert sent[-1]["code"] == "radio.rig_answers" and asked == [1]


@pytest.mark.slow("runs a daemon through its loop")
async def test_the_status_names_the_hamlib_carried_for_about_and_none_where_none_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    e, _ = await started(tmp_path)
    monkeypatch.setattr(righandlers, "finder", lambda: object())
    carrying = await e.ws()
    await carrying.until(lambda: carrying.of("status"))
    assert carrying.of("status")[-1]["hamlib"] == hamlib.VERSION
    monkeypatch.setattr(righandlers, "finder", lambda: None)
    bare = await e.ws()
    await bare.until(lambda: bare.of("status"))
    assert bare.of("status")[-1]["hamlib"] == ""
    await e.stop()
