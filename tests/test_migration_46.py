"""Migration 46 (neoaprs/migrationsteps46.py): an object of ours has no path of its own, and a Mercury radio
starts at its Default path. `own_object.path` goes with what it held, a Mercury radio's kept `path` row goes;
everything else is kept, and the file comes out as a fresh one.
"""

import logging
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.ownlog import object_of
from neoaprs.ownsql import object_columns
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migrations import GOLDEN, raw, shape

AT = "2026-12-01T10:00:00.000000Z"
# name, kind, comment, path (the own path of version 45), radios, paused
OBJECTS = [
    ("NET", "object", "Net 21:00", "WIDE1-1,WIDE2-1", "1", 0),
    ("FIELDDAY", "item", "", "DIRECT", "1,2", 1),
    ("HAMFEST", "object", "Sunday", None, "2", 0),
]
RADIOS = [(1, "fm", "kiss"), (2, "hf", "mercury"), (3, "lora", "lora-tcp"), (4, "hf", "dummy-hf")]
# a Mercury radio's path is the beacon's of before, which migration 31 kept on it
PATHS = [(1, "WIDE1-1,WIDE2-2"), (2, "WIDE2-2"), (3, "WIDE1-1"), (4, "DIRECT")]


def version_45(path: Path) -> None:
    """A database at version 45: three objects of ours, two with a path of their own; four radios, each with a path."""
    opened(path, FixedClock()).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 46")
    step_back(db, 45)
    db.execute("PRAGMA user_version = 45")
    db.executemany(
        "INSERT INTO own_object (name, kind, lat, lon, symbol_table, symbol_code, comment, course_deg, speed_kmh, path,"
        " alive, created_at, updated_at, sent, last_sent_at, qru_group, on_request, radios, paused)"
        " VALUES (?, ?, 60.1, 24.9, '/', '/', ?, NULL, NULL, ?, 1, ?, ?, 2, ?, '', 0, ?, ?)",
        [
            (name, kind, comment, own, AT, AT, AT, radios, paused)
            for name, kind, comment, own, radios, paused in OBJECTS
        ],
    )
    db.execute("DELETE FROM radio_setting")
    db.execute("DELETE FROM radio")
    db.executemany(
        "INSERT INTO radio (id, kind, type, name, enabled, position) VALUES (?, ?, ?, '', 1, ?)",
        [(id, kind, type, id) for id, kind, type in RADIOS],
    )
    db.executemany("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, 'path', ?)", PATHS)
    db.close()


def test_an_objects_own_path_goes_and_the_rest_of_it_stays(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    path = tmp_path / DB_NAME
    version_45(path)
    with caplog.at_level(logging.INFO):
        migrated = opened(path, FixedClock())
    fresh = opened(tmp_path / "fresh.sqlite", FixedClock())
    assert migrated.version() == SCHEMA_VERSION and [(r[0], r[1], r[2]) for r in migrated.history()][45] == (
        46,
        "_v46",
        GOLDEN[46],
    )
    assert shape(migrated.db) == shape(fresh.db), "the file has exactly the tables and checks of a new one"
    columns = [str(r[1]) for r in migrated.db.execute("PRAGMA table_info(own_object)")]
    assert "path" not in columns
    rows = migrated.db.execute(f"SELECT {', '.join(object_columns())} FROM own_object ORDER BY name").fetchall()
    objects = {obj.name: obj for obj in map(object_of, rows)}
    assert [
        (o.name, o.kind, o.comment, o.radios, o.paused, o.sent) for o in sorted(objects.values(), key=lambda o: o.name)
    ] == [
        ("FIELDDAY", "item", "", (1, 2), True, 2),
        ("HAMFEST", "object", "Sunday", (2,), False, 2),
        ("NET", "object", "Net 21:00", (1,), False, 2),
    ]
    assert "2 object(s) of ours had a path of their own" in caplog.text
    assert migrated.db.execute(
        "SELECT radio_id, value FROM radio_setting WHERE key = 'path' ORDER BY radio_id"
    ).fetchall() == [
        (1, "WIDE1-1,WIDE2-2"),
        (3, "WIDE1-1"),
    ], "Packet and LoRa keep theirs"
    assert "the path kept on 2 Mercury radio(s)" in caplog.text
    migrated.close()
    fresh.close()
