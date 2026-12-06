"""The message board: bulletins, announcements and group bulletins heard, one per sender and slot.

Persisted in the database; `changed` fires for each new or different bulletin, `removed` for each
deleted one. The board is bounded per sender and in all, and lets go of what was not heard for
BOARD_KEEP_DAYS (neoaprs/policy.py).
"""

import logging
from dataclasses import replace
from datetime import datetime, timedelta

from neoaprs.bulletin import BulletinRecord, board_slot, is_group_call, key_of
from neoaprs.bulletinlog import BulletinLog
from neoaprs.clock import Clock, utcnow
from neoaprs.packet import Message, Packet
from neoaprs.policy import BOARD_KEEP_DAYS, BOARD_MAX, BOARD_PER_SENDER
from neoaprs.signal import Signal

log = logging.getLogger("neoaprs.bulletins")

# a copy this soon after is the same transmission
COPY_SEC = 10.0


class Bulletins:
    def __init__(self, bulletinlog: BulletinLog, clock: Clock = utcnow) -> None:
        self._log = bulletinlog
        self.clock = clock
        self.changed: Signal[[BulletinRecord]] = Signal("bulletins_changed")
        self.removed: Signal[[BulletinRecord]] = Signal("bulletins_removed")
        self._board: dict[str, BulletinRecord] = {}

    def records(self) -> list[BulletinRecord]:
        """The board, most recently heard first."""
        return sorted(self._board.values(), key=lambda b: (b.last_heard, b.key), reverse=True)

    def get(self, key: str) -> BulletinRecord | None:
        return self._board.get(key)

    async def start(self) -> None:
        """Load the board from the database."""
        for record in reversed(await self._log.all()):
            self._board[record.key] = record
        for record in [r for r in self._board.values() if is_group_call(r.slot)]:
            self._remove(record)
        self._bound(None)

    def heard(self, packet: Packet, message: Message) -> None:
        """Record a message to a board addressee; one without text is ignored."""
        found = board_slot(message.addressee)
        text = message.text.strip()
        if not packet.on_air or found is None or not text or is_group_call(found.slot):
            return
        key = key_of(packet.sender, found.slot)
        before = self._board.get(key)
        at = packet.heard_at
        if before is None or before.text != text:
            record = BulletinRecord(packet.sender, found.slot, found.group, found.kind, text, at, at)
        elif (at - before.last_heard).total_seconds() <= COPY_SEC:
            record = replace(before, last_heard=max(at, before.last_heard))
        else:
            record = replace(before, last_heard=max(at, before.last_heard), times_heard=before.times_heard + 1)
        self._put(record)

    def _put(self, record: BulletinRecord) -> None:
        self._board[record.key] = record
        self._log.save(record)
        self.changed.emit(record)
        self._bound(record.sender)

    def _bound(self, sender: str | None) -> None:
        """Let go of the least recently heard entries beyond the sender's share (every sender's when None) and
        beyond the board's."""
        by_age = sorted(self._board.values(), key=lambda b: (b.last_heard, b.key))
        counts: dict[str, int] = {}
        for record in by_age:
            counts[record.sender] = counts.get(record.sender, 0) + 1
        over = [r for r in by_age if sender in (None, r.sender) and counts[r.sender] > BOARD_PER_SENDER]
        gone: list[BulletinRecord] = []
        for record in over:
            if counts[record.sender] > BOARD_PER_SENDER:
                counts[record.sender] -= 1
                gone.append(record)
        left = len(self._board) - len(gone)
        for record in by_age:
            if left <= BOARD_MAX:
                break
            if record not in gone:
                gone.append(record)
                left -= 1
        if gone:
            log.info("the message board lets go of %d entries beyond its bounds, the least recently heard", len(gone))
        for record in gone:
            self._remove(record)

    def prune(self, now: datetime) -> int:
        """Let go of the entries not heard for BOARD_KEEP_DAYS before `now`; return how many."""
        cut = now - timedelta(days=BOARD_KEEP_DAYS)
        old = [record for record in self._board.values() if record.last_heard < cut]
        for record in old:
            self._remove(record)
        return len(old)

    def _remove(self, record: BulletinRecord) -> None:
        del self._board[record.key]
        self._log.delete(record)
        self.removed.emit(record)

    def delete(self, sender: str, slot: str) -> bool:
        """Remove the entry from the board and database; return False if there is none."""
        record = self._board.get(key_of(sender, slot))
        if record is None:
            return False
        self._remove(record)
        return True
