"""What the Tnc does with a frame it may send.

A frame of a Packet or LoRa radio is written at the end of the loop's turn, frames of one turn in the
order of their kind (txdoor.py). A Mercury radio's frames wait in its door while the modem holds the
channel; on a packing radio a frame too long for one Mercury frame is packed (airpack.py), and a second
waiting frame goes in the same Mercury frame when both fit.
"""

import logging
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Protocol

from . import airpack, ax25, kiss
from .mercury import FRAME_SEC, frame_words
from .packet import Packet
from .radiotype import RadioId, RadioType
from .signal import Signal
from .tnc2line import text_of
from .tncmode import packet_of, printable
from .txdoor import Batch, Kind, TxDoor, key_of, kind_of

log = logging.getLogger("neoaprs.tnc")


@dataclass(frozen=True)
class Outgoing:
    """A frame handed to the line: its bytes, and how it fits a packing radio (None on any other)."""

    port: object  # the line it was handed for: it is written only while that line is open
    raw: bytes
    frame: ax25.Frame
    fit: airpack.Fit | None = None


class Refuses(Protocol):
    """The transmit interlock (interlock.py): the reason nothing may be sent now, or None."""

    def refused(self, kind: str) -> str | None: ...


class Line(Protocol):
    """What the sender needs of the Tnc."""

    radio_id: RadioId
    packet: Signal[[Packet]]
    # a frame handed was not sent: True when it waited longer than it is of use, False when refused
    unsent: Signal[[ax25.Frame, bool]]
    handed: Callable[[], None]

    @property
    def _port(self) -> object: ...
    @property
    def is_dummy(self) -> bool: ...
    @property
    def rtype(self) -> RadioType: ...
    @property
    def label(self) -> str: ...
    @property
    def usable(self) -> bool: ...
    @property
    def interlock(self) -> Refuses | None: ...
    def now(self) -> datetime: ...
    def _held(self) -> str: ...
    def _modem(self) -> object | None: ...
    def _write(self, port: Any, data: bytes) -> bool: ...
    def _note(self, text: str) -> None: ...
    def why_unusable(self) -> str: ...


def _tells(tnc: Line) -> bool:
    """Whether the log has the words of each frame: on an HF radio."""
    return tnc.rtype.kind == "hf"


# Runs a call after a delay on the event loop and returns True; False where no loop runs
Later = Callable[[float, Callable[[], None]], bool]


