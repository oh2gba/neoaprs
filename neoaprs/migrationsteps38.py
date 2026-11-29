"""Migration 38: when each radio last heard a station direct.

A released step is never edited. It reads only the database."""

import sqlite3


def _v38(db: sqlite3.Connection) -> None:
    """`station_radio.direct_at` is the time of the station's last packet on that radio that came direct: not a third-party copy and with no used hop in its path. A row kept before has none, since
    its packets cannot be told apart any more: the radio is chosen as before until the station is heard direct again."""
    form = (
        "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'"
    )
    db.execute(
        f"ALTER TABLE station_radio ADD COLUMN direct_at TEXT CONSTRAINT station_radio_direct_at_form CHECK (direct_at IS NULL OR direct_at GLOB {form})"
    )
