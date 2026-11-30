"""Migration 39: a radio's digipeater is a choice (Disabled, Fill-in, Wide), no longer a tick.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import logging
import sqlite3

log = logging.getLogger(__name__)

_KEY39 = "digipeat"
_TRUE39 = ("1", "true", "yes", "on")                    # what a stored true is
_CHOICES39 = ("off", "fillin", "wide")


def _v39(db: sqlite3.Connection) -> None:
    """A radio's `digipeat` row that was true becomes `fillin`, the rule the tick stood for; any other word (false, or one the tick read as its default, false) becomes `off`. A radio without a row keeps
    none, which is `off`; a row that already holds one of the choices is left as it is. One INFO line in the log says how many radios repeat."""
    rows = db.execute("SELECT radio_id, value FROM radio_setting WHERE key = ?", (_KEY39,)).fetchall()
    filled = 0
    for radio, value in rows:
        word = str(value).strip().lower()
        if word in _CHOICES39:
            continue
        new = "fillin" if word in _TRUE39 else "off"
        filled += new == "fillin"
        db.execute("UPDATE radio_setting SET value = ?, rev = rev + 1 WHERE radio_id = ? AND key = ?", (new, radio, _KEY39))
    if filled:
        log.info("the digipeater of %d radio(s) is Fill-in, as its tick was", filled)
