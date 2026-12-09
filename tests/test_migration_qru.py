"""Migration 18 (neoaprs/migrationsteps12to21.py): the QRU group and on-request flag of our objects;
existing objects get no group and the schedule, and the table refuses an impossible group.
"""

import sqlite3
from pathlib import Path

import pytest

from neoaprs.migrations import SCHEMA_VERSION
from neoaprs.store import DB_NAME
from tests.support.clock import FixedClock
from tests.support.migrated import opened, step_back
from tests.test_migration_own import INSERT_OBJECT, OBJECT
from tests.test_migrations import GOLDEN, raw, shape

OLD_INSERT = INSERT_OBJECT


def version_seventeen(path: Path, clock: FixedClock) -> None:
    """A database as version 17 left it, with an object of ours in it."""
    opened(path, clock).close()
    db = raw(path)
    db.execute("DELETE FROM schema_history WHERE version >= 18")
    db.execute("PRAGMA user_version = 17")
    step_back(db, 17)
    db.execute(OLD_INSERT, OBJECT)
    db.close()


@pytest.mark.slow("runs the migrations on database files of old versions")
def test_every_object_there_is_keeps_its_values_and_gets_no_group_and_the_schedule(tmp_path: Path) -> None:
    clock = FixedClock()
    old = tmp_path / "old" / DB_NAME
    old.parent.mkdir()
    version_seventeen(old, clock)
    migrated = opened(old, clock)
    fresh = opened(tmp_path / DB_NAME, clock)
    assert migrated.version() == fresh.version() == SCHEMA_VERSION >= 18
    assert [(r[0], r[1], r[2]) for r in migrated.history()][17:] == [
        (18, "_v18", GOLDEN[18]),
        (19, "_v19", GOLDEN[19]),
        (20, "_v20", GOLDEN[20]),
        (21, "_v21", GOLDEN[21]),
        (22, "_v22", GOLDEN[22]),
        (23, "_v23", GOLDEN[23]),
        (24, "_v24", GOLDEN[24]),
        (25, "_v25", GOLDEN[25]),
        (26, "_v26", GOLDEN[26]),
        (27, "_v27", GOLDEN[27]),
        (28, "_v28", GOLDEN[28]),
        (29, "_v29", GOLDEN[29]),
        (30, "_v30", GOLDEN[30]),
        (31, "_v31", GOLDEN[31]),
        (32, "_v32", GOLDEN[32]),
        (33, "_v33", GOLDEN[33]),
        (34, "_v34", GOLDEN[34]),
        (35, "_v35", GOLDEN[35]),
        (36, "_v36", GOLDEN[36]),
        (37, "_v37", GOLDEN[37]),
        (38, "_v38", GOLDEN[38]),
        (39, "_v39", GOLDEN[39]),
        (40, "_v40", GOLDEN[40]),
        (41, "_v41", GOLDEN[41]),
        (42, "_v42", GOLDEN[42]),
        (43, "_v43", GOLDEN[43]),
        (44, "_v44", GOLDEN[44]),
        (45, "_v45", GOLDEN[45]),
        (46, "_v46", GOLDEN[46]),
        (47, "_v47", GOLDEN[47]),
        (48, "_v48", GOLDEN[48]),
        (49, "_v49", GOLDEN[49]),
        (50, "_v50", GOLDEN[50]),
        (51, "_v51", GOLDEN[51]),
        (52, "_v52", GOLDEN[52]),
        (53, "_v53", GOLDEN[53]),
        (54, "_v54", GOLDEN[54]),
    ]
    assert shape(migrated.db) == shape(fresh.db), (
        "a migrated database has exactly the tables, indexes and checks of a new one"
    )
    assert migrated.db.execute("SELECT name, comment, sent, qru_group, on_request FROM own_object").fetchall() == [
        ("LEADER", "Rescue 1", 2, "", 0)
    ]
    for opened_ in (migrated, fresh):
        opened_.close()


@pytest.mark.parametrize(
    "group, flag, check",
    [
        ("rp70", 0, "own_object_qru_group_form"),
        ("LIFEBOATS", 0, "own_object_qru_group_form"),
        ("R P", 0, "own_object_qru_group_form"),
        ("RP70", 2, "own_object_on_request"),
    ],
)
def test_the_table_refuses_a_group_that_is_not_one_and_a_flag_that_is_not_a_flag(
    tmp_path: Path, group: str, flag: int, check: str
) -> None:
    db = opened(tmp_path / DB_NAME, FixedClock())
    db.db.execute(OLD_INSERT, OBJECT)
    with pytest.raises(sqlite3.IntegrityError, match=check):
        db.db.execute("UPDATE own_object SET qru_group = ?, on_request = ?", (group, flag))
    db.db.execute("UPDATE own_object SET qru_group = 'RP70', on_request = 1")
    db.close()
