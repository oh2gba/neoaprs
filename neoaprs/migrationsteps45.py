"""Migration 45: one gateway for the station, by its own call.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import logging
import re
import sqlite3

log = logging.getLogger(__name__)

_TRUE45 = ("1", "true", "yes", "on")                    # what a stored true is
_PAIR45 = r"pair/([1-9][0-9]{0,8})/([1-9][0-9]{0,8})/enabled"


def _v45(db: sqlite3.Connection) -> None:
    """The first pair that is on (else the first pair) is kept as the gateway; the rows of every other pair and every
    `pair/*/ssid` row go. The kept pair, when on, has the beacon sent on both its radios that are not removed (radio
    setting `beacon` true). One INFO line in the log says what changed."""
    db.execute("DELETE FROM settings WHERE key GLOB 'pair/*/ssid'")
    pairs = []
    for key, value in db.execute("SELECT key, value FROM settings WHERE key GLOB 'pair/*'").fetchall():
        found = re.fullmatch(_PAIR45, key)
        if found is None or int(found[1]) >= int(found[2]):
            db.execute("DELETE FROM settings WHERE key = ?", (key,))
            continue
        pairs.append(((int(found[1]), int(found[2])), str(value).strip().lower() in _TRUE45, key))
    if not pairs:
        return
    pairs.sort()
    kept = next((pair for pair in pairs if pair[1]), pairs[0])
    for pair in pairs:
        if pair is not kept:
            db.execute("DELETE FROM settings WHERE key = ?", (pair[2],))
    if kept[1]:
        for radio in kept[0]:
            if db.execute("SELECT 1 FROM radio WHERE id = ? AND removed_at IS NULL", (radio,)).fetchone() is None:
                continue
            db.execute("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, 'beacon', 'true') ON CONFLICT(radio_id, key) DO UPDATE SET value = 'true', rev = rev + 1 WHERE value <> 'true'", (radio,))
    log.info("the gateway is between radios %d and %d (%s); %d other pair(s) removed", *kept[0], "on" if kept[1] else "off", len(pairs) - 1)
