"""The latest packets the digipeater and the gateways dealt with, in memory only: each sent on
(repeated, passed) or left unsent (filtered, with the reason's code and values)."""

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from neoaprs.radiotype import RadioId
from neoaprs.signal import Signal

DIGI_LOG_MAX = 200

DigiKind = Literal["repeated", "passed", "filtered"]


@dataclass(frozen=True)
class DigiEntry:
    """One packet: heard on `heard_on` with `path_in`, for `sent_on` (sent with `path_out`, empty when
    filtered). `gateway` is the gateway's call for a pass, empty for the digipeater; `what` the kind
    of packet; `reason` and `params` why it was filtered, or `trapped` for a repeat that used up its path."""

    id: int
    at: datetime
    kind: DigiKind
    heard_on: RadioId
    sent_on: RadioId
    source: str
    path_in: str
    path_out: str
    what: str = "other"
    gateway: str = ""
    reason: str | None = None
    params: tuple[tuple[str, int | str], ...] = ()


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
        *,
        what: str = "other",
        gateway: str = "",
        reason: str | None = None,
        params: tuple[tuple[str, int | str], ...] = (),
    ) -> DigiEntry:
        entry = DigiEntry(
            self._next, at, kind, heard_on, sent_on, source, path_in, path_out, what, gateway, reason, params
        )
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
