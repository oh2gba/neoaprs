"""Tests for the gateway's setting (neoaprs/pairsetting.py): `pair/<low>/<high>/enabled`, one pair on at
most, its validation on save, the beacon on both its radios when it is made, the `config` topic, and
removal with either radio."""

import logging
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from neoaprs.config import DEFAULTS, Config, SettingError
from neoaprs.dbfile import transaction
from neoaprs.pairsetting import (
    PAIR_FIELDS,
    PairError,
    PairSpec,
    changed_rows,
    gateway,
    may_pair,
    newly_on,
    offered,
    own_calls,
    pair_defaults,
    pair_key,
    pair_key_of,
    pair_of,
    pair_values,
    pairs_from_rows,
    rows_of,
    with_pair_values,
    without_radio,
)
from neoaprs.radioedits import removed
from neoaprs.radiospec import RadioSpec
from neoaprs.radiosql import insert_radio, remove_radio
from neoaprs.store import DB_NAME
from neoaprs.web.confighandlers import split_values, with_pairs
from tests.support.clock import FixedClock
from tests.support.migrated31 import radio_tables
from tests.support.settingsdoc import undescribed
from tests.support.storedb import store_at
from tests.test_radios_wire import added, refused, started

GONE = datetime(2026, 11, 19, tzinfo=UTC)
CALL = "OH2GBA"


def radio(id: int, type: str, removed: bool = False, enabled: bool = True) -> RadioSpec:
    kind = {"dummy-hf": "hf", "mercury": "hf", "dummy-lora": "lora", "lora-console": "lora"}.get(type, "fm")
    return RadioSpec(id, kind, type, "", enabled, id, GONE if removed else None)  # type: ignore[arg-type]


RADIOS = (
    radio(1, "kiss"),
    radio(2, "mercury"),
    radio(3, "dummy"),
    radio(4, "dummy-hf"),
    radio(5, "tnc-text"),
    radio(6, "kiss", removed=True),
    radio(7, "direwolf", enabled=False),
)


def put(values: Mapping[str, str], pairs: tuple[PairSpec, ...] = ()) -> tuple[PairSpec, ...]:
    return with_pair_values(RADIOS, pairs, values)


def refusal(values: Mapping[str, str], pairs: tuple[PairSpec, ...] = ()) -> PairError:
    with pytest.raises(PairError) as e:
        put(values, pairs)
    return e.value


# ---- the keys and the rows


def test_a_pair_key_names_two_radios_low_first_and_enabled_and_any_other_key_is_none() -> None:
    assert (
        pair_key(2, 1) == pair_key(1, 2, "enabled") == "pair/1/2/enabled"
        and pair_key_of("pair/1/12/enabled") == (1, 12, "enabled")
        and PAIR_FIELDS == ("enabled",)
    )
    for key in (
        "pair/2/1/enabled",
        "pair/1/1/enabled",
        "pair/0/2/enabled",
        "pair/01/2/enabled",
        "pair/1/2/ssid",
        "pair/1/2/call",
        "pair/1/2",
        "pair/1/2/enabled/x",
        "radio/1/path",
        "station/call",
    ):
        assert pair_key_of(key) is None, key


def test_the_rows_are_read_into_pairs_and_a_wrong_value_is_logged_with_its_key_and_is_off(
    caplog: pytest.LogCaptureFixture,
) -> None:
    rows = {
        "pair/1/2/enabled": "true",
        "pair/1/2/ssid": "12",
        "pair/3/4/enabled": "maybe",
        "pair/2/1/enabled": "true",
        "station/call": CALL,
    }
    with caplog.at_level(logging.WARNING, "neoaprs.pairsetting"):
        assert pairs_from_rows(rows) == (PairSpec(1, 2, True), PairSpec(3, 4))
    assert [r.getMessage().split(":")[0] for r in caplog.records] == ["pair/3/4/enabled"]
    assert rows_of(pairs_from_rows(rows)) == {"pair/1/2/enabled": "true", "pair/3/4/enabled": "false"}
    assert changed_rows((PairSpec(1, 2, True),), (PairSpec(1, 2, False), PairSpec(3, 4))) == {
        "pair/1/2/enabled": "false"
    }, "a pair switched off is written false; a new pair at its default writes nothing"


