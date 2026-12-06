"""What a modem does around a run of its program so that it never keys the radio in vain: it waits
while another program holds its sound card, runs without keying after a busy card until the card
opens, parks the keying port before a start and waits for the card to close after a stop.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

from . import cardbusy, keyingport
from .coded import Reason
from .mercury import Keying
from .source import MODEM_NOT_RUNNING as NOT_RUNNING
from .tasks import TaskSet

CARD_WAIT_SEC = 2.0  # how often a held card is read again
PROBE_SEC = 3.0  # a run without keying that is up this long with no audio error shows the card opens
PROBE_LIMIT_SEC = 30.0  # a run without keying not up by then (loop time) is ended and tried again after the back-off
RUN_LIMIT_SEC = PROBE_LIMIT_SEC  # the same for a run with keying
CLOSE_WAIT_SEC, CLOSE_POLL_SEC = 2.0, 0.1
CARD_IN_USE = "the sound card is in use by another program"
CARD_IN_USE_REASON = "sound_card_in_use"


class ProbeHold:
    """A modem whose line opens whenever its program listens: a run without keying takes no line and no frame."""

    probing: bool

    def frame_hold(self) -> Reason | str:
        return NOT_RUNNING if self.probing else super().frame_hold()  # type: ignore[misc]

    def refuses_line(self) -> Reason | str:
        return NOT_RUNNING if self.probing else super().refuses_line()  # type: ignore[misc]


class StartGuard:
    PROGRAM: str
    LOG: logging.Logger
    state: str
    sound_card: str
    keying: Keying
    _tasks: TaskSet
    _generation: int
    _waits: int
    _program: Any  # a childprogram.Program

    if TYPE_CHECKING:  # (given by ModemLife, which follows this class)

        def _set(self, state: str, problem: str, reason: str = "", quiet: bool = False) -> None: ...

        def _stop_run_later(self, name: str) -> None: ...

        def _gone(self, problem: str, reason: str) -> None: ...

        async def _launch(self) -> None: ...

        async def _end_probe(self) -> None:
            """End the run without keying (the program and what talks to it)."""

    def _init_guard(self) -> None:
        self.pause: Callable[[float], Awaitable[None]] = asyncio.sleep  # a test gives its own clock
        self.probe_needed = False  # a start failed on the sound card: the next runs key nothing
        self.probing = False  # the run now is one without keying
        self._probe_came = False  # the run without keying is up
        self._told: set[str] = set()  # what this wait said in the log already
        self._runs = 0  # the runs given a limit, so that a limit is only that run's
        self._run_came = False  # the run now came up

    def _guard_fresh(self) -> None:
        """A new start of the radio: the card is tried with its keying first."""
        self.probe_needed = False
        self._guard_ran()

    def _guard_ran(self) -> None:
        """The program runs for real: the wait is over."""
        self._told.clear()
        self._run_came = True

    def _first(self, what: str) -> bool:
        if what in self._told:
            return False
        self._told.add(what)
        return True

    def _next_wait(self) -> int:
        """Begin a wait that voids every earlier one (a relaunch after a back-off too)."""
        self._waits += 1
        return self._waits

    def _stale(self, generation: int, wait: int) -> bool:
        return generation != self._generation or wait != self._waits or self.state != "waiting"

    def _probe_stale(self, generation: int, wait: int) -> bool:
        """A run without keying may be `starting` (after a wait) or `waiting` (after a failure)."""
        return generation != self._generation or wait != self._waits or self.state == "stopped"

    # ---- the sound card another program holds
    async def _card_free(self) -> bool:
        """Return whether the start may go on; else the modem waits until the card is free."""
        found = await asyncio.to_thread(cardbusy.card_state, self.sound_card)
        if not isinstance(found, cardbusy.Holder):
            return True
        if self._first("card"):
            self.LOG.info(
                "%s is not started: the sound card %s is in use by %s (process %d)",
                self.PROGRAM,
                self.sound_card,
                found.program,
                found.pid,
            )
        self._set("waiting", CARD_IN_USE, CARD_IN_USE_REASON, quiet=True)
        self._tasks.spawn(self._card_wait(self._generation, self._next_wait()), f"{self.PROGRAM.lower()}-card-wait")
        return False

    async def _card_wait(self, generation: int, wait: int) -> None:
        while True:
            await self.pause(CARD_WAIT_SEC)
            if self._stale(generation, wait):
                return
            if not isinstance(await asyncio.to_thread(cardbusy.card_state, self.sound_card), cardbusy.Holder):
                break
        self._set("starting", "")
        await self._launch()

    # ---- the run without keying
    def _probe_keying(self, keying: Keying) -> Keying:
        """Return the keying of the run about to start: none while the card has not been seen to open."""
        self.probing = self.probe_needed
        if not self.probing:
            return keying
        self.LOG.log(
            logging.INFO if self._first("probe") else logging.DEBUG,
            "%s is started without keying until its sound card opens",
            self.PROGRAM,
        )
        self._probe_came = False
        self._tasks.spawn(self._probe_limit(self._generation, self._waits), f"{self.PROGRAM.lower()}-probe-limit")
        return Keying("vox")

    async def _probe_limit(self, generation: int, wait: int) -> None:
        await asyncio.sleep(PROBE_LIMIT_SEC)
        if self._probe_stale(generation, wait) or not self.probing or self._probe_came:
            return
        self.LOG.info(
            "%s's run without keying did not come up within %g s: it is ended and tried again later",
            self.PROGRAM,
            PROBE_LIMIT_SEC,
        )
        self._stop_run_later(f"{self.PROGRAM.lower()}-probe-stop")
        self._gone(f"{self.PROGRAM} did not come up", "not_started")

    def _probe_up(self) -> None:
        """The run without keying is up: unless its audio fails within PROBE_SEC, the real start follows."""
        self._probe_came = True
        self._tasks.spawn(self._probe_over(self._generation, self._waits), f"{self.PROGRAM.lower()}-probe")

    async def _probe_over(self, generation: int, wait: int) -> None:
        await self.pause(PROBE_SEC)
        if self._probe_stale(generation, wait) or not self.probing:
            return
        self.LOG.info("%s's sound card opened: it is started with its keying", self.PROGRAM)
        self.probing = self.probe_needed = False
        await self._end_probe()
        if not self._probe_stale(generation, wait):
            await self._launch()

    # ---- every run with keying
    def _limit_run(self) -> None:
        """Give the run just started RUN_LIMIT_SEC to come up."""
        self._runs += 1
        self._run_came = False
        self._tasks.spawn(
            self._run_limit(self._generation, self._waits, self._runs), f"{self.PROGRAM.lower()}-run-limit"
        )

    async def _run_limit(self, generation: int, wait: int, run: int) -> None:
        await asyncio.sleep(RUN_LIMIT_SEC)
        if self._probe_stale(generation, wait) or run != self._runs or self._run_came or self.probing:
            return
        self.LOG.warning(
            "%s did not come up within %g s: it is ended and started again later", self.PROGRAM, RUN_LIMIT_SEC
        )
        self._stop_run_later(f"{self.PROGRAM.lower()}-run-stop")
        self._gone(f"{self.PROGRAM} did not come up", "not_started")

    # ---- the keying port and the card around a run
    async def _park(self, keying: Keying) -> None:
        if keyingport.wanted(keying):
            await asyncio.to_thread(keyingport.park, keying.device)

    async def _stop_program(self) -> None:
        """End the run, blocking in a thread, then wait for its sound card to close."""
        card, pid = self.sound_card, self._program.pid
        threads = frozenset() if pid is None else await asyncio.to_thread(cardbusy.threads_of, card, pid)
        await asyncio.to_thread(self._program.stop)
        self.probing = False
        await self._card_closed(card, threads)

    async def _card_closed(self, card: str, threads: frozenset[int]) -> None:
        """Wait, up to CLOSE_WAIT_SEC, until the ended run's threads hold none of the card's substreams."""
        for _ in range(round(CLOSE_WAIT_SEC / CLOSE_POLL_SEC)):
            if not await asyncio.to_thread(cardbusy.still_open, card, threads):
                return
            await self.pause(CLOSE_POLL_SEC)
        if await asyncio.to_thread(cardbusy.still_open, card, threads):
            self.LOG.info(
                "%s ended, and the sound card %s is still open %g s after", self.PROGRAM, card, CLOSE_WAIT_SEC
            )
