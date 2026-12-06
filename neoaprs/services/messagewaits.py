"""Why a message of ours waits, and Send now: the next attempt of one message made at once.

Send now skips the line behind another message to the station and the retry wait, once. It never skips
a busy or keyed channel, the radio's pace, receive only or a radio that cannot send."""

import logging
from collections.abc import Iterable
from datetime import datetime
from typing import Protocol

from neoaprs.clock import Clock
from neoaprs.coded import code_of
from neoaprs.config import can_transmit
from neoaprs.message import UNCONFIRMED_MAX, MessageRecord, MessagingError
from neoaprs.services.answers import CHANNEL_HOLDS, as_pick
from neoaprs.services.common import ConfigSource, Radio
from neoaprs.services.pace import Pace, within
from neoaprs.services.radioset import AirRadio, RadioPick
from neoaprs.signal import Signal

log = logging.getLogger("neoaprs.messaging")

# Another press for the same message waits this long.
SEND_NOW_SEC = 10.0
# A press lapses unused after this: longer than a busy hold (12 s) and the pace between frames (10 s) together.
SEND_NOW_LAPSE_SEC = 30.0
# What holds a frame for seconds only: Send now waits for these instead of being refused.


def in_line(record: MessageRecord) -> bool:
    """Return whether the message is being sent and expects an ack, so it goes one at a time."""
    return (
        record.direction == "out"
        and record.state == "sending"
        and record.msg_id is not None
        and record.attempts_max > UNCONFIRMED_MAX
    )


def behind(record: MessageRecord, records: Iterable[MessageRecord]) -> bool:
    """Return whether the message waits for an earlier one to the same station to settle."""
    return (
        in_line(record)
        and record.attempts == 0
        and any(
            other.id != record.id
            and other.to_call == record.to_call
            and in_line(other)
            and (other.attempts > 0 or other.id < record.id)
            for other in records
        )
    )


def line_of(record: MessageRecord, records: Iterable[MessageRecord]) -> list[MessageRecord]:
    """Return the other queued messages to the station; this one may change their waiting."""
    return [other for other in records if other.id != record.id and other.to_call == record.to_call and in_line(other)]


class Host(Protocol):
    """What Send now asks of messaging."""

    pace: Pace
    changed: Signal[[MessageRecord]]

    def get(self, number: int) -> MessageRecord | None: ...
    def attempt(self, record: MessageRecord) -> MessageRecord: ...
    def by_internet(self, to: str) -> bool: ...
    def radio_now(self, record: MessageRecord) -> AirRadio | None: ...


class MessageWaits:
    def __init__(self, host: Host, radios: RadioPick | Radio, config: ConfigSource, clock: Clock) -> None:
        self._host, self._given, self._config, self._clock = host, radios, config, clock
        # by message: when Send now was pressed, and the attempts it had then
        self._pressed: dict[int, tuple[datetime, int]] = {}

    def now_once(self, record: MessageRecord) -> bool:
        """Whether the message's next attempt is due now by a press that has not lapsed or been used."""
        pressed = self._pressed.get(record.id)
        return (
            pressed is not None
            and record.state == "sending"
            and pressed[1] == record.attempts
            and within(pressed[0], self._clock(), SEND_NOW_LAPSE_SEC)
        )

    def forget(self, number: int) -> None:
        self._pressed.pop(number, None)

    def sweep(self) -> None:
        """Drop the presses older than SEND_NOW_LAPSE_SEC; a message one left unused is told again (it is back in line)."""
        now = self._clock()
        for number, (at, attempts) in list(self._pressed.items()):
            if within(at, now, SEND_NOW_LAPSE_SEC):
                continue
            del self._pressed[number]
            record = self._host.get(number)
            if record is not None and record.state == "sending" and record.attempts == attempts:
                log.info(
                    "message %d to %s: Send now lapsed unused after %g s", number, record.to_call, SEND_NOW_LAPSE_SEC
                )
                self._host.changed.emit(record)

    def send_now(self, number: int) -> MessageRecord:
        """Make the message's next attempt now, or as soon as a busy or keyed channel and the pace let it.

        Return the message as it is then. Raise MessagingError (`message.not_waiting`, `message.too_soon`)."""
        record = self._host.get(number)
        if record is None or record.direction != "out":
            raise MessagingError(f"there is no message {number} that we sent", "failed")
        now = self._clock()
        if why := self._not_waiting(record):
            log.debug("message %d to %s is not sent now (the operator asked): %s", number, record.to_call, why)
            raise MessagingError("this message is not waiting", "message.not_waiting")
        if why := self._too_soon(record, now):
            log.debug("message %d to %s is not sent now (the operator asked): %s", number, record.to_call, why)
            raise MessagingError("wait a moment before sending it again", "message.too_soon")
        self._pressed[number] = (now, record.attempts)
        log.info(
            "message %d to %s is sent now (the operator asked): attempt %d of %d",
            number,
            record.to_call,
            record.attempts + 1,
            record.attempts_max,
        )
        try:
            after = self._host.attempt(record)
        except BaseException:
            self._pressed.pop(number, None)
            raise
        if after.attempts == record.attempts and not self._held(record):
            self._pressed.pop(number, None)
        if after is record:
            self._host.changed.emit(record)
        return after

    def _held(self, record: MessageRecord) -> bool:
        """Whether the attempt waits for a busy or keyed channel, which the press outlasts; else it was made or failed."""
        radio = self._host.radio_now(record)
        return radio is not None and not radio.usable and code_of(radio.why_unusable())[0] in CHANNEL_HOLDS

    def _not_waiting(self, record: MessageRecord) -> str:
        if record.state != "sending":
            return f"it is {record.state}"
        if record.attempts >= record.attempts_max:
            return "it has no attempt left"
        if self._host.by_internet(record.to_call):
            return "it goes over the Internet connection"
        if (shut := can_transmit(self._config())) is not None:
            return shut
        radio = self._host.radio_now(record)
        if radio is None or all(radio.id != r.id for r in as_pick(self._given, self._config).senders()):
            return "it has no radio to go on now"
        if not radio.usable and code_of(why := radio.why_unusable())[0] not in CHANNEL_HOLDS:
            return why
        return ""

    def _too_soon(self, record: MessageRecord, now: datetime) -> str:
        pressed = self._pressed.get(record.id)
        if pressed is not None and within(pressed[0], now, SEND_NOW_SEC):
            return f"Send now was pressed less than {SEND_NOW_SEC:g} s ago"
        if record.last_attempt_at is not None and within(record.last_attempt_at, now, self._host.pace.spacing_sec):
            return f"its last attempt was less than {self._host.pace.spacing_sec:g} s ago"
        return ""
