"""Migration 53: other devices open the page over https only, so its switch `web/https` goes.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import logging
import sqlite3

log = logging.getLogger(__name__)


def _v53(db: sqlite3.Connection) -> None:
    """The row `web/https` is deleted. When the page was served to the network without it, one INFO line in the
    log says that other devices now open it over https, on the port after the page's own, with the same key."""
    https = db.execute("SELECT value FROM settings WHERE key = 'web/https'").fetchone()
    network = db.execute("SELECT value FROM settings WHERE key = 'web/network'").fetchone()
    db.execute("DELETE FROM settings WHERE key = 'web/https'")
    if network is not None and str(network[0]) == "true" and (https is None or str(https[0]) != "true"):
        log.info(
            "other devices now open the page over https only, on the port after the page's own, with the same access "
            "key; its plain http address answers on this computer alone"
        )
