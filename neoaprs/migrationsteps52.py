"""Migration 52: each radio has its own antenna (power, height, gain, direction) for the PHG of its beacon.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import logging
import sqlite3

log = logging.getLogger(__name__)

# (the station's setting of before, the radio's own key it becomes)
_MOVES52 = (
    ("beacon/power_w", "power_w"),
    ("beacon/antenna_height_m", "antenna_height_m"),
    ("beacon/antenna_gain_db", "antenna_gain_db"),
    ("beacon/antenna_direction", "antenna_direction"),
)


def _v52(db: sqlite3.Connection) -> None:
    """The station's one antenna (`beacon/power_w`, `beacon/antenna_height_m`, `beacon/antenna_gain_db`,
    `beacon/antenna_direction`) becomes the own (`power_w` ...) of every radio that is there (not removed), of any
    type, so that each radio's beacon, and the iGate's position, carry the figures they carried before; a radio that
    already has a row keeps it. The station's rows are deleted (with no radio the figures go). A value the settings
    did not take is copied as it is: the radio's settings leave it out as they left it out before, with its default.
    One INFO line in the log says how many radios were given a power."""
    radios = [int(row[0]) for row in db.execute("SELECT id FROM radio WHERE removed_at IS NULL ORDER BY id")]
    powered = 0
    for old, new in _MOVES52:
        row = db.execute("SELECT value FROM settings WHERE key = ?", (old,)).fetchone()
        if row is None:
            continue
        for radio in radios:
            written = db.execute(
                "INSERT OR IGNORE INTO radio_setting (radio_id, key, value) VALUES (?, ?, ?)", (radio, new, str(row[0]))
            ).rowcount
            if new == "power_w" and str(row[0]).strip() != "":
                powered += written
        db.execute("DELETE FROM settings WHERE key = ?", (old,))
    if powered:
        log.info("the antenna of the station is now that of %d radio(s)", powered)
