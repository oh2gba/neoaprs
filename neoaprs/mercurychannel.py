"""Keyed, busy and SNR state of the Mercury HF modem from its control port (mixin of `Mercury`).

`hold` supplies the carrier sense the modem lacks: no frame goes while keyed, or busy as long as `HoldBudget` allows.
"""

import asyncio
import logging
import math
import time

from .mercury import (
    BUSY_HOLD_MAX_SEC,
    FRAME_SEC,
    KEY_TEST_SEC,
    MODE,
    RIG_FRAME_SEC,
    RIG_MARGIN_SEC,
    TUNE_SEC,
    ControlEvent,
)
from .busyhold import HoldBudget
from .reading import Pending, Reading
from .signal import Signal
from .tasks import TaskSet
from .coded import Reason

log = logging.getLogger("neoaprs.mercury")

TRANSMITTING = Reason("the radio is transmitting", "radio.transmitting")
CHANNEL_BUSY = Reason("the channel is busy", "radio.channel_busy")
AUTO_STALE_SEC = 1.0
LEARNT = ": a lasting change of the noise, now taken as the quiet channel"
# A `PTT ON` without `PTT OFF` for this long, no test on, is not believed, and the program is ended
# (a choice, not a measurement).
KEYED_MAX_SEC = 2 * FRAME_SEC + 5.0
# A frame handed to Mercury and not keyed for this long since the last hand or PTT is not believed waiting.
HANDED_MAX_SEC = KEYED_MAX_SEC
KEYED_TOO_LONG = "Mercury kept the radio keyed too long and is started again"


