"""Key a radio through a rig program the operator runs: flrig's XML-RPC server or Hamlib's rigctld.

Each call is one short connection on the event loop; `set` returns once the program says the rig is
in the state asked for. Everything that goes wrong is a `RigRefused` whose text is ready for the log.
"""

import asyncio
import logging
import xmlrpc.client
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from . import nodevices, rigconnect

log = logging.getLogger("neoaprs.rig")

ANSWER_SEC = 2.0  # from the connection; flrig's set_ptt waits up to 1 s for the rig's own state
MAX_ANSWER_BYTES = 65536
# rigctld's answer to `t` from a rig whose PTT cannot be read: RIG_ENIMPL, RIG_ENAVAIL (Hamlib rig.h)
PTT_UNREADABLE = ("RPRT -4", "RPRT -11")
# flrig names a mode as the rig does: the names a Hamlib mode may have there, the likeliest first
FLRIG_NAMES = {
    "USB": ("USB", "USB-N", "USB-W"),
    "LSB": ("LSB", "LSB-N", "LSB-W"),
    "FM": ("FM", "FM-N", "NFM", "FMN", "FM-W"),
    "PKTUSB": ("DATA-U", "USB-D", "USB-D1", "PKT-U", "D-U", "DIGU", "DIG-U", "DATA-USB", "USB DATA", "PKTUSB"),
    "PKTLSB": ("DATA-L", "LSB-D", "LSB-D1", "PKT-L", "D-L", "DIGL", "DIG-L", "DATA-LSB", "LSB DATA", "PKTLSB"),
    "PKTFM": ("DATA-FM", "FM-D", "FM-D1", "PKT-FM", "D-FM", "DATA-FMN", "PKTFM"),
}

Talk = Callable[[asyncio.StreamReader, asyncio.StreamWriter], Awaitable[Any]]


class RigRefused(Exception):
    """The rig program did not do what it was asked, did not answer, or cannot be reached.

    `answered`: the program refused the command, or nothing listens there (a refused key-down keyed nothing)."""

    def __init__(self, text: str, answered: bool = False) -> None:
        super().__init__(text)
        self.answered = answered


class RigBusy(RigRefused):
    """A frequency set was not written: the radio went on the air (it is set once the radio is idle again)."""

    def __init__(self, text: str = "the radio is on the air") -> None:
        super().__init__(text, answered=True)


Unless = Callable[[], bool]  # asked just before a set is written: whether it must not be


def never() -> bool:
    return False


class Ptt(Protocol):
    def describe(self) -> str: ...
    def address(self) -> str: ...
    async def set(self, on: bool) -> None: ...
    async def probe(self) -> None: ...


def _host_text(host: str) -> str:
    return f"[{host}]" if ":" in host else host


async def _exchange(host: str, port: int, what: str, talk: Talk, timeout_sec: float) -> Any:
    """Run `talk(reader, writer)` on a fresh connection; raise RigRefused for any failure.

    The lookup and the connection have `timeout_sec`, and the answer has it again from the connection."""
    where = f"{what} at {_host_text(host)}:{port}"
    try:
        nodevices.check_host(host, what)
        async with asyncio.timeout(timeout_sec):
            reader, writer = await rigconnect.connect(host, port, MAX_ANSWER_BYTES)
        try:
            async with asyncio.timeout(timeout_sec):
                return await talk(reader, writer)
        finally:
            writer.transport.abort()
    except RigRefused:
        raise
    except TimeoutError:
        raise RigRefused(f"{where} gave no answer in {timeout_sec:g} s") from None
    except ConnectionRefusedError:
        # nothing listens there, so nothing was keyed through it
        raise RigRefused(f"{where} refused the connection: is it running?", answered=True) from None
    except (asyncio.IncompleteReadError, ConnectionError):
        raise RigRefused(f"{where} hung up") from None
    except OSError as e:
        raise RigRefused(f"{where}: {e.strerror or e}") from None
    except Exception as e:
        raise RigRefused(f"{where}: {type(e).__name__}: {e}") from None


