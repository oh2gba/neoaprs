"""Migration 53 (neoaprs/migrationsteps53.py): the switch `web/https` of 0.42.0 goes, since other devices open
the page over https only; a station that served it over plain http is told once in the log, and after the update
its page is reached by https with the same access key."""

import logging
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from neoaprs.clock import utcnow
from tests.support.clock import FixedClock
from tests.support.env import Env
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

KEY = "k7m2-x9pq-4hrt"
TOLD = "other devices now open the page over https only"


def version_52(path: Path, settings: dict[str, str]) -> None:
    """A database of 0.42.0 (version 52) with these settings rows."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 53")
    step_back(db, 52)
    db.execute("PRAGMA user_version = 52")
    db.executemany("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", settings.items())
    db.close()


def migrated_rows(path: Path) -> dict[str, str]:
    migrated = opened(path, FixedClock())
    assert migrated.version() == SCHEMA_VERSION
    assert [(r[0], r[1], r[2]) for r in migrated.history()][52] == (53, "_v53", GOLDEN[53])
    rows = {str(k): str(v) for k, v in migrated.db.execute("SELECT key, value FROM settings")}
    fresh = opened(path.parent / "fresh.sqlite", FixedClock())
    assert shape(migrated.db) == shape(fresh.db)
    migrated.close()
    fresh.close()
    return rows


@pytest.mark.parametrize(
    ("settings", "told"),
    [
        ({"web/network": "true", "web/key": KEY, "web/https": "false"}, True),
        ({"web/network": "true", "web/key": KEY}, True),
        ({"web/network": "true", "web/key": KEY, "web/https": "true"}, False),
        ({"web/network": "false", "web/https": "false"}, False),
        ({"web/https": "true"}, False),
        ({}, False),
    ],
)
def test_the_https_row_goes_and_a_station_that_served_plain_http_to_the_network_is_told_once(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, settings: dict[str, str], told: bool
) -> None:
    path = tmp_path / DB_NAME
    version_52(path, settings)
    with caplog.at_level(logging.INFO, logger="neoaprs.migrationsteps53"):
        rows = migrated_rows(path)
    assert "web/https" not in rows
    assert {k: v for k, v in rows.items() if k in settings} == {k: v for k, v in settings.items() if k != "web/https"}
    assert [m for m in caplog.messages if TOLD in m] == ([caplog.messages[0]] if told else [])
    with caplog.at_level(logging.INFO, logger="neoaprs.migrationsteps53"):
        opened(path, FixedClock()).close()
    assert sum(TOLD in m for m in caplog.messages) == (1 if told else 0), "once"


async def test_a_page_served_to_the_network_over_plain_http_in_0_42_0_is_reached_by_https_with_the_same_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr("neoaprs.web.server.lan_addresses", lambda: ["192.168.1.20"])
    monkeypatch.setattr("neoaprs.web.secureside.lan_addresses", lambda: ["192.168.1.20"])
    version_52(
        tmp_path / DB_NAME, {"station/call": "OH2GBA", "web/network": "true", "web/key": KEY, "web/https": "false"}
    )
    caplog.set_level(logging.INFO)
    # the real time: the certificates carry dates
    e = Env(tmp_path, web=True, clock=utcnow)
    await e.start()
    assert e.server is not None
    assert e.ctl.config.web_key == KEY, "the same key"
    assert e.server.secure.state.on and e.server.address == "127.0.0.1"
    assert e.server.reach() == [f"https://192.168.1.20:{e.server.secure.port}/", e.server.reach()[1]]
    assert all(url.startswith("https://") for url in e.server.reach())
    assert sum(TOLD in m for m in caplog.messages) == 1
