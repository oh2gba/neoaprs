"""The one source: serial line, KISS and AX.25 decoders and APRS parser in a row, emitting packets.

What is sent to the TNC comes from its profile (tncprofile.py). SILENT is an open line to a radio
that does not answer: nothing is sent until a byte comes.
"""

import asyncio
import logging
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime

from . import airpack, ax25, kiss, serialprobe
from .framedamage import damage
from .claims import Claims
from .clock import Clock, utcnow
from .dummyline import DUMMY_PATH, DummyPort
from .dummyworlds import dummy_line, dummy_words
from .interlock import Interlock
from .mercury import FRAME_SEC, frame_words, station_message
from .packet import Packet
from .radiotype import FM_ID, HF_ID, RadioId, RadioType
from .radiotypes import type_of
from .reading import NO_READING, Reading
from .policy import TNC_CHECK_SEC
from .serialport import HeldError, NotChosenError, SerialError, is_socket
from .signal import Signal
from .source import MODEM_NOT_RUNNING, Backoff, Source, minutes_between
from .tncentry import KissEntry
from .tncfollow import AdapterFollow
from .tnclines import TimedSource
from .tncmode import Mode, ModeDetector, packet_of, printable as _printable, read_frame
from .tncport import Modem, TncPort
from .tnctextreader import accepts, reader_for
from .tnchealth import COMMAND_MODE as COMMAND_MODE
from .tnchealth import takes_frames, why_unusable
from .tnc2line import text_of
from .tncsearch import PortSearch, hold_port, may_open, release_port, taken
from .tncprofile import KENWOOD_TNC2, KISS_EXIT as KISS_EXIT, Profile
from .tncwatchdog import ANSWER_SEC, CHECK_PAUSE_SEC, PROBE_SEC, PROMPT, REPLY_SEC, TncStats, Watchdog
from .coded import Reason, code_of
from .txdoor import Batch, Kind, TxDoor, kind_of

log = logging.getLogger("neoaprs.tnc")

ENTER_KISS = KENWOOD_TNC2.enter[0][0]  # the default profile's entry, for the tests


@dataclass(frozen=True)
class Outgoing:
    """A frame handed to the line: its bytes, and how it fits a packing radio (None on any other)."""

    port: TncPort
    raw: bytes
    frame: ax25.Frame
    fit: airpack.Fit | None = None


def _speed(path: str, baud: int) -> str:
    """Return " at 9600" for a serial line; "" for a TCP line and the Dummy."""
    return "" if is_socket(path) or path == DUMMY_PATH else f" at {baud}"


async def open_port(tnc: "Tnc", path: str) -> TncPort | DummyPort:
    """Return the open line at `path` (serial, socket or Dummy); raise SerialError."""
    port: TncPort | DummyPort = dummy_line(tnc) if tnc.is_dummy else TncPort(path, tnc.baud, tnc._on_data, tnc._on_lost)
    if isinstance(port, DummyPort):
        port.label = tnc.label
    else:
        port.on_written = tnc._on_written
    await port.open()
    return port


def _describe(tnc: "Tnc") -> str:
    if tnc.is_dummy:
        return f"{dummy_words(tnc.profile.key)}, made-up traffic, {tnc.stats.packets} packets, nothing goes on the air"
    if tnc.state is Source.State.SILENT and tnc.last_byte_at is not None:
        return f"silent since {tnc.last_byte_at:%H:%M} ({minutes_between(tnc.last_byte_at, tnc.now())})"
    if tnc._port is None and (words := tnc._search.words):
        return words
    if (modem := tnc._modem()) is not None:
        return f"{modem.describe()}, {tnc.stats.packets} packets"
    if tnc._port is None:
        return f"{tnc.path or tnc.port or 'no port'}{_speed(tnc.path or tnc.port, tnc.baud)}, {tnc.state.value}"
    mode = (
        "KISS"
        if tnc._reader.kiss_seen
        else "text"
        if tnc.profile.framing == "text"
        else ("entering KISS" if tnc.entering_kiss else "listening")
    )
    return f"{tnc.path}{_speed(tnc.path, tnc.baud)}, {mode}, {tnc.stats.packets} packets"


