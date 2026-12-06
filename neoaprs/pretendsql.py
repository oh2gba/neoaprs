"""The statements that forget what a Dummy radio brought: its packets, stations, weather and messages."""

import sqlite3
from collections.abc import Collection


# a message of ours whose attempts, if any, all went on the radio
_ON_THE_RADIO = "NOT EXISTS (SELECT 1 FROM message_attempt a WHERE a.message_id = m.id AND a.radio IS NOT ?2)"


def heard_for_real(db: sqlite3.Connection, radio: int) -> bool:
    """Whether the radio carried packets that were not made up: it was a real radio before it became a Dummy."""
    return bool(
        db.execute("SELECT EXISTS (SELECT 1 FROM packet WHERE radio = ? AND via != 'dummy')", (radio,)).fetchone()[0]
    )


def made_up_messages(db: sqlite3.Connection, radio: int, calls: Collection[str], real: bool = False) -> list[int]:
    """Return the numbers of the messages heard on the radio (none when it was `real` before) and of those to and
    from the stations forgotten on it."""
    found = set() if real else {int(row[0]) for row in db.execute("SELECT id FROM message WHERE radio = ?", (radio,))}
    for call in calls:
        found.update(
            int(row[0])
            for row in db.execute(
                f"SELECT m.id FROM message m WHERE (m.to_call = ?1 OR m.from_call = ?1) AND (m.radio = ?2 OR (m.radio IS NULL AND {_ON_THE_RADIO}))",
                (call, radio),
            )
        )
    return sorted(found)


def delete_made_up(
    db: sqlite3.Connection, radio: int, calls: Collection[str], messages: Collection[int], real: bool = False
) -> None:
    """Delete the messages, the packets the radio made up, what it heard of the stations (where it was not `real`
    before), and the stations only it heard with their weather."""
    numbers = [(number,) for number in messages]
    db.executemany("DELETE FROM message_hop WHERE message_id = ?", numbers)
    db.executemany("DELETE FROM message_attempt WHERE message_id = ?", numbers)
    db.executemany("DELETE FROM message WHERE id = ?", numbers)
    gone = [(call,) for call in calls]
    if real:
        db.execute("DELETE FROM packet WHERE radio = ? AND via = 'dummy'", (radio,))
        for table in ("station_radio", "station_path"):
            db.executemany(f"DELETE FROM {table} WHERE radio_id = ? AND call = ?", [(radio, call) for call in calls])
    else:
        db.execute("DELETE FROM packet WHERE radio = ?", (radio,))
        db.execute("DELETE FROM station_radio WHERE radio_id = ?", (radio,))
        db.execute("DELETE FROM station_path WHERE radio_id = ?", (radio,))
    db.executemany("DELETE FROM station WHERE call = ?", gone)
    db.executemany("DELETE FROM weather WHERE station = ?", gone)


def pretend_radios_left(db: sqlite3.Connection, types: Collection[str]) -> list[int]:
    """Return the ids of the radios of these types that are off or removed and still have packets, stations
    or messages."""
    off = [
        int(row[0])
        for row in db.execute("SELECT id, type FROM radio WHERE enabled = 0 OR removed_at IS NOT NULL ORDER BY id")
        if str(row[1]) in types
    ]
    return [
        radio
        for radio in off
        if db.execute(
            "SELECT EXISTS (SELECT 1 FROM packet WHERE radio = ?1) OR EXISTS (SELECT 1 FROM station_radio WHERE radio_id = ?1) "
            "OR EXISTS (SELECT 1 FROM message WHERE radio = ?1)",
            (radio,),
        ).fetchone()[0]
    ]
