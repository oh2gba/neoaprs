"""Migration 54: AISStream closes, so ships from it come from Open Waters, which needs no key.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import sqlite3


def _v54(db: sqlite3.Connection) -> None:
    """A `map/ships` of `aisstream` becomes `openwaters`, and the row `map/ships_key` is deleted."""
    db.execute("UPDATE settings SET value = 'openwaters' WHERE key = 'map/ships' AND value = 'aisstream'")
    db.execute("DELETE FROM settings WHERE key = 'map/ships_key'")
