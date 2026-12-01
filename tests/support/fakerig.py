"""Stand-ins for flrig's XML-RPC server and Hamlib's rigctld, in the test's loop or (`program`) as a process.

Each records every key-down and key-up (`time.monotonic`) and misbehaves as told (`Mode`; rigctld also `Behaviour`);
`gate`, when set, holds each answer until it is opened. A set of the PTT takes effect before the answer is written.
"""

import asyncio
import getopt
import os
import signal
import sys
import time
import xmlrpc.client
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Literal, Self

from tests.support import children

# hang: read and never answer; refuse: flrig has no radio, rigctld `RPRT -1` (nothing keyed); stuck: the key-up
# is not taken; split: each answer in pieces; garbage, huge, reset: an answer that cannot be read, one over
# every limit, half an answer and the connection reset; error: rigctld keys on `T 1` but answers `RPRT -5`
# to every `T` and takes no `T 0`; unreadable: rigctld cannot read the PTT (`t` answers `RPRT -11`);
# deaf_probe: the question asked while idle is never answered, the rest is; late: a key-down is taken and the PTT
# still reads 0 (the rig keys later)
Mode = Literal[
    "ok", "hang", "refuse", "stuck", "split", "garbage", "huge", "reset", "error", "unreadable", "deaf_probe", "late"
]
HUGE = 70000  # over asyncio's and the client's 64 KiB


