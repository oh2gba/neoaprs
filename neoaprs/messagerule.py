"""The radio a message of ours to a station goes out on (plan rule 3.2). No I/O.

Order: the only sender, the operator's choice, the radio the station's latest message to us came on
(within the reply window), the radios that heard it direct, those that heard it at all, else the first sender.
"""

from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timedelta

from .policy import MESSAGE_RADIO_RECENT_HOURS
from .radiospec import NOT_HEARD, RadioHeard, RadioId, RadioSpec, in_force_choice, senders, unheard_radio
from .radiotype import LOCAL_KINDS

RECENT = timedelta(hours=MESSAGE_RADIO_RECENT_HOURS)
# a reply goes on the radio the station's message came in on for this long after it
REPLY_WINDOW_SEC = 1800

Entry = tuple[int, RadioSpec, RadioHeard]


def message_radio(
    choice: RadioId | None,
    heard: Mapping[RadioId, RadioHeard],
    specs: Iterable[RadioSpec],
    now: datetime,
    reply: tuple[RadioId | None, datetime | None] = (None, None),
) -> RadioId | None:
    """Return the id of the radio the message goes out on; None if no enabled radio can send.

    `reply` is the radio the station's latest message to us came on direct, and when."""
    pool = list(specs)
    on = senders(pool)
    # one radio that sends: that one; else the operator's choice while it names one
    if (picked := in_force_choice(choice, on)) is not None:
        return picked
    heard_on = [
        (order, spec, found) for order, spec in enumerate(on) if (found := heard.get(spec.id, NOT_HEARD)).count > 0
    ]
    if not heard_on:
        return unheard_radio(pool)
    direct = [entry for entry in heard_on if entry[2].direct_at is not None]
    if direct:
        replied, at = reply
        if replied is not None and at is not None and now - at <= timedelta(seconds=REPLY_WINDOW_SEC):
            if any(entry[1].id == replied for entry in direct):
                return replied
        return _recent_first(direct, now, _direct_at)
    return _recent_first(heard_on, now, _last_at)


def _direct_at(found: RadioHeard) -> datetime | None:
    return found.direct_at


def _last_at(found: RadioHeard) -> datetime | None:
    return found.last_at


def _recent_first(entries: list[Entry], now: datetime, at: Callable[[RadioHeard], datetime | None]) -> RadioId:
    """Return among the radios that heard the station within RECENT a local one, else the latest."""
    recent = [entry for entry in entries if (when := at(entry[2])) is not None and when >= now - RECENT]
    local = [entry for entry in recent if entry[1].kind in LOCAL_KINDS]
    return _latest(local or recent or entries, at)


def _latest(entries: list[Entry], at: Callable[[RadioHeard], datetime | None]) -> RadioId:
    """Return the radio that heard the station last; ties go to a local kind, then position."""

    def when(entry: Entry) -> tuple[float, bool, int]:
        order, spec, found = entry
        time = at(found)
        return (float("-inf") if time is None else time.timestamp(), spec.kind in LOCAL_KINDS, -order)

    return max(entries, key=when)[1].id


def on_present_band(
    heard: Mapping[RadioId, RadioHeard], since: Callable[[RadioId], datetime | None]
) -> dict[RadioId, RadioHeard]:
    """Return what each radio heard of a station on the band it is on now: what a radio heard before its dial
    changed band (`since`) was heard on another band, and counts as not heard on it."""
    return {
        radio: found
        for radio, found in heard.items()
        if (at := since(radio)) is None or (found.last_at is not None and found.last_at >= at)
    }


def stood_in(
    radio: RadioId,
    choice: RadioId | None,
    heard: Mapping[RadioId, RadioHeard],
    known_since: datetime | None,
    taken_at: datetime,
) -> bool:
    """Return whether the radio only stood in for the station's own radio, which was off."""
    if choice == radio or heard.get(radio, NOT_HEARD).count > 0 or known_since is None or known_since > taken_at:
        return False
    return any(found.count > 0 for id, found in heard.items() if id != radio)
