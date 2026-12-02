"""Migration 46: the path is set on each radio, a Mercury radio's too; an object of ours has none of its own.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import logging
import sqlite3

log = logging.getLogger(__name__)


def _v46(db: sqlite3.Connection) -> None:
    """`own_object.path` goes, with every object's own path in it: an object goes by the path of each radio it goes out on. A `path` row of a radio of the kind hf
    (Mercury), which had no path until now and kept the beacon's of before in case it got one, is deleted: every Mercury radio starts at its Default. One INFO line
    in the log for each that held anything."""
    objects = db.execute("SELECT count(*) FROM own_object WHERE path IS NOT NULL").fetchone()[0]
    db.execute("ALTER TABLE own_object DROP COLUMN path")
    radios = db.execute("DELETE FROM radio_setting WHERE key = 'path' AND radio_id IN (SELECT id FROM radio WHERE kind = 'hf')").rowcount
    if objects:
        log.info("%d object(s) of ours had a path of their own: each goes by its radios' paths now", objects)
    if radios:
        log.info("the path kept on %d Mercury radio(s) from before they had one is gone: each goes by its Default", radios)
