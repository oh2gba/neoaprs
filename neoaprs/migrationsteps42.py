"""Migration 42: a station's digipeater kind as it was heard to work, and whether it runs NeoAPRS.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import sqlite3


def _v42(db: sqlite3.Connection) -> None:
    """`station.digi_heard`: what the station was heard to do as a digipeater, `fillin` (only ever seen taking WIDE1-1) or `wide` (seen taking a WIDEn-N
    of 2 or more); null for a station never heard as one. `station.neo`: 1 when its newest packet carried NeoAPRS's destination call. Every row starts null and 0."""
    db.execute("ALTER TABLE station ADD COLUMN digi_heard TEXT CONSTRAINT station_digi_heard CHECK (digi_heard IN ('fillin', 'wide'))")
    db.execute("ALTER TABLE station ADD COLUMN neo INTEGER NOT NULL DEFAULT 0 CONSTRAINT station_neo CHECK (neo IN (0, 1))")
