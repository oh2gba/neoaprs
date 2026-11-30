"""Key a radio through a rig program as its modem says PTT ON and PTT OFF.

One task sends every command, one at a time: it brings the rig to what is wanted, ends a key-down at its
limit, repeats a key-up until the program confirms it, and asks the program while idle.
"""

import asyncio
import logging
import math
import time
from collections.abc import Callable
from pathlib import Path

from .coded import Reason
from .rigptt import Ptt, RigRefused
from .tasks import Failures, TaskSet

log = logging.getLogger("neoaprs.rig")

RIG_SILENT = Reason("the rig program does not answer", "radio.rig_silent")
PROBLEMS = ("", "rig_silent", "rig_keyed_long")
PROBE_SEC = 10.0
RETRY_SEC = (0.2, 0.5, 1.0, 2.0, 5.0)
SHOUT_SEC = 60.0  # an unconfirmed key-up is logged again this often
STOP_SEC = 5.0
# a key-down given up on may still reach the rig after the key-up that followed it: key up again this much later
RECHECK_SEC = 5.0
# a stopped keyer asks for its key-up this long, then leaves it to the marker and the next start
LEFT_MAX_SEC = 120.0

# keyers stopped before their key-up was confirmed, by address; a keyer started on that address takes over
_left: dict[str, "RigKeyer"] = {}


def owed(address: str) -> bool:
    """Return whether a stopped keyer of `address` still owes the rig a key-up."""
    keyer = _left.get(address)
    return keyer is not None and keyer.maybe_keyed


async def key_up_waited(address: str, limit_sec: float) -> bool:
    """Wait up to `limit_sec` until no stopped keyer of `address` owes a key-up or a second one after a key-down
    given up on; return whether none does."""
    keyer = _left.get(address)
    if keyer is None:
        return True
    try:
        async with asyncio.timeout(limit_sec):
            await keyer._ended.wait()
    except TimeoutError:
        return False
    return not keyer.maybe_keyed


def _why(e: BaseException) -> str:
    return str(e) if isinstance(e, RigRefused) else f"{type(e).__name__}: {e}"


