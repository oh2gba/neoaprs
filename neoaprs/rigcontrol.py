"""A radio's control: the one way NeoAPRS reads the radio's dial and mode, sets its dial and keys it through
its CAT port, whichever program answers for it (rigbackends.py).

Owned by the radio's driver from the radio's start to its stop; a restart of the modem keeps it. The rig is
the truth: a dial turned by hand is followed and never put back.
"""

import asyncio
import ipaddress
import logging
import math
import socket
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from . import rigkeyer
from .childprogram import Command
from .claims import Claim, Claims
from .coded import Reason
from .mercury import CONTROL, DIAL_TEXT, keying_of
from .radiospec import RadioSpec
from .rigbackends import DummyRig, FlrigRig, OtherRigctld, OwnRig, RigBackend, RigReading
from .rigfollow import MARKER_FILE, Control
from .rigkeyer import RIG_SILENT
from .rigmodels import Line, models
from .rigptt import FLRIG_NAMES, Ptt, RigBusy, RigRefused, Unless
from .rigsetting import HAMLIB, program_host, rig_of
from .serialprobe import claim_value
from .signal import Signal
from .tasks import TaskSet

__all__ = ["ControlSlot", "RigControl", "RigReading", "RigSpec", "spec_of"]

log = logging.getLogger("neoaprs.rig")

READ_SEC = 2.0
LOOKUP_SEC = 2.0  # for the addresses of a program's host name, for its claim
CONFIRM_SEC = 1.0  # the reading that confirms a set is asked at least this long after it
AFTER_KEY_SEC = 1.0  # no question for this long after a key-up
KEYED_POLL_SEC = 0.25
ANSWER_ROOM_SEC = 6.0  # the longest a program takes to answer (riglink's LINK_ANSWER_SEC): a write of the mode step
# starts only with this much left of RETUNE_WAIT_SEC
IDLE_POLL_SEC = 0.1
RETUNE_WAIT_SEC = 30.0  # for the radio to be idle, and again for the reading that confirms the set
KEYUP_WAIT_SEC = 10.0
ON_AIR_READ_SEC = 15.0  # on the air for longer than any frame, tone or test: it is read all the same
RETUNING = Reason("the radio is changing frequency", "radio.retuning")
NO_ANSWER = Reason("the radio does not answer", "radio.rig_no_answer")
DUMMY_HZ = round(float(DIAL_TEXT.split()[0]) * 1_000_000)

Kind = Literal["hamlib", "rigctld", "flrig", "dummy"]
State = Literal["starting", "answers", "silent"]
# the modes in which a radio sends the sound card's audio (6.2); keyed by the control with `T 1`, plain USB is the
# microphone on many radios
DATA_MODES = frozenset({"PKTUSB", "USBD1", "USBD2", "USBD3", "ISBUSB"})
LINE_MODES = DATA_MODES | {"USB"}
FLRIG_DATA_MODES = frozenset({"DATA-U", "PKT-U", "D-U", "DIGU", "DIG-U", "USB-D"})


@dataclass(frozen=True)
class RigSpec:
    radio_id: int
    kind: Kind
    model: int | None = None
    cat_port: str = ""
    speed: int | None = None
    line: Line = ""  # the CAT port's RTS or DTR keys (`rig:rts`, `rig:dtr`)
    host: str = ""
    port: int = 0
    by_control: bool = False  # the keying is `rig`, `rig:rts` or `rig:dtr`
    dial_hz: int | None = None  # the operator's last choice, where the Dummy starts

    @property
    def address(self) -> str:
        """The keyers' address of this control (rigkeyer's take-over of an owed key-up)."""
        return f"own:{self.radio_id}" if self.kind == HAMLIB else ""


