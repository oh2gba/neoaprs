"""The version an installation was updated from (services/updatecheck.py `note_run`): noted at each start, kept
across restarts of the same version, and said in the page's hello, so What's new shows every version since."""

import json
import lzma
from pathlib import Path

import pytest

from neoaprs import VERSION
from neoaprs.cli.dbcmd import daemon_state
from neoaprs.config import DEFAULTS, RAN_VERSION, UPDATED_FROM
from neoaprs.migrations import open_database
from neoaprs.services.updatecheck import UpdateCheck
from neoaprs.store import DB_NAME, Store
from tests.support.env import Env, remember_stop
from tests.support.storedb import store_at

RELEASES = Path(__file__).resolve().parent / "fixtures" / "releases"


async def never(*_: object) -> None:
    return None


def check(version: str, memory: Store | None) -> UpdateCheck:
    service = UpdateCheck(lambda: DEFAULTS, version, "linux", never, environ={}, memory=memory)
    remember_stop(service.stop)
    return service


async def ran(version: str, memory: Store | None) -> str:
    service = check(version, memory)
    await service.note_run()
    return service.updated_from


async def store_of_0_42_2(folder: Path) -> Store:
    """The database 0.42.2 left behind, migrated as the daemon opens it."""
    manifest = json.loads((RELEASES / "manifest.json").read_text(encoding="utf-8"))
    path = folder / DB_NAME
    path.write_bytes(lzma.decompress((RELEASES / manifest["v0.42.2"]["file"]).read_bytes()))
    db, why = open_database(path)
    assert db is not None, why
    db.close()
    return await store_at(path)


async def test_an_update_from_0_42_2_knows_no_older_version_and_the_next_update_knows_this_one(tmp_path: Path) -> None:
    store = await store_of_0_42_2(tmp_path)
    assert await store.setting(RAN_VERSION) is None
    assert await ran("0.43.0", store) == "", "0.42.2 noted nothing"
    assert (await store.setting(RAN_VERSION), await store.setting(UPDATED_FROM)) == ("0.43.0", None), "no empty row"
    assert await ran("0.43.0", store) == ""
    assert await ran("0.45.0", store) == "0.43.0", "updated across two versions"
    assert await ran("0.45.0", store) == "0.43.0", "kept while the same version starts again"
    assert (await store.setting(RAN_VERSION), await store.setting(UPDATED_FROM)) == ("0.45.0", "0.43.0")


@pytest.mark.parametrize("before", ["0.46.0", "nonsense", ""])
async def test_a_copy_put_back_or_a_row_that_is_no_older_version_gives_none(tmp_path: Path, before: str) -> None:
    store = await store_at(tmp_path / DB_NAME)
    assert await store.put_settings({RAN_VERSION: before, UPDATED_FROM: "0.40.0"})
    assert await ran("0.45.0", store) == ""
    assert await store.setting(RAN_VERSION) == "0.45.0"
    assert await ran("0.45.0", store) == "", "the older version noted before is not taken up again"


async def test_without_a_database_nothing_is_noted() -> None:
    assert await ran("0.45.0", None) == ""


def test_the_rows_are_the_daemons_own_not_settings() -> None:
    assert daemon_state(RAN_VERSION) and daemon_state(UPDATED_FROM)


async def test_the_hello_says_the_version_this_was_updated_from(tmp_path: Path) -> None:
    e = Env(tmp_path, web=True, settings={RAN_VERSION: "0.0.1"})
    await e.start()
    page = await e.ws()
    hello = await page.expect("hello")
    assert (hello["version"], hello["updated_from"]) == (VERSION, "0.0.1")
    assert await e.ctl.store.setting(RAN_VERSION) == VERSION
    await e.stop()