def test_the_gateway_is_the_first_pair_that_is_on_and_the_own_calls_are_the_station_call_alone() -> None:
    pairs = (PairSpec(1, 2, False), PairSpec(1, 3, True), PairSpec(2, 3, True))
    assert gateway(pairs) == PairSpec(1, 3, True) and gateway(pairs[:1]) is None and gateway(()) is None
    assert newly_on(pairs[:1], pairs) == PairSpec(1, 3, True) and newly_on(pairs, pairs) is None
    assert newly_on(pairs, pairs[:1]) is None, "a gateway switched off is made by nobody"
    assert newly_on((PairSpec(1, 2, True),), (PairSpec(1, 2, False), PairSpec(2, 3, True))) == PairSpec(2, 3, True)
    assert own_calls("OH2GBA-9") == ("OH2GBA-9",) and own_calls("") == ()
    assert (
        pair_of(pairs, 3, 1) == PairSpec(1, 3, True)
        and pair_of(pairs, 4, 1) == PairSpec(1, 4)
        and without_radio(pairs, 3) == (PairSpec(1, 2, False),)
    )


def test_two_live_radios_that_both_send_and_are_both_dummy_or_both_real_may_pair() -> None:
    assert offered(RADIOS) == [(1, 2), (1, 7), (2, 7), (3, 4)], (
        "a removed radio and one that only receives pair with none; a disabled radio may"
    )
    assert (
        not may_pair(RADIOS[0], RADIOS[2])
        and not may_pair(RADIOS[0], RADIOS[0])
        and not may_pair(RADIOS[0], radio(9, "no-such-type"))
    )
    assert list(pair_values(RADIOS, (PairSpec(1, 2, True), PairSpec(1, 6, True)))) == [
        pair_key(*p) for p in offered(RADIOS)
    ]
    assert pair_values(RADIOS, (PairSpec(1, 2, True),))["pair/1/2/enabled"] == "true" and set(
        pair_defaults(RADIOS).values()
    ) == {"false"}


# ---- a save


def test_a_pair_switched_on_is_the_gateway_and_every_other_pair_is_switched_off() -> None:
    assert put({"pair/1/2/enabled": "true"}) == (PairSpec(1, 2, True),)
    assert put({"pair/1/7/enabled": "true"}, (PairSpec(1, 2, True), PairSpec(3, 4, True))) == (
        PairSpec(1, 2, False),
        PairSpec(1, 7, True),
        PairSpec(3, 4, False),
    )
    assert put({"pair/1/2/enabled": "false"}, (PairSpec(1, 2, True),)) == (PairSpec(1, 2, False),)
    assert put({"pair/1/2/enabled": "false"}) == (), "a pair at its default with no row writes none"
    assert put({}, (PairSpec(1, 2, True),)) == (PairSpec(1, 2, True),)


def test_two_pairs_switched_on_in_one_save_are_refused() -> None:
    e = refusal({"pair/1/2/enabled": "true", "pair/3/4/enabled": "true"})
    assert (e.key, e.code) == ("pair/3/4/enabled", "failed")


def test_a_pair_of_a_radio_that_only_receives_or_of_a_dummy_and_a_real_radio_is_refused_when_switched_on() -> None:
    e = refusal({"pair/1/5/enabled": "true"})
    assert (e.key, e.code, e.params, str(e)) == (
        "pair/1/5/enabled",
        "pair.receive_only",
        {"name": "Packet 3"},
        "pair/1/5/enabled: radio Packet 3 only receives",
    )
    e = refusal({"pair/1/3/enabled": "true"})
    assert (e.key, e.code, e.params, str(e)) == (
        "pair/1/3/enabled",
        "pair.dummy_and_real",
        {},
        "pair/1/3/enabled: a Dummy radio and a real one make no gateway",
    )
    assert put({"pair/1/5/enabled": "false"}, (PairSpec(1, 5, True),)) == (PairSpec(1, 5, False),), (
        "switching off is never refused"
    )