def spec_of(spec: RadioSpec) -> RigSpec | None:
    """Return the radio's control as its settings name it; None for a radio without one."""
    can = spec.rtype.can
    dial = spec.value("dial") if can.dial else None
    if spec.rtype.dummy:
        return RigSpec(spec.id, "dummy", dial_hz=dial) if can.dial else None
    if not can.rig_control:
        return None
    try:
        rig = rig_of(str(spec.value("rig")))
    except ValueError:
        return None
    kind, device = keying_parts(str(spec.settings.get("keying", "")))
    by_control = kind == CONTROL and spec.rtype.field("keying") is not None
    if rig.kind == HAMLIB:
        line: Line = "rts" if by_control and device == "rts" else "dtr" if by_control and device == "dtr" else ""
        return RigSpec(
            spec.id,
            "hamlib",
            rig.model,
            str(spec.value("rig_port")),
            spec.value("rig_speed"),
            line,
            by_control=by_control,
            dial_hz=dial,
        )
    if rig.program:
        host, port = rig.host_port
        kind_of: Kind = "rigctld" if rig.kind == "rigctld" else "flrig"
        return RigSpec(spec.id, kind_of, host=host, port=port, by_control=by_control, dial_hz=dial)
    return None


def keying_parts(text: str) -> tuple[str, str]:
    """Return a keying setting's kind and device; ("", "") for one that is none."""
    try:
        keying = keying_of(text)
    except ValueError:
        return "", ""
    return keying.kind, keying.device


def rig_mode_of(spec: RadioSpec) -> str:
    """Return the mode the radio's control sets with each frequency chosen; "" for none."""
    return str(spec.value("rig_mode")) if spec.rtype.field("rig_mode") is not None else ""


def is_mode(mode: str, wanted: str, kind: Kind) -> bool:
    """Whether the rig's mode is the Hamlib mode `wanted`, as the control's program names it."""
    if kind == "flrig":
        return mode.strip().upper() in FLRIG_NAMES.get(wanted, (wanted,))
    return mode == wanted


def mode_warns(mode: str, kind: Kind, by_control: bool, data: bool, wanted: str = "") -> bool:
    """Whether the rig's mode is not the one a frequency choice sets (`wanted`), or without one outside the modes in
    which the radio sends the sound card (6.2); never when unread."""
    if not mode:
        return False
    if wanted:
        return not is_mode(mode, wanted, kind)
    if kind == "dummy":
        return False
    plain = by_control and not data  # keyed by the control with `T 1`
    if kind == "flrig":
        name = mode.upper()
        if plain and name == "USB":
            return True
        return not ("USB" in name or name in FLRIG_DATA_MODES)
    return mode not in (DATA_MODES if plain else LINE_MODES)


def backend_of(spec: RigSpec, home: Path, finder: Callable[[], Command | None] | None = None) -> RigBackend:
    if spec.kind == "hamlib":
        model = models()[spec.model] if spec.model is not None else None
        if model is None:
            raise ValueError("a radio model is needed")
        return OwnRig(
            spec.radio_id,
            model,
            spec.cat_port,
            spec.speed,
            spec.line,
            home,
            lambda: (home / MARKER_FILE).exists(),
            finder,
        )
    if spec.kind == "rigctld":
        return OtherRigctld(spec.host, spec.port)
    if spec.kind == "flrig":
        return FlrigRig(spec.host, spec.port)
    return DummyRig(spec.radio_id, spec.dial_hz or DUMMY_HZ)