class RigKeyer:
    """Follows `key(on, limit_sec)`; `problem` is a code of PROBLEMS, `holds()` why no frame may go.

    `marker`: a file that exists while the rig may be keyed, so that a later run keys up what an
    ended one left keyed; nothing else makes a keyer send a key-up it did not key down."""

    def __init__(
        self,
        ptt: Ptt,
        changed: Callable[[], None],
        monotonic: Callable[[], float] = time.monotonic,
        marker: Path | None = None,
    ) -> None:
        self.ptt, self._changed, self.monotonic, self.marker = ptt, changed, monotonic, marker
        self.want = False
        self.state: bool | None = None  # what the program confirmed last; None: not known
        self.answering: bool | None = None
        self.failing = False  # the latest command was refused or not answered
        self.keyed_long = False
        self.maybe_keyed = False  # a key-down was sent and no key-up confirmed since
        self.key_downs = 0
        self.latency_sec: float | None = None  # of the latest key-down: asked to confirmed
        self._modem_on = False
        self._deadline = math.inf
        self._asked_at = 0.0
        self._shouted = -math.inf
        self._next_probe = 0.0
        self._recheck_at = math.inf
        self._given_up = False  # a key-down got no answer: it may reach the rig late
        self._stopping = self._taken = False
        self._retries = 0
        self._wake = asyncio.Event()
        self._up = asyncio.Event()  # set while no key-up is owed
        self._up.set()
        self._ended = asyncio.Event()  # set once its task has ended
        self._stopped_at = math.inf
        self._finishing: asyncio.Task[None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._tasks = TaskSet(log, "rig")

    def describe(self) -> str:
        return self.ptt.describe()

    def start(self) -> None:
        marked = self._marked()
        self._loop = asyncio.get_running_loop()
        if (old := _left.pop(self.ptt.address(), None)) is not None and old is not self and old._loop is self._loop:
            self._take_over(old)
        if marked and not self.maybe_keyed:
            log.warning("%s: a key-down of an earlier run may not have ended: key-up is sent", self.describe())
            self._may_be_keyed(True)
        self._tasks.spawn(self._drive(), "rig-drive")

    @property
    def problem(self) -> str:
        if self.failing or self.answering is False:
            return "rig_silent"
        return "rig_keyed_long" if self.keyed_long else ""

    def holds(self) -> Reason | str:
        """Return why no frame may go: the program does not answer, or a key-up is not confirmed."""
        return RIG_SILENT if self.failing or self.answering is not True else ""

    def key(self, on: bool, limit_sec: float = math.inf) -> None:
        """Key down for at most `limit_sec`, or key up: the modem's PTT ON and PTT OFF."""
        if self._stopping or on == self._modem_on:
            if not on:
                self._end_long()
            return
        self._modem_on = on
        if on:
            self.want = True
            self._deadline, self._asked_at = self.monotonic() + limit_sec, self.monotonic()
        else:
            self.want = False
            self._end_long()
        self._wake.set()

    def extend(self, seconds: float) -> None:
        """Let the key-down under way last `seconds` longer."""
        if self.want:
            self._deadline += seconds
            self._wake.set()

    async def stop(self, final: bool = False) -> None:
        """Stop following; key up and wait up to STOP_SEC for the confirmation.

        A cancelled stop goes on in the background; a key-up not confirmed by then is asked for until it is, or
        with `final` (the radio is removed or keyed otherwise) given up."""
        if self._finishing is None:
            owed = self.maybe_keyed
            self._stopping, self._modem_on, self.want = True, False, False
            self._stopped_at = self.monotonic()
            self._wake.set()
            _left[self.ptt.address()] = self
            self._finishing = asyncio.get_running_loop().create_task(self._finish(owed, final), name="rig-stop")
        await asyncio.shield(self._finishing)
        if final:
            await self._give_up()

    async def end(self) -> None:
        """End for good a keyer that was stopped: what it still owes after the stop's limit is given up."""
        await self.stop(final=True)

    async def _finish(self, owed: bool, final: bool) -> None:
        try:
            async with asyncio.timeout(STOP_SEC):
                await self._up.wait()
        except TimeoutError:
            if not final:
                log.error(
                    "the radio may still be keyed: %s did not confirm the key-up before the radio stopped; it is asked again",
                    self.describe(),
                )
            return
        if owed and not self._taken:
            log.info("%s: key-up confirmed", self.describe())

    async def _give_up(self) -> None:
        """Send nothing more: a key-up still owed is given up with an ERROR."""
        if _left.get(self.ptt.address()) is self:
            del _left[self.ptt.address()]
        if self._taken or not self._tasks:
            return
        if self.maybe_keyed or self._given_up or self._recheck_at < math.inf:
            log.error(
                "the radio may still be keyed: %s did not confirm the key-up, and is not asked again as the radio's keying is gone",
                self.describe(),
            )
        await self._tasks.cancel_all()

    def _take_over(self, old: "RigKeyer") -> None:
        """Go on with what a stopped keyer of this address still owes the rig."""
        old._taken = True
        for task in old._tasks:
            task.cancel()
        owed = old.maybe_keyed or old._given_up or old._recheck_at < math.inf
        old._may_be_keyed(False)
        if owed:
            self._may_be_keyed(True)
            self._given_up = True  # its command under way is abandoned

    def _idle(self) -> bool:
        return not self.want and not self.maybe_keyed and self._recheck_at == math.inf

    async def _drive(self) -> None:
        try:
            await self._steps()
        finally:
            self._ended.set()
        if self._idle() and _left.get(self.ptt.address()) is self:
            del _left[self.ptt.address()]

    async def _steps(self) -> None:
        failures = Failures(f"the keying through {self.describe()}")
        while not (self._stopping and self._idle()):
            if self.monotonic() - self._stopped_at >= LEFT_MAX_SEC:
                log.error(
                    "the radio may still be keyed: %s did not confirm the key-up within %g s of the radio's stop;"
                    " the next start of the radio keys it up first",
                    self.describe(),
                    LEFT_MAX_SEC,
                )
                return
            try:
                await self._step()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                failures.failed(e)
                await asyncio.sleep(RETRY_SEC[-1])
            else:
                failures.worked()

    async def _step(self) -> None:
        self._wake.clear()
        now = self.monotonic()
        if self.want and now >= self._deadline:
            self._dead_man()
        if not self.want and now >= self._recheck_at:
            self._recheck_at = math.inf
            self._may_be_keyed(True)
        if self.want and self.state is not True:
            await self._key_down()
        elif not self.want and self.maybe_keyed:
            if not await self._key_up():
                await self._wait(self.monotonic() + RETRY_SEC[min(self._retries, len(RETRY_SEC) - 1)])
                self._retries += 1
        elif not self.want and not self._stopping and now >= self._next_probe:
            await self._probe()
        else:
            await self._wait(min(self._deadline if self.want else self._recheck_at, self._probe_at()))

    def _probe_at(self) -> float:
        return math.inf if self.want or self._stopping else self._next_probe

    async def _wait(self, until: float) -> None:
        """Wait for a change of what is wanted, or until `until`."""
        if (left := until - self.monotonic()) <= 0:
            return
        try:
            async with asyncio.timeout(left if left < math.inf else None):
                await self._wake.wait()
        except TimeoutError:
            pass

    async def _key_down(self) -> None:
        was, self.state = self.maybe_keyed, None
        self._may_be_keyed(True)
        try:
            # the key-down's limit bounds a command that is not answered too
            async with asyncio.timeout(max(0.0, self._deadline - self.monotonic())) as limit:
                await self.ptt.set(True)
        except asyncio.CancelledError:
            self._given_up = True
            raise
        except Exception as e:
            answered = isinstance(e, RigRefused) and e.answered
            if answered:
                self._may_be_keyed(was)  # it keyed nothing; what an earlier command left stays owed
            else:
                self._given_up = True
            if limit.expired():
                self._dead_man()
            else:
                self.want = False
                self._refused(True, _why(e))
            return
        self.state, self._recheck_at, self._given_up = True, math.inf, False
        self._confirmed(True)

    async def _key_up(self) -> bool:
        self.state = None
        try:
            await self.ptt.set(False)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self._refused(False, _why(e))
            return False
        self.state = False
        if self._given_up:
            self._given_up, self._recheck_at = False, self.monotonic() + RECHECK_SEC
        self._may_be_keyed(False)
        self._confirmed(False)
        return True

    def _dead_man(self) -> None:
        log.error(
            "the radio was keyed for longer than its frame and the modem has not ended it: key-up is sent to %s",
            self.describe(),
        )
        self.want, self.keyed_long = False, True
        self._changed()

    def _end_long(self) -> None:
        """The modem ended its key-down: a key-down cut by the limit is no longer shown once the rig is up."""
        if self.keyed_long and not self._modem_on and self.state is False:
            self.keyed_long = False
            self._changed()

    def _marked(self) -> bool:
        """Whether an earlier run marked a key-down at this address; a mark that cannot be read may be one."""
        if self.marker is None:
            return False
        try:
            return self.marker.read_text("utf-8").strip() == self.ptt.address()
        except FileNotFoundError:
            return False
        except (OSError, ValueError) as e:
            log.info("%s: the mark %s cannot be read (%s): it is taken as this one's", self.describe(), self.marker, e)
            return True

    def _may_be_keyed(self, keyed: bool) -> None:
        if keyed == self.maybe_keyed:
            return
        self.maybe_keyed = keyed
        (self._up.clear if keyed else self._up.set)()
        try:
            if self.marker is not None:
                if self.marker.is_dir():
                    self.marker.rmdir()
                if keyed:
                    self.marker.write_text(self.ptt.address(), "utf-8")
                else:
                    self.marker.unlink(missing_ok=True)
        except OSError as e:
            log.debug("%s: the mark of a key-down in %s: %s", self.describe(), self.marker, e)

    def _refused(self, target: bool, why: str) -> None:
        was = self.problem
        self.failing, self.answering = True, False
        now = self.monotonic()
        if target:
            log.warning(
                "%s did not key the radio (%s): the frame goes out unheard, and frames wait until it answers",
                self.describe(),
                why,
            )
        elif now - self._shouted >= SHOUT_SEC:
            self._shouted = now
            log.error(
                "the radio may still be keyed: %s did not confirm the key-up (%s); it is asked again",
                self.describe(),
                why,
            )
        if self.problem != was:
            self._changed()

    def _confirmed(self, target: bool) -> None:
        was, unconfirmed = self.problem, self.failing and not target
        self.failing, self.answering, self._retries = False, True, 0
        if target:
            self.key_downs += 1
            self.latency_sec = self.monotonic() - self._asked_at
            log.debug("%s keyed the radio in %.3f s", self.describe(), self.latency_sec)
        else:
            if unconfirmed:
                self._shouted = -math.inf
                log.warning("%s confirmed the key-up", self.describe())
            self._end_long()
        if self.problem != was:
            self._changed()

    async def _probe(self) -> None:
        """Ask the program whether it answers; a key-down wanted meanwhile ends the question."""
        self._next_probe = self.monotonic() + PROBE_SEC
        asking = asyncio.ensure_future(self.ptt.probe())
        woken = asyncio.ensure_future(self._wake.wait())
        try:
            await asyncio.wait((asking, woken), return_when=asyncio.FIRST_COMPLETED)
        finally:
            woken.cancel()
            if not asking.done():
                asking.cancel()
                self._next_probe = 0.0
        if asking.cancelled() or not asking.done():
            return
        if (e := asking.exception()) is not None:
            if self.answering is not False:
                log.warning(
                    "%s does not answer (%s): frames for the radio wait until it does", self.describe(), _why(e)
                )
                self.answering = False
                self._changed()
            return
        if self.answering is not True or self.failing:
            log.info("%s answers", self.describe())
            self.answering = True
            self.failing = False  # no key-up is owed while it is asked
            self._changed()