def _pieces(answer: bytes) -> list[bytes]:
    """`answer` cut after its first byte, in the end of a head, in a length, in the middle, before its last byte.

    A few pieces, not one a byte: each waits for a timer, and a timer of Windows' loop lasts 15.6 ms."""
    cuts = {1, len(answer) // 2, len(answer) - 1}
    if (end := answer.find(b"\r\n\r\n")) >= 0:
        cuts.add(end + 2)
    if (length := answer.lower().find(b"length: ")) >= 0:
        cuts.add(length + len(b"length: ") + 1)
    ends = sorted(cut for cut in cuts if 0 < cut < len(answer))
    return [answer[a:b] for a, b in zip([0, *ends], [*ends, len(answer)], strict=True)]


@dataclass
class Keyed:
    on: bool
    at: float


@dataclass
class FakeRig:
    """What both stand-ins share: the rig's PTT, what was asked, and how to misbehave."""

    mode: Mode = "ok"
    ptt: int = 0
    keyed: list[Keyed] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)
    heads: list[str] = field(default_factory=list)
    port: int = 0
    host: str = "127.0.0.1"
    gate: asyncio.Event | None = None
    dropped: int = 0  # unanswered questions whose connection the client ended
    _server: asyncio.Server | None = None
    _writers: list[asyncio.StreamWriter] = field(default_factory=list)
    _hanging: list[asyncio.Event] = field(default_factory=list)

    async def start(self) -> Self:
        self._server = await asyncio.start_server(self._client, self.host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]
        from tests.support.env import remember_stop  # (here: the program form starts without the daemon's modules)

        remember_stop(self.die)
        return self

    async def die(self) -> None:
        """Stop listening and drop every connection: the program is gone."""
        for event in self._hanging:
            event.set()
        if self._server is not None:
            self._server.close()
            self._server = None
        for writer in self._writers:
            writer.transport.abort()
        self._writers.clear()

    @property
    def downs(self) -> list[float]:
        return [k.at for k in self.keyed if k.on]

    @property
    def ups(self) -> list[float]:
        return [k.at for k in self.keyed if not k.on]

    def _set(self, on: int) -> bool:
        """Take a set of the PTT; return whether it was refused."""
        if self.mode == "refuse" or (self.mode == "error" and not on):
            return True
        self.keyed.append(Keyed(bool(on), time.monotonic()))
        if not (self.mode == "stuck" and not on) and not (self.mode == "late" and on):
            self.ptt = on
        return self.mode == "error"

    async def _hang(self, reader: asyncio.StreamReader) -> None:
        """Answer nothing until the program dies or the client gives up."""
        event = asyncio.Event()
        self._hanging.append(event)
        dying, eof = asyncio.ensure_future(event.wait()), asyncio.ensure_future(reader.read())
        try:
            await asyncio.wait((dying, eof), return_when=asyncio.FIRST_COMPLETED)
        finally:
            dying.cancel()
            eof.cancel()
        if eof.done() and not eof.cancelled():
            eof.exception()  # a reset connection: taken
        if not event.is_set():
            self.dropped += 1

    async def _write(self, writer: asyncio.StreamWriter, answer: bytes, garbage: bytes, huge: bytes) -> None:
        if self.gate is not None:
            await self.gate.wait()
        if self.mode == "garbage":
            answer = garbage
        elif self.mode == "huge":
            answer = huge
        if self.mode == "reset":
            writer.write(answer[: len(answer) // 2])
            await writer.drain()
            writer.transport.abort()
            return
        for part in _pieces(answer) if self.mode == "split" else [answer]:
            writer.write(part)
            await writer.drain()
            if self.mode == "split":
                await asyncio.sleep(0.001)

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._writers.append(writer)
        try:
            await self._serve(reader, writer)
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.transport.abort()

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        raise NotImplementedError


@dataclass
class FakeFlrig(FakeRig):
    """flrig's XML-RPC server, answering in the bytes of its XmlRpc++ (src/xmlrpcpp/XmlRpcServer.cpp).

    While it has no radio (`online` false, or `mode` "refuse") it answers as flrig's xml_server.cxx does:
    `rig.get_xcvr` empty, `rig.get_vfo` "14070000", `rig.get_mode` "USB", `rig.set_verify_frequency` 0.
    `rig.set_mode` takes a name of `modes` (another is a fault), moving the dial by `mode_shift`.
    `calls` holds each method with its parameters and the loop's time.
    """

    online: bool = True
    xcvr: str = "FTDX101D"
    vfo_hz: int = 14_105_000
    rig_mode: str = "DATA-U"
    # the FTdx101D's (flrig's src/rigs/yaesu/FTdx101D.cxx)
    modes: tuple[str, ...] = tuple(
        "LSB USB CW-U FM AM RTTY-L CW-L DATA-L RTTY-U DATA-FM FM-N DATA-U AM-N PKT DATA-FMN".split()
    )
    mode_shift: int = 0
    calls: list[tuple[str, tuple[Any, ...], float]] = field(default_factory=list)

    @property
    def offline(self) -> bool:
        return not self.online or self.mode == "refuse"

    @staticmethod
    def answer(value_xml: str, body: str = "") -> bytes:
        body = (
            body
            or f'<?xml version="1.0"?>\r\n<methodResponse><params><param>\r\n\t{value_xml}\r\n</param></params></methodResponse>\r\n'
        )
        head = (
            f"HTTP/1.1 200 OK\r\nServer: XMLRPC++ 0.8\r\nContent-Type: text/xml\r\nContent-length: {len(body)}\r\n\r\n"
        )
        return (head + body).encode()

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        while True:
            head = (await reader.readuntil(b"\r\n\r\n")).decode("latin-1")
            self.heads.append(head)
            length = next(
                int(f.split(":", 1)[1]) for f in head.split("\r\n") if f.lower().startswith("content-length:")
            )
            params, method = xmlrpc.client.loads((await reader.readexactly(length)).decode())
            self.asked.append(str(method))
            self.calls.append((str(method), tuple(params), asyncio.get_running_loop().time()))
            if self.mode == "hang" or (self.mode == "deaf_probe" and method == "main.get_version"):
                await self._hang(reader)
                return
            if method == "rig.set_ptt":
                # flrig answers 0 at once while it has no radio, else nothing (an invalid XmlRpcValue)
                answer = self.answer("<value><i4>0</i4></value>" if self._set(int(str(params[0]))) else "")
            elif method == "rig.get_ptt":
                answer = self.answer(f"<value><i4>{self.ptt}</i4></value>")
            elif method == "rig.get_xcvr":
                answer = self.answer(f"<value>{'' if self.offline else self.xcvr}</value>")
            elif method == "rig.get_vfo":
                answer = self.answer(f"<value>{'14070000' if self.offline else self.vfo_hz}</value>")
            elif method == "rig.get_mode":
                answer = self.answer(f"<value>{'USB' if self.offline else self.rig_mode}</value>")
            elif method == "rig.get_modes":
                answer = self.answer(
                    "<value><array><data>"
                    + "".join(f"<value>{m}</value>" for m in self.modes)
                    + "</data></array></value>"
                )
            elif method == "rig.set_mode":
                if str(params[0]) in self.modes:
                    self.rig_mode, self.vfo_hz = str(params[0]), self.vfo_hz + self.mode_shift
                    answer = self.answer("<value></value>")
                else:
                    answer = self.answer(
                        "",
                        '<?xml version="1.0"?>\r\n<methodResponse><fault><value><struct>'
                        "<member><name>faultCode</name><value><i4>-1</i4></value></member>"
                        "<member><name>faultString</name><value>no such mode</value></member>"
                        "</struct></value></fault></methodResponse>\r\n",
                    )
            elif method == "rig.set_verify_frequency":
                if not self.offline:
                    self.vfo_hz = int(float(str(params[0])))
                answer = self.answer(f"<value><i4>{0 if self.offline else 1}</i4></value>")
            else:
                answer = self.answer("<value>2.0.05</value>")
            # garbage: well-formed XML that is no methodResponse; huge: a head over every limit
            await self._write(writer, answer, self.answer("", "<foo/>"), b"HTTP/1.1 200 OK\r\nX: " + b"x" * HUGE)


class Behaviour(Enum):
    """How the fake rigctld behaves (docs of the CAT work, section 10); a test may assign another at any time."""

    ANSWERS = "answers"  # every command answered as rigctld does with the rig open
    RADIO_OFF = "radio_off"  # each connection read and never answered, closed after `close_after`
    CABLE_PULLED = "cable_pulled"  # answers until `pull()`, then as RADIO_OFF until `plug_in()`
    HAND_TURN = "hand_turn"  # the dial moves by itself (`hand_turn`)
    CACHED = "cached"  # `f` answers the last `F` for `cache_sec`, then the rig's own value
    REFUSES = "refuses"  # the commands of `refused` answer `RPRT <refuse_code>` and change nothing
    SLOW = "slow"  # each answer after `delay`
    FOREIGN = "foreign"  # `\get_conf rig_pathname` names `foreign`, not our CAT port
    EXITS = "exits"  # the program ends on the line `exit_on`, after taking it, without an answer
    EMPTY_MODE = "empty_mode"  # `m` answers an empty mode line


@dataclass(frozen=True)
class Line:
    text: str
    at: float  # the loop's time
    connection: int  # 1 for the first connection


@dataclass
class FakeRigctld(FakeRig):
    """rigctld's default protocol on the loopback, on a port the system chooses (unless `port` is given).

    `\\get_conf rig_pathname` names `pathname`, `f` the dial in Hz, `m` the mode and the passband, `F`, `M` (which moves
    the dial by `mode_shift`) and `T` answer `RPRT 0`, `t` the PTT; anything else `RPRT -4`. Every line read is in `lines` and every answer in `said`,
    each with the loop's time and its connection. `mode` (the keyer's misbehaviours) still applies to `T` and `t`.
    """

    behaviour: Behaviour = Behaviour.ANSWERS
    pathname: str = "/dev/ttyUSB0"
    foreign: str = "/dev/ttyUSB9"
    hz: int = 14_074_000
    rig_mode: str = "PKTUSB"
    passband: int = 3000
    conf: dict[str, str] = field(default_factory=dict)  # other `\get_conf` tokens
    close_after: float = 4.0
    cache_sec: float = 0.5
    lands_on: int | None = None  # where the rig ends after any `F` (None: where it was asked to)
    mode_shift: int = 0  # how far an `M` moves the dial
    refused: frozenset[str] = frozenset({"F", "T"})
    refuse_code: int = -1
    delay: float = 0.5
    exit_on: str = "T 1"
    lines: list[Line] = field(default_factory=list)
    said: list[Line] = field(default_factory=list)
    connections: int = 0
    unanswered: int = 0  # connections closed without an answer
    pulled: bool = False
    exited: asyncio.Event = field(default_factory=asyncio.Event)
    _turn: tuple[int, float] | None = None
    _cached: tuple[int, float] | None = None

    def heard(self, connection: int | None = None) -> list[str]:
        """The lines read, of one connection or of all."""
        return [line.text for line in self.lines if connection is None or line.connection == connection]

    def hand_turn(self, hz: int, at: float) -> None:
        """From the loop's time `at` on the dial is on `hz`, as if the operator turned it."""
        self.behaviour, self._turn = Behaviour.HAND_TURN, (hz, at)

    def pull(self) -> None:
        """The CAT cable comes out: the open connection's next line and every new connection go unanswered."""
        self.behaviour, self.pulled = Behaviour.CABLE_PULLED, True

    def plug_in(self) -> None:
        self.pulled = False

    async def exit(self) -> None:
        """The program ends: nothing listens and every connection is dropped. The radio keeps its PTT."""
        self.exited.set()
        await self.die()

    async def restarted(self) -> "FakeRigctld":
        """A new program on the same port, on the same radio: its dial, mode and PTT as they were."""
        await self.die()
        again = FakeRigctld(
            host=self.host,
            port=self.port,
            pathname=self.pathname,
            hz=self.hz,
            rig_mode=self.rig_mode,
            passband=self.passband,
            ptt=self.ptt,
            conf=dict(self.conf),
        )
        return await again.start()

    def _off(self) -> bool:
        return self.behaviour is Behaviour.RADIO_OFF or (self.behaviour is Behaviour.CABLE_PULLED and self.pulled)

    def _heard(self, raw: bytes, connection: int) -> str:
        text = raw.decode("latin-1").strip()
        self.asked.append(text)
        self.lines.append(Line(text, asyncio.get_running_loop().time(), connection))
        return text

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.connections += 1
        connection = self.connections
        loop = asyncio.get_running_loop()
        if self._off():
            await self._unanswered(reader, writer, connection, loop.time())
            return
        first = True
        while raw := await reader.readline():
            line = self._heard(raw, connection)
            if self._off():
                await self._unanswered(reader, writer, connection, loop.time())
                return
            if self.mode == "hang" or (self.mode == "deaf_probe" and first and line == "t"):
                await self._hang(reader)
                return
            first = False
            answer = self._answer(line)
            if self.behaviour is Behaviour.EXITS and line == self.exit_on:
                await self.exit()
                return
            if self.behaviour is Behaviour.SLOW:
                await asyncio.sleep(self.delay)
            await self._write(writer, answer, b"\x00\xff\xfezz\n", b"1" * HUGE)
            self.said.append(Line(answer.decode("latin-1"), loop.time(), connection))

    async def _unanswered(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, connection: int, since: float
    ) -> None:
        """As rigctld while it cannot open the rig: read, answer nothing, close after `close_after`."""
        try:
            async with asyncio.timeout_at(since + self.close_after):
                while raw := await reader.readline():
                    self._heard(raw, connection)
        except TimeoutError:
            pass
        self.unanswered += 1
        writer.close()

    def _answer(self, line: str) -> bytes:
        command, _, argument = line.partition(" ")
        if self.behaviour is Behaviour.REFUSES and command in self.refused:
            return f"RPRT {self.refuse_code}\n".encode()
        try:
            if command == "T":
                answer = b"RPRT -1\n" if self.mode == "refuse" else b"RPRT 0\n"
                if self._set(int(argument)) and self.mode == "error":
                    answer = b"RPRT -5\n"
                return answer
            if command == "F":
                self._set_hz(round(float(argument)))
                return b"RPRT 0\n"
            if command == "M":
                mode, passband = argument.split()
                self.rig_mode, self.hz = mode, self.hz + self.mode_shift
                if int(passband) > 0:
                    self.passband = int(passband)
                return b"RPRT 0\n"
        except ValueError:
            return b"RPRT -1\n"
        if line == "t":
            return (
                b"RPRT -1\n"
                if self.mode == "refuse"
                else b"RPRT -11\n"
                if self.mode == "unreadable"
                else f"{self.ptt}\n".encode()
            )
        if line == "f":
            return f"{self._reading()}\n".encode()
        if line == "m":
            return f"{'' if self.behaviour is Behaviour.EMPTY_MODE else self.rig_mode}\n{self.passband}\n".encode()
        if command == "\\get_conf":
            return self._conf(argument.strip())
        return b"RPRT -4\n"

    def _conf(self, token: str) -> bytes:
        if token == "rig_pathname":
            value = self.foreign if self.behaviour is Behaviour.FOREIGN else self.pathname
        elif token in self.conf:
            value = self.conf[token]
        else:
            return b"RPRT -1\n"
        return f"{token}={value}\n".encode()

    def _set_hz(self, hz: int) -> None:
        self._cached = (hz, asyncio.get_running_loop().time())
        self.hz = hz if self.lands_on is None else self.lands_on

    def _reading(self) -> int:
        now = asyncio.get_running_loop().time()
        if self.behaviour is Behaviour.HAND_TURN and self._turn is not None and now >= self._turn[1]:
            self.hz, self._turn = self._turn[0], None
        if self.behaviour is Behaviour.CACHED and self._cached is not None and now - self._cached[1] < self.cache_sec:
            return self._cached[0]
        return self.hz


async def end_left() -> None:
    """End the keyers of this loop that were stopped and still ask for a key-up (rigkeyer's left-overs)."""
    from neoaprs import rigkeyer

    loop = asyncio.get_running_loop()
    left = rigkeyer._left
    for address, keyer in list(left.items()):
        del left[address]
        if keyer._loop is loop:
            await keyer._tasks.cancel_all()


# rigctld's command line (tests/rigctld.c, SHORT_OPTIONS and long_options)
SHORT_OPTIONS = "m:r:p:d:P:D:s:S:c:T:t:C:W:w:x:lLuovhVZRA:b"
LONG_OPTIONS = {
    "model": "m",
    "rig-file": "r",
    "ptt-file": "p",
    "dcd-file": "d",
    "ptt-type": "P",
    "dcd-type": "D",
    "serial-speed": "s",
    "separator": "S",
    "civaddr": "c",
    "listen-addr": "T",
    "port": "t",
    "set-conf": "C",
    "list": "l",
    "show-conf": "L",
    "dump-caps": "u",
    "vfo": "o",
    "verbose": "v",
    "help": "h",
    "version": "V",
    "twiddle_timeout": "W",
    "twiddle_rit": "w",
    "uplink": "x",
    "debug-time-stamps": "Z",
    "password": "A",
    "rigctld-idle": "R",
    "bind-all": "b",
}


def rigctld_options(argv: list[str]) -> list[tuple[str, str]]:
    """rigctld's options in `argv` as (short flag, value), in order; raises getopt.GetoptError as rigctld refuses."""
    takes_value = {flag for flag in SHORT_OPTIONS if SHORT_OPTIONS[SHORT_OPTIONS.index(flag) + 1 :][:1] == ":"}
    longs = [name + ("=" if short in takes_value else "") for name, short in LONG_OPTIONS.items()]
    options, _ = getopt.gnu_getopt(argv, SHORT_OPTIONS, longs)
    return [("-" + LONG_OPTIONS[flag[2:]] if flag.startswith("--") else flag, value) for flag, value in options]


ROOT = Path(__file__).resolve().parents[2]
RUNS_FILE = "fake-rigctld-runs.txt"
BIND_FAILED = 1  # rigctld's status when it cannot listen
CRASH_STATUS = 134


def program(
    behaviour: Behaviour = Behaviour.ANSWERS,
    exit_status: int | None = None,
    exit_after_sec: float = 0.0,
    ignore_term: bool = False,
    reuse_port: bool = False,
) -> list[str]:
    """The command of a rigctld stand-in process; rigctld's own options go after it. It listens on -t at -T's
    loopback and answers for the CAT port of -r with `behaviour` (EXITS: ends with CRASH_STATUS); with
    `exit_status` it listens on nothing and ends with it after `exit_after_sec`; with `reuse_port` it listens beside
    another listener of the port that allows it (SO_REUSEPORT, as rigctld sets it)."""
    command = [
        sys.executable,
        "-c",
        f"import sys, runpy; sys.path.insert(0, {str(ROOT)!r}); runpy.run_module('tests.support.fakerig', run_name='__main__')",
        "--fake-behaviour",
        behaviour.value,
    ]
    if exit_status is not None:
        command += ["--fake-exit", str(exit_status), "--fake-exit-after", str(exit_after_sec)]
    return command + (["--fake-ignore-term"] if ignore_term else []) + (["--fake-reuse-port"] if reuse_port else [])


def runs(folder: Path) -> list[list[str]]:
    """The rigctld command lines the stand-in was started with in this working folder, oldest first."""
    path = folder / RUNS_FILE
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


HEARD_FILE = "fake-rigctld-heard.txt"
PTT_FILE = "fake-rigctld-ptt.txt"


@dataclass
class ProgramRig(FakeRigctld):
    """The process's rig: what it reads goes to HEARD_FILE (its pid, the line), the PTT lives in PTT_FILE, so
    that a test reads both and a restarted program finds the radio as the last one left it."""

    def _heard(self, raw: bytes, connection: int) -> str:
        text = super()._heard(raw, connection)
        with open(HEARD_FILE, "a", encoding="utf-8") as f:
            f.write(f"{os.getpid()}\t{text}\n")
        return text

    def _set(self, on: int) -> bool:
        refused = super()._set(on)
        Path(PTT_FILE).write_text(str(self.ptt), encoding="utf-8")
        return refused


def heard(folder: Path) -> list[tuple[int, str]]:
    """What the stand-in processes of this working folder read, as (pid, line), in order."""
    path = folder / HEARD_FILE
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    return [(int(pid), text) for pid, _, text in (line.partition("\t") for line in lines)]


def _fake_options(argv: list[str]) -> tuple[dict[str, str], list[str]]:
    own: dict[str, str] = {}
    rest: list[str] = []
    words = iter(argv)
    for word in words:
        if word in ("--fake-ignore-term", "--fake-reuse-port"):
            own[word] = ""
        elif word.startswith("--fake-"):
            own[word] = next(words)
        else:
            rest.append(word)
    return own, rest


async def _run_program(own: dict[str, str], rig: list[str]) -> int:
    if "--fake-exit" in own:
        await asyncio.sleep(float(own["--fake-exit-after"]))
        return int(own["--fake-exit"])
    options = dict(rigctld_options(rig))
    if "-t" not in options:
        print("fake rigctld: no -t; it never takes rigctld's usual port", flush=True)
        return BIND_FAILED
    left = Path(PTT_FILE)
    fake = ProgramRig(
        ptt=int(left.read_text(encoding="utf-8")) if left.is_file() else 0,
        behaviour=Behaviour(own["--fake-behaviour"]),
        pathname=options.get("-r", ""),
        host="::1" if options.get("-T") == "::1" else "127.0.0.1",
        port=int(options["-t"]),
    )
    try:
        fake._server = await asyncio.start_server(
            fake._client, fake.host, fake.port, reuse_port=True if "--fake-reuse-port" in own else None
        )
    except OSError as e:
        print(f"fake rigctld: bind: {e.strerror}", flush=True)
        return BIND_FAILED
    stop = asyncio.Event()
    if "--fake-ignore-term" in own:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    elif sys.platform != "win32":
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stop.set)
    print(f"fake rigctld: listening on {fake.host} {fake.port}", flush=True)
    ending = [asyncio.ensure_future(stop.wait()), asyncio.ensure_future(fake.exited.wait())]
    await asyncio.wait(ending, return_when=asyncio.FIRST_COMPLETED)
    for task in ending:
        task.cancel()
    await fake.die()
    return CRASH_STATUS if fake.exited.is_set() else 0


def main(argv: list[str]) -> int:
    own, rig = _fake_options(argv)
    with open(RUNS_FILE, "a", encoding="utf-8") as f:
        f.write("\t".join(rig) + "\n")
    return asyncio.run(_run_program(own, rig))


if __name__ == "__main__":
    children.end_with_the_run()
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    sys.exit(main(sys.argv[1:]))
