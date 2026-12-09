"""A radio's timetable of frequencies (neoaprs/timetable.py, neoaprs/services/timetable.py): the setting, the row in
force around midnight, and the radio set by its control at each row's time with a fake clock, never while it sends or
a test of ours runs; a frequency chosen by hand stops the following until Timetable is ticked again."""

import asyncio
import json
import lzma
import sqlite3
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from neoaprs import rigcontrol
from neoaprs.clock import utc
from neoaprs.coded import CodedError
from neoaprs.config import DEFAULTS, Config
from neoaprs.migrations import open_database
from neoaprs.radiodial import control_of
from neoaprs.radiospec import RadioSpec
from neoaprs.services.skeds import Skeds
from neoaprs.services.timetable import Timetables, follows
from neoaprs.skeds import Board, Sked
from neoaprs.store import DB_NAME
from neoaprs.timetable import MAX_ROWS, InForce, Row, in_force, rows_of, timetable_setting
from tests.support.clock import FixedClock
from tests.support.storedb import store_at
from tests.test_radios_wire import added, started
from tests.test_rigwire import rig_of

RELEASES = Path(__file__).resolve().parent / "fixtures" / "releases"
DAY_NIGHT = "06:00=7041000,18:00=3585000"


# ---- the setting


def test_a_timetable_is_stored_in_time_order_and_one_that_is_none_is_refused_with_a_code() -> None:
    assert timetable_setting(" 18:00=3585000 , 06:00=7041000") == DAY_NIGHT
    assert timetable_setting("") == ""
    for wrong in ("6:00=7041000", "24:00=7041000", "06:60=7041000", "06:00=0", "06:00=x", "06:00", "06:00=1,06:00=2"):
        with pytest.raises(CodedError) as refused:
            timetable_setting(wrong)
        assert refused.value.code == "setting.not_timetable", wrong
    rows = ",".join(f"{h:02d}:00={7_000_000 + h}" for h in range(24))
    assert len(rows_of(timetable_setting(rows))) == MAX_ROWS
    with pytest.raises(CodedError):
        timetable_setting(rows + ",23:30=7000000")


def test_a_row_holds_from_its_time_to_the_next_ones_and_the_last_over_midnight() -> None:
    rows = rows_of(DAY_NIGHT)
    assert in_force(rows, utc(2026, 12, 9, 6, 0)) == InForce(utc(2026, 12, 9, 6, 0), 7_041_000)
    assert in_force(rows, utc(2026, 12, 9, 17, 59, 59)) == InForce(utc(2026, 12, 9, 6, 0), 7_041_000)
    assert in_force(rows, utc(2026, 12, 9, 23, 0)) == InForce(utc(2026, 12, 9, 18, 0), 3_585_000)
    assert in_force(rows, utc(2026, 12, 10, 2, 0)) == InForce(utc(2026, 12, 9, 18, 0), 3_585_000), "yesterday's last"
    assert in_force((Row(720, 14_105_000),), utc(2026, 12, 9, 3, 0)) == InForce(utc(2026, 12, 8, 12, 0), 14_105_000)
    assert in_force((), utc(2026, 12, 9)) is None


# ---- the daemon follows it


class Control:
    """A radio's control as the timetable uses it: what was set, whether it sends, a choice that waits."""

    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []
        self.sending = False
        self.pending_hz: int | None = None
        self.taken: bool | None = True  # the outcome of the next choice: taken, dropped (False) or not yet (None)
        self._settled: asyncio.Future[int | None] | None = None

    def on_air(self) -> bool:
        return self.sending

    async def set_dial(self, hz: int, mode: str = "") -> str:
        self.sent.append((hz, mode))
        self._settled = asyncio.get_running_loop().create_future()
        if self.taken is not None:
            self._settled.set_result(hz if self.taken else None)
        return ""

    def settled(self) -> "asyncio.Future[int | None]":
        assert self._settled is not None
        return self._settled

    @property
    def hz(self) -> list[int]:
        return [hz for hz, _ in self.sent]


def radio(**settings: str) -> RadioSpec:
    return RadioSpec(2, "hf", "dummy-hf", "", True, 2, settings={"timetable": DAY_NIGHT, **settings})


class World:
    def __init__(self, spec: RadioSpec, at: datetime) -> None:
        self.config = Config.from_data({}, radios=(spec,))
        self.control: Control | None = Control()
        self.clock = FixedClock(at)
        self.test = False
        self.timetables = Timetables(lambda: self.config, lambda _id: self.control, lambda _now: self.test, self.clock)  # type: ignore[arg-type,return-value]

    def change(self, **settings: str) -> None:
        """Store settings as the controller does, telling the timetables."""
        spec, previous = self.config.radios[0], self.config
        self.config = Config.from_data({}, radios=(replace(spec, settings={**spec.settings, **settings}),))
        self.timetables.settings_changed(previous, self.config)

    async def at(self, hour: int, minute: int = 0, day: int = 9, second: int = 0) -> list[int]:
        self.clock.set(utc(2026, 12, day, hour, minute, second))
        await self.timetables.tick()
        await asyncio.sleep(0)
        assert self.control is not None
        return self.control.hz