class RigControl:
    """`changed()` is called when what the page shows changes; `idle()` says whether the radio may change its
    frequency now; `keyed_by_rig()` whether the rig is or is about to be keyed (no question goes then)."""

    def __init__(
        self,
        spec: RigSpec,
        home: Path,
        changed: Callable[[], None],
        idle: Callable[[], bool],
        keyed_by_rig: Callable[[], bool],
        *,
        backend: RigBackend | None = None,
        finder: Callable[[], Command | None] | None = None,
    ) -> None:
        self.spec, self.home = spec, home
        self._changed, self._idle, self._keyed_by_rig = changed, idle, keyed_by_rig
        self.backend = backend if backend is not None else backend_of(spec, home, finder)
        self.state: State = "starting"
        self.reading: RigReading | None = None
        self.pending_hz: int | None = None
        self.retuning = False  # a frequency chosen and not yet set: new frames wait
        self._set_at: float | None = None
        self._settled: asyncio.Future[int | None] | None = None
        self._next_read = 0.0
        self._keyed_at = -math.inf
        self._on_air_since: float | None = None
        self._wake = asyncio.Event()
        self._tasks = TaskSet(log, "rig")
        self._told_refused = False

    def describe(self) -> str:
        what = {"hamlib": "rigctld", "rigctld": "the operator's rigctld", "flrig": "flrig", "dummy": "the Dummy"}
        return f"the control of radio {self.spec.radio_id} ({what[self.spec.kind]})"

    async def start(self) -> None:
        await self.backend.open()
        self._tasks.spawn(self._read_loop(), "rig-read")

    async def stop(self) -> None:
        """Stop reading, wait (at most KEYUP_WAIT_SEC) for a key-up a stopped keyer owes, then close."""
        await self._tasks.cancel_all()
        if self.spec.address and not await rigkeyer.key_up_waited(self.spec.address, KEYUP_WAIT_SEC):
            log.error(
                "the radio may still be keyed: %s did not confirm the key-up within %g s; the next start keys it up first",
                self.describe(),
                KEYUP_WAIT_SEC,
            )
        await self.backend.close()
        self.retuning, self.pending_hz = False, None
        self._settle(None)

    def ptt(self) -> Ptt:
        return self.backend.ptt()

    def on_air(self) -> bool:
        """Whether the radio is keyed or about to be: no question is asked of it then."""
        return self._keyed_by_rig()

    @property
    def answers(self) -> bool:
        return self.state == "answers"

    def mode_warns(self, wanted: str = "") -> bool:
        mode = self.reading.mode if self.reading is not None else ""
        return mode_warns(mode, self.spec.kind, self.spec.by_control, self.backend.ptt_data, wanted)

    def holds(self) -> Reason | str:
        """Why no new frame may go now: the frequency is being changed, or our own rigctld that keys is silent."""
        if self.retuning:
            return RETUNING
        if self.spec.kind == "hamlib" and self.spec.by_control and self.state == "silent":
            return RIG_SILENT
        return ""

    async def set_dial(self, hz: int, mode: str = "") -> str:
        """Choose a frequency, and the mode to set with it ("" leaves the mode): they are set once the radio is idle;
        return "" or a refusal code."""
        if self.pending_hz is not None:
            return "dial.busy"
        self.pending_hz, self.retuning, self._set_at = hz, True, None
        self._settled = asyncio.get_running_loop().create_future()
        self._changed()
        self._tasks.spawn(self._retune(hz, mode), "rig-retune")
        return ""

    def settled(self) -> "asyncio.Future[int | None]":
        """The outcome of the latest choice: the frequency the reading after the set confirmed, or None when it
        was dropped or refused."""
        if self._settled is None:
            self._settled = asyncio.get_running_loop().create_future()
            self._settled.set_result(None)
        return self._settled

    async def test(self) -> RigReading | Reason:
        """Ask the dial and mode now."""
        try:
            reading = await self.backend.read()
        except Exception as e:
            log.info("%s: %s", self.describe(), e)
            return NO_ANSWER
        self._took(reading)
        return reading

    # ---- the frequency change
    async def _retune(self, hz: int, mode: str) -> None:
        try:
            if await self._set_when_idle(hz, mode):
                await self._confirmation(hz)
        except Exception:
            log.exception("%s: the change to %d Hz failed", self.describe(), hz)
            self._unpend()

    async def _set_when_idle(self, hz: int, mode: str) -> bool:
        """Set `hz`, then `mode`, once the radio is idle, never while it is on the air; return whether `hz` was set.

        New frames wait until both are done, at most RETUNE_WAIT_SEC from the choice."""
        loop = asyncio.get_running_loop()
        until = loop.time() + RETUNE_WAIT_SEC
        try:
            done = await self._when_idle(lambda unless: self.backend.set_freq(hz, unless), until)
        except RigRefused as e:
            log.warning("%s did not set %d Hz: %s", self.describe(), hz, e)
            self._unpend()
            return False
        if not done:
            log.info("%s: the radio was not idle within %g s: %d Hz is not set", self.describe(), RETUNE_WAIT_SEC, hz)
            self._unpend()
            return False
        if mode:
            await self._set_mode(hz, mode, until)
        self.retuning, self._set_at = False, loop.time()
        self._next_read = self._set_at + CONFIRM_SEC
        self._wake.set()
        self._changed()
        return True

    async def _when_idle(self, write: Callable[[Unless], Awaitable[None]], until: float, room: float = 0.0) -> bool:
        """Write once the radio is idle and again after a write it went on the air before; return False when it was
        not idle by `until`, or `room` before it. A refusal is raised."""
        loop = asyncio.get_running_loop()
        while True:
            while not self._idle():
                if loop.time() + room >= until:
                    return False
                await asyncio.sleep(IDLE_POLL_SEC)
            if room and loop.time() + room > until:
                return False
            try:
                await write(lambda: not self._idle())
            except RigBusy:
                continue
            return True

    async def _set_mode(self, hz: int, mode: str, until: float) -> None:
        """Set the mode after the dial; a dial the mode change moved is set to `hz` once more. All of it ends by
        `until`: what would not fit is left out. A mode the rig refuses is logged and the frequency stays chosen."""
        try:
            if not await self._when_idle(lambda unless: self.backend.set_mode(mode, unless), until, ANSWER_ROOM_SEC):
                log.info("%s: no time was left within %g s for the mode %s", self.describe(), RETUNE_WAIT_SEC, mode)
                return
        except RigRefused as e:
            log.info("%s did not set the mode %s: %s", self.describe(), mode, e)
            return
        moved = await self._dial_now(until)
        if moved is None or moved == hz:
            return
        log.info("%s: the mode %s moved the dial to %d Hz: %d Hz is set once more", self.describe(), mode, moved, hz)
        try:
            if not await self._when_idle(lambda unless: self.backend.set_freq(hz, unless), until, ANSWER_ROOM_SEC):
                log.info("%s: no time was left within %g s to set %d Hz again", self.describe(), RETUNE_WAIT_SEC, hz)
        except RigRefused as e:
            log.info("%s did not set %d Hz again: %s", self.describe(), hz, e)

    async def _dial_now(self, until: float) -> int | None:
        """Return the dial read CONFIRM_SEC after the mode (past the program's cache of the dial), by the reader's
        rule: not while the rig is keyed nor AFTER_KEY_SEC after it. None when that does not fit before `until` or
        the rig does not answer: the reader's next reading shows the dial then."""
        loop = asyncio.get_running_loop()
        due = loop.time() + CONFIRM_SEC
        while True:
            now = loop.time()
            if self._keyed_by_rig():
                self._keyed_at = now
            if max(due, self._keyed_at + AFTER_KEY_SEC) + ANSWER_ROOM_SEC > until:
                return None
            if now >= max(due, self._keyed_at + AFTER_KEY_SEC) and self._idle() and not self._keyed_by_rig():
                break
            await asyncio.sleep(IDLE_POLL_SEC)
        try:
            async with asyncio.timeout_at(until):
                reading = await self.backend.read()
        except Exception as e:
            log.info("%s: the dial after the mode was not read: %s", self.describe(), e)
            return None
        self._took(reading)
        return reading.hz

    async def _confirmation(self, hz: int) -> None:
        """Wait for the reading that confirms the set; a radio silent after it does not keep the choice pending."""
        settled = self._settled
        if settled is None:
            return
        try:
            async with asyncio.timeout(RETUNE_WAIT_SEC):
                await asyncio.shield(settled)
        except TimeoutError:
            if self._settled is settled and self.pending_hz == hz:
                log.info("%s: no reading confirmed %d Hz within %g s", self.describe(), hz, RETUNE_WAIT_SEC)
                self._unpend()

    def _unpend(self) -> None:
        self.pending_hz, self.retuning, self._set_at = None, False, None
        self._settle(None)
        self._changed()

    def _settle(self, hz: int | None) -> None:
        if self._settled is not None and not self._settled.done():
            self._settled.set_result(hz)

    # ---- the reader
    async def _read_loop(self) -> None:
        while True:
            await self._read_due()
            await self._read_once()

    async def _read_due(self) -> None:
        """Wait until a question is due: READ_SEC after the last, never while keyed nor AFTER_KEY_SEC after it."""
        loop = asyncio.get_running_loop()
        while True:
            self._wake.clear()
            now = loop.time()
            if not self._keyed_by_rig():
                self._on_air_since = None
            elif self._on_air_since is None:
                self._on_air_since = now
            if self._on_air_since is not None and now - self._on_air_since < ON_AIR_READ_SEC:
                self._keyed_at = now
                wait = KEYED_POLL_SEC
            else:
                due = max(self._next_read, self._keyed_at + AFTER_KEY_SEC)
                if now >= due:
                    return
                wait = due - now
            try:
                async with asyncio.timeout(wait):
                    await self._wake.wait()
            except TimeoutError:
                pass

    async def _read_once(self) -> None:
        loop = asyncio.get_running_loop()
        try:
            reading = await self.backend.read()
        except Exception as e:
            if self.state != "silent":
                log.warning("%s does not answer (%s)", self.describe(), e if isinstance(e, RigRefused) else repr(e))
                self.state = "silent"
                self._changed()
        else:
            self._took(reading)
        self._next_read = max(self._next_read, loop.time() + READ_SEC)

    def _took(self, reading: RigReading) -> None:
        was = (self.state, self.reading.hz if self.reading else None, self.reading.mode if self.reading else "")
        if self.state != "answers":
            log.info("%s answers: %s Hz %s", self.describe(), reading.hz, reading.mode or "(no mode)")
        self.state, self.reading = "answers", reading
        confirmed = self._set_at is not None and reading.at >= self._set_at + CONFIRM_SEC
        if confirmed:
            if reading.hz != self.pending_hz:
                log.info("%s: the radio is on %s Hz, not the %s Hz set", self.describe(), reading.hz, self.pending_hz)
            self.pending_hz, self._set_at = None, None
            self._settle(reading.hz)
        if confirmed or was != (self.state, reading.hz, reading.mode):
            self._changed()


