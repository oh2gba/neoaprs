"""The four ways a radio's control reaches the rig: the rigctld NeoAPRS runs, the operator's own rigctld or
flrig, and the Dummy. Each reads the dial and mode, sets the dial and the mode and keys the radio (`ptt`)."""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from . import rigctld
from .childprogram import Command
from .riglink import SET, LinkPtt, RigLink, RigSilent
from .rigmodels import Line, RigModel
from .rigprogram import NoProgram, RigFailed, RigProgram
from .rigptt import Flrig, Ptt, RigBusy, RigRefused, Rigctld, Unless, never
from .source import Backoff
from .tasks import TaskSet

log = logging.getLogger("neoaprs.rig")

ANSWER_SEC = 2.0  # the operator's program, on a fresh connection
RESTART_DELAYS_SEC = [1.0, 2.0, 5.0, 10.0, 30.0]
FOREIGN_TRIES = 3  # runs in a row whose program named another CAT port: it is not started again


@dataclass(frozen=True)
class RigReading:
    hz: int | None
    mode: str  # as the rig reported it; "" when unread
    at: float  # the loop's (monotonic) time of the question


class RigBackend(Protocol):
    ptt_data: bool  # `T 3` is sent for a key-down

    async def open(self) -> None: ...
    async def close(self) -> None: ...
    async def read(self) -> RigReading: ...
    async def set_freq(self, hz: int, unless: Unless = never) -> None: ...
    async def set_mode(self, mode: str, unless: Unless = never) -> None: ...
    def ptt(self) -> Ptt: ...


def _now() -> float:
    return asyncio.get_running_loop().time()


def _hz_of(text: str, who: str) -> int:
    try:
        hz = round(float(text))
    except (ValueError, OverflowError):
        raise RigSilent(f"{who} gave {text[:40]!r} for the frequency") from None
    if hz <= 0:
        raise RigSilent(f"{who} gave {text[:40]!r} for the frequency")
    return hz


class OwnRig:
    """The carried rigctld for a model on a CAT port: started, checked, restarted after a crash.

    `owed()` says whether a key-up is owed (the keyer's marker): then the first restart after a crash is at once."""

    def __init__(
        self,
        radio_id: int,
        model: RigModel,
        cat_port: str,
        speed: int | None,
        line: Line,
        home: Path,
        owed: Callable[[], bool],
        finder: Callable[[], Command | None] | None = None,
        program: RigProgram | None = None,
    ) -> None:
        self.radio_id, self.model, self.cat_port, self.speed, self.line, self.home = (
            radio_id,
            model,
            cat_port,
            speed,
            line,
            home,
        )
        self._owed = owed
        self.ptt_data = model.ptt_data and not line
        self.program = program or RigProgram(finder)
        self._retire = asyncio.Event()
        self._foreign = 0  # runs in a row that ended because the program named another CAT port
        self.link = RigLink(0, cat_port, foreign=self._named_another)
        self.program.on_ended = lambda code: self._retire.set()
        self.backoff = Backoff(list(RESTART_DELAYS_SEC))
        self.refused = False  # the no-devices switch keeps it from starting
        self._tasks = TaskSet(log, "rig")

    def describe(self) -> str:
        return f"rigctld for {self.model.maker} {self.model.name} on {self.cat_port}"

    def _named_another(self) -> None:
        self._foreign += 1
        self._retire.set()

    async def open(self) -> None:
        self._tasks.spawn(self._run(), "rig-program")

    async def _run(self) -> None:
        """Start rigctld, and again after it ended or proved not ours: at once while a key-up is owed (once per run
        that lasted), else after the back-off."""
        loop = asyncio.get_running_loop()
        at_once = True
        while True:
            self._retire.clear()
            try:
                port = await self.program.start(self.model, self.cat_port, self.speed, self.line, self.home)
            except FileNotFoundError:
                self.refused = True
                return
            except NoProgram as e:
                log.warning("%s is not started: %s", self.describe(), e)
                return
            except (RigFailed, ValueError) as e:
                log.warning("%s: %s", self.describe(), e)
                port = 0
            if port:
                began, identified, foreign = loop.time(), self.link.identified, self._foreign
                self.backoff.connected()
                self.link.point(port)
                await self._retire.wait()
                self.link.point(0)
                await self.program.stop()
                if self._foreign == foreign or self.link.identified > identified:
                    self._foreign = 0
                if self._foreign >= FOREIGN_TRIES:
                    log.error(
                        "%s: the program on its port named another CAT port %d times in a row: it is not started"
                        " again until the radio is",
                        self.describe(),
                        self._foreign,
                    )
                    return
                if loop.time() - began >= self.backoff.stable_after_sec:
                    at_once = True
            if at_once and self._owed():
                at_once = False
                log.info("%s is started again at once: a key-up is owed to the radio", self.describe())
                continue
            await asyncio.sleep(self.backoff.next_delay_sec())

    async def close(self) -> None:
        await self._tasks.cancel_all()
        await self.link.close()
        await self.program.stop()

    async def read(self) -> RigReading:
        at = _now()
        answers = await self.link.ask(["f", "m"])
        hz = _hz_of(answers[0], self.describe()) if answers else None
        mode = answers[1] if len(answers) > 1 and not answers[1].startswith("RPRT") else ""
        return RigReading(hz, mode, at)

    async def set_freq(self, hz: int, unless: Unless = never) -> None:
        (answer,) = await self.link.ask([f"F {hz}"], priority=SET, unless=unless)
        if answer != "RPRT 0":
            raise RigRefused(f"{self.describe()} answered {answer[:40]!r} to F {hz}", answered=True)

    async def set_mode(self, mode: str, unless: Unless = never) -> None:
        command = rigctld.mode_command(mode)
        (answer,) = await self.link.ask([command], priority=SET, unless=unless)
        if answer != "RPRT 0":
            raise RigRefused(f"{self.describe()} answered {answer[:40]!r} to {command}", answered=True)

    def ptt(self) -> Ptt:
        return LinkPtt(self.link, self.radio_id, self.ptt_data)


