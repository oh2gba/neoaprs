"""Migration 43: an object of ours can be paused.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import sqlite3


def _v43(db: sqlite3.Connection) -> None:
    """`own_object.paused`: 1 while the operator has paused the object, which is then kept but not sent; every row starts at 0."""
    db.execute(
        "ALTER TABLE own_object ADD COLUMN paused INTEGER NOT NULL DEFAULT 0 CONSTRAINT own_object_paused CHECK (paused IN (0, 1))"
    )
