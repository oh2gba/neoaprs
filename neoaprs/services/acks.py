"""Message ids and acks: allocate the next message id and send the ack for a message to us.

An ack goes back on the radio the message came on, with RFONLY when the message had RFONLY or NOGATE;
it is dropped while the interlock is shut and waits (`flush`, ACK_HOLD_MAX_SEC) while the radio is
briefly unusable. Each radio has an ack budget (AckBudget); an ack over it is not sent. The ack of a
message that came through a digipeater or an iGate on a fast radio waits until its copies are over
(`settle`, `copy`, policy.ACK_SETTLE_SEC), and is dropped once ACK_HOLD_MAX_SEC past due.
"""

import logging
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from neoaprs import ax25
from neoaprs.aprsmessage import MessageError, format_ack
from neoaprs.clock import Clock, utcnow
from neoaprs.crossrule import slow_channel
from neoaprs.interlock import Interlock
from neoaprs.message import MSG_IDS, MessageRecord, MessagingError, next_msg_id
from neoaprs.policy import (
    ACK_BUCKET,
    ACK_BUCKET_EVERY_SEC,
    ACK_RESERVE,
    ACK_SETTLE_MAX_SEC,
    ACK_SETTLE_RANDOM_SEC,
    ACK_SETTLE_SEC,
    ACK_SLOW_BUCKET,
    ACK_SLOW_BUCKET_EVERY_SEC,
)
from neoaprs.radiotype import RadioId
from neoaprs.route import rf_only_path
from neoaprs.services.radioset import NO_RADIO, AirRadio, RadioPick, first_sender
from neoaprs.source import Source

log = logging.getLogger("neoaprs.messaging")
TOLD_FULL_MAX = 100

# How long past its time an ack waits for its radio before it is dropped.
ACK_HOLD_MAX_SEC = 60
OVER_BUDGET_TOLD_SEC = 60


class AckBudget:
    """The acks of one radio: a token bucket of `most`, one more every `every_sec` seconds."""

    def __init__(self, most: int, every_sec: float) -> None:
        self.most, self.every_sec = most, every_sec
        self._tokens = float(most)
        self._at: datetime | None = None

    def level(self, now: datetime) -> float:
        if self._at is None:
            return self._tokens
        if self._at > now:
            return float(self.most)
        return min(float(self.most), self._tokens + (now - self._at).total_seconds() / self.every_sec)

    def take(self, now: datetime, reserve: int) -> bool:
        """Take one ack if more than `reserve` are left; return whether it was taken."""
        level = self.level(now)
        if level < reserve + 1:
            return False
        self._tokens, self._at = level - 1, now
        return True

    def give_back(self, now: datetime) -> None:
        """Return the place of an ack that was taken and then dropped unsent."""
        self._tokens, self._at = min(float(self.most), self.level(now) + 1), now


@dataclass(frozen=True)
class Waiting:
    to: str
    msg_id: str
    reply_ack: str | None
    until: datetime
    radio: RadioId
    rf_only: bool = False


@dataclass(frozen=True)
class Settling:
    reply_ack: str | None
    radio: RadioId
    rf_only: bool
    first: datetime
    due: datetime