async def program_addresses(spec: RigSpec) -> tuple[str, ...]:
    """Return the addresses of the host name of the operator's program, for its claim; none for an address, a
    control of another kind or a name not looked up in LOOKUP_SEC."""
    if spec.kind not in ("rigctld", "flrig") or _is_address(spec.host) or program_host(spec.host) == "loopback":
        return ()
    try:
        async with asyncio.timeout(LOOKUP_SEC):
            infos = await asyncio.get_running_loop().getaddrinfo(spec.host, spec.port, type=socket.SOCK_STREAM)
    except (OSError, TimeoutError) as e:
        log.debug("the program's host %s was not looked up for its claim: %s", spec.host, e)
        return ()
    return tuple(str(info[4][0]) for info in infos)


def _is_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        return False
    return True


def control_claim(spec: RigSpec, addresses: Sequence[str] = ()) -> Claim | None:
    """Return what the control holds in the station's table: its CAT port, or the operator's program.

    A program on this computer's loopback is one, by whatever name or address (`addresses`: the host name's,
    `program_addresses`), so that no radio's key-up through it ends another's frame."""
    if spec.kind == "hamlib" and (port := claim_value(spec.cat_port)):
        return Claim("serial", port, spec.radio_id)
    if spec.kind in ("rigctld", "flrig"):
        return Claim("serial", f"rig {program_host(spec.host, addresses)}:{spec.port}", spec.radio_id)
    return None