def test_a_key_that_is_no_pair_key_and_a_value_that_is_no_boolean_are_refused() -> None:
    e = refusal({"station/comment": "5"})
    assert (e.key, e.code, e.params) == ("station/comment", "setting.unknown", {})
    e = refusal({"pair/1/2/enabled": "maybe"})
    assert (e.key, e.code) == ("pair/1/2/enabled", "setting.not_boolean")


# ---- the settings: Config and set_config's helpers


def config_with(pairs: tuple[PairSpec, ...]) -> Config:
    return replace(DEFAULTS, radios=RADIOS, station_call=CALL, pairs=pairs)


def test_a_save_of_another_setting_keeps_the_pairs_and_writes_no_pair_row() -> None:
    base = config_with((PairSpec(1, 2, True),))
    after = Config.checked(base, {"station/comment": "only this", "station/call": "OH2GBA-15"})
    assert (
        after.pairs == base.pairs
        and after.station_comment == "only this"
        and changed_rows(base.pairs, after.pairs) == {}
    )
    assert (
        Config.from_data({**base.to_data(), **rows_of(base.pairs)}, radios=RADIOS).pairs == base.pairs
        and Config.from_data(rows_of(base.pairs)).pairs == ()
    ), "read only once the radios are stored"


def test_the_values_are_split_three_ways_and_a_key_that_is_no_pair_key_goes_to_the_settings_which_refuse_it() -> None:
    assert split_values(
        {"station/call": CALL, "radio/1/path": "", "pair/1/2/enabled": "true", "pair/2/1/enabled": "true"}
    ) == (
        {"station/call": CALL, "pair/2/1/enabled": "true"},
        {"radio/1/path": ""},
        {"pair/1/2/enabled": "true"},
    )
    for key in ("pair/2/1/enabled", "pair/1/1/enabled", "pair/1/2/call", "pair/1/2/ssid"):
        with pytest.raises(SettingError) as e:
            Config.checked(config_with(()), split_values({key: "true"})[0])
        assert (e.value.key, e.value.code, e.value.params) == (
            key,
            "setting.unknown",
            {},
        ) and f"{key}: no such setting (the settings are " in str(e.value), key


def checked_pairs(values: dict[str, str], base: Config | None = None) -> Config:
    base = base or config_with(())
    flat, own, pairs = split_values(values)
    return with_pairs(base, Config.checked(base, flat), pairs)


def beacons(config: Config) -> dict[int, object]:
    return {spec.id: spec.settings.get("beacon") for spec in config.radios if "beacon" in spec.settings}


def test_with_pairs_refuses_a_radio_that_is_none_or_removed_as_no_radio_and_makes_a_setting_error_of_a_pairs_refusal() -> (
    None
):
    with pytest.raises(SettingError) as e:
        checked_pairs({"pair/1/6/enabled": "true"})
    assert (e.value.key, e.value.code, e.value.params) == (
        "pair/1/6/enabled",
        "radio.unknown",
        {"radio": 6, "name": "Packet 5", "removed": 1},
    )
    with pytest.raises(SettingError) as e:
        checked_pairs({"pair/1/9/enabled": "true"})
    assert (e.value.key, e.value.code, e.value.params, str(e.value)) == (
        "pair/1/9/enabled",
        "radio.unknown",
        {"radio": 9},
        "pair/1/9/enabled: there is no radio 9",
    )
    with pytest.raises(SettingError) as e:
        checked_pairs({"pair/1/3/enabled": "true"})
    assert (e.value.key, e.value.code) == ("pair/1/3/enabled", "pair.dummy_and_real")
    assert checked_pairs({"pair/1/7/enabled": "true"}).pairs == (PairSpec(1, 7, True),), (
        "a disabled radio's pair may be set"
    )


