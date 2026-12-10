"""A modem never keys the radio in vain at a start (neoaprs/modemstart.py): it is
not started while another program holds its sound card, runs without keying after a card that did
not open, parks its keying port before each start, waits out taken ports and its card's close.
"""

import asyncio
import contextlib
import logging
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from neoaprs import cardbusy, direwolfmodem, keyingport, mercurymodem, mercuryruns, modemstart
from neoaprs.config import Config
from neoaprs.direwolfmodem import DirewolfModem
from neoaprs.mercury import Keying
from neoaprs.mercuryclaims import radio_folder
from neoaprs.mercuryhelper import PortsTaken
from neoaprs.mercurymodem import Mercury
from neoaprs.mercuryruns import PORTS_TAKEN
from neoaprs.modemstart import CARD_WAIT_SEC, CLOSE_POLL_SEC, PROBE_SEC
from neoaprs.source import MODEM_NOT_RUNNING, Backoff
from tests.support import fakedirewolf, fakemercury
from tests.support.clock import FixedClock
from tests.support.env import until_started
from tests.support.fakemercury import of_radio
from tests.support.modemports import WORKER_SPAN, WORKERS, base_of_this_test, own_ports
from tests.test_mercury_modem import HF, QUICK

linux_only = pytest.mark.skipif(sys.platform != "linux", reason="ALSA's status files and the park are Linux's")

CLOSED = "closed\n"
RUNNING = "state: RUNNING\nowner_pid   : {pid}\ntrigger_time: 32.181940350\n"
# a browser: its process and the thread that opened the card
BROWSER, BROWSER_THREAD = 5024, 5028


@pytest.fixture(autouse=True)
def _ports_of_this_test(monkeypatch: pytest.MonkeyPatch) -> None:
    """Direwolf's KISS ports and Mercury's pairs from this test's own bases (tests/support/modemports.py): a port
    another test takes between the probe and the bind would start the modem twice."""
    monkeypatch.setattr(direwolfmodem, "FIRST_PORT", base_of_this_test())
    own_ports(monkeypatch)
    # (a run without keying is ended after this many real seconds if it is not up: a slow machine starts the
    # program later than 30 s, and the run is made once more; the test that needs the limit sets its own)
    monkeypatch.setattr(modemstart, "PROBE_LIMIT_SEC", 3600.0)
    monkeypatch.setattr(modemstart, "RUN_LIMIT_SEC", 3600.0)


class Pauses:
    """The modem's pauses on a clock the test holds: each moves it on; past `stop_at` they wait for `go`."""

    def __init__(self, clock: FixedClock, stop_at: float = float("inf")) -> None:
        self.clock, self.stop_at, self.go = clock, stop_at, asyncio.Event()
        self.taken: list[float] = []
        self.each: Callable[[float], None] = lambda sec: None

    async def __call__(self, sec: float) -> None:
        self.taken.append(sec)
        self.clock.advance(sec)
        self.each(sec)
        if self.clock.monotonic() >= self.stop_at:
            await self.go.wait()
        else:
            await asyncio.sleep(0)


def write_card(alsa: Path, capture: str, playback: str) -> None:
    """Card 1, "CODEC" (the setting plughw:1,0), with its two substreams' status."""
    for device, text in (("pcm0c", capture), ("pcm0p", playback)):
        folder = alsa / "card1" / device / "sub0"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "status").write_text(text, encoding="utf-8")
    (alsa / "card1" / "id").write_text("CODEC\n", encoding="utf-8")


@pytest.fixture
def alsa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "asound"
    monkeypatch.setenv("NEOAPRS_ALSA_ROOT", str(root))
    write_card(root, CLOSED, CLOSED)
    return root