def _until_settings_change(tnc: "Tnc", problem: str) -> None:
    """Go WAITING with no retry: the radio cannot be opened until its settings change."""
    log.warning("%s: %s", tnc.label, problem)
    tnc.problem = ""
    tnc._set_state(Source.State.WAITING, problem)
    tnc._note(problem)


def _soon(call: Callable[[], None]) -> None:
    try:
        asyncio.get_running_loop().call_soon(call)
    except RuntimeError:
        call()


class Tnc(TimedSource):
    stats: TncStats
    _modem_ran = False  # the modem was running at its last change

    def __init__(
        self,
        port: str = "",
        baud: int = 9600,
        profile: Profile = KENWOOD_TNC2,
        pattern: str = "",
        clock: Clock = utcnow,
        probe_seconds: float = 0.0,
        backoff: Backoff | None = None,
        settle_sec: float | None = None,
        pace: float = 1.0,
        fallback_probe: bool = True,
        probe_nudge_sec: float = serialprobe.NUDGE_SEC,
        skip: tuple[str, ...] = (),
        check_sec: float = TNC_CHECK_SEC,
        check_pause_sec: float = CHECK_PAUSE_SEC,
        reply_sec: float = REPLY_SEC,
        answer_sec: float = ANSWER_SEC,
        probe_sec: float = PROBE_SEC,
        *,
        claims: Claims | None = None,
        search_lock: asyncio.Lock | None = None,
    ) -> None:
        super().__init__("tnc", clock)
        self.stats = TncStats()
        self._out = Batch(_soon)
        # A Mercury radio's frames wait in its door: the modem does not listen before it sends
        draws = random.Random()  # noqa: S311 (waiting times, no secret)
        self.door: TxDoor[Outgoing] = TxDoor(FRAME_SEC, True, draws, self._door_dropped)
        self._pump_handle: asyncio.Handle | None = None
        self.port, self.baud, self.profile, self.pattern = port, baud, profile, pattern or serialprobe.search_pattern()
        self.probe_seconds, self.probe_nudge_sec, self.skip, self.claims, self.search_lock = (
            probe_seconds,
            probe_nudge_sec,
            skip,
            claims,
            search_lock,
        )
        self.where: Callable[[], tuple[float, float] | None] = lambda: None
        self.interlock: Interlock | None = None
        self.modem: Modem | None = None
        self.handed: Callable[[], None] = lambda: None  # a frame was written to the modem behind the line
        self.radio_id: RadioId = HF_ID if self.rtype.kind == "hf" else FM_ID
        self.radio_name = ""
        self.fallback_probe, self._probe_next = fallback_probe, False
        self.remembered = False
        self.backoff = backoff or Backoff()
        self.packet: Signal[[Packet]] = Signal("tnc.packet")
        self.path = ""
        self._search = PortSearch(self._spawn, self._note, PROMPT, lambda: self.label)
        self._entry = KissEntry(
            self._spawn, lambda data: self._port is not None and self._write(self._port, data), settle_sec, pace
        )
        self._port: TncPort | None = None
        self._follow = AdapterFollow(lambda: self.label)
        self._watchdog_task: asyncio.Task[None] | None = None
        self.watchdog = Watchdog(self, check_sec, check_pause_sec, reply_sec, answer_sec, probe_sec)
        self.last_watchdog_action = ""
        self.last_watchdog_at: datetime | None = None
        self._reader = reader_for(self)
        # why the last line was lost when a write timed out; None once a write went through or a byte came
        self.write_stuck: Reason | None = None
        self._open_reset()

    def _open_reset(self) -> None:
        self._reader = reader_for(self, self._reader)
        self._reader.reset()
        self.confirmed = not (self.profile.can_probe and self.profile.detect_command_mode and self.watchdog.sec > 0)

    async def start(self) -> None:
        if self.state is not Source.State.STOPPED:
            await self.stop()
        self._probe_next = False
        self.write_stuck = None
        self.backoff.reset()  # a start is a fresh try
        await self._connect()

    async def stop(self) -> None:
        self._generation += 1
        port, self._port = self._port, None  # first: what the line says meanwhile is no one's
        if port is not None:
            port.close()
        await self._cancel_tasks()
        self._watchdog_task = None
        self.watchdog.probes = 0
        release_port(self.claims, self.radio_id)
        self._set_state(Source.State.STOPPED)

    async def _connect(self, reopen: str = "", silent: bool = False) -> None:
        """Open the line: `reopen`, else the named port, else the one the search finds."""
        generation = self._generation
        if not silent:
            self._set_state(Source.State.CONNECTING)
        named = bool(reopen or self.port) and not self._probe_next
        self._probe_next = False
        try:
            found = await self._find_line(reopen, named, generation)
        except SerialError as e:
            if generation != self._generation:
                return  # stopped meanwhile: no retry
            self.write_stuck = None  # the open failed: that is the problem now
            self._probe_next = named and self.fallback_probe and self._search.possible and not isinstance(e, HeldError)
            said = e.args[0] if e.args and isinstance(e.args[0], Reason) else str(e)
            self._wait(said, again=not isinstance(e, NotChosenError))
            return
        except Exception:
            if generation != self._generation:
                return
            log.exception("%s: connecting failed", self.label)
            self._wait("the radio could not be opened; the log says why")
            return
        if found is not None:
            try:
                self._opened(*found, named, reopen, silent)
            except BaseException:
                self._port = None
                found[0].close()
                raise
            self.modem_changed()  # the modem may have stopped while the line was opened

    async def _find_line(
        self, reopen: str, named: bool, generation: int
    ) -> tuple[TncPort | DummyPort, str, bytes] | None:
        """Return the open line, its path and what the search heard; None if `stop` came."""
        if not named and (not self.profile.search or self._modem() is not None):
            raise NotChosenError(
                "no address is chosen: type the board's address in the settings"
                if self.profile.transport == "tcp"
                else "no port is chosen: choose the radio's port in the settings"
            )
        path, heard = (
            (reopen or self.port, b"")
            if named
            else await self._search.find(
                self.pattern,
                self.baud,
                self.probe_seconds,
                lambda heard: accepts(self.profile, heard),
                self.profile.can_probe,
                self.probe_nudge_sec,
                self.skip,
                lambda: generation == self._generation,
                self.port,
                claims=self.claims,
                holder=self.radio_id,
                lock=self.search_lock,
            )
        )
        if generation != self._generation:
            return None
        if named and (modem := self._modem()) is not None and (why := await asyncio.to_thread(modem.refuses_line)):
            raise SerialError(why)
        if named and not self.is_dummy and await asyncio.to_thread(serialprobe.incoming_bluetooth, path):
            raise NotChosenError(serialprobe.incoming_port_reason(path))
        if named and not self.is_dummy:
            await may_open(self.claims, self.radio_id, path, self.remembered and not reopen)
        asked = path
        port, path = await self._follow.open(
            path,
            named and not self.is_dummy,
            lambda where: open_port(self, where),
            self._note,
            lambda where: taken(self.claims, self.radio_id, where),
        )
        if generation != self._generation:
            port.close()
            return None
        hold_port(None if self.is_dummy else self.claims, self.radio_id, path, port.close)
        if self._follow.following(path, named and not self.is_dummy):
            self._spawn(self._follow.remember(asked, path))
        return port, path, heard

    def _opened(
        self, port: TncPort | DummyPort, path: str, heard: bytes, named: bool, reopen: str, silent: bool
    ) -> None:
        self._port, self.path = port, path
        self._open_reset()
        self.confirmed = self.confirmed or not named
        self.last_byte_at = self.last_byte_at or self.now()
        self.stats.opens += 1
        self.backoff.connected()
        self._set_state(Source.State.SILENT if silent else Source.State.CONNECTED)
        if not reopen:
            self._note(
                "opened the line to the modem"
                if self._modem() is not None
                else f"opened {path}{_speed(path, self.baud)}"
            )
        log.log(logging.DEBUG if reopen else logging.INFO, "%s: opened %s%s", self.label, path, _speed(path, self.baud))
        if heard and self.profile.detect_command_mode and ModeDetector().feed(heard) is Mode.MONITOR:
            self._reader.enter_kiss(port, "the search found the TNC in command mode")
        self._start_watchdog()

    def _wait(self, problem: str, again: bool = True) -> None:
        """Go WAITING and retry after the back-off; with `again` False, only new settings retry."""
        self.watchdog.probes = 0
        expected = False
        if (modem := self._modem()) is not None:
            # the modem says why it does not run; the line's wait follows from it
            expected = modem.starting() or modem.state == "waiting"
            problem = modem.problem or f"waiting for {modem.describe()}"
        self._waiting(
            problem, self.backoff.next_delay_sec(), self._connect, expected=expected
        ) if again else _until_settings_change(self, problem)

    def _modem(self) -> Modem | None:
        return self.modem if self.profile.transport == "modem" else None

    @property
    def modem_in_use(self) -> Modem | None:
        """The modem program behind the line, for a type that has one."""
        return self._modem()

    def modem_changed(self) -> None:
        """Follow the modem: the line is closed while the modem does not run, and opened once it does."""
        if (modem := self._modem()) is None:
            return
        if self.rtype.driver == "mercury":
            # the door sees the channel held and cleared also while no frame waits
            self._pump_soon()
        ran, self._modem_ran = self._modem_ran, modem.state == "running"
        if self.state is Source.State.STOPPED:
            return
        if modem.state != "running" and (port := self._port) is not None:
            self._port = None
            self._drop_tasks()
            port.close()
            self._wait(MODEM_NOT_RUNNING)
        elif not ran and modem.state == "running" and self.state is Source.State.WAITING and self._port is None:
            self._generation += 1  # the retry already due is void: this one connects now
            self._spawn(self._connect())

    def _held(self) -> str:
        """Return why the modem wants no frame now (not running, transmitting, channel busy), else ""."""
        modem = self._modem()
        return modem.frame_hold() if modem is not None else ""

    @property
    def label(self) -> str:
        return self.radio_name or ("hf radio" if self.rtype.kind == "hf" else "tnc")

    @property
    def rtype(self) -> RadioType:
        return type_of(self.profile.key)

    @property
    def max_frame(self) -> int | None:
        return self.rtype.limits.max_frame

    def _on_lost(self, port: TncPort, reason: str) -> None:
        if port is not self._port:
            return
        self._port = None
        self._drop_tasks()
        text = Reason.of(reason, f"{port.path} lost: {reason}")
        self.write_stuck = (
            Reason.of(reason, f"{port.path}: a write timed out: {reason}")
            if code_of(reason)[0] == "radio.write_timeout"
            else None
        )
        self._wait(self.write_stuck or text)

    def _on_written(self, port: TncPort) -> None:
        if port is self._port and self.write_stuck is not None:
            self._took_data("a write went through")

    def _drop_tasks(self) -> None:
        watchdog, self._watchdog_task = self._watchdog_task, None
        if watchdog is not None and watchdog is not asyncio.current_task():
            watchdog.cancel()

    def _on_data(self, port: TncPort, chunk: bytes) -> None:
        if port is self._port:
            if self.write_stuck is not None:
                self._took_data("a byte came")
            self._reader.read(port, chunk)

    def _took_data(self, how: str) -> None:
        """The line works again after a write timed out: the radio is shown connected."""
        self.write_stuck = None
        log.info("%s: the port takes data again: %s", self.label, how)
        self._note(f"the port takes data again: {how}")
        self.changed.emit()

    def _handle(self, kiss_frame: kiss.KissFrame) -> None:
        if self.rtype.kind == "hf" and station_message(kiss_frame.command, kiss_frame.payload):
            self._reading()
            self._saw(f"another program's station message, not APRS: passed over ({len(kiss_frame.payload)} bytes)")
            return
        if self.rtype.limits.packs and kiss_frame.command == 0 and airpack.is_packed(kiss_frame.payload):
            return self._take_packed(kiss_frame.payload)
        if how := damage(kiss_frame):
            self.stats.damaged += 1
            self._saw(f"damaged, {how}: {kiss_frame.payload[:40].hex()}")
            log.info("%s: a damaged frame (%s)", self.label, how)
            return self._reject()
        read = read_frame(
            kiss_frame,
            self.now(),
            self.is_dummy,
            reading=self._reading() if kiss_frame.command == 0 else NO_READING,
            radio_id=self.radio_id,
        )
        if isinstance(read, str):
            self._saw(f"rejected, {read}: {kiss_frame.payload[:40].hex()}")
            log.debug("%s: rejected, %s: %s", self.label, read, kiss_frame.payload.hex())
            return self._reject()
        self._take(*read)

    def _take_packed(self, payload: bytes) -> None:
        """Hand on the packets of a packed Mercury frame in order, each as the plain frame it stands for."""
        try:
            packed = airpack.unpack(payload)
        except airpack.PackError as e:
            self.stats.damaged += 1
            self._saw(f"damaged, a packed frame that cannot be read ({e}): {payload[:40].hex()}")
            log.info("%s: a damaged frame (a packed frame that cannot be read: %s)", self.label, e)
            return self._reject()
        reading, now = self._reading(), self.now()
        for one in packed:
            raw = one.raw
            frame = ax25.decode(raw)
            if not frame.is_ui:
                self._saw(
                    f"rejected, not a UI frame (control 0x{frame.control:02X}, PID 0x{frame.pid:02X}): {raw[:40].hex()}"
                )
                self._reject()
                continue
            packet = packet_of("in", raw, frame, now, self.is_dummy, reading, radio_id=self.radio_id)
            self._take(replace(packet, path_cut=True) if one.cut else packet, frame)

    def _take(self, packet: Packet, frame: ax25.Frame) -> None:
        self.stats.packets, self.stats.last_packet = self.stats.packets + 1, packet.heard_at
        self._saw(_printable(f"{frame.tnc2()}  ->  {packet.summary}"))
        if self.rtype.kind == "hf":
            log.info("%s", frame_words("in", len(packet.raw), packet.source, packet.snr))
        self.packet.emit(packet)

    def _reading(self) -> Reading:
        port = self._port
        source = port if isinstance(port, DummyPort) else self._modem() or self._reader.board
        return NO_READING if source is None else source.take_reading().only(self.profile.readings)

    def set_check(self, seconds: float) -> None:
        self.watchdog.sec = seconds
        self.confirmed = self.confirmed or seconds <= 0
        self._start_watchdog()

    def _start_watchdog(self) -> None:
        self._drop_tasks()
        port = self._port
        if (
            port is not None
            and self.profile.can_probe
            and self.profile.detect_command_mode
            and (self.watchdog.sec > 0 or self.state is Source.State.SILENT)
        ):
            self.watchdog.opened()
            self._watchdog_task = self._spawn(self.watchdog.run(lambda: port is self._port, not self.confirmed))

    @property
    def usable(self) -> bool:
        return takes_frames(self)

    describe, why_unusable = _describe, why_unusable
    _looking, _entered = property(lambda self: self._reader.looking), property(lambda self: self._reader.entered)
    entering_kiss = property(
        lambda self: self._port is not None and self._reader.entered and not self._reader.kiss_seen
    )
    is_dummy = property(lambda self: self.profile.transport == "dummy")
    # the line brings lines of text and no KISS frame (tncmode.TextWatch)
    sends_text = property(lambda self: self._port is not None and self._reader.text_watch.alarm)

    def look_begin(self) -> bool:
        """Start a check or probe (nothing is sent meanwhile); False when there is no line."""
        if self._port is None:
            return False
        self._reader.asked_afresh()
        return True

    def look_send(self, data: bytes) -> bool:
        return self._port is not None and self._write(self._port, data)

    def look_enter_kiss(self) -> None:
        """Send KISS ON unless it was entered already or a KISS frame came."""
        if self._port is not None and not self._reader.entered and not self._reader.kiss_seen:
            self._reader.enter_kiss(self._port, "the keep-alive asked the TNC", logging.DEBUG, note=False)

    def look_end(self) -> None:
        self._reader.looking = False

    async def reopen_port(self) -> None:
        port, self._port = self._port, None
        if port is not None:
            silent = self.state is Source.State.SILENT
            self._drop_tasks()
            port.close()
            await self._connect(reopen=port.path, silent=silent)

    def _write(self, port: TncPort, data: bytes) -> bool:
        if self.profile.writes_nothing:
            return False
        try:
            port.write(data)
        except SerialError as e:
            self._note(f"write failed: {e}")
            port.fail(str(e))
            return False
        self.stats.bytes_out += len(data)
        return True

    def send_frame(self, frame: ax25.Frame, raw: bytes | None = None, cut: bool = False) -> bool:
        """Send the frame; `raw` is its bytes when they are to go unchanged (the digipeater's); `cut`: its path
        was cut before, a mark a packing radio carries on."""
        return self._transmit(ax25.encode(frame) if raw is None else raw, frame, cut)

    async def send(self, data: bytes) -> bool:
        try:
            frame = ax25.decode(data)
        except ax25.Ax25Error as e:
            self._note(f"not sent, not an AX.25 frame: {e}")
            return False
        return self._transmit(data, frame)

    def _transmit(self, raw: bytes, frame: ax25.Frame, cut: bool = False) -> bool:
        if self.interlock is not None and self.interlock.refused("frame"):
            return False
        port = self._port
        if not self.usable or port is None:
            self._note(f"not sent: {self.why_unusable()}")
            if self.rtype.kind == "hf":
                log.info(
                    "%s: a frame from %s (%d bytes) was not sent: %s",
                    self.label,
                    frame.source,
                    len(raw),
                    self.why_unusable(),
                )
            return False
        if why := self.rtype.limits.too_long(raw, text_of(frame)):
            self._note(_printable(f"not sent: {why}: {frame.tnc2()}"))
            log.warning("%s: a frame was not sent: %s", self.label, why)
            return False
        used = any(hop.repeated for hop in frame.path)
        kind = kind_of(used, frame.info)
        if self.rtype.driver != "mercury":
            self._out.add(kind, lambda: self._send_now(port, [Outgoing(port, raw, frame)]))
            return True
        limits = self.rtype.limits
        fitted = (
            airpack.fit(raw, frame, limits.max_frame, cut) if limits.packs and limits.max_frame is not None else None
        )
        self.door.put(Outgoing(port, raw, frame, fitted), kind, time.monotonic())
        self._pump_soon()
        return True

    def _pump_soon(self, delay: float = 0.0) -> None:
        """Let the door look again after `delay`, or at once where no loop runs."""
        if self._pump_handle is not None:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._pump(again=False)
            return
        self._pump_handle = loop.call_later(delay, self._pump) if delay else loop.call_soon(self._pump)

    def _pump(self, again: bool = True) -> None:
        """Send what the door lets go now, with a second frame packed beside it where both fit."""
        self._pump_handle = None
        first = self.door.take(time.monotonic(), bool(self._held()))
        if first is not None:
            going = [first]
            most = self.rtype.limits.max_frame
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
            self._pump_soon(min(0.1, max(0.005, self.door.frame_sec / 40)))

    def _door_dropped(self, item: Outgoing, kind: Kind) -> None:
        self._note(_printable(f"not sent: it waited for the channel longer than it is of use: {item.frame.tnc2()}"))
        log.info("%s: a frame (%s) waited for the channel longer than it is of use: not sent", self.label, kind)

    def _send_now(self, port: TncPort, going: list[Outgoing]) -> None:
        """Write the frames handed in this turn of the loop, or let go by the door, as one frame on the air."""
        fits = [one.fit for one in going if one.fit is not None]
        data = airpack.air_bytes(fits) if len(fits) == len(going) else going[0].raw
        if port is not self._port or not self._write(port, kiss.encode(data)):
            return
        if self._modem() is not None:
            self.handed()
        for one in going:
            cut = one.fit is not None and one.fit.packet.cut
            raw, frame = (
                (one.fit.packet.raw, one.fit.packet.frame) if one.fit is not None and cut else (one.raw, one.frame)
            )
            packet = packet_of("out", raw, frame, self.now(), self.is_dummy, radio_id=self.radio_id)
            self._note(_printable(f"sent {frame.tnc2()}"))
            if self.rtype.kind == "hf":
                packed = f", packed with {len(going) - 1} more" if len(going) > 1 else ", packed" if data != raw else ""
                log.info("%s%s", frame_words("out", len(data), packet.source, None), packed)
            self.packet.emit(replace(packet, path_cut=True) if cut else packet)

    @property
    def searching(self) -> list[str]:
        return list(self._search.listening) if self._port is None else []
