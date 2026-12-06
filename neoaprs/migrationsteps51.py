"""Migration 51: the people who may mail the station are kept with the station.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import sqlite3


def _v51(db: sqlite3.Connection) -> None:
    """The e-mail gateway's shortcuts (a name and the address it stands for) were kept by each browser; now the station keeps them in `email_person`, so that every page shows the same list. `since` is the id of the
    message that told the gateway (0 for a person a browser handed over), `added` whether the gateway answered "name added." to it."""
    db.execute("""CREATE TABLE email_person (
        name TEXT NOT NULL PRIMARY KEY COLLATE NOCASE CONSTRAINT email_person_name_present CHECK (name <> ''),
        address TEXT NOT NULL CONSTRAINT email_person_address_present CHECK (address <> ''),
        since INTEGER NOT NULL CONSTRAINT email_person_since_known CHECK (since >= 0),
        added INTEGER NOT NULL CONSTRAINT email_person_added_flag CHECK (added IN (0, 1))
    ) STRICT""")
