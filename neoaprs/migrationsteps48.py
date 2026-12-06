"""Migration 48: a packet heard on the Mercury radio with calls of its path dropped to fit says so.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import sqlite3


def _v48(db: sqlite3.Connection) -> None:
    """`packet.path_cut`: 1 for a packet whose path was shortened on the Mercury radio to make its frame fit (calls already used were dropped), else 0; every packet kept so far
    is 0."""
    db.execute(
        "ALTER TABLE packet ADD COLUMN path_cut INTEGER NOT NULL DEFAULT 0 CONSTRAINT packet_path_cut CHECK (path_cut IN (0, 1))"
    )
