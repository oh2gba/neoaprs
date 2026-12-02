"""Recently passed messages, so an ack heard on the far radio goes back once, and the ack that went
back, so a further copy of its message is answered with it; the way each station's passed packet
came, so an answer to it goes back the same way; and the way each message went, so its copies follow.
Each holds only while the radio the packet came on is still on the band it came on (station.BandSince)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from neoaprs import ax25
from neoaprs.packet import Message, Packet
from neoaprs.radiotype import RadioId
from neoaprs.services.passlimits import source_name

PASS_BACK_SEC = 600.0  # longer than our own retry schedule of about 6 minutes
PASSED_KEEP_MAX = 200  # the oldest go first
WAYS_KEEP_MAX = 200  # the oldest go first
Since = Callable[[RadioId], datetime | None]


def always(radio: RadioId) -> datetime | None:
    return None


def _before(at: datetime, radio: RadioId, since: Since) -> bool:
    """Whether `at` is before the radio came onto the band it is on."""
    return (back := since(radio)) is not None and at < back


@dataclass(frozen=True)
class Passed:
    """A message passed from radio `heard_on` to radio `sent_on` at `at`, with its text."""

    source: str
    addressee: str
    msg_id: str
    heard_on: RadioId
    sent_on: RadioId
    at: datetime
    text: str


def _key(source: str, addressee: str, msg_id: str) -> tuple[str, str, str]:
    return source_name(source), source_name(addressee), msg_id


class PassedMessages:
    """Passed messages by (source, addressee, id), oldest first, at most PASSED_KEEP_MAX."""

    def __init__(self) -> None:
        self._passed: dict[tuple[str, str, str], Passed] = {}

    def note(self, passed: Passed) -> None:
        """Record a passed message; passing the same message again replaces the entry."""
        key = _key(passed.source, passed.addressee, passed.msg_id)
        self._passed.pop(key, None)
        self._passed[key] = passed
        while len(self._passed) > PASSED_KEEP_MAX:
            del self._passed[next(iter(self._passed))]

    def answer(
        self,
        sender: str,
        addressee: str,
        msg_id: str,
        heard_on: RadioId,
        now: datetime,
        take: bool = True,
        since: Since = always,
    ) -> Passed | None:
        """Return the passed message an ack or rej answers (sent on `heard_on`), or None.

        With `take` the entry is removed; otherwise `forget` removes it."""
        key = _key(addressee, sender, msg_id)
        passed = self._passed.get(key)
        if passed is None:
            return None
        if (now - passed.at).total_seconds() >= PASS_BACK_SEC or _before(passed.at, passed.heard_on, since):
            del self._passed[key]
            return None
        if passed.sent_on != heard_on:
            return None
        if take:
            del self._passed[key]
        return passed

    def forget(self, passed: Passed) -> None:
        """Remove the entry once its ack has gone back, so a further copy answers nothing."""
        self._passed.pop(_key(passed.source, passed.addressee, passed.msg_id), None)


@dataclass(frozen=True)
class Answer:
    """The ack or rej of a passed message as it went back on radio `sent_on` at `at`; `text` is the
    message's own, so that another message that reuses the id is not taken for a copy."""

    sent_on: RadioId
    frame: ax25.Frame
    raw: bytes
    packet: Packet
    was: str
    at: datetime
    text: str


class Answers:
    """The acks and rejs that went back, by the (source, addressee, id) of the message they answer;
    at most PASSED_KEEP_MAX, the oldest first."""

    def __init__(self) -> None:
        self._answers: dict[tuple[str, str, str], Answer] = {}

    def note(self, source: str, addressee: str, msg_id: str, answer: Answer) -> None:
        key = _key(source, addressee, msg_id)
        self._answers.pop(key, None)
        self._answers[key] = answer
        while len(self._answers) > PASSED_KEEP_MAX:
            del self._answers[next(iter(self._answers))]

    def of(
        self,
        source: str,
        addressee: str,
        msg_id: str,
        text: str,
        heard_on: RadioId,
        now: datetime,
        since: Since = always,
    ) -> Answer | None:
        """Return the answer to a copy of the message (the same text) heard on `heard_on` within
        PASS_BACK_SEC, else None."""
        key = _key(source, addressee, msg_id)
        found = self._answers.get(key)
        if found is None:
            return None
        if not 0 <= (now - found.at).total_seconds() < PASS_BACK_SEC or _before(found.at, found.sent_on, since):
            del self._answers[key]
            return None
        return found if found.sent_on == heard_on and found.text == text else None


class Ways:
    """The used hops before the pair's call of each station's latest packet a pair passed, by
    (station, radio heard on, radio sent on); at most WAYS_KEEP_MAX, the oldest first."""

    def __init__(self) -> None:
        self._ways: dict[tuple[str, RadioId, RadioId], tuple[tuple[str, ...], datetime]] = {}

    def __len__(self) -> int:
        return len(self._ways)

    def note(self, station: str, heard_on: RadioId, sent_on: RadioId, came: tuple[str, ...], at: datetime) -> None:
        key = (source_name(station), heard_on, sent_on)
        self._ways.pop(key, None)
        self._ways[key] = (came, at)
        while len(self._ways) > WAYS_KEEP_MAX:
            del self._ways[next(iter(self._ways))]

    def way(
        self, station: str, heard_on: RadioId, sent_on: RadioId, now: datetime, since: Since = always
    ) -> tuple[str, ...] | None:
        """Return the hops the station's packet came by within PASS_BACK_SEC, else None."""
        key = (source_name(station), heard_on, sent_on)
        found = self._ways.get(key)
        if found is None:
            return None
        if (now - found[1]).total_seconds() >= PASS_BACK_SEC or _before(found[1], heard_on, since):
            del self._ways[key]
            return None
        return found[0]


Turn = tuple[str, str, str | None, str | None, str | None]


def turn_of(source: str, message: Message) -> Turn | None:
    """Return the key of a message with an id, an ack or a rej from `source`; None for any other."""
    ids = (message.msg_id or None, message.ack_id, message.rej_id)
    return None if ids == (None, None, None) else (source_name(source), source_name(message.addressee), *ids)


class Turns:
    """The hops after the gateway's of the first copy of each message, ack or rej passed, by
    `turn_of`, so that every copy goes the same way; at most WAYS_KEEP_MAX, the oldest first."""

    def __init__(self) -> None:
        self._turns: dict[Turn, tuple[tuple[ax25.Address, ...], RadioId, datetime]] = {}

    def __len__(self) -> int:
        return len(self._turns)

    def note(self, turn: Turn, rest: tuple[ax25.Address, ...], sent_on: RadioId, at: datetime) -> None:
        """Keep the way of a copy sent on radio `sent_on` unless an earlier copy's is kept."""
        if turn in self._turns:
            return
        self._turns[turn] = (rest, sent_on, at)
        while len(self._turns) > WAYS_KEEP_MAX:
            del self._turns[next(iter(self._turns))]

    def rest(self, turn: Turn, now: datetime, since: Since = always) -> tuple[ax25.Address, ...] | None:
        """Return the hops after the gateway's of the first copy, passed within PASS_BACK_SEC while its
        radio stayed on its band, else None."""
        found = self._turns.get(turn)
        if found is None:
            return None
        if not 0 <= (now - found[2]).total_seconds() < PASS_BACK_SEC or _before(found[2], found[1], since):
            del self._turns[turn]
            return None
        return found[0]