class Modem(Protocol):
    changed: Signal[[]]
    control: Control | None

    def on_air(self) -> bool: ...


class ControlSlot:
    """The control a driver owns for its radio: made at the radio's start from its settings, given to its modem,
    stopped after the modem at the radio's stop."""

    def __init__(
        self, holder: int, claims: Claims, home: Path, finder: Callable[[], Command | None] | None = None
    ) -> None:
        self.holder, self.claims, self.home, self.finder = holder, claims, home, finder
        self.control: RigControl | None = None

    async def start(self, spec: RadioSpec, modem: Modem) -> None:
        await self.stop(modem)
        rig = spec_of(spec)
        if rig is None:
            return
        claim = control_claim(rig, await program_addresses(rig))
        if claim is not None and (other := self.claims.hold(claim)) is not None:
            log.warning(
                "radio %d has no control: %s is held by %s", self.holder, claim.value, self.claims.words(other.holder)
            )
            return
        try:
            control = RigControl(
                rig, self.home, modem.changed.emit, lambda: not modem.on_air(), modem.on_air, finder=self.finder
            )
        except ValueError as e:
            log.warning("radio %d has no control: %s", self.holder, e)
            self.claims.release(self.holder, "serial")
            return
        self.control = modem.control = control
        await control.start()

    async def stop(self, modem: Modem) -> None:
        control, self.control = self.control, None
        if control is not None:
            if modem.control is control:
                modem.control = None
            await control.stop()
        self.claims.release(self.holder, "serial")
