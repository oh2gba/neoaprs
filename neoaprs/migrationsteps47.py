"""Migration 47: an e-mail goes out on one way, the Internet is a way to choose.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import logging
import sqlite3

log = logging.getLogger(__name__)


def _v47(db: sqlite3.Connection) -> None:
    """Where Send what I hear (`igate/gate`) is on and no way is chosen for e-mail (no `email/radio` row, or an empty one), the choice is the Internet ("0"): until now the Internet carried the e-mail
    and the messages to the other internet services there, and goes on doing so. A radio that is chosen is kept. One INFO line in the log says it."""
    gate = db.execute("SELECT value FROM settings WHERE key = 'igate/gate'").fetchone()
    if gate is None or str(gate[0]).strip().lower() not in ("1", "true", "yes", "on"):
        return
    row = db.execute("SELECT value FROM settings WHERE key = 'email/radio'").fetchone()
    if row is None:
        db.execute("INSERT INTO settings (key, value) VALUES ('email/radio', '0')")
    elif str(row[0]).strip() == "":
        db.execute("UPDATE settings SET value = '0', rev = rev + 1 WHERE key = 'email/radio'")
    else:
        return
    log.info("Send what I hear is on and no way was chosen for e-mail: e-mail goes over the Internet, as it did")