class Channel:
    state: str
    problem: str
    test: str
    changed: Signal[[]]
    frames_keyed: int
    attached: str
    _generation: int
    _tasks: TaskSet

    def _end_run(self, problem: str) -> bool:
        raise NotImplementedError

    @property
    def deaf(self) -> bool:
        raise NotImplementedError

    def _rig_ptt(self, on: bool, limit_sec: float) -> None:
        raise NotImplementedError

    def _rig_release(self) -> None:
        raise NotImplementedError

    def _watch_keyed(self) -> None:
        """A key-down began: end the program if it lasts too long."""
        self._tasks.spawn(self._keyed_limit(self._generation, self.frames_keyed), "mercury-keyed-limit")

    async def _keyed_limit(self, generation: int, keying: int) -> None:
        """End our own program when one key-down outlasts KEYED_MAX_SEC with no test on: its end lowers the line."""
        while True:
            await asyncio.sleep(KEYED_MAX_SEC)
            if generation != self._generation or keying != self.frames_keyed or not self.keyed:
                return
            if not self.test:
                break
        if self.attached:
            return
        log.warning("Mercury: PTT ON and no PTT OFF for over %g s: it is ended", KEYED_MAX_SEC)
        self._end_run(KEYED_TOO_LONG)

    def _rig_limit(self) -> float:
        """Return how long a key-down through a rig program may last: its frame, tone or test, and a margin."""
        return {"tune": TUNE_SEC, "key": KEY_TEST_SEC}.get(self.test, RIG_FRAME_SEC) + RIG_MARGIN_SEC

    def _init_channel(self) -> None:
        self.keyed = False
        self.busy = False
        self._mercury_busy = False
        self._auto_at = -math.inf  # (no spectrum yet: a zero is a time on a machine just switched on)
        # SNR of the latest decoded frame, dB.
        self.snr: float | None = None
        self._reading = Pending()
        # -inf, not 0: a zero would mean "keyed at boot" on a machine that was just switched on.
        self._keyed_at = -math.inf
        self._keyed_since = self._busy_since = 0.0
        self._hold = HoldBudget()
        self._told_long: set[str] = set()
        self._handed = self._keyed_upto = 0
        self._handed_at = -math.inf

    def _clear_channel(self) -> None:
        """Forget the state the modem reported; the rig is let go."""
        self._rig_release()
        self.keyed = self.busy = self._mercury_busy = False
        self._auto_at = -math.inf
        self._reading.clear()
        self._hold = HoldBudget()
        self._handed = self._keyed_upto = 0

    def frame_handed(self) -> None:
        """A frame was written to Mercury's KISS line: it is on its way to the air until a PTT ON keys it."""
        self._handed += 1
        self._handed_at = time.monotonic()

    def _event(self, event: ControlEvent) -> None:
        now = time.monotonic()
        if event.kind == "ptt":
            self._on_ptt(event.on, now)
        elif event.kind == "busy":
            self._on_busy(event.on, now)
        elif event.kind == "snr" and event.value is not None:
            self.snr = event.value
            self._reading.put(Reading(snr=event.value), now)
        else:
            return
        self.changed.emit()

    def take_reading(self) -> Reading:
        """Return the SNR reported for the frame that just arrived on the broadcast port, if any."""
        now = time.monotonic()
        self.frame_heard(now)
        return self._reading.take(now)

    def frame_heard(self, now: float) -> None:
        """A Mercury frame was decoded: the run of busy without traffic ends."""
        self._hold.heard(now)

    def _on_ptt(self, on: bool, now: float) -> None:
        """Record keying or release; on release log how long the radio was keyed."""
        if on and not self.keyed:
            self.frames_keyed += 1
            self._keyed_since = now
            if not self.test and self._keyed_upto < self._handed:
                self._keyed_upto += 1
            self._told_long.discard("keyed")
            self._watch_keyed()
        elif not on and self.keyed:
            what = {"tune": "the tune tone", "key": "the keying test"}.get(self.test, f"frame {self.frames_keyed}")
            log.info("Mercury: the radio was keyed for %.1f s (%s)", now - self._keyed_since, what)
        self.keyed, self._keyed_at = on, now
        self._rig_ptt(on, self._rig_limit())

    def _on_busy(self, on: bool, now: float) -> None:
        """Record Mercury's detector state, used while the spectrum is not read."""
        self._mercury_busy = on
        if not self.auto_live(now):
            self._set_busy(on, now, "")

    def auto_live(self, now: float) -> bool:
        """Return True if the automatic control has a spectrum younger than AUTO_STALE_SEC."""
        return now - self._auto_at < AUTO_STALE_SEC

    def auto_busy(self, on: bool, now: float, learnt: bool = False, width: int = 0) -> None:
        """Record the automatic control's verdict; it rules while it is fed.

        `learnt`: a clear that came because what stayed was taken as the noise; `width`: the signal's bands."""
        was = self.auto_live(now)
        self._auto_at = now
        if not was:
            log.info("Mercury: the channel is judged by the spectrum, not by the modem's fixed threshold")
        if on != self.busy:
            self._set_busy(on, now, " (by the spectrum)", learnt, width)
            self.changed.emit()
        elif on and "busy" not in self._told_long and not self._hold.holds(now):
            self._tell_long()  # the page no longer says the frames wait
            self.changed.emit()

    @property
    def busy_holds(self) -> bool:
        """Whether the channel is busy and still holds our frames."""
        return self.busy and self._hold.holds(time.monotonic())

    def auto_lost(self, now: float) -> None:
        """Fall back to Mercury's own detector when the spectrum is lost."""
        if self._auto_at > -math.inf:
            self._auto_at = -math.inf
            log.info("Mercury: the spectrum is not read any more, the channel is judged by the modem's own detector")
            if self.busy != self._mercury_busy:
                self._set_busy(self._mercury_busy, now, "")
                self.changed.emit()

    def _set_busy(self, on: bool, now: float, how: str, learnt: bool = False, width: int = 0) -> None:
        """Record busy or clear; on clear log how long the channel was busy and how wide the signal was."""
        if on and not self.busy:
            self._busy_since = now
            self._told_long.discard("busy")
        elif not on and self.busy:
            lasted, allowed = now - self._busy_since, self._hold.allowed_sec
            log.info(
                "Mercury: the channel was busy for %.1f s%s%s%s%s",
                lasted,
                how,
                f" ({width} bands wide)" if width else "",
                f" (our frames were held for the first {allowed:g} s)" if lasted > allowed else "",
                LEARNT if learnt else "",
            )
        self._hold.busy(on, now)
        self.busy = on

    def _frames_handed(self) -> bool:
        if self._keyed_upto >= self._handed:
            return False
        if time.monotonic() - max(self._handed_at, self._keyed_at) < HANDED_MAX_SEC:
            return True
        log.info("Mercury: %d frames handed to it were never keyed", self._handed - self._keyed_upto)
        self._keyed_upto = self._handed
        return False

    def keyed_now(self, now: float) -> bool:
        """Return whether the radio is keyed as far as it is believed (`now` monotonic)."""
        return self.keyed and now - self._keyed_at < KEYED_MAX_SEC

    def hold(self) -> str:
        """Return why no frame may go now (keyed, or recently busy), or ""."""
        now = time.monotonic()
        # The spectrum may stop without the link reporting it.
        if self._auto_at > -math.inf and not self.auto_live(now):
            self.auto_lost(now)
        if self.test or self.keyed_now(now):
            return TRANSMITTING
        if self.busy and self._hold.holds(now):
            return CHANNEL_BUSY
        self._tell_long()
        return ""

    def describe(self) -> str:
        """Return the modem in a few words, e.g. "Mercury DATAC3, listening, SNR 3 dB"."""
        if self.state == "waiting":
            return f"Mercury {MODE}: {self.problem}"
        if self.state != "running":
            return f"Mercury {MODE}, {self.state}"
        held = self.hold()
        words = (
            ("tuning" if self.test == "tune" else "keyed" if self.test == "key" else "transmitting")
            if held == TRANSMITTING
            else "channel busy"
            if held == CHANNEL_BUSY
            else "hearing nothing"
            if self.deaf
            else "listening"
        )
        snr = f", SNR {self.snr:.0f} dB" if self.snr is not None else ""
        return f"Mercury {MODE}, {words}{snr}"

    def _tell_long(self) -> None:
        """Log once per state that a keyed or busy state outlasted the hold."""
        if self.keyed and "keyed" not in self._told_long:
            self._told_long.add("keyed")
            log.warning(
                "Mercury: PTT ON and no PTT OFF for over %g s: not believed, frames are sent again", KEYED_MAX_SEC
            )
        if self.busy and "busy" not in self._told_long:
            self._told_long.add("busy")
            if self._hold.allowed_sec >= BUSY_HOLD_MAX_SEC:
                log.warning(
                    "Mercury: the channel has been busy for over %g s: it no longer holds our frames", BUSY_HOLD_MAX_SEC
                )
            else:
                log.info(
                    "Mercury: the channel is still busy after %g s: it no longer holds our frames"
                    " (a run of busy with no frame decoded holds them %g s beyond the first %g s of each busy)",
                    self._hold.allowed_sec,
                    self._hold.budget_sec,
                    self._hold.floor_sec,
                )
