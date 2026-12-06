"""Removing messages: one, a conversation, a radio's CQ chat, an overheard pair, or all.

A message still being sent is cancelled first; a message still being stored is waited for, so that it
goes with the rest.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import replace
from typing import Protocol

from neoaprs.bulletin import is_group_call
from neoaprs.callsign import CallsignError, normal_name
from neoaprs.message import EMAIL_GATEWAY, MessageRecord, MessagingError
from neoaprs.messagelog import MessageLog
from neoaprs.radiotype import RadioId
from neoaprs.services.inbox import Inbox
from neoaprs.services.messageradio import named


class Held(Protocol):
    """What the deletes need of Messaging."""

    _records: dict[int, MessageRecord]
    _log: MessageLog
    inbox: Inbox

    def put(self, record: MessageRecord) -> None: ...
    def _drop(self, number: int) -> None: ...


class Deletes:
    def __init__(self, messaging: Held) -> None:
        self._m = messaging

    async def one(self, number: int) -> None:
        m = self._m
        record = m._records.get(number)
        if record is None:
            raise MessagingError(f"there is no message {number}", "failed")
        if record.state == "sending":
            m.put(replace(record, state="cancelled"))
        if not await m._log.delete(number):
            raise MessagingError(f"message {number} could not be removed: the database would not take it", "failed")
        m._drop(number)

    async def conversation(self, call: str) -> int:
        try:
            peer = normal_name(call)
        except CallsignError as e:
            raise MessagingError.of(e) from None
        return await self._remove(
            lambda r: r.state != "overheard" and r.peer == peer,
            lambda: self._m._log.delete_conversation(peer),
            MessagingError(
                f"the conversation with {peer} could not be removed: the database would not take it", "failed"
            ),
            MessagingError(f"there is no conversation with {peer}", "failed"),
        )

    async def group(self, radio: RadioId) -> int:
        return await self._remove(
            lambda r: is_group_call(r.to_call) and r.radio_id == radio,
            lambda: self._m._log.delete_group(radio),
            MessagingError(
                f"the lines to CQ on radio {radio} could not be removed: the database would not take it", "failed"
            ),
        )

    async def everything(self) -> int:
        return await self._remove(
            lambda r: r.state == "overheard" or r.peer != EMAIL_GATEWAY,
            lambda: self._m._log.delete_all(EMAIL_GATEWAY),
            MessagingError("the messages could not be removed: the database would not take it", "failed"),
        )

    async def overheard(self, from_call: str, to_call: str) -> int:
        sender, addressee = named(from_call), named(to_call)
        return await self._remove(
            lambda r: r.state == "overheard" and r.from_call == sender and r.to_call == addressee,
            lambda: self._m._log.delete_overheard(sender, addressee),
            MessagingError(
                f"the overheard messages from {sender} to {addressee} could not be removed: the database would not take it",
                "failed",
            ),
            MessagingError(f"there is no overheard message from {sender} to {addressee}", "failed"),
        )

    async def _remove(
        self,
        chosen: Callable[[MessageRecord], bool],
        delete: Callable[[], Awaitable[int | None]],
        refused: MessagingError,
        none: MessagingError | None = None,
    ) -> int:
        """Remove the messages `chosen` by `delete` in the database; return the count. Raise MessagingError
        when the database refuses, or when `none` is given and there was nothing to remove."""
        m = self._m
        await asyncio.gather(*m.inbox.tasks, return_exceptions=True)
        held = [r for r in m._records.values() if chosen(r)]
        for record in held:
            if record.state == "sending":
                m.put(replace(record, state="cancelled"))
        count = await delete()
        if count is None:
            raise refused
        if none is not None and not held and count == 0:
            raise none
        for record in held:
            m._drop(record.id)
        return count
