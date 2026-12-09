"""The radios' timetables: each radio that follows one is set to the frequency of the row in force by its control.

A row is set once when it begins, at the start, when the timetable is ticked again or changed, and after a test of
ours ends; a dial turned meanwhile is left alone. Nothing is set while the radio sends or one of our tests runs.
"""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime

from neoaprs.clock import Clock, utcnow
from neoaprs.config import Config
from neoaprs.radiospec import RadioId, RadioSpec
from neoaprs.radiotype import RadioTypeError
from neoaprs.rigcontrol import RigControl, rig_mode_of
from neoaprs.tasks import TaskSet, every
from neoaprs.timetable import InForce, in_force, stored_rows

log = logging.getLogger("neoaprs.rig")

TICK_SEC = 5.0


def follows(spec: RadioSpec) -> bool:
    """Whether the radio follows a timetable that has rows."""
    try:
        rtype = spec.rtype
    except RadioTypeError:
        return False
    if not spec.enabled or spec.removed or not rtype.can.dial or rtype.field("timetable") is None:
        return False
    return bool(spec.value("timetable_on")) and stored_rows(str(spec.value("timetable"))) != ()


class Timetables:
    def __init__(
        self,
        config: Callable[[], Config],
        controls: Callable[[RadioId], RigControl | None],
        testing: Callable[[datetime], bool],
        clock: Clock = utcnow,
        tick_sec: float = TICK_SEC,
    ) -> None:
        self._config, self._controls, self._testing, self._clock = config, controls, testing, clock
        self.tick_sec = tick_sec
        self._set: dict[RadioId, tuple[RigControl, InForce]] = {}  # the row each radio's control was set to
        self._tested = False
        self._tasks = TaskSet(log, "timetable")

    async def start(self) -> None:
        if not self._tasks:
            self._tasks.spawn(every(self.tick_sec, self.tick, "the timetables", at_start=True), "timetable")

    async def stop(self) -> None:
        await self._tasks.cancel_all()

    def picked(self, spec: RadioSpec) -> bool:
        """A frequency was chosen by hand: whether that stops the radio following its timetable (not during a test
        of ours, after which the timetable takes over again)."""
        return follows(spec) and not self._testing(self._clock())

    async def tick(self) -> None:
        now = self._clock()
        testing = self._testing(now)
        if self._tested and not testing:
            self._set.clear()
        self._tested = testing
        for spec in self._config().radios:
            if not follows(spec):
                self._set.pop(spec.id, None)
            elif not testing:
                await self._follow(spec, now)

    async def _follow(self, spec: RadioSpec, now: datetime) -> None:
        control = self._controls(spec.id)
        row = in_force(stored_rows(str(spec.value("timetable"))), now)
        if control is None or row is None or self._set.get(spec.id) == (control, row):
            return
        if control.on_air() or control.pending_hz is not None:
            return
        if await control.set_dial(row.hz, rig_mode_of(spec)):
            return
        log.info("radio %d follows its timetable: %d Hz from %s", spec.id, row.hz, row.since.strftime("%H:%M UTC"))
        self._set[spec.id] = (control, row)
        control.settled().add_done_callback(lambda done: self._dropped(spec.id, control, row, done))

    def _dropped(self, radio: RadioId, control: RigControl, row: InForce, done: "asyncio.Future[int | None]") -> None:
        """A row the radio did not take is set again at the next tick."""
        if not done.cancelled() and done.result() is None and self._set.get(radio) == (control, row):
            del self._set[radio]
