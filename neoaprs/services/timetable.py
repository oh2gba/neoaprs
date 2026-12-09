"""The radios' timetables: each radio that follows one is set to the frequency of the row in force by its control.

A row is set once when it begins, at the start, when the timetable is ticked again or changed, and after a test of
ours ends; a dial turned meanwhile is left alone. Nothing is set while the radio sends or one of our tests runs, nor
after a frequency was chosen by hand. A row the radio refuses or never confirms is tried again after RETRY_SEC,
doubling up to RETRY_MAX_SEC, until the next row, a new control, the end of a test of ours or a change of the
timetable.
"""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from neoaprs.clock import Clock, utcnow
from neoaprs.config import Config
from neoaprs.radiospec import RadioId, RadioSpec
from neoaprs.radiotype import RadioTypeError
from neoaprs.rigcontrol import RigControl, rig_mode_of
from neoaprs.tasks import TaskSet, every
from neoaprs.timetable import InForce, in_force, stored_rows

log = logging.getLogger("neoaprs.rig")

TICK_SEC = 5.0
RETRY_SEC = 60.0
RETRY_MAX_SEC = 3600.0


def _has_timetable(spec: RadioSpec) -> bool:
    """Whether the radio's type has a timetable at all."""
    try:
        return spec.rtype.field("timetable") is not None
    except RadioTypeError:
        return False


def follows(spec: RadioSpec) -> bool:
    """Whether the radio follows a timetable that has rows."""
    try:
        rtype = spec.rtype
    except RadioTypeError:
        return False
    if not spec.enabled or spec.removed or not rtype.can.dial or rtype.field("timetable") is None:
        return False
    return bool(spec.value("timetable_on")) and stored_rows(str(spec.value("timetable"))) != ()


@dataclass(frozen=True)
class _Retry:
    control: RigControl
    row: InForce
    at: datetime
    wait_sec: float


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
        self._retry: dict[RadioId, _Retry] = {}  # a row the radio did not take, and when it is tried again
        self._picked: set[RadioId] = set()  # chosen by hand: not set until the tick is stored as off
        self._tested = False
        self._tasks = TaskSet(log, "timetable")

    async def start(self) -> None:
        if not self._tasks:
            self._tasks.spawn(every(self.tick_sec, self.tick, "the timetables", at_start=True), "timetable")

    async def stop(self) -> None:
        await self._tasks.cancel_all()

    def picked(self, spec: RadioSpec) -> bool:
        """A frequency was chosen by hand: whether that stops the radio following its timetable (not during a test
        of ours, after which the timetable takes over again). When it does, the radio is not set from now on."""
        if not follows(spec) or self._testing(self._clock()):
            return False
        self._picked.add(spec.id)
        return True

    def forget(self, radio: RadioId) -> None:
        """Set the radio to the row in force at the next tick, as at the start."""
        self._set.pop(radio, None)
        self._retry.pop(radio, None)
        self._picked.discard(radio)

    def settings_changed(self, previous: Config, config: Config) -> None:
        """A timetable ticked again is followed afresh; a changed one tries a row the radio did not take at once."""
        was = {spec.id: spec for spec in previous.radios}
        for spec in config.radios:
            old = was.get(spec.id)
            if old is None or not _has_timetable(spec) or not _has_timetable(old):
                self.forget(spec.id)
            elif spec.value("timetable_on") and not old.value("timetable_on"):
                self.forget(spec.id)
            elif old.value("timetable") != spec.value("timetable"):
                self._retry.pop(spec.id, None)

    async def tick(self) -> None:
        now = self._clock()
        testing = self._testing(now)
        if self._tested and not testing:
            self._set.clear()
            self._retry.clear()
        self._tested = testing
        for spec in self._config().radios:
            if not follows(spec):
                self.forget(spec.id)
            elif not testing and spec.id not in self._picked:
                await self._follow(spec, now)

    async def _follow(self, spec: RadioSpec, now: datetime) -> None:
        control = self._controls(spec.id)
        row = in_force(stored_rows(str(spec.value("timetable"))), now)
        if control is None or row is None or self._set.get(spec.id) == (control, row):
            return
        retry = self._retry.get(spec.id)
        if retry is not None and (retry.control, retry.row) != (control, row):
            del self._retry[spec.id]
            retry = None
        if retry is not None and now < retry.at:
            return
        if control.on_air() or control.pending_hz is not None:
            return
        if await control.set_dial(row.hz, rig_mode_of(spec)):
            return
        if retry is None:
            log.info("radio %d follows its timetable: %d Hz from %s", spec.id, row.hz, row.since.strftime("%H:%M UTC"))
        self._set[spec.id] = (control, row)
        control.settled().add_done_callback(lambda done: self._dropped(spec.id, control, row, done))

    def _dropped(self, radio: RadioId, control: RigControl, row: InForce, done: "asyncio.Future[int | None]") -> None:
        """A row the radio did not take is tried again later, each time after twice as long."""
        if done.cancelled() or done.result() is not None or self._set.get(radio) != (control, row):
            return
        del self._set[radio]
        retry = self._retry.get(radio)
        if retry is None or (retry.control, retry.row) != (control, row):
            wait = RETRY_SEC
            log.info("radio %d did not take %d Hz from its timetable: it is tried again later", radio, row.hz)
        else:
            wait = min(retry.wait_sec * 2, RETRY_MAX_SEC)
        self._retry[radio] = _Retry(control, row, self._clock() + timedelta(seconds=wait), wait)
