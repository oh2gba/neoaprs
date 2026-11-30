"""Migration 41: the HF dial the version page named is no longer kept.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import logging
import sqlite3

log = logging.getLogger(__name__)


def _v41(db: sqlite3.Connection) -> None:
    """`update/hf_dial` held the one dial the version page named before the project's list of frequencies (`update/frequencies`) existed; the box shows that list, else the one built in, and nothing reads
    the row: it is deleted. One INFO line in the log says it."""
    if db.execute("DELETE FROM settings WHERE key = 'update/hf_dial'").rowcount:
        log.info("the HF dial kept from the version page is dropped: the suggested frequencies are the project's list, else the built-in one")
