"""Tests for the station's two settings of how the page writes values (`units/non_metric` and
`units/utc`): off by default, booleans, and read by nothing of the daemon but the settings, so
nothing sent on the air or kept follows them."""

from pathlib import Path

import pytest

from neoaprs.config import DEFAULTS, Config, SettingError

PACKAGE = Path(__file__).resolve().parent.parent / "neoaprs"
SWITCHES = [("units/non_metric", "units_non_metric"), ("units/utc", "units_utc")]


@pytest.mark.parametrize(("key", "field"), SWITCHES)
def test_the_switch_is_off_unless_set(key: str, field: str) -> None:
    assert getattr(DEFAULTS, field) is False and getattr(Config.from_data({}), field) is False
    assert DEFAULTS.to_data()[key] == "false"


@pytest.mark.parametrize(("key", "field"), SWITCHES)
def test_the_switch_takes_true_and_false(key: str, field: str) -> None:
    assert Config.check(key, " true ") == "true"
    assert Config.check(key, "false") == "false"
    assert getattr(Config.checked(DEFAULTS, {key: "true"}), field) is True
    assert Config.from_data({key: "true"}).to_data()[key] == "true"


@pytest.mark.parametrize(("key", "field"), SWITCHES)
def test_a_wrong_value_is_refused_and_a_stored_one_falls_back(key: str, field: str) -> None:
    with pytest.raises(SettingError) as refused:
        Config.check(key, "miles")
    assert refused.value.key == key and refused.value.code == "setting.not_boolean"
    assert getattr(Config.from_data({key: "miles"}), field) is False


@pytest.mark.parametrize(("key", "field"), SWITCHES)
def test_nothing_but_config_reads_the_switch(key: str, field: str) -> None:
    readers = sorted(
        str(path.relative_to(PACKAGE))
        for path in PACKAGE.rglob("*.py")
        if field in (text := path.read_text(encoding="utf-8")) or key in text
    )
    assert readers == ["config.py"]
