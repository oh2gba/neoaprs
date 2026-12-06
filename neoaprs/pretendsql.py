"""The statements that forget what a Dummy radio brought: its packets, stations, weather and messages."""

import sqlite3
from collections.abc import Collection


def made_up_messages(db: sqlite3.Connection, radio: int, calls: Collection[str]) -> list[int]:
    """Return the numbers of the messages heard on the radio and of those to and from the stations forgotten."""
    found = {int(row[0]) for row in db.execute("SELECT id FROM message WHERE radio = ?", (radio,))}
    for call in calls:
        found.update(
            int(row[0]) for row in db.execute("SELECT id FROM message WHERE to_call = ?1 OR from_call = ?1", (call,))
        )
    return sorted(found)


def delete_made_up(db: sqlite3.Connection, radio: int, calls: Collection[str], messages: Collection[int]) -> None:
    """Delete the messages, the packets the radio carried, what it heard of the stations, and the stations
    only it heard with their weather."""
    numbers = [(number,) for number in messages]
    db.executemany("DELETE FROM message_hop WHERE message_id = ?", numbers)
    db.executemany("DELETE FROM message_attempt WHERE message_id = ?", numbers)
    db.executemany("DELETE FROM message WHERE id = ?", numbers)
    db.execute("DELETE FROM packet WHERE radio = ?", (radio,))
    db.execute("DELETE FROM station_radio WHERE radio_id = ?", (radio,))
    db.execute("DELETE FROM station_path WHERE radio_id = ?", (radio,))
    gone = [(call,) for call in calls]
    db.executemany("DELETE FROM station WHERE call = ?", gone)
    db.executemany("DELETE FROM weather WHERE station = ?", gone)
