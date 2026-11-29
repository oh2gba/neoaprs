"""Wire model of the topic `digi_log`: the latest packets the station repeated or passed."""

from collections.abc import Callable
from typing import Any, Literal

from pydantic import Field

from neoaprs.digilog import DigiEntry, DigiLog

from .wirebase import Call, Iso, PathText, _Model


class DigiLogRow(_Model):
    """A packet this station sent again: repeated by a radio's digipeater on the radio that heard it, or passed by a pair from one radio to the other."""

    at: Iso = Field(description="when it was sent")
    kind: Literal["repeated", "passed"] = Field(
        description="`repeated`: the radio's digipeater sent it again on the radio it was heard on (`heard_on` and `sent_on` are the same). `passed`: a pair sent it from `heard_on` to `sent_on`"
    )
    heard_on: int = Field(ge=1, description="the radio it was heard on, by id")
    sent_on: int = Field(ge=1, description="the radio it was sent on, by id")
    source: Call = Field(description="the station whose packet it is, as its frame says it (`OH2XYZ-9`)")
    path_in: PathText = Field(
        description="the path as heard, as TNC2 text: the last used hop marked with `*` (`OH2RCH-2*,WIDE1-1`); empty for none"
    )
    path_out: PathText = Field(description="the path as sent (`OH2GBA*,WIDE2-1`)")

    @classmethod
    def of(cls, entry: DigiEntry) -> dict[str, Any]:
        return cls.row(entry)


def digi_topic(ring: DigiLog) -> tuple[Callable[[], dict[str, Any]], Callable[[str], dict[str, Any] | None]]:
    """Return the topic's whole value and one item by key, read from the ring."""

    def item(key: str) -> dict[str, Any] | None:
        entry = ring.entry(int(key)) if key.isdigit() else None
        return None if entry is None else DigiLogRow.of(entry)

    return lambda: {str(entry.id): DigiLogRow.of(entry) for entry in ring.entries()}, item
