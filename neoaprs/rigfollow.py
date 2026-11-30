"""The keying of a radio by its control (mixin of the modems): keying `rig`, `rig:rts` or `rig:dtr`.

The modem keys nothing itself then; its PTT ON and PTT OFF are followed here (rigkeyer.py) through the
control its driver gives it (`control`, rigcontrol.py). A run without keying keys nothing through it either.
"""

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from .coded import Reason
from .mercury import Keying, keying_of
from .rigkeyer import RIG_SILENT, RigKeyer
from .rigptt import Ptt
from .signal import Signal

log = logging.getLogger("neoaprs.rig")

MARKER_FILE = "rig-keyed"  # exists while the rig may be keyed (rigkeyer.RigKeyer)
NO_CONTROL = Reason("the radio has no control to key it", "radio.no_control")


class Control(Protocol):
    """What a modem asks of its radio's control (rigcontrol.RigControl)."""

    def ptt(self) -> Ptt: ...

    def holds(self) -> Reason | str: ...


def rig_keying(text: str) -> Keying | None:
    """Return the keying a setting names when the radio's control keys, else None."""
    try:
        keying = keying_of(text)
    except ValueError:
        return None
    return keying if keying.by_control else None


class RigFollow:
    changed: Signal[[]]
    home: Path
    keyed: bool
    test: str
    probing: bool
    rig: RigKeyer | None = None
    control: Control | None = None  # the radio's control, given by its driver; it outlives a modem's run
    _rig_keying: Keying | None = None

    if TYPE_CHECKING:  # (given by the modem's other parts)

        def _frames_handed(self) -> bool:
            """Whether a frame was handed to the modem and is not yet keyed."""

    async def _rig_begin(self, keying: Keying) -> None:
        """Follow the modem through the control when `keying` is by the control; the same keying keeps its keyer."""
        if keying == self._rig_keying and self.rig is not None:
            return
        await self._rig_end()
        self._rig_keying = keying if keying.by_control else None
        if keying.by_control and self.control is not None:
            rig = RigKeyer(self.control.ptt(), self.changed.emit, marker=self.home / MARKER_FILE)
            rig.start()
            self.rig = rig
            log.info("the radio is keyed through %s", rig.describe())
        elif keying.by_control:
            log.warning("the radio is to be keyed by its control, and it has none: its frames wait")

    async def _rig_end(self) -> None:
        """Key up and stop following; a stop cancelled meanwhile goes on in the background (RigKeyer.stop)."""
        rig, self.rig, self._rig_keying = self.rig, None, None
        if rig is not None:
            await rig.stop()

    def _rig_ptt(self, on: bool, limit_sec: float) -> None:
        if self.rig is not None and not (on and self.probing):
            self.rig.key(on, limit_sec)

    def _rig_release(self) -> None:
        """Key up: the modem's keying is over, whatever it said last (it stopped, died or is not heard)."""
        if self.rig is not None:
            self.rig.key(False)

    def _rig_holds(self) -> Reason | str:
        if self.rig is not None:
            return self.rig.holds() or (self.control.holds() if self.control is not None else "")
        if self._rig_keying is not None:
            return NO_CONTROL if self.control is None else RIG_SILENT
        return self.control.holds() if self.control is not None else ""

    def on_air(self) -> bool:
        """Whether the radio is keyed, about to be (a frame handed), or a key-down is not known to be over."""
        rig = self.rig
        return (
            self.keyed
            or bool(self.test)
            or self._frames_handed()
            or (rig is not None and (rig.want or rig.maybe_keyed))
        )

    @property
    def rig_problem(self) -> str:
        """`rig_silent`, `rig_keyed_long`, `no_control` (keyed by a control it does not have) or ""; "" for a radio
        keyed otherwise."""
        if self.rig is not None:
            return self.rig.problem
        return "no_control" if self._rig_keying is not None and self.control is None else ""
