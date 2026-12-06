"""The people who may mail the station (neoaprs/services/emailpeople.py): kept with the station, told to the gateway
EMAIL-2, added only by its answer after the message that told it."""

from dataclasses import dataclass, field
from pathlib import Path

import pytest

from neoaprs.message import EMAIL_GATEWAY, MessageRecord, MessagingError
from neoaprs.messagelog import MessageLog
from neoaprs.services.emailpeople import EmailPeople, Person, fits
from neoaprs.store import DB_NAME
from neoaprs.web.protocol import TOPIC_NAMES
from tests.support.clock import FixedClock
from tests.support.env import Env
from tests.support.storedb import store_at

CLOCK = FixedClock()


def record(id: int, text: str, direction: str = "in", from_call: str = EMAIL_GATEWAY) -> MessageRecord:
    to = "OH2GBA" if direction == "in" else EMAIL_GATEWAY
    return MessageRecord(id, CLOCK.now, direction, from_call, to, text, "1", "received")  # type: ignore[arg-type]


@dataclass
class Gateway:
    """Stands in for messaging's send: each message gets the next id; `refuse` refuses the next one."""

    sent: list[tuple[str, str]] = field(default_factory=list)
    refuse: bool = False
    next_id: int = 10

    async def send(self, to: str, text: str) -> MessageRecord:
        if self.refuse:
            raise MessagingError("the database is not open", "failed")
        self.sent.append((to, text))
        self.next_id += 1
        return record(self.next_id, text, "out", "OH2GBA")


@pytest.fixture
async def log(tmp_path: Path) -> MessageLog:
    store = await store_at(tmp_path / DB_NAME, CLOCK)
    assert store.db is not None
    return MessageLog(store.db, CLOCK)


async def test_adding_tells_the_gateway_and_keeps_the_person_waiting_also_after_a_restart(log: MessageLog) -> None:
    gateway = Gateway()
    people = EmailPeople(log, gateway.send)
    told: list[str] = []
    people.changed.connect(told.append)
    await people.add(" John ", " john@example.org ")
    assert gateway.sent == [(EMAIL_GATEWAY, "John john@example.org")]
    assert people.all() == [Person("John", "john@example.org", 11, False)] and told == ["john"]
    again = EmailPeople(log, gateway.send)
    await again.load()
    assert again.get("john") == Person("John", "john@example.org", 11, False)


async def test_a_refused_message_keeps_nobody_and_a_name_that_does_not_fit_sends_nothing(log: MessageLog) -> None:
    gateway = Gateway(refuse=True)
    people = EmailPeople(log, gateway.send)
    with pytest.raises(MessagingError):
        await people.add("john", "john@example.org")
    gateway.refuse = False
    with pytest.raises(MessagingError):
        await people.add("get", "john@example.org")
    assert people.all() == [] and gateway.sent == []


async def test_only_an_answer_after_the_add_confirms_and_the_mark_is_kept(log: MessageLog) -> None:
    gateway = Gateway()
    people = EmailPeople(log, gateway.send)
    await people.add("john", "john@example.org")
    people.heard(record(5, "john added."))
    people.heard(record(12, "JOHN ADDED.", from_call="OH2XYZ"))
    people.heard(record(13, "mary added."))
    assert people.get("john") == Person("john", "john@example.org", 11, False)
    people.heard(record(14, "John added."))
    assert people.get("john") == Person("john", "john@example.org", 11, True)
    again = EmailPeople(log, gateway.send)
    await again.load()
    assert again.get("john") == Person("john", "john@example.org", 11, True)


async def test_adding_the_same_name_again_waits_for_a_new_answer(log: MessageLog) -> None:
    gateway = Gateway()
    people = EmailPeople(log, gateway.send)
    await people.add("john", "john@example.org")
    people.heard(record(20, "john added."))
    gateway.next_id = 30
    await people.add("JOHN", "john@work.example.org")
    assert people.all() == [Person("JOHN", "john@work.example.org", 31, False)]
    people.heard(record(20, "john added."))
    assert people.get("john") == Person("JOHN", "john@work.example.org", 31, False)
    people.heard(record(32, "john added."))
    assert people.get("john") == Person("JOHN", "john@work.example.org", 31, True)


async def test_removing_tells_the_gateway_and_forgets_the_person(log: MessageLog) -> None:
    gateway = Gateway()
    people = EmailPeople(log, gateway.send)
    await people.add("john", "john@example.org")
    await people.remove("JOHN")
    await people.remove("nobody")
    assert gateway.sent[-1] == (EMAIL_GATEWAY, "john R") and len(gateway.sent) == 2
    again = EmailPeople(log, gateway.send)
    await again.load()
    assert people.all() == [] and again.all() == []


async def test_a_pages_old_list_is_taken_without_telling_the_gateway_and_the_stations_names_stay(
    log: MessageLog,
) -> None:
    gateway = Gateway()
    people = EmailPeople(log, gateway.send)
    await people.add("john", "john@example.org")
    await people.take(
        [("JOHN", "old@example.org", True), ("mary", "mary@example.org", True), ("bad name", "x@y", False)]
    )
    assert gateway.sent == [(EMAIL_GATEWAY, "john john@example.org")]
    assert sorted(people.all(), key=lambda p: p.name) == [
        Person("john", "john@example.org", 11, False),
        Person("mary", "mary@example.org", 0, True),
    ]


def test_a_name_and_an_address_fit_the_gateway_as_the_page_checks_them() -> None:
    assert fits("john", "john@example.org")
    assert not fits("john smith", "john@example.org")
    assert not fits("john", "john.example.org")
    assert not fits("john", "a@b@c")
    assert not fits("Get", "john@example.org")
    assert not fits("", "john@example.org")


async def test_a_page_adds_a_person_and_a_second_page_sees_the_same_list_and_the_gateways_answer(
    tmp_path: Path,
) -> None:
    e = Env(tmp_path, web=True)
    await e.start()
    page, other = await e.ws(), await e.ws()
    for one in (page, other):
        await one.until(lambda one=one: len(one.of("state")) == len(TOPIC_NAMES))
    await page.send({"cmd": "email_person_add", "name": "jane", "address": "jane@example.org"})
    await other.until(lambda: "jane" in other.topics["email_people"])
    assert other.topics["email_people"] == {"jane": {"name": "jane", "address": "jane@example.org", "added": False}}
    told = [m for m in other.topics["messages"].values() if m["to_call"] == EMAIL_GATEWAY]
    assert [m["text"] for m in told] == ["jane jane@example.org"]
    await page.send(
        {"cmd": "email_people_take", "people": [{"name": "bob", "address": "b@example.org", "added": True}]}
    )
    await other.until(lambda: "bob" in other.topics["email_people"])
    await page.send({"cmd": "email_person_remove", "name": "jane"})
    await other.until(lambda: "jane" not in other.topics["email_people"])
    assert page.of("error") == []
    await e.stop()