async def test_right_after_the_start_the_radio_is_set_to_the_row_in_force_with_the_mode_it_names() -> None:
    world = World(radio(rig_mode="PKTUSB"), utc(2026, 12, 9, 10, 0))
    await world.timetables.tick()
    assert world.control is not None and world.control.sent == [(7_041_000, "PKTUSB")]


async def test_the_frequency_changes_at_each_rows_time_and_once_only_around_midnight() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert await world.at(10) == [7_041_000]
    assert await world.at(17, 59) == [7_041_000], "nothing set again while the row holds"
    assert await world.at(18, 0) == [7_041_000, 3_585_000]
    assert await world.at(23, 59) == [7_041_000, 3_585_000]
    assert await world.at(0, 0, day=10) == [7_041_000, 3_585_000], "midnight is no row's time"
    assert await world.at(5, 59, day=10) == [7_041_000, 3_585_000]
    assert await world.at(6, 0, day=10) == [7_041_000, 3_585_000, 7_041_000]


async def test_a_dial_turned_meanwhile_is_left_alone_and_a_changed_row_in_force_is_set() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert await world.at(10) == [7_041_000]
    assert await world.at(11) == [7_041_000]
    world.change(timetable="06:00=7045000,18:00=3585000")
    assert await world.at(11, 1) == [7_041_000, 7_045_000]
    world.change(timetable="06:00=7045000,20:00=3585000")
    assert await world.at(11, 2) == [7_041_000, 7_045_000], "the row in force is the same"


async def test_nothing_is_set_while_the_radio_sends_and_the_row_is_set_once_it_has_finished() -> None:
    world = World(radio(), utc(2026, 12, 9, 17, 0))
    assert world.control is not None
    assert await world.at(17) == [7_041_000]
    world.control.sending = True
    assert await world.at(18, 0) == [7_041_000]
    assert await world.at(18, 1) == [7_041_000]
    world.control.sending = False
    assert await world.at(18, 2) == [7_041_000, 3_585_000]


async def test_a_choice_still_waiting_is_never_overtaken_and_one_the_radio_dropped_is_set_again_later() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert world.control is not None
    world.control.pending_hz = 14_107_000
    assert await world.at(10) == []
    world.control.pending_hz = None
    world.control.taken = False
    assert await world.at(10, 1) == [7_041_000]
    world.control.taken = True
    assert await world.at(10, 1, second=55) == [7_041_000], "not before a minute"
    assert await world.at(10, 2) == [7_041_000, 7_041_000]
    assert await world.at(10, 3) == [7_041_000, 7_041_000]


async def test_a_row_the_radio_refuses_is_tried_again_after_twice_as_long_each_time_and_logged_once(
    caplog: pytest.LogCaptureFixture,
) -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert world.control is not None
    world.control.taken = False
    caplog.set_level("INFO", "neoaprs.rig")
    tries = [len(await world.at(10, minute)) for minute in range(0, 16)]
    assert tries == [1, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 5], "after 1, 2, 4 and 8 minutes"
    later = []
    for _ in range(180):
        world.clock.set(world.clock() + timedelta(minutes=1))
        before = len(world.control.sent)
        await world.timetables.tick()
        await asyncio.sleep(0)
        if len(world.control.sent) > before:
            later.append(world.clock().strftime("%H:%M"))
    assert later == ["10:31", "11:03", "12:03", "13:03"], "the wait grows to an hour at most"
    refused = [r for r in caplog.records if "did not take" in r.getMessage()]
    follows_ = [r for r in caplog.records if "follows its timetable" in r.getMessage()]
    assert (len(refused), len(follows_)) == (1, 1)


async def test_a_row_never_confirmed_waits_too_and_the_next_row_a_new_control_or_a_changed_timetable_clear_it() -> None:
    world = World(radio(), utc(2026, 12, 9, 17, 0))
    assert world.control is not None
    world.control.taken = None
    assert await world.at(17, 0) == [7_041_000]
    world.control.settled().set_result(None)
    assert await world.at(17, 0, second=5) == [7_041_000]
    world.control.taken = False
    assert await world.at(18, 0) == [7_041_000, 3_585_000], "the next row at once"
    assert await world.at(18, 0, second=5) == [7_041_000, 3_585_000]
    world.change(timetable="06:00=7041000,18:00=3586000")
    assert await world.at(18, 0, second=10) == [7_041_000, 3_585_000, 3_586_000], "a changed timetable at once"
    world.control = Control()
    assert await world.at(18, 0, second=15) == [3_586_000], "a new control at once"


