"""Wire models of the people who may mail the station: the topic `email_people` and its commands."""

from typing import Any, Literal

from pydantic import Field

from .wirebase import MessageText, _Command, _Model


class EmailPerson(_Model):
    """A person who may mail the station: a shortcut name at the e-mail gateway `EMAIL-2` and the address it stands for. The values of the topic `email_people`, keyed by the name in lower case."""

    name: str = Field(description="the shortcut name, one word, as it was given")
    address: str = Field(description="the e-mail address it stands for")
    added: bool = Field(
        description="the gateway answered `name added.` after the message that told it; false while that answer has not come"
    )

    @classmethod
    def of(cls, name: str, address: str, added: bool) -> dict[str, Any]:
        return {"name": name, "address": address, "added": added}


class EmailPersonAdd(_Command):
    """Tells the gateway `name address` as a message to `EMAIL-2` (as `send_message` sends it) and keeps the person, not yet `added`, once the message is kept: a `set` of its entry in the topic `email_people`, which replaces one of
    the same name in any letters. The name is one word, not `get`; the address one word with one `@`. Answered by the `set`, or by an `error` that names the reason (as for `send_message`)."""

    cmd: Literal["email_person_add"]
    name: MessageText
    address: MessageText


class EmailPersonRemove(_Command):
    """Tells the gateway `name R` as a message to `EMAIL-2` and forgets the person: a `del` of its entry. A name not kept is no error. Answered by the `del`, or by an `error`."""

    cmd: Literal["email_person_remove"]
    name: MessageText


class EmailPersonGiven(_Model):
    name: MessageText
    address: MessageText
    added: bool


class EmailPeopleTake(_Command):
    """Hands over the people a page kept itself before the station did (versions before 0.40.0); nothing is sent to the gateway. A name the station keeps already stays as it is, one that is not a name and an address is left out.
    Answered by a `set` of each entry taken."""

    cmd: Literal["email_people_take"]
    people: list[EmailPersonGiven] = Field(max_length=200)
