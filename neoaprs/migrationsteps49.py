"""Migration 49: Radio only of a station is kept for each radio.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import sqlite3


def _v49(db: sqlite3.Connection) -> None:
    """Radio only is a property of the path, so a station has it on each radio: `station_rf_only` (the station, the radio) in place of `station_pref.rf_only`. A station ticked Radio only so far is Radio only on
    every radio that is not removed. The column `station_pref.rf_only` stays as it was, like the other columns the program no longer reads, and is read no more."""
    db.execute("""CREATE TABLE station_rf_only (
        call TEXT NOT NULL CONSTRAINT station_rf_only_call_present CHECK (call <> ''),
        radio_id INTEGER NOT NULL CONSTRAINT station_rf_only_radio_known REFERENCES radio (id),
        PRIMARY KEY (call, radio_id)
    ) STRICT""")
    db.execute(
        "INSERT INTO station_rf_only (call, radio_id) SELECT p.call, r.id FROM station_pref p, radio r WHERE p.rf_only = 1 AND r.removed_at IS NULL"
    )
