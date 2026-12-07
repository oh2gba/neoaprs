"""The database of every release, made by that release's own code (scripts/make-release-db), opened
by today's: each is migrated and keeps what was put in, as the manifest says it was put in."""

import hashlib
import json
import lzma
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

import pytest

from neoaprs import VERSION
from neoaprs.bulletinlog import BulletinLog
from neoaprs.config import KEYS
from neoaprs.messagelog import MessageLog
from neoaprs.migrations import SCHEMA_VERSION, open_database
from neoaprs.ownlog import OwnLog
from neoaprs.radiospec import live
from neoaprs.store import DB_NAME
from tests.support.storedb import sql, store_at

ROOT = Path(__file__).resolve().parent.parent
RELEASES = ROOT / "tests" / "fixtures" / "releases"
MANIFEST: dict[str, dict[str, Any]] = json.loads((RELEASES / "manifest.json").read_text(encoding="utf-8"))
SMALL = [name for name in MANIFEST if not name.startswith("large-")]
LARGE = [name for name in MANIFEST if name.startswith("large-")]
# The settings a migration takes away for good (migration 12, neoaprs/migrationsteps12to21.py):
# fixed numbers since, not settings
TAKEN_AWAY = {"messages/attempts", "log/keep_days", "map/hide_after_min"}
# The station's settings that became each radio's own (migration 52), by the radio's key
TO_RADIOS = {
    "beacon/power_w": "power_w",
    "beacon/antenna_height_m": "antenna_height_m",
    "beacon/antenna_gain_db": "antenna_gain_db",
    "beacon/antenna_direction": "antenna_direction",
}
# The large database's whole opening, its migration included, on this machine (measured: see
# docs/development.md); the app waits 60 s for the page, which is the limit on a shared CI runner
LARGE_OPEN_SEC = 60.0 if os.environ.get("CI") else 20.0


def unpacked(name: str, folder: Path) -> Path:
    row = MANIFEST[name]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / DB_NAME
    path.write_bytes(lzma.decompress((RELEASES / row["file"]).read_bytes()))
    return path


def version_of(tag: str) -> tuple[int, ...]:
    return tuple(int(n) for n in tag.removeprefix("large-").lstrip("v").split("."))