class Flrig:
    """flrig's XML-RPC server: `rig.set_ptt` then `rig.get_ptt` (flrig's src/server/xml_server.cxx)."""

    def __init__(self, host: str, port: int, timeout_sec: float = ANSWER_SEC) -> None:
        self.host, self.port, self.timeout_sec = host, port, timeout_sec

    def address(self) -> str:
        return f"{_host_text(self.host.lower())}:{self.port}"

    def describe(self) -> str:
        return f"flrig at {_host_text(self.host)}:{self.port}"

    async def _call(self, method: str, *params: Any, unless: Unless = never) -> Any:
        body = xmlrpc.client.dumps(params, method).encode()

        async def talk(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> bytes:
            if unless():
                raise RigBusy()
            writer.write(
                (
                    f"POST /RPC2 HTTP/1.1\r\nHost: {_host_text(self.host)}:{self.port}\r\nContent-Type: text/xml\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n"
                ).encode()
                + body
            )
            head = await reader.readuntil(b"\r\n\r\n")
            status, *fields = head.decode("latin-1").split("\r\n")
            if " 200 " not in f"{status} ":
                raise RigRefused(f"flrig answered {status.strip()[:80]!r}")
            length = next((f.split(":", 1)[1] for f in fields if f.lower().startswith("content-length:")), "")
            if not length.strip().isdigit() or int(length) > MAX_ANSWER_BYTES:
                raise RigRefused("flrig's answer has no length")
            return await reader.readexactly(int(length))

        answer = await _exchange(self.host, self.port, "flrig", talk, self.timeout_sec)
        try:
            values, _ = xmlrpc.client.loads(answer.decode("utf-8", "replace"))
        except xmlrpc.client.Fault as e:
            raise RigRefused(f"flrig refused {method}: {str(e.faultString)[:80]}") from None
        except Exception as e:
            raise RigRefused(f"flrig's answer to {method} cannot be read: {type(e).__name__}") from None
        return values[0] if len(values) == 1 else None

    async def set(self, on: bool) -> None:
        # flrig answers set_ptt with 0 at once while it has no radio (or its XML-RPC is off), else with nothing
        if await self._call("rig.set_ptt", int(on)) == 0:
            raise RigRefused("flrig has no radio connected, or its XML-RPC control is switched off", answered=True)
        state = await self._call("rig.get_ptt")
        if state != int(on):
            # a key-down taken may still reach the rig: a key-up is owed whatever the state reads
            raise RigRefused(f"flrig says the PTT is {state!r:.20} after it was set to {int(on)}")

    async def probe(self) -> None:
        await self._call("main.get_version")

    async def radio(self) -> str:
        """Return the radio flrig has connected; "" while it has none (it then answers a made-up dial and mode)."""
        return str(await self._call("rig.get_xcvr") or "").strip()

    async def frequency(self) -> int:
        value = str(await self._call("rig.get_vfo") or "").strip()
        try:
            hz = round(float(value))
        except (ValueError, OverflowError):
            raise RigRefused(f"flrig gave {value[:40]!r} for the frequency") from None
        if hz <= 0:
            raise RigRefused(f"flrig gave {value[:40]!r} for the frequency")
        return hz

    async def mode(self) -> str:
        return str(await self._call("rig.get_mode") or "").strip()

    async def set_mode(self, mode: str, unless: Unless = never) -> None:
        """Set the rig's own name of the Hamlib mode `mode` among those `rig.get_modes` lists; RigRefused when the
        rig has none."""
        modes = await self._call("rig.get_modes", unless=unless)
        name = flrig_mode(mode, [str(m) for m in modes] if isinstance(modes, list) else [])
        if not name:
            raise RigRefused(f"{self.describe()}: the radio has no mode for {mode}", answered=True)
        await self._call("rig.set_mode", name, unless=unless)

    async def set_frequency(self, hz: int, unless: Unless = never) -> None:
        """Set the dial and have flrig read it back (`rig.set_verify_frequency`: 1 done, 0 offline)."""
        if await self._call("rig.set_verify_frequency", float(hz), unless=unless) != 1:
            raise RigRefused(f"flrig did not set the frequency {hz}", answered=True)


def flrig_mode(mode: str, modes: list[str]) -> str:
    """Return the name among flrig's `modes` of the Hamlib mode `mode`, as flrig spells it; "" for none."""
    spelled = {m.strip().upper(): m for m in modes}
    return next((spelled[name] for name in FLRIG_NAMES.get(mode, (mode,)) if name in spelled), "")


class Rigctld:
    """Hamlib's rigctld: `T 1` / `T 0`, answered `RPRT 0`, then `t` (rigctld(1), set_ptt and get_ptt).

    A rig whose PTT cannot be read (`t` answers PTT_UNREADABLE) is believed on the `RPRT 0` of its `T`."""

    def __init__(self, host: str, port: int, timeout_sec: float = ANSWER_SEC) -> None:
        self.host, self.port, self.timeout_sec = host, port, timeout_sec
        self.unreadable = False

    def address(self) -> str:
        return f"{_host_text(self.host.lower())}:{self.port}"

    def describe(self) -> str:
        return f"rigctld at {_host_text(self.host)}:{self.port}"

    async def _ask(self, lines: list[str]) -> list[str]:
        async def talk(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> list[str]:
            answers = []
            for line in lines:
                writer.write(f"{line}\n".encode())
                raw = await reader.readline()
                if not raw.endswith(b"\n"):
                    raise RigRefused(f"{self.describe()} hung up")
                answers.append(raw.decode("latin-1").strip())
            return answers

        answers: list[str] = await _exchange(self.host, self.port, "rigctld", talk, self.timeout_sec)
        return answers

    def _cannot_read(self, answer: str) -> bool:
        if answer not in PTT_UNREADABLE:
            return False
        if not self.unreadable:
            self.unreadable = True
            log.info("%s cannot read the rig's PTT (%s): its answer to T is taken", self.describe(), answer)
        return True

    async def set(self, on: bool) -> None:
        reply, state = await self._ask([f"T {int(on)}", "t"])
        if reply != "RPRT 0":
            # an error or timeout of the rig's own line: the command may have reached the rig
            raise RigRefused(f"{self.describe()} answered {reply[:40]!r} to T {int(on)}")
        if self._cannot_read(state):
            return
        if state not in (("1", "2", "3") if on else ("0",)):
            # a key-down taken may still reach the rig: a key-up is owed whatever the state reads
            raise RigRefused(f"{self.describe()} says the PTT is {state[:40]!r} after it was set to {int(on)}")

    async def probe(self) -> None:
        (state,) = await self._ask(["t"])
        if state not in ("0", "1", "2", "3") and not self._cannot_read(state):
            raise RigRefused(f"{self.describe()} answered {state[:40]!r} when asked for the PTT")


def ptt_for(kind: str, host: str, port: int) -> Ptt:
    """Return the client of the rig program `kind` (`flrig`, `rigctld`)."""
    return (Flrig if kind == "flrig" else Rigctld)(host, port, ANSWER_SEC)