def test_a_gateway_made_has_the_beacon_ticked_on_both_its_radios_and_nothing_else_does() -> None:
    unticked = replace(
        config_with(()),
        radios=tuple(replace(spec, settings={"beacon": "false"}) if spec.id in (1, 2, 7) else spec for spec in RADIOS),
    )
    made = checked_pairs({"pair/1/2/enabled": "true"}, unticked)
    assert beacons(made) == {1: "true", 2: "true", 7: "false"}
    moved = checked_pairs({"pair/2/7/enabled": "true"}, replace(made, radios=unticked.radios))
    assert moved.pairs == (PairSpec(1, 2, False), PairSpec(2, 7, True)) and beacons(moved) == {
        1: "false",
        2: "true",
        7: "true",
    }, "another gateway made: its radios"
    kept = replace(made, radios=unticked.radios)
    assert beacons(checked_pairs({"station/comment": "x"}, kept)) == beacons(unticked), "a gateway kept is no new one"
    assert beacons(checked_pairs({"pair/1/2/enabled": "false"}, kept)) == beacons(unticked)
    assert beacons(checked_pairs({"pair/1/2/enabled": "true", "radio/1/beacon": "false"}, unticked))[1] == "true"


def test_a_removed_radio_takes_its_pairs_out_of_the_settings_in_force() -> None:
    config = config_with((PairSpec(1, 2, True), PairSpec(2, 7, False), PairSpec(3, 4, False)))
    assert removed(config, RADIOS[1], GONE).pairs == (PairSpec(3, 4, False),)


def test_every_field_of_a_pair_is_described_in_the_settings_document() -> None:
    assert not [key for key in undescribed() if key.startswith("pair/")]


# ---- the database


def test_remove_takes_away_the_rows_of_every_pair_of_the_radio_and_no_other(tmp_path: Path) -> None:
    radio_tables(tmp_path / DB_NAME, FixedClock())
    db = sqlite3.connect(tmp_path / DB_NAME, isolation_level=None)
    for type in ("kiss", "mercury", "dummy"):
        insert_radio(db, "fm", type, "", True, 1)
    rows = {
        "pair/1/2/enabled": "true",
        "pair/2/3/enabled": "false",
        "pair/1/3/enabled": "false",
        "pair/1/12/enabled": "false",
        "pair/12/20/enabled": "false",
        "radio/12/path": "x",
    }
    db.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", rows.items())
    assert transaction(db, lambda conn: remove_radio(conn, 2, "2026-11-19T00:00:00.000000Z")) == 1
    assert dict(db.execute("SELECT key, value FROM settings").fetchall()) == {
        "pair/1/3/enabled": "false",
        "pair/1/12/enabled": "false",
        "pair/12/20/enabled": "false",
        "radio/12/path": "x",
    }
    db.close()


async def test_a_late_write_of_a_removed_radios_pair_is_not_stored(tmp_path: Path) -> None:
    radio_tables(tmp_path / DB_NAME, FixedClock())
    store = await store_at(tmp_path / DB_NAME, FixedClock())
    assert (
        await store.add_radio("fm", "dummy", "", True, 1) == 1
        and await store.add_radio("hf", "dummy-hf", "", True, 2) == 2
    )
    assert await store.put_settings({"pair/1/2/enabled": "true"}) and await store.remove_radio(2)
    assert not await store.put_settings({"pair/1/2/enabled": "false"}) and not await store.put_setting(
        "pair/1/2/enabled", "true"
    )
    assert not [key for key in await store.settings() if key.startswith("pair/")] and await store.put_setting(
        "pair/1/3/enabled", "true"
    ), "a pair of a radio with no row is not a removed one's"


# ---- through the page