def released() -> list[str]:
    """The releases CHANGELOG.md names, before this version."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    names = re.findall(r"^## (\d+\.\d+\.\d+)\b", text, flags=re.MULTILINE)
    return [f"v{n}" for n in names if version_of(n) < version_of(VERSION) or n == VERSION]


def test_every_release_before_this_version_has_its_database_and_each_file_is_the_manifests() -> None:
    missing = [tag for tag in released() if tag not in MANIFEST and version_of(tag) < version_of(VERSION)]
    assert not missing, f"scripts/make-release-db {' '.join(missing)} (docs/MAINTAINING.md)"
    for name, row in MANIFEST.items():
        assert hashlib.sha256((RELEASES / row["file"]).read_bytes()).hexdigest() == row["sha256"], name
    assert sum((RELEASES / row["file"]).stat().st_size for row in MANIFEST.values()) < 5 * 1024 * 1024


@pytest.mark.parametrize("tag", SMALL)
async def test_a_releases_database_is_migrated_and_keeps_its_settings_radios_stations_messages_and_bulletins(
    tag: str, tmp_path: Path
) -> None:
    row = MANIFEST[tag]
    path = unpacked(tag, tmp_path)
    store = await store_at(path)
    assert store.db is not None
    assert (await sql(store, "PRAGMA user_version"))[0][0] == SCHEMA_VERSION

    settings = await store.settings()
    radios = {r.id: r for r in await store.radios()}
    for key, value in row["settings"].items():
        if key in TAKEN_AWAY:
            assert key not in KEYS, f"{key} is a setting again: it should be kept"
            continue
        if key in TO_RADIOS:
            assert key not in settings, f"{tag}: {key} is still the station's"
            for radio in live(radios.values()):
                assert radio.settings.get(TO_RADIOS[key]) == value, f"{tag}: radio {radio.id}'s {TO_RADIOS[key]}"
            continue
        assert settings.get(key) == value, f"{tag}: {key} is {settings.get(key)!r}, was {value!r}"

    assert sorted(radios) == [r["id"] for r in row["radios"]], f"{tag}: the radios {sorted(radios)}"
    for put in row["radios"]:
        radio = radios[put["id"]]
        assert (radio.kind, radio.type, radio.enabled, radio.name) == (
            put["kind"],
            put["type"],
            put["enabled"],
            put["name"],
        ), f"{tag}: radio {put['id']} is {radio}"
        for key, value in put.get("settings", {}).items():
            assert radio.settings.get(key) == value, f"{tag}: radio {put['id']}'s {key}"
    assert radios[1].settings.get("path") == row["radio_1_path"], f"{tag}: radio 1's path {radios[1].settings}"

    calls = {r[0] for r in await sql(store, "SELECT call FROM station")}
    assert set(row["stations"]) <= calls, f"{tag}: stations gone: {set(row['stations']) - calls}"
    assert (await sql(store, "SELECT count(*) FROM packet"))[0][0] == row["packets"]

    messages = await MessageLog(store.db).recent(100)
    for put in row["messages"]:
        found = [m for m in messages if m.text == put["text"]]
        assert len(found) == 1, f"{tag}: the message {put['text']!r}: {found}"
        kept = found[0]
        assert (kept.from_call if put["state"] == "received" else kept.to_call) == (
            put["from"] if put["state"] == "received" else put["to"]
        )
        assert kept.state == put["state"], f"{tag}: {put['text']!r} is {kept.state}"
        if "attempts" in put:
            assert kept.attempts == put["attempts"], f"{tag}: {put['text']!r} has {kept.attempts} attempts"
        if "msg_id" in put:
            assert kept.msg_id == put["msg_id"]

    bulletins = await BulletinLog(store.db).all()
    for put in row["bulletins"]:
        assert any((b.sender, b.slot, b.text) == (put["from"], put["slot"], put["text"]) for b in bulletins), (
            f"{tag}: the bulletin heard {put}: {bulletins}"
        )
    own = OwnLog(store.db)
    if "own_bulletin" in row:
        assert any(b.text == row["own_bulletin"]["text"] for b in await own.bulletins()), f"{tag}: our bulletin"
    if "own_object" in row:
        put = row["own_object"]
        objects = {o.name: o for o in await own.objects()}
        assert put["name"] in objects and objects[put["name"]].comment == put["comment"], f"{tag}: our object"
        assert not objects[put["name"]].paused, f"{tag}: an object of before the pause is not paused"
        assert (objects[put["name"]].lat, objects[put["name"]].lon) == pytest.approx((put["lat"], put["lon"]))


def test_a_database_of_a_newer_neoaprs_is_refused_and_left_as_it_was(tmp_path: Path) -> None:
    path = unpacked(SMALL[-1], tmp_path)
    db = sqlite3.connect(path)
    db.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    db.close()
    before = path.read_bytes()
    opened, why = open_database(path)
    assert opened is None and "made by a newer NeoAPRS than this one" in why
    assert path.read_bytes() == before and not (tmp_path / "backup").exists()


@pytest.mark.slow("opens and migrates a database of some 50,000 packets")
@pytest.mark.parametrize("name", LARGE)
def test_the_large_database_opens_within_its_time_and_keeps_its_packets(name: str, tmp_path: Path) -> None:
    row = MANIFEST[name]
    path = unpacked(name, tmp_path)
    began = time.monotonic()
    db, why = open_database(path)
    took = time.monotonic() - began
    assert db is not None, why
    try:
        assert db.execute("SELECT count(*) FROM packet").fetchone()[0] == row["packets"] >= 50_000
        assert {r[0] for r in db.execute("SELECT call FROM station")} >= set(row["stations"])
    finally:
        db.close()
    assert took < LARGE_OPEN_SEC, f"{took:.1f} s"
