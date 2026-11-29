"""The latest packets the station repeated or passed between radios, in memory only."""

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from neoaprs.radiotype import RadioId
from neoaprs.signal import Signal

DIGI_LOG_MAX = 50

DigiKind = Literal["repeated", "passed"]


@dataclass(frozen=True)
class DigiEntry:
    """One frame sent again: heard on `heard_on` with `path_in`, sent on `sent_on` with `path_out`."""

    id: int
    at: datetime
    kind: DigiKind
    heard_on: RadioId
    sent_on: RadioId
    source: str
    path_in: str
    path_out: str


class DigiLog:
    """A ring of the latest entries; `changed` gives the ids added and dropped."""

    def __init__(self, most: int = DIGI_LOG_MAX) -> None:
        self._entries: deque[DigiEntry] = deque()
        self._most = most
        self._next = 1
        self.changed: Signal[[list[int]]] = Signal("digilog.changed")

    def add(
        self,
        at: datetime,
        kind: DigiKind,
        heard_on: RadioId,
        sent_on: RadioId,
        source: str,
        path_in: str,
        path_out: str,
    ) -> DigiEntry:
        entry = DigiEntry(self._next, at, kind, heard_on, sent_on, source, path_in, path_out)
        self._next += 1
        self._entries.append(entry)
        ids = [entry.id]
        while len(self._entries) > self._most:
            ids.append(self._entries.popleft().id)
        self.changed.emit(ids)
        return entry

    def entries(self) -> list[DigiEntry]:
        """Return the entries, oldest first."""
        return list(self._entries)

    def entry(self, id: int) -> DigiEntry | None:
        return next((entry for entry in self._entries if entry.id == id), None)