async def test_after_a_test_of_ours_a_row_the_radio_refused_is_tried_again_at_once() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert world.control is not None
    world.control.taken = False
    assert await world.at(10, 0) == [7_041_000]
    world.test = True
    assert await world.at(10, 0, second=5) == [7_041_000]
    world.test = False
    assert await world.at(10, 0, second=10) == [7_041_000, 7_041_000]


async def test_while_a_test_of_ours_runs_the_timetable_waits_then_takes_over_again() -> None:
    world = World(radio(), utc(2026, 12, 9, 17, 0))
    assert await world.at(17) == [7_041_000]
    world.test = True
    assert await world.at(18, 0) == [7_041_000]
    assert not world.timetables.picked(world.config.radios[0]), "a frequency picked for the test keeps the tick"
    assert await world.at(19, 0) == [7_041_000]
    world.test = False
    assert await world.at(19, 1) == [7_041_000, 3_585_000]
    assert await world.at(19, 2) == [7_041_000, 3_585_000]


async def test_a_frequency_picked_by_hand_stops_the_following_and_ticking_timetable_again_sets_the_row() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert await world.at(10) == [7_041_000]
    assert world.timetables.picked(world.config.radios[0])
    world.change(timetable_on="false")
    assert not world.timetables.picked(world.config.radios[0]), "already not followed"
    assert await world.at(18, 0) == [7_041_000], "not followed: the row's time passes"
    world.change(timetable_on="true")
    assert await world.at(18, 5) == [7_041_000, 3_585_000]


async def test_a_hand_pick_holds_from_its_moment_while_the_untick_is_being_stored() -> None:
    world = World(radio(), utc(2026, 12, 9, 17, 0))
    assert await world.at(17, 0) == [7_041_000]
    assert world.timetables.picked(world.config.radios[0])
    assert await world.at(18, 0) == [7_041_000], "the row's time does not overrun the pick"
    world.timetables.forget(world.config.radios[0].id)
    assert await world.at(18, 1) == [7_041_000, 3_585_000], "an untick not stored leaves the timetable followed"


async def test_ticking_timetable_again_before_the_next_tick_sets_the_row_after_a_hand_pick() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert await world.at(10) == [7_041_000]
    assert world.timetables.picked(world.config.radios[0])
    world.change(timetable_on="false")
    world.change(timetable_on="true")
    assert await world.at(10, 0, second=5) == [7_041_000, 7_041_000]


async def test_a_radio_off_without_rows_or_without_a_running_control_is_never_set() -> None:
    world = World(radio(timetable=""), utc(2026, 12, 9, 10, 0))
    assert await world.at(10) == []
    world.control = None
    world.change(timetable=DAY_NIGHT)
    await world.timetables.tick()
    off = World(replace(radio(), enabled=False), utc(2026, 12, 9, 10, 0))
    assert await off.at(10) == []
    assert not follows(Config.from_data({}, radios=(RadioSpec(1, "fm", "kiss", "", True, 1),)).radios[0])


def test_a_change_of_a_radio_without_a_timetable_is_taken_without_a_word() -> None:
    lora = RadioSpec(3, "lora", "dummy-lora", "", True, 3)
    world = World(lora, utc(2026, 12, 9, 10, 0))
    world.change(name="Attic")


async def test_a_new_control_after_the_radio_restarted_is_set_to_the_row_in_force() -> None:
    world = World(radio(), utc(2026, 12, 9, 10, 0))
    assert await world.at(10) == [7_041_000]
    world.control = Control()
    assert await world.at(10, 1) == [7_041_000]


# ---- what a release before left behind


def radio_of_0_42_2(folder: Path) -> Path:
    """The database 0.42.2 left behind, with a Mercury radio whose control sets its frequency."""
    manifest = json.loads((RELEASES / "manifest.json").read_text(encoding="utf-8"))
    path = folder / DB_NAME
    path.write_bytes(lzma.decompress((RELEASES / manifest["v0.42.2"]["file"]).read_bytes()))
    db = sqlite3.connect(path)
    db.execute("INSERT INTO radio (id, kind, type, name, enabled, position) VALUES (9, 'hf', 'dummy-hf', '', 1, 9)")
    db.executemany(
        "INSERT INTO radio_setting (radio_id, key, value) VALUES (9, ?, ?)", [("dial", "7041000"), ("rig_mode", "")]
    )
    db.commit()
    db.close()
    return path


