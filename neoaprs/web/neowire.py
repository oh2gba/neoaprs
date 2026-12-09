"""Wire models of Neo, the help and feedback conversation: the topic `neo`, the commands to say a line and
to look at the chat, and the rows they are built from."""

from typing import Any, Literal

from pydantic import Field, field_validator

from neoaprs.chat import clean_text
from neoaprs.clock import iso
from collections.abc import Sequence

from neoaprs.neo import LANG, MAX_LINES, MAX_REPLY, MAX_TEXT, Line, Pending

from .wirebase import REGISTRATION, REGISTRATION_TEXT, Iso, _Command, _Model, with_registration


class NeoLineRow(_Model):
    """A line of the conversation, checked by the daemon. The page shows the text as text, never as markup."""

    id: int = Field(
        description="the server's id of the line, which grows by one with each line; negative for a line said here that the server has not taken yet"
    )
    at: Iso = Field(description="when the server took it (by the server's clock), or when it was said here")
    sender: Literal["user", "neo"] = Field(
        description="`user`: the operator of this installation; `neo`: Neo, or the project's owner (`by`)"
    )
    text: str = Field(max_length=MAX_REPLY, description="what was said; empty for a fixed line of Neo (`code`)")
    by: str = Field(
        max_length=9,
        description="of a line of `neo`: the call of the project's owner when he wrote it himself (`OH2GBA`), shown as its sender; empty for Neo's own line and a line of the user",
    )
    code: Literal["", "received", "update"] = Field(
        description="a fixed line of Neo the page says in its own words: `received` (thank you, received), `update` (update NeoAPRS first); empty for a line with a text"
    )
    state: Literal["sent", "queued", "working", "done"] = Field(
        description="of a line of the user: `sent` (the daemon has it and is getting it to the server, or the server cannot be reached), `queued` (on the server's queue), `working` (being answered), `done`; `done` for a line of Neo"
    )

    @classmethod
    def of(cls, line: Line) -> dict[str, Any]:
        return {
            "id": line.id,
            "at": iso(line.at),
            "sender": line.sender,
            "text": line.text,
            "by": line.by,
            "code": line.code,
            "state": line.state,
        }

    @classmethod
    def waiting(cls, line: Pending) -> dict[str, Any]:
        return {
            "id": line.id,
            "at": iso(line.at),
            "sender": "user",
            "text": line.text,
            "by": "",
            "code": "",
            "state": "sent",
        }


class NeoState(_Model):
    """Neo's conversation for this installation, as the project's server keeps it, and the lines said here that it has not taken yet. The value of the topic `neo`, told whole as it changes."""

    state: Literal["off", "connecting", "ok", "offline", "key"] = Field(
        description="`off`: no installation id (a run from the source tree, a copy not counted) or contact with the project's server is off (`update/server` false, or `NEOAPRS_UPDATE_CHECK=0` for a run): nothing is read or said. `connecting`: no read has finished since the start. `ok`: the latest read worked. `offline`: the project's server could not be read; `lines` are the last ones known. `key`: the server keeps this chat for another key (a data folder from an older backup): nothing more is read or said until the daemon starts again"
    )
    can_say: bool = Field(description="a line can be said (`neo_say`): false while `state` is `off` or `key`")
    registration: REGISTRATION | None = Field(default=None, description=REGISTRATION_TEXT)
    lines: list[NeoLineRow] = Field(
        max_length=MAX_LINES + 50,
        description="the lines oldest first: the server's, then those said here that it has not taken yet",
    )

    @classmethod
    def of(
        cls,
        state: str,
        can_say: bool,
        lines: Sequence[Line],
        pending: Sequence[Pending],
        registration: str | None = None,
    ) -> dict[str, Any]:
        rows = [NeoLineRow.of(line) for line in lines] + [NeoLineRow.waiting(line) for line in pending]
        return {"state": state, "can_say": can_say, "lines": rows} | with_registration(registration)


class NeoSay(_Command):
    """Says a line to Neo: the daemon posts it to the project's server, over the Internet and never by radio, with this installation's id, the version, the page's language, the logs and the radio traffic of the last hours as text, and the support bundle (made from `page`, as the download of the logs is).
    The line shows at once in the topic `neo` as `sent`; one the server cannot take yet (no connection, the installation too new to it) stays `sent` and is posted again every minute. One the server refuses for good stays `sent` and is not posted again. An `error` when this copy has no installation id (`neo.off`), twenty lines were said today (`neo.day`) or the server takes lines only from an approved installation (`registration.needed`; the topics then say `registration`): the line is then not kept."""

    cmd: Literal["neo_say"]
    text: str = Field(
        max_length=MAX_TEXT * 4,
        description="the line; not empty once cleaned (white space made single spaces, at most 1000 characters)",
    )
    lang: str = Field(max_length=10, description="the page's language (`en`, `fi`, `pt-BR`), in which Neo answers")
    page: dict[str, Any] = Field(description="what the page knows of itself, as for the download of the logs")

    @field_validator("text")
    @classmethod
    def _said(cls, text: str) -> str:
        if not clean_text(text, MAX_TEXT):
            raise ValueError("an empty line")
        return text

    @field_validator("lang")
    @classmethod
    def _lang(cls, lang: str) -> str:
        if not LANG.fullmatch(lang):
            raise ValueError("not a language code")
        return lang


class NeoLook(_Command):
    """The page opened Neo's conversation: the daemon reads the chat from the server now (else it reads every 5 seconds for 5 minutes after a line was said, and once an hour)."""

    cmd: Literal["neo_look"]
