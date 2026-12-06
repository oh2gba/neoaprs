"""The people who may mail the station (table email_person): the e-mail gateway's shortcut name, the address it
stands for, the id of the message that told the gateway and whether the gateway answered."""

import sqlite3

from .dberror import Row, rows


def all_people(db: sqlite3.Connection) -> list[Row]:
    return rows(db.execute("SELECT name, address, since, added FROM email_person ORDER BY name"))


def save_person(db: sqlite3.Connection, name: str, address: str, since: int, added: bool) -> None:
    db.execute("DELETE FROM email_person WHERE name = ?", (name,))
    db.execute(
        "INSERT INTO email_person (name, address, since, added) VALUES (?, ?, ?, ?)", (name, address, since, int(added))
    )


def confirm_person(db: sqlite3.Connection, name: str) -> None:
    db.execute("UPDATE email_person SET added = 1 WHERE name = ?", (name,))


def delete_person(db: sqlite3.Connection, name: str) -> None:
    db.execute("DELETE FROM email_person WHERE name = ?", (name,))
