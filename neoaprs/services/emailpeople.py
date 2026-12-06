"""The people who may mail the station: each a shortcut name at the e-mail gateway EMAIL-2 and the address it stands
for (aprs-is.net/Email.aspx). The station keeps them, so every page shows the same list. Adding one tells the gateway
`name address` and the person is waiting until the gateway answers `name added.`; removing one tells it `name R`."""

import logging
import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, replace

from neoaprs.message import EMAIL_GATEWAY, MessageRecord, MessagingError
from neoaprs.messagelog import MessageLog
from neoaprs.signal import Signal

log = logging.getLogger("neoaprs.emailpeople")

# what the page sends for Check email; never a name
_CHECK = "get"
_ADDRESS = re.compile(r"[^\s@]+@[^\s@]+")
_WORD = re.compile(r"\S+")

Send = Callable[[str, str], Awaitable[MessageRecord]]


@dataclass(frozen=True)
class Person:
    name: str
    address: str
    # the id of our message that told the gateway; 0 for a person a page handed over
    since: int
    added: bool


def fits(name: str, address: str) -> bool:
    """Whether the gateway can take them: one word each, the address with one @, the name not Check email's word."""
    return _WORD.fullmatch(name) is not None and _ADDRESS.fullmatch(address) is not None and name.lower() != _CHECK


class EmailPeople:
    def __init__(self, messagelog: MessageLog, send: Send) -> None:
        self._log = messagelog
        self._send = send
        self._people: dict[str, Person] = {}
        self.changed: Signal[[str]] = Signal("email_people_changed")

    async def load(self) -> None:
        self._people = {
            str(name).lower(): Person(str(name), str(address), int(since), bool(added))
            for name, address, since, added in await self._log.people()
        }

    def all(self) -> list[Person]:
        return list(self._people.values())

    def get(self, key: str) -> Person | None:
        return self._people.get(key)

    async def _keep(self, person: Person) -> None:
        if not await self._log.save_person(person.name, person.address, person.since, person.added):
            raise MessagingError("the person could not be kept", "failed")
        self._people[person.name.lower()] = person
        self.changed.emit(person.name.lower())

    async def add(self, name: str, address: str) -> None:
        """Tell the gateway `name address`; the person is kept once the message is, waiting for the answer. Raise
        MessagingError if refused."""
        name, address = name.strip(), address.strip()
        if not fits(name, address):
            raise MessagingError(f"{name!r} {address!r} is not a name and an address", "failed")
        record = await self._send(EMAIL_GATEWAY, f"{name} {address}")
        await self._keep(Person(name, address, record.id, False))

    async def remove(self, name: str) -> None:
        """Tell the gateway `name R` and forget the person. Raise MessagingError if refused."""
        key = name.strip().lower()
        person = self._people.get(key)
        if person is None:
            return
        await self._send(EMAIL_GATEWAY, f"{person.name} R")
        await self._log.forget_person(person.name)
        del self._people[key]
        self.changed.emit(key)

    async def take(self, people: Iterable[tuple[str, str, bool]]) -> None:
        """Keep the people a page kept before the station did; a name the station has already stays as it is."""
        for name, address, added in people:
            name, address = name.strip(), address.strip()
            if fits(name, address) and name.lower() not in self._people:
                await self._keep(Person(name, address, 0, added))
                log.info("e-mail person %s taken from a page", name)

    def heard(self, record: MessageRecord) -> None:
        """Mark a person added when the gateway answers `name added.` after the message that told it."""
        if record.direction != "in" or record.from_call != EMAIL_GATEWAY:
            return
        text = record.text.strip().lower()
        for key, person in self._people.items():
            if not person.added and record.id > person.since and text == f"{key} added.":
                self._people[key] = replace(person, added=True)
                self._log.confirm_person(person.name)
                self.changed.emit(key)