class OtherRigctld:
    """A rigctld the operator runs: a fresh short connection for each question; its cache is his."""

    ptt_data = False

    def __init__(self, host: str, port: int) -> None:
        self.host, self.port = host, port

    async def open(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def read(self) -> RigReading:
        at = _now()
        try:
            found = await rigctld.read_rig(self.host, self.port, ANSWER_SEC)
        except rigctld.RigError as e:
            raise RigSilent(f"rigctld at {self.host}:{self.port}: {e}") from None
        return RigReading(found.hz, found.mode, at)

    async def set_freq(self, hz: int, unless: Unless = never) -> None:
        try:
            await rigctld.set_freq(self.host, self.port, hz, ANSWER_SEC, unless)
        except rigctld.Busy:
            raise RigBusy() from None
        except rigctld.RigError as e:
            raise RigRefused(f"rigctld at {self.host}:{self.port}: {e}", answered=True) from None

    async def set_mode(self, mode: str, unless: Unless = never) -> None:
        try:
            await rigctld.set_mode(self.host, self.port, mode, ANSWER_SEC, unless)
        except rigctld.Busy:
            raise RigBusy() from None
        except rigctld.RigError as e:
            raise RigRefused(f"rigctld at {self.host}:{self.port}: {e}", answered=True) from None

    def ptt(self) -> Ptt:
        return Rigctld(self.host, self.port, ANSWER_SEC)


class FlrigRig:
    """flrig: no reading while it names no radio (its offline answers are made up)."""

    ptt_data = False

    def __init__(self, host: str, port: int) -> None:
        self.flrig = Flrig(host, port, ANSWER_SEC)

    async def open(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def read(self) -> RigReading:
        at = _now()
        try:
            if not await self.flrig.radio():
                raise RigSilent(f"{self.flrig.describe()} has no radio connected")
            return RigReading(await self.flrig.frequency(), await self.flrig.mode(), at)
        except RigSilent:
            raise
        except RigRefused as e:
            raise RigSilent(str(e)) from None

    async def set_freq(self, hz: int, unless: Unless = never) -> None:
        await self.flrig.set_frequency(hz, unless)

    async def set_mode(self, mode: str, unless: Unless = never) -> None:
        await self.flrig.set_mode(mode, unless)

    def ptt(self) -> Ptt:
        return Flrig(self.flrig.host, self.flrig.port, ANSWER_SEC)


class DummyPtt:
    """The Dummy radio's keying: every command is done at once."""

    def __init__(self, radio_id: int) -> None:
        self.radio_id = radio_id
        self.on = False

    def address(self) -> str:
        return f"dummy:{self.radio_id}"

    def describe(self) -> str:
        return "the Dummy radio's control"

    async def set(self, on: bool) -> None:
        self.on = on

    async def probe(self) -> None:
        pass


class DummyRig:
    """A made-up radio: its dial and mode are where they were last set."""

    ptt_data = False

    def __init__(self, radio_id: int, hz: int, mode: str = "PKTUSB") -> None:
        self.hz, self.mode = hz, mode
        self._ptt = DummyPtt(radio_id)

    async def open(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def read(self) -> RigReading:
        return RigReading(self.hz, self.mode, _now())

    async def set_freq(self, hz: int, unless: Unless = never) -> None:
        if unless():
            raise RigBusy()
        self.hz = hz

    async def set_mode(self, mode: str, unless: Unless = never) -> None:
        if unless():
            raise RigBusy()
        self.mode = mode

    def ptt(self) -> Ptt:
        return self._ptt