async def test_the_stored_settings_of_0_42_2_start_with_no_timetable_and_nothing_is_set(tmp_path: Path) -> None:
    path = radio_of_0_42_2(tmp_path)
    db, why = open_database(path)
    assert db is not None, why
    db.close()
    store = await store_at(path)
    radios = await store.read_radios()
    assert radios is not None
    spec = next(spec for spec in radios if spec.id == 9)
    assert (spec.value("timetable"), spec.value("timetable_on")) == ("", True)
    assert not any(follows(spec) for spec in radios)
    config = Config.from_data({}, radios=radios)
    control = Control()
    timetables = Timetables(lambda: config, lambda _id: control, lambda _now: False)  # type: ignore[arg-type,return-value]
    await timetables.tick()
    assert control.sent == []


# ---- over the page socket


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_a_daemon_follows_a_timetable_a_hand_pick_unticks_it_and_ticking_it_follows_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # (each set is confirmed by a reading a tenth of a second after it, not a whole second)
    monkeypatch.setattr(rigcontrol, "CONFIRM_SEC", 0.1)
    e, page = await started(tmp_path)
    id = await added(page, "dummy-hf")
    values = lambda: page.topics["config"]["radio_values"]  # noqa: E731
    await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    assert (values()[f"radio/{id}/timetable"], values()[f"radio/{id}/timetable_on"]) == ("", "true")
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/timetable": "00:00=14105000"}})
    await page.until(lambda: values()[f"radio/{id}/timetable"] == "00:00=14105000")
    await e.ctl.timetables.tick()
    await rig_of(page, id, lambda rig: rig["hz"] == 14_105_000 and rig["pending_hz"] is None)
    monkeypatch.setattr(e.ctl.skeds, "testing", lambda _now: True)
    await page.send({"cmd": "radio_dial", "radio": id, "hz": 7_041_000})
    await rig_of(page, id, lambda rig: rig["hz"] == 7_041_000 and rig["pending_hz"] is None)
    assert values()[f"radio/{id}/timetable_on"] == "true", "a pick during a test of ours keeps the tick"
    monkeypatch.setattr(e.ctl.skeds, "testing", lambda _now: False)
    await page.send({"cmd": "radio_dial", "radio": id, "hz": 7_042_000})
    await page.until(lambda: values()[f"radio/{id}/timetable_on"] == "false")
    await e.ctl.timetables.tick()
    await rig_of(page, id, lambda rig: rig["hz"] == 7_042_000 and rig["pending_hz"] is None)
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/timetable_on": "true"}})
    await page.until(lambda: values()[f"radio/{id}/timetable_on"] == "true")
    await e.ctl.timetables.tick()
    await rig_of(page, id, lambda rig: rig["hz"] == 14_105_000 and rig["pending_hz"] is None)
    assert [err for err in page.of("error")] == []
    await e.stop()


@pytest.mark.slow("runs a daemon with a Dummy Mercury through its loop")
async def test_a_hand_pick_holds_at_once_while_the_untick_waits_to_be_stored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    e, page = await started(tmp_path)
    id = await added(page, "dummy-hf")
    values = lambda: page.topics["config"]["radio_values"]  # noqa: E731
    await rig_of(page, id, lambda rig: rig is not None and rig["state"] == "answers")
    await page.send({"cmd": "set_config", "values": {f"radio/{id}/timetable": "00:00=14105000"}})
    await page.until(lambda: values()[f"radio/{id}/timetable"] == "00:00=14105000")
    monkeypatch.setattr(e.ctl.skeds, "testing", lambda _now: True)
    await e.ctl.timetables.tick()
    monkeypatch.setattr(e.ctl.skeds, "testing", lambda _now: False)
    held = asyncio.Event()

    async def waits(_id: int, _values: object) -> bool:
        await held.wait()
        return False

    monkeypatch.setattr(e.ctl, "save_radio_settings", waits)
    await page.send({"cmd": "radio_dial", "radio": id, "hz": 7_042_000})
    await rig_of(page, id, lambda rig: rig["hz"] == 7_042_000 and rig["pending_hz"] is None)
    await e.ctl.timetables.tick()
    control = control_of(e.ctl.radios.get(id))
    assert control is not None and control.pending_hz is None, "the row is not set over the pick"
    held.set()
    await e.stop()


def test_a_test_of_ours_runs_from_its_start_to_its_end_and_another_stations_sked_is_none() -> None:
    async def no_id() -> str:
        return ""

    skeds = Skeds("0.43.0", "linux", lambda: DEFAULTS, no_id, environ={})
    ours = Sked("0123456789ab", "OH2GBA", utc(2026, 12, 9, 18), utc(2026, 12, 9, 20), "7.0541 MHz USB", "")
    theirs = replace(ours, id="ba9876543210", call="EA8EE", start=utc(2026, 12, 9, 21), end=utc(2026, 12, 9, 22))
    skeds._board, skeds._ours = Board(False, (ours, theirs)), [ours.id]
    assert [skeds.testing(utc(2026, 12, 9, h, m)) for h, m in ((17, 59), (18, 0), (19, 59), (20, 0), (21, 30))] == [
        False,
        True,
        True,
        False,
        False,
    ]
