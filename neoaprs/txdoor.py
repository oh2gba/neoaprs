"""One door for every frame of ours on a radio: the order they leave in, and on a radio whose modem does not
listen before it sends (Mercury), the wait for a clear channel, a random wait after it clears, and a
listening gap after each frame of our own.

Pure: the caller says the time and whether the channel holds our frames (busy within its hold, or keyed)."""

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Generic, Literal, TypeVar

from .aprsmessage import MessageError, parse_message

Kind = Literal["ack", "message", "pass", "retry", "repeat", "answer", "beacon"]
ORDER: tuple[Kind, ...] = ("ack", "message", "pass", "retry", "repeat", "answer", "beacon")
# How long a frame stays of use while it waits; a beacon until the next one replaces it.
USE_SEC: dict[Kind, float] = {
    "ack": 60.0,
    "message": 60.0,
    "pass": 30.0,
    "retry": 30.0,
    "repeat": 30.0,
    "answer": 60.0,
    "beacon": 600.0,
}

T = TypeVar("T")


@dataclass(order=True)
class _Waiting(Generic[T]):
    rank: int
    seq: int
    at: float = field(compare=False)
    kind: Kind = field(compare=False)
    item: T = field(compare=False)
    key: object = field(compare=False, default=None)


class TxDoor(Generic[T]):
    """Frames waiting to go on one radio, in ORDER and then as they came.

    With `waits` (a radio whose modem does not listen first) a frame goes only while nothing holds the
    channel and its wait is over: after the channel clears a random 0 to 2 frame-times (an ack 0 to half
    a frame-time), after a frame of our own one frame-time more (an ack none)."""

    def __init__(
        self,
        frame_sec: float,
        waits: bool,
        draws: random.Random,
        dropped: Callable[[T, Kind], None] = lambda item, kind: None,
    ) -> None:
        self.frame_sec = frame_sec
        self.waits = waits
        self._draws = draws
        self._dropped = dropped
        self._queue: list[_Waiting[T]] = []
        self._seq = 0
        self._held = False
        self._held_since = -1e18
        self._clear_at = -1e18
        self._ours_until = -1e18
        self._after_ours = False
        self._ready: tuple[Kind, float] | None = None

    def __len__(self) -> int:
        return len(self._queue)

    def items(self) -> list[T]:
        return [w.item for w in self._queue]

    def put(self, item: T, kind: Kind, now: float, key: object = None) -> None:
        """Add a frame; it replaces a waiting one with the same `key` (key_of), or a waiting beacon equal to it."""
        for old in [
            w
            for w in self._queue
            if (key is not None and w.key == key) or (kind == "beacon" == w.kind and w.item == item)
        ]:
            self._queue.remove(old)
        self._seq += 1
        self._queue.append(_Waiting(ORDER.index(kind), self._seq, now, kind, item, key))
        self._queue.sort()

    def take(self, now: float, held: bool) -> T | None:
        """Return the frame to send now, if any; `held`: the channel holds our frames (busy or keyed)."""
        self._drop_stale(now)
        if not self.waits:
            return self._pop() if self._queue else None
        if held or now < self._ours_until:
            if not self._held:
                self._held, self._held_since = True, now
            self._ready = None
            return None
        if self._held:
            # Held without a break since a frame of our own: the listening gap applies
            self._held, self._clear_at = False, now
            self._after_ours = self._held_since <= self._ours_until
        if not self._queue:
            return None
        head = self._queue[0].kind
        if self._ready is None or (head == "ack" and self._ready[0] != "ack"):
            self._ready = head, self._clear_at + self._wait(head)
        if now < self._ready[1]:
            return None
        self._ready = None
        self._ours_until = now + self.frame_sec
        return self._pop()

    def take_also(self, fits: Callable[[T], bool]) -> T | None:
        """Return the first waiting frame, in order, that goes out with the one just taken (`fits`)."""
        for waiting in self._queue:
            if fits(waiting.item):
                self._queue.remove(waiting)
                return waiting.item
        return None

    def _wait(self, kind: Kind) -> float:
        if kind == "ack":
            return 0.0 if self._after_ours else self._draws.uniform(0.0, self.frame_sec / 2)
        drawn = self._draws.uniform(0.0, 2 * self.frame_sec)
        return drawn + self.frame_sec if self._after_ours else drawn

    def _pop(self) -> T:
        return self._queue.pop(0).item

    def _drop_stale(self, now: float) -> None:
        for waiting in [w for w in self._queue if now - w.at > USE_SEC[w.kind]]:
            self._queue.remove(waiting)
            self._dropped(waiting.item, waiting.kind)


def kind_of(path_used: bool, info: bytes) -> Kind:
    """Return the kind of a frame by its information field; `path_used`: a hop of its path is used, so
    it is one we pass or repeat."""
    if path_used:
        return "pass"
    if info.startswith(b":") and len(info) > 11 and info[10:11] == b":":
        if _is_ack(info):
            return "ack"
        return "message" if b"{" in info[11:] else "answer"
    return "beacon"


def _is_ack(info: bytes) -> bool:
    try:
        message = parse_message(info[1:])
    except MessageError:
        return False
    return message.ack_id is not None or message.rej_id is not None


def key_of(source: str, info: bytes) -> tuple[str, bytes] | None:
    """Return what a newer frame of ours from `source` replaces while it waits: a message by addressee and
    id, an object or item by name, any other report by its kind; None for an ack or a message without id."""
    kind = info[:1]
    if kind == b":":
        text = info[11:]
        if info[10:11] != b":" or b"{" not in text or _is_ack(info):
            return None
        return source, info[1:10] + b"{" + text.rsplit(b"{", 1)[1].split(b"}", 1)[0]
    if kind == b";":
        return source, info[:10]
    if kind == b")":
        return source, b")" + info[1:11].replace(b"_", b"!").split(b"!", 1)[0]
    if kind == b"?":
        return source, info  # each general query its own
    return source, b"!" if kind in b"!=/@`'" else kind


class Batch:
    """The frames handed in one turn of the event loop, sent together in ORDER at its end; `soon` runs
    a call at the end of the turn."""

    def __init__(self, soon: Callable[[Callable[[], None]], None]) -> None:
        self._soon = soon
        self._sends: list[tuple[int, int, Callable[[], None]]] = []

    def add(self, kind: Kind, send: Callable[[], None]) -> None:
        self._sends.append((ORDER.index(kind), len(self._sends), send))
        if len(self._sends) == 1:
            self._soon(self.flush)

    def flush(self) -> None:
        sends, self._sends = sorted(self._sends, key=lambda s: s[:2]), []
        for _, _, send in sends:
            send()