class Acks:
    def __init__(
        self,
        radios: Callable[[], RadioPick],
        interlock: Interlock,
        frame: Callable[[bytes, str, AirRadio], ax25.Frame],
        clock: Clock = utcnow,
        written_to: Callable[[str], bool] = lambda call: False,
        draws: random.Random | None = None,
    ) -> None:
        self._radios = radios
        self._written_to = written_to
        self._budgets: dict[RadioId, AckBudget] = {}
        self._over = 0  # acks over the budget not yet told
        self._over_told_at: datetime | None = None
        self._interlock = interlock
        self._frame = frame
        self._clock = clock
        self._last_id: str | None = None
        self.waiting: list[Waiting] = []
        self.settling: dict[tuple[str, str], Settling] = {}  # by (to, msg_id)
        self.draws = draws if draws is not None else random.Random()  # noqa: S311 (not for security)
        self._told_full: dict[tuple[str, str], bool] = {}  # acks whose RFONLY had no room, told once

    def resume(self, records: Iterable[MessageRecord], last: str | None = None) -> None:
        """Continue the numbering after the `last` id given, else after the latest outgoing id in `records` (oldest
        first)."""
        self._last_id = (
            last
            if last in MSG_IDS
            else next((r.msg_id for r in reversed(list(records)) if r.direction == "out" and r.msg_id in MSG_IDS), None)
        )

    def allocate(self, records: Iterable[MessageRecord]) -> str:
        """Return the next message id, skipping ids of messages still being sent."""
        ident = next_msg_id(self._last_id, {r.msg_id for r in records if r.state == "sending" and r.msg_id is not None})
        if ident is None:
            raise MessagingError(
                f"{len(MSG_IDS)} messages are being sent at once: no message id is free",
                "message.busy",
                count=len(MSG_IDS),
            )
        self._last_id = ident
        return ident

    def send(
        self,
        to: str,
        msg_id: str,
        reply_ack: str | None = None,
        radio: AirRadio | None = None,
        rf_only: bool = False,
        settle: bool = False,
    ) -> None:
        """Ack message `msg_id` of `to` on `radio` (default: first sender), now or once usable; with
        `settle` on a fast radio once the copies of the message are over."""
        if self._interlock.refused("ack"):
            return
        radio = radio or first_sender(self._radios())
        if radio is None:
            log.warning("no ack for message %s from %s: %s", msg_id, to, NO_RADIO)
            return
        if (to, msg_id) in self.settling or any(ack.to == to and ack.msg_id == msg_id for ack in self.waiting):
            return  # that ack is on its way already and holds its place of the allowance
        if not self._within_budget(to, radio):
            return
        if settle and not slow_channel(radio.limits):
            now = self._clock()
            self.settling[(to, msg_id)] = Settling(reply_ack, radio.id, rf_only, now, now + self._pause())
            log.debug("the ack of message %s from %s waits for the copies of the message", msg_id, to)
            return
        if radio.state is Source.State.CONNECTED and not radio.usable:
            # A copy of the message arriving while its ack waits gets that one ack.
            until = self._clock() + timedelta(seconds=ACK_HOLD_MAX_SEC)
            self.waiting.append(Waiting(to, msg_id, reply_ack, until, radio.id, rf_only))
            log.info("the ack of message %s from %s waits: %s", msg_id, to, radio.why_unusable())
            return
        self._transmit(to, msg_id, reply_ack, radio, rf_only)

    def _pause(self) -> timedelta:
        return timedelta(seconds=ACK_SETTLE_SEC + self.draws.uniform(0.0, ACK_SETTLE_RANDOM_SEC))

    def copy(self, to: str, msg_id: str, direct: bool = False) -> None:
        """A further copy of the message was heard: its waiting ack waits again, up to ACK_SETTLE_MAX_SEC;
        a copy heard direct lets it go at once."""
        held = self.settling.get((to, msg_id))
        if held is None:
            return
        now = self._clock()
        if direct:
            self.settling[(to, msg_id)] = replace(held, due=now)
            self._flush_settled()
            return
        due = min(now + self._pause(), held.first + timedelta(seconds=ACK_SETTLE_MAX_SEC))
        self.settling[(to, msg_id)] = replace(held, due=max(held.due, due))

    def _within_budget(self, to: str, radio: AirRadio) -> bool:
        """Take one ack of the radio's budget; a station we did not write to leaves the reserve."""
        now = self._clock()
        budget = self._budgets.get(radio.id)
        if budget is None:
            slow = slow_channel(radio.limits)
            budget = self._budgets[radio.id] = (
                AckBudget(ACK_SLOW_BUCKET, ACK_SLOW_BUCKET_EVERY_SEC)
                if slow
                else AckBudget(ACK_BUCKET, ACK_BUCKET_EVERY_SEC)
            )
        if budget.take(now, ACK_RESERVE) or (self._written_to(to) and budget.take(now, 0)):
            return True
        self._over += 1
        told = self._over_told_at
        if told is None or not 0 <= (now - told).total_seconds() < OVER_BUDGET_TOLD_SEC:
            log.warning(
                "%d ack(s) over the ack budget of %s not sent, the last to %s: their senders send again",
                self._over,
                radio.name,
                to,
            )
            self._over, self._over_told_at = 0, now
        return False

    def _give_back(self, radio: RadioId, now: datetime) -> None:
        if (budget := self._budgets.get(radio)) is not None:
            budget.give_back(now)

    def flush(self) -> None:
        """Send waiting acks whose radio is usable again, dropping those older than ACK_HOLD_MAX_SEC;
        then the settling acks that are due."""
        if self.waiting:
            self._flush_waiting()
        if self.settling:
            self._flush_settled()

    def _flush_settled(self) -> None:
        now = self._clock()
        radios = self._radios()
        for (to, msg_id), held in list(self.settling.items()):
            if held.due > now:
                continue
            del self.settling[to, msg_id]
            if (now - held.due).total_seconds() > ACK_HOLD_MAX_SEC:
                log.info(
                    "the ack of message %s from %s fell due over %d s ago while nothing could send and is dropped",
                    msg_id,
                    to,
                    ACK_HOLD_MAX_SEC,
                )
                self._give_back(held.radio, now)
                continue
            if self._interlock.refused("ack"):
                continue
            radio = radios.get(held.radio)
            if radio is None:
                log.warning("no ack for message %s from %s: %s", msg_id, to, NO_RADIO)
            elif radio.state is Source.State.CONNECTED and not radio.usable:
                until = now + timedelta(seconds=ACK_HOLD_MAX_SEC)
                self.waiting.append(Waiting(to, msg_id, held.reply_ack, until, radio.id, held.rf_only))
                log.info("the ack of message %s from %s waits: %s", msg_id, to, radio.why_unusable())
            else:
                self._transmit(to, msg_id, held.reply_ack, radio, held.rf_only)

    def _flush_waiting(self) -> None:
        now = self._clock()
        waiting, self.waiting = self.waiting, []
        radios = self._radios()
        for ack in waiting:
            radio = radios.get(ack.radio)
            if now > ack.until:
                log.info(
                    "the ack of message %s from %s waited over %d s for the radio and is dropped: the sender sends again",
                    ack.msg_id,
                    ack.to,
                    ACK_HOLD_MAX_SEC,
                )
                self._give_back(ack.radio, now)
            elif (
                radio is None
                or not radio.usable
                or not self._transmit(ack.to, ack.msg_id, ack.reply_ack, radio, ack.rf_only, quiet=True)
            ):
                self.waiting.append(ack)

    def _transmit(
        self, to: str, msg_id: str, reply_ack: str | None, radio: AirRadio, rf_only: bool = False, quiet: bool = False
    ) -> bool:
        """Send the ack; return False if the TNC refused it. An unbuildable ack counts as done."""
        try:
            frame = self._frame(b":" + format_ack(to, msg_id, reply_ack), to, radio)
            if rf_only:
                frame = self._rf_only(frame, to, msg_id)
            sent = radio.send_frame(frame)
        except (MessageError, MessagingError) as e:
            log.warning("no ack for message %s from %s: %s", msg_id, to, e)
            return True
        if not sent and not quiet:
            log.warning("the ack of message %s from %s was not sent: the TNC would not take it", msg_id, to)
        return sent

    def _rf_only(self, frame: ax25.Frame, to: str, msg_id: str) -> ax25.Frame:
        """Return the frame with RFONLY last in its path, unchanged if that makes the path too long."""
        calls = rf_only_path(tuple(str(hop) for hop in frame.path))
        if len(calls) <= ax25.MAX_PATH:
            return replace(frame, path=tuple(ax25.Address.parse(call) for call in calls))
        if self._told_full.get((to, msg_id)) is None:
            self._told_full[(to, msg_id)] = True
            while len(self._told_full) > TOLD_FULL_MAX:
                del self._told_full[next(iter(self._told_full))]
            log.info(
                "the ack of message %s from %s goes without RFONLY: its path of %d digipeaters has no room for it",
                msg_id,
                to,
                len(frame.path),
            )
        return frame