async def config_of(page: Any, values: dict[str, str], told: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
    """The topic `config` once the save is told in it."""
    await page.send({"cmd": "set_config", "values": values})
    await page.until(lambda: told(page.topics["config"]))
    return dict(page.topics["config"])


@pytest.mark.slow("runs a daemon with its radios and services through its loop")
async def test_through_the_page_a_gateway_is_offered_set_refused_kept_and_survives_a_restart(tmp_path: Path) -> None:
    e, page = await started(tmp_path, {"tnc/profile": "dummy"})
    hf = await added(page, "dummy-hf")
    real = await added(page, "kiss")
    monitor = await added(page, "tnc-text")
    config = page.topics["config"]
    assert [k for k in config["radio_values"] if k.startswith("pair/")] == [f"pair/1/{hf}/enabled"], (
        "only the radios that may pair: none of the real or receive-only radio"
    )
    assert (config["radio_values"][f"pair/1/{hf}/enabled"], config["radio_defaults"][f"pair/1/{hf}/enabled"]) == (
        "false",
        "false",
    )
    for values, key, code, params in (
        ({f"pair/1/{real}/enabled": "true"}, f"pair/1/{real}/enabled", "pair.dummy_and_real", {}),
        (
            {f"pair/{real}/{monitor}/enabled": "true"},
            f"pair/{real}/{monitor}/enabled",
            "pair.receive_only",
            {"name": "Packet 3"},
        ),
        ({f"pair/1/{hf}/enabled": "maybe"}, f"pair/1/{hf}/enabled", "setting.not_boolean", {"value": "maybe"}),
        ({f"pair/1/{hf}/ssid": "3"}, f"pair/1/{hf}/ssid", "setting.unknown", {}),
    ):
        error = await refused(page, {"cmd": "set_config", "values": {**values, "station/comment": "not stored"}})
        assert (error["code"], error["key"], error["params"]) == (code, key, params), key
    assert e.ctl.config.pairs == () and e.ctl.config.station_comment != "not stored"

    await config_of(page, {f"radio/{hf}/beacon": "false"}, lambda c: c["radio_values"][f"radio/{hf}/beacon"] == "false")
    config = await config_of(
        page, {f"pair/1/{hf}/enabled": "true"}, lambda c: c["radio_values"][f"pair/1/{hf}/enabled"] == "true"
    )
    assert e.ctl.config.pairs == (PairSpec(1, hf, True),)
    assert config["radio_values"][f"radio/{hf}/beacon"] == "true", "the beacon goes out on both radios of the gateway"
    await config_of(page, {"station/comment": "kept"}, lambda c: c["values"]["station/comment"] == "kept")
    assert e.ctl.config.pairs == (PairSpec(1, hf, True),), "a save of another setting keeps the gateway"
    await e.stop()

    db = sqlite3.connect(tmp_path / DB_NAME)
    assert dict(db.execute("SELECT key, value FROM settings WHERE key GLOB 'pair/*'").fetchall()) == {
        f"pair/1/{hf}/enabled": "true",
    }
    db.close()
    again, page = await started(tmp_path)
    assert (
        again.ctl.config.pairs == (PairSpec(1, hf, True),)
        and page.topics["config"]["radio_values"][f"pair/1/{hf}/enabled"] == "true"
    ), "read back after a restart"
    await page.send({"cmd": "radio_remove", "radio": hf})
    await page.until(lambda: not [k for k in page.topics["config"]["radio_values"] if k.startswith("pair/")])
    assert again.ctl.config.pairs == ()
    error = await refused(page, {"cmd": "set_config", "values": {f"pair/1/{hf}/enabled": "true"}})
    assert (error["code"], error["key"], error["params"]["removed"]) == ("radio.unknown", f"pair/1/{hf}/enabled", 1)
    await again.stop()
    db = sqlite3.connect(tmp_path / DB_NAME)
    assert not db.execute("SELECT key FROM settings WHERE key GLOB 'pair/*'").fetchall(), "the rows went with the radio"
    db.close()