def browser_holds(alsa: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    proc = tmp_path / "proc"
    for pid in (BROWSER, BROWSER_THREAD):
        (proc / str(pid)).mkdir(parents=True)
        (proc / str(pid) / "status").write_text(f"Tgid:\t{BROWSER}\nPid:\t{pid}\nPPid:\t1\n", encoding="utf-8")
        (proc / str(pid) / "comm").write_text("firefox-bin\n", encoding="utf-8")
    monkeypatch.setattr(cardbusy, "PROC", proc)
    write_card(alsa, CLOSED, RUNNING.format(pid=BROWSER_THREAD))


def parks(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    parked: list[str] = []
    monkeypatch.setattr(keyingport, "park", lambda device: parked.append(device) or True)
    return parked


def modem(tmp_path: Path, finder: Callable[[], list[str]] = fakemercury.program, backoff: Backoff = QUICK) -> Mercury:
    m = Mercury(tmp_path, finder=finder, backoff=backoff, control_backoff=Backoff([0.05, 0.05]), **of_radio(tmp_path))
    m.ports = lambda: []
    return m


def runs_of(m: Mercury) -> list[list[str]]:
    """Record the command line of every run the modem starts."""
    argvs: list[list[str]] = []
    start = m._program.start

    def recorded(argv: list[str], *rest: Any) -> None:
        argvs.append(argv)
        start(argv, *rest)

    m._program.start = recorded  # type: ignore[method-assign]
    return argvs


def keyed_by(argv: list[str]) -> str:
    return argv[argv.index("-P") + 1]


@linux_only
async def test_a_card_another_program_holds_starts_no_mercury_for_a_minute_says_so_once_and_one_start_follows_its_release(
    tmp_path: Path, alsa: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Started again every 5 to 30 s on a held card, Mercury would key the radio at each start."""
    browser_holds(alsa, tmp_path, monkeypatch)
    parked = parks(monkeypatch)
    clock = FixedClock()
    m = modem(tmp_path)
    m.pause = pauses = Pauses(clock, stop_at=60.0)
    argvs = runs_of(m)
    caplog.set_level(logging.DEBUG, "neoaprs.mercury")
    await m.start(replace(HF, mercury_sound_card="plughw:CARD=CODEC,DEV=0"))  # a card by its name
    try:
        await until_started(lambda: clock.monotonic() >= 60.0)
        assert argvs == [] and m.starts == 0 and parked == [], "no start, no port opened"
        assert (m.state, m.reason) == ("waiting", "sound_card_in_use") and m.frame_hold() == MODEM_NOT_RUNNING
        assert set(pauses.taken) == {CARD_WAIT_SEC} and len(pauses.taken) == 30
        said = [r.getMessage() for r in caplog.records if r.levelno >= logging.INFO and r.name == "neoaprs.mercury"]
        assert [line for line in said if "in use" in line] == [
            "Mercury is not started: the sound card plughw:CARD=CODEC,DEV=0 is in use by firefox-bin (process 5024)"
        ]
        assert sum(line.startswith("Mercury program:") for line in said) == 1, "the card is read, nothing more"
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING], "a wait, not a fault"
        write_card(alsa, CLOSED, CLOSED)
        seen: list[tuple[str, str]] = []
        m.changed.connect(lambda: seen.append((m.state, m.reason)))
        pauses.go.set()
        await until_started(lambda: m.running)
        assert len(argvs) == 1 and keyed_by(argvs[0]) == "serial" and m.starts == 1 and parked == ["/dev/ttyUSB0"]
        assert seen[0] == ("starting", ""), "the card is free: the old reason goes as the start begins"
    finally:
        await m.stop()


async def test_after_a_start_on_a_busy_card_the_tries_key_nothing_and_the_real_start_comes_once_the_card_opens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    parked = parks(monkeypatch)
    programs = iter([fakemercury.program(audio_error=True)])
    m = modem(tmp_path, finder=lambda: next(programs, fakemercury.program()))
    m.pause = Pauses(FixedClock())
    argvs = runs_of(m)
    seen: list[tuple[str, bool, str]] = []
    m.changed.connect(lambda: seen.append((m.state, m.probing, str(m.frame_hold()))))
    await m.start(HF)
    try:
        await until_started(lambda: len(argvs) >= 3 and m.running)
        assert [keyed_by(argv) for argv in argvs] == ["serial", "none", "serial"]
        assert m.starts == 2 and parked == (["/dev/ttyUSB0", "/dev/ttyUSB0"] if sys.platform == "linux" else []), (
            "the run without keying parks nothing (and a port is parked on Linux only)"
        )
        probe = [s for s in seen if s[1]]
        assert probe and all(state == "waiting" and hold == MODEM_NOT_RUNNING for state, _, hold in probe), (
            "the run without keying is never running and takes no frame"
        )
        assert PROBE_SEC in m.pause.taken  # type: ignore[attr-defined]
    finally:
        await m.stop()


async def test_ports_another_program_holds_are_said_once_at_info_for_ten_tries_and_the_modem_starts_once_free(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    real, tries = mercurymodem.free_ports, [0]

    def taken_ten_times(*args: Any, **kwargs: Any) -> tuple[int, int]:
        tries[0] += 1
        if tries[0] <= 10:
            raise PortsTaken([8100, 8300])
        return real(*args, **kwargs)

    monkeypatch.setattr(mercurymodem, "free_ports", taken_ten_times)
    monkeypatch.setattr(mercuryruns, "owners_of", lambda ports: "8100 on 0.0.0.0, 8300 on 0.0.0.0")
    monkeypatch.setattr(mercuryruns.childprogram, "foreign_listeners", lambda ports: [])
    m = modem(tmp_path)
    m.pause = pauses = Pauses(FixedClock())
    seen: list[tuple[str, str]] = []
    m.changed.connect(lambda: seen.append((m.state, m.reason)))
    caplog.set_level(logging.DEBUG, "neoaprs.mercury")
    await m.start(HF)
    try:
        await until_started(lambda: m.running)
        after = seen[len(seen) - seen[::-1].index(("waiting", "ports_taken")) :]
        assert after[0] == ("starting", ""), "the ports are free: the old reason goes as the start begins"
        lines = [r for r in caplog.records if PORTS_TAKEN in r.getMessage()]
        assert [r.levelno for r in lines if r.levelno >= logging.INFO] == [logging.INFO], [
            r.getMessage() for r in lines
        ]
        assert sum(1 for r in lines if r.getMessage().startswith("Mercury is not started")) == 10
        assert pauses.taken.count(mercuryruns.PORTS_WAIT_SEC) == 10 and m.starts == 1
    finally:
        await m.stop()


@linux_only
@pytest.mark.parametrize("closes_after", [5, None], ids=["closes", "stays-open"])
async def test_stop_waits_for_the_cards_substreams_of_the_ended_run_to_close_for_2_s_at_most(
    tmp_path: Path,
    alsa: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    closes_after: int | None,
) -> None:
    parks(monkeypatch)
    m = modem(tmp_path)
    m.pause = pauses = Pauses(FixedClock())
    await m.start(HF)
    await until_started(lambda: m.running)
    write_card(alsa, RUNNING.format(pid=m.pid), RUNNING.format(pid=m.pid))

    def close_at(sec: float) -> None:
        if sec == CLOSE_POLL_SEC and pauses.taken.count(CLOSE_POLL_SEC) == closes_after:
            write_card(alsa, CLOSED, CLOSED)

    pauses.each = close_at
    caplog.set_level(logging.INFO, "neoaprs.mercury")
    await m.stop()
    polls = pauses.taken.count(CLOSE_POLL_SEC)
    still = [r for r in caplog.records if "is still open" in r.getMessage()]
    if closes_after is None:
        assert polls == 20 and len(still) == 1
    else:
        assert polls == closes_after and not still


@pytest.mark.parametrize(
    ("keying", "parked"),
    [("rts:/dev/ttyUSB0", ["/dev/ttyUSB0"]), ("dtr:/dev/ttyUSB0", ["/dev/ttyUSB0"]), ("vox", []), ("cm108", [])],
)
async def test_the_keying_port_is_parked_before_each_start_with_rts_or_dtr_keying_and_never_else(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keying: str, parked: list[str]
) -> None:
    found = parks(monkeypatch)
    m = modem(tmp_path, finder=lambda: fakemercury.program(die_after_sec=0.5))
    config: Config = replace(HF, mercury_keying=keying)
    await m.start(config)
    try:
        await until_started(lambda: m.starts >= 2)
        if sys.platform == "linux" and parked:
            assert set(found) == set(parked) and len(found) >= 2, "parked before each start"
        else:
            assert found == [], "only an RTS or DTR line is parked, and on Linux only"
    finally:
        await m.stop()


def test_a_rig_programs_keying_parks_no_port() -> None:
    assert not keyingport.wanted(Keying("rigctld", "127.0.0.1:4532")) and not keyingport.wanted(Keying("flrig"))


def test_the_reason_is_a_code_of_both_radio_types() -> None:
    from neoaprs import direwolfmodem

    assert "sound_card_in_use" in mercuryruns.REASONS and "sound_card_in_use" in direwolfmodem.REASONS


# ---- the Sound card radio (Direwolf) gets the same


@linux_only
async def test_a_sound_card_radio_is_not_started_while_another_program_holds_its_card_and_parks_its_port_before_the_start(
    tmp_path: Path, alsa: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    from tests.test_direwolf_modem import CARD, modem as direwolf_modem

    browser_holds(alsa, tmp_path, monkeypatch)
    parked = parks(monkeypatch)
    clock = FixedClock()
    m = direwolf_modem(tmp_path)
    m.pause = pauses = Pauses(clock, stop_at=60.0)
    caplog.set_level(logging.INFO, "neoaprs.direwolf")
    await m.start(CARD, "rts:/dev/ttyUSB7", 0)
    try:
        await until_started(lambda: clock.monotonic() >= 60.0)
        assert m.starts == 0 and m.pid is None and parked == [] and m.reason == "sound_card_in_use"
        said = [r.getMessage() for r in caplog.records if "in use" in r.getMessage()]
        assert said == ["Direwolf is not started: the sound card plughw:1,0 is in use by firefox-bin (process 5024)"]
        write_card(alsa, CLOSED, CLOSED)
        pauses.go.set()
        await until_started(lambda: m.running)
        assert m.starts == 1 and parked == ["/dev/ttyUSB7"]
        assert 20000 <= m.kiss_port < 20000 + WORKER_SPAN * WORKERS, "a port of this test's own"
    finally:
        await m.stop()


async def test_a_sound_card_radio_whose_card_did_not_open_runs_without_ptt_and_takes_no_line_until_it_opens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from neoaprs import direwolfmodem
    from tests.test_direwolf_modem import CARD, modem as direwolf_modem

    parks(monkeypatch)
    # (Windows: the made-up card is a WinMM pair, as tests/test_direwolf_modem.py has it for its own tests)
    monkeypatch.setattr(direwolfmodem, "_numbers_of", lambda name: (1, 1))
    m = direwolf_modem(tmp_path, "--fail-card")
    m.pause = Pauses(FixedClock())
    holds: list[tuple[str, str]] = []
    m.changed.connect(lambda: holds.append((str(m.frame_hold()), str(m.refuses_line()))) if m.probing else None)
    await m.start(CARD, "rts:/dev/ttyUSB7", 0)
    try:
        await until_started(lambda: len(holds) >= 1)
        assert all(hold == (MODEM_NOT_RUNNING, MODEM_NOT_RUNNING) for hold in holds)
    finally:
        await m.stop()


async def test_a_stop_that_cancels_the_end_of_a_run_without_keying_still_stops_its_control_line(
    tmp_path: Path,
) -> None:
    class Line:
        """A control line whose first stop is still under way when the end of the run is cancelled."""

        def __init__(self) -> None:
            self.stops = 0
            self.hold = asyncio.Event()

        async def stop(self) -> None:
            self.stops += 1
            if self.stops == 1:
                await self.hold.wait()

    m = modem(tmp_path)
    line = Line()
    m._control = line  # type: ignore[assignment]
    ending = asyncio.ensure_future(m._end_probe())
    await until_started(lambda: line.stops == 1)
    ending.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await ending
    await m.stop()
    assert line.stops == 2, "the stop finds the line and stops it"


@pytest.mark.slow("a silent run is ended only at the probe limit of a second, among four program starts")
async def test_a_run_without_keying_whose_control_port_never_answers_is_ended_and_tried_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(modemstart, "PROBE_LIMIT_SEC", 1.0)
    parks(monkeypatch)
    silent = [sys.executable, "-c", "import time; time.sleep(600)"]
    programs = iter([fakemercury.program(audio_error=True), silent])
    m = modem(tmp_path, finder=lambda: next(programs, fakemercury.program()))
    m.pause = Pauses(FixedClock())
    argvs = runs_of(m)
    await m.start(HF)
    try:
        await until_started(lambda: len(argvs) >= 4 and m.running)
        kinds = [keyed_by(argv) for argv in argvs]
        # (on a loaded machine a run without keying that is slow to start is ended as well: one "none" more)
        assert kinds[0] == kinds[-1] == "serial" and len(kinds) >= 4 and set(kinds[1:-1]) == {"none"}, kinds
    finally:
        await m.stop()


SILENT = [sys.executable, "-c", "import time; time.sleep(600)"]


async def test_a_mercury_that_neither_comes_up_nor_ends_is_ended_and_started_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(modemstart, "RUN_LIMIT_SEC", 1.0)
    parks(monkeypatch)
    programs = iter([SILENT])
    m = modem(tmp_path, finder=lambda: next(programs, fakemercury.program()))
    argvs = runs_of(m)
    await m.start(HF)
    try:
        await until_started(lambda: m.reason == "not_started")
        assert m.state == "waiting" and len(argvs) == 1
        await until_started(lambda: m.running)
        assert len(argvs) == 2 and m.starts == 2
    finally:
        await m.stop()


async def test_a_direwolf_that_neither_comes_up_nor_ends_is_ended_and_started_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(modemstart, "RUN_LIMIT_SEC", 1.0)
    monkeypatch.setattr(direwolfmodem, "_numbers_of", lambda name: (1, 1))
    parks(monkeypatch)
    programs = iter([[sys.executable, "-c", "import sys; sys.stdin.read()"]])  # (it ends when its input closes)
    m = DirewolfModem(
        radio_folder(tmp_path, 3),
        finder=lambda: next(programs, fakedirewolf.program()),
        backoff=QUICK,
        holder=3,
        lister=fakemercury.program,
    )
    m.ports = lambda: []
    await m.start("plughw:1,0", "vox", 0)
    try:
        await until_started(lambda: m.reason == "not_started")
        assert m.state == "waiting" and m.starts == 1
        await until_started(lambda: m.state == "running")
        assert m.starts == 2
    finally:
        await m.stop()
