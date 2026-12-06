"""What a Dummy radio brought goes with it when the radio is switched off or removed, and at start when it was
left behind by an earlier version."""

import logging
from functools import partial

from .app import Services
from .dberror import DbClosed, SqlError
from .message import MessagingError
from .pretendsql import delete_made_up, heard_for_real, made_up_messages, pretend_radios_left
from .radiotype import RadioId
from .radiotypes import TYPES
from .station import Station

log = logging.getLogger("neoaprs.pretend")


def _alone(station: Station, radio: RadioId) -> bool:
    """Whether only the radio ever heard the station, and what it heard was made up."""
    return (
        not station.is_me
        and not station.own
        and set(station.heard_by) == {radio}
        and station.heard_rf == station.heard_rf_gated == station.heard_is == 0
    )


def forget_stations(parts: Services, radio: RadioId, real: bool = False) -> list[str]:
    """Forget the stations only the radio heard with their bulletins, and what it heard of the others unless it was
    `real` before; return the calls forgotten."""
    gone: list[str] = []
    for station in parts.stationbook.stations():
        if radio not in station.heard_by:
            continue
        if _alone(station, radio):
            gone.append(station.call)
            continue
        if real:
            continue
        del station.heard_by[radio]
        station.routes.pop(radio, None)
        parts.stationbook.changed.emit(station)
    for call in gone:
        parts.stationbook.forget(call)
    if gone:
        for record in [r for r in parts.bulletins.records() if r.sender in gone]:
            parts.bulletins.delete(record.sender, record.slot)
    return gone


async def forget_made_up(parts: Services, radio: RadioId) -> None:
    """Forget the stations, tracks, packets and messages of the radio, in memory and in the database. Of a radio that
    was a real one before, what cannot be told from its real past stays: the messages heard on it and what it heard
    of the stations others heard too."""
    db = parts.store.db
    if db is None or not db.is_open:
        forget_stations(parts, radio)
        return
    numbers: list[int] = []
    gone: list[str] = []
    try:
        real = await db.read(partial(heard_for_real, radio=radio))
        gone = forget_stations(parts, radio, real)
        numbers = await db.read(partial(made_up_messages, radio=radio, calls=gone, real=real))
        held = {record.id for record in parts.messaging.records()}
        for number in numbers:
            if number in held:
                try:
                    await parts.messaging.delete(number)
                except MessagingError as e:
                    log.warning("message %d of radio %d could not be removed: %s", number, radio, e)
        await db.write(partial(delete_made_up, radio=radio, calls=gone, messages=numbers, real=real))
    except (SqlError, DbClosed) as e:
        log.warning("what radio %d made up could not be removed from the database: %s", radio, e)
    parts.packetlog.forget_counts()
    parts.aloha.refresh()
    parts.radio_forgotten.emit(radio)
    log.info("forgot what radio %d made up: %d stations, %d messages", radio, len(gone), len(numbers))


async def forget_left_behind(parts: Services) -> None:
    """Forget what the Dummy radios that are off or removed made up and an earlier version kept."""
    db = parts.store.db
    if db is None or not db.is_open:
        return
    dummies = frozenset(rtype.key for rtype in TYPES if rtype.dummy)
    try:
        left = await db.read(partial(pretend_radios_left, types=dummies))
    except (SqlError, DbClosed) as e:
        log.warning("the Dummy radios that left something behind could not be read: %s", e)
        return
    for radio in left:
        await forget_made_up(parts, radio)
