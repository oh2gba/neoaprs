"""The rig program a Sound card radio is keyed through when its keying is flrig or rigctld (mixin of the modems).

The modem keys nothing itself then; its PTT ON and PTT OFF are followed here (rigkeyer.py).
"""

import logging
from pathlib import Path

from .coded import Reason
from .mercury import Keying, keying_of
from .rigkeyer import RigKeyer
from .rigptt import ptt_for
from .signal import Signal

log = logging.getLogger("neoaprs.rig")

MARKER_FILE = "rig-keyed"  # exists while the rig may be keyed (rigkeyer.RigKeyer)


def rig_keying(text: str) -> Keying | None:
    """Return the keying a setting names when it is a rig program's, else None."""
    try:
        keying = keying_of(text)
    except ValueError:
        return None
    return keying if keying.rig else None


class RigFollow:
    changed: Signal[[]]
    home: Path
    rig: RigKeyer | None = None
    _rig_keying: Keying | None = None

    async def _rig_begin(self, keying: Keying) -> None:
        """Follow the modem with the rig program of `keying`, or with none; the same keying keeps its keyer."""
        if keying == self._rig_keying and self.rig is not None:
            return
        await self._rig_end()
        if keying.rig:
            host, port = keying.address
            ptt = ptt_for(keying.kind, host, port)
            rig = RigKeyer(ptt, self.changed.emit, marker=self.home / MARKER_FILE)
            rig.start()
            self.rig, self._rig_keying = rig, keying
            log.info("the radio is keyed through %s", rig.describe())

    async def _rig_end(self) -> None:
        """Key up and stop following; a stop cancelled meanwhile goes on in the background (RigKeyer.stop)."""
        rig, self.rig, self._rig_keying = self.rig, None, None
        if rig is not None:
            await rig.stop()

    def _rig_ptt(self, on: bool, limit_sec: float) -> None:
        if self.rig is not None:
            self.rig.key(on, limit_sec)

    def _rig_release(self) -> None:
        """Key up: the modem's keying is over, whatever it said last (it stopped, died or is not heard)."""
        if self.rig is not None:
            self.rig.key(False)

    def _rig_holds(self) -> Reason | str:
        return self.rig.holds() if self.rig is not None else ""

    @property
    def rig_problem(self) -> str:
        """`rig_silent`, `rig_keyed_long` or ""; "" for a radio keyed otherwise."""
        return self.rig.problem if self.rig is not None else ""