class Sender:
    def __init__(self, tnc: Line, later: Later) -> None:
        self._tnc = tnc
        self._later = later
        self._out = Batch(lambda call: None if later(0.0, call) else call())
        # A Mercury radio's frames wait in its door: the modem does not listen before it sends
        draws = random.Random()  # noqa: S311 (waiting times, no secret)
        self.door: TxDoor[Outgoing] = TxDoor(FRAME_SEC, True, draws, self._dropped)
        self._pumping = False  # a look of the door is due

    def transmit(self, raw: bytes, frame: ax25.Frame, cut: bool = False) -> bool:
        """Hand the frame on unless the interlock, the line or the type's limits refuse it; True if handed."""
        tnc = self._tnc
        if tnc.interlock is not None and tnc.interlock.refused("frame"):
            return False
        port = tnc._port
        if not tnc.usable or port is None:
            tnc._note(f"not sent: {tnc.why_unusable()}")
            if _tells(tnc):
                log.info(
                    "%s: a frame from %s (%d bytes) was not sent: %s",
                    tnc.label,
                    frame.source,
                    len(raw),
                    tnc.why_unusable(),
                )
            return False
        if why := tnc.rtype.limits.too_long(raw, text_of(frame)):
            tnc._note(printable(f"not sent: {why}: {frame.tnc2()}"))
            log.warning("%s: a frame was not sent: %s", tnc.label, why)
            return False
        self.hand(port, raw, frame, cut)
        return True

    def hand(self, port: object, raw: bytes, frame: ax25.Frame, cut: bool) -> None:
        """Take a frame the Tnc may send now on `port`; `cut`: its path was cut before."""
        kind = kind_of(any(hop.repeated for hop in frame.path), frame.info)
        rtype = self._tnc.rtype
        if not rtype.limits.waits:
            self._out.add(kind, lambda: self._send_now(port, [Outgoing(port, raw, frame)]))
            return
        limits = rtype.limits
        fitted = (
            airpack.fit(raw, frame, limits.max_frame, cut) if limits.packs and limits.max_frame is not None else None
        )
        key = None if kind == "pass" else key_of(str(frame.source), frame.info)
        self.door.put(Outgoing(port, raw, frame, fitted), kind, time.monotonic(), key)
        self.pump_soon()

    def withdraw(self, info: bytes) -> bool:
        """Take a frame with this information field out of the door while it still waits; True if one was."""
        return self.door.take_also(lambda waiting: waiting.frame.info == info) is not None

    def pump_soon(self, delay: float = 0.0) -> None:
        """Let the door look again after `delay`, or at once where no loop runs."""
        if self._pumping:
            return
        self._pumping = True
        if not self._later(delay, self._pump):
            self._pump(again=False)

    def _pump(self, again: bool = True) -> None:
        """Send what the door lets go now, with a second frame packed beside it where both fit."""
        self._pumping = False
        tnc = self._tnc
        if tnc.interlock is not None and (why := tnc.interlock.refused("frame")):
            while (waiting := self.door.take_also(lambda other: True)) is not None:
                self._refused(waiting.frame, why)
        # a line that takes no frames now holds them as a busy channel does
        first = self.door.take(time.monotonic(), bool(tnc._held()) or not tnc.usable)
        if first is not None:
            going = [first]
            most = self._tnc.rtype.limits.max_frame
            if first.fit is not None and most is not None:
                fit = first.fit
                second = self.door.take_also(
                    lambda other: (
                        other.port is first.port
                        and other.fit is not None
                        and airpack.fits_together([fit, other.fit], most)
                    )
                )
                if second is not None:
                    going.append(second)
            self._send_now(first.port, going)
        if again and len(self.door):
            self.pump_soon(min(0.1, max(0.005, self.door.frame_sec / 40)))

    def _dropped(self, item: Outgoing, kind: Kind) -> None:
        tnc = self._tnc
        tnc._note(printable(f"not sent: it waited for the channel longer than it is of use: {item.frame.tnc2()}"))
        log.info("%s: a frame (%s) waited for the channel longer than it is of use: not sent", tnc.label, kind)
        tnc.unsent.emit(item.frame, True)

    def _refused(self, frame: ax25.Frame, why: str) -> None:
        tnc = self._tnc
        tnc._note(printable(f"not sent: {why}: {frame.tnc2()}"))
        log.info("%s: a frame that waited was not sent: %s", tnc.label, why)
        tnc.unsent.emit(frame, False)

    def _send_now(self, port: object, going: list[Outgoing]) -> None:
        """Write the frames handed in this turn of the loop, or let go by the door, as one frame on the air."""
        tnc = self._tnc
        fits = [one.fit for one in going if one.fit is not None]
        data = airpack.air_bytes(fits) if len(fits) == len(going) else going[0].raw
        if port is not tnc._port or not tnc._write(port, kiss.encode(data)):
            for one in going:
                self._refused(one.frame, "the line was closed" if port is not tnc._port else "the write failed")
            return
        if tnc._modem() is not None:
            tnc.handed()
        for one in going:
            cut = one.fit is not None and one.fit.packet.cut
            raw, frame = (
                (one.fit.packet.raw, one.fit.packet.frame) if one.fit is not None and cut else (one.raw, one.frame)
            )
            packet = packet_of("out", raw, frame, tnc.now(), tnc.is_dummy, radio_id=tnc.radio_id)
            tnc._note(printable(f"sent {frame.tnc2()}"))
            if _tells(tnc):
                packed = f", packed with {len(going) - 1} more" if len(going) > 1 else ", packed" if data != raw else ""
                log.info("%s%s", frame_words("out", len(data), packet.source, None), packed)
            tnc.packet.emit(replace(packet, path_cut=True) if cut else packet)
