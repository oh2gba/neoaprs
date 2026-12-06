"""The rigctld NeoAPRS runs for a radio (neoaprs/rigprogram.py), with the fake rigctld as a process of its own:
a port another program holds, a listener beside ours, the stop, a crash, a run an earlier daemon left behind
and the no-devices switch."""

import asyncio
import inspect
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from neoaprs import childprogram, controller, hamlib, keyingport, riglink, rigprogram
from neoaprs.riglink import IDENTITY
from neoaprs.rigmodels import DUMMY, models
from neoaprs.rigprogram import PID_FILE, RigFailed, RigProgram
from neoaprs.tcplisten import Listener
from tests.support import fakerig
from tests.support.env import remember_stop, until_started
from tests.support.fakerig import Behaviour
from tests.support.patience import PATIENCE_SEC
from tests.test_no_devices import under_the_switch as under_the_switch

CAT = "neoaprs-test/cat"  # a path: a bare name would be a network host to rigctld


def program_of(tmp_path: Path, command: list[str], **kwargs: object) -> RigProgram:
    program = RigProgram(lambda: command, **kwargs)  # type: ignore[arg-type]
    remember_stop(program.stop)
    return program


def ports_of(folder: Path) -> list[int]:
    return [int(dict(fakerig.rigctld_options(run))["-t"]) for run in fakerig.runs(folder)]


async def test_a_run_that_listens_alone_is_taken_and_its_stop_ends_it_and_its_pid_file(tmp_path: Path) -> None:
    program = program_of(tmp_path, fakerig.program())
    port = await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    assert ports_of(tmp_path) == [port] and program.running and program.port == port
    assert (tmp_path / PID_FILE).read_text() == str(program.pid)
    (run,) = fakerig.runs(tmp_path)
    assert dict(fakerig.rigctld_options(run))["-T"] == "127.0.0.1" and ("-r", CAT) in fakerig.rigctld_options(run)
    await program.stop()
    assert not program.running and not (tmp_path / PID_FILE).exists()


async def test_a_port_that_is_taken_is_left_for_another_three_times_then_the_start_fails(tmp_path: Path) -> None:
    program = program_of(tmp_path, fakerig.program(exit_status=fakerig.BIND_FAILED))
    with pytest.raises(RigFailed, match="3 ports"):
        await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    ports = ports_of(tmp_path)
    assert len(ports) == 3 and len(set(ports)) == 3 and not program.running


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="two listeners of one port: SO_REUSEPORT of Linux")
async def test_a_listener_of_another_program_beside_ours_on_the_port_makes_it_take_another(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    beside = socket.socket()
    beside.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)  # type: ignore[attr-defined,unused-ignore]
    beside.bind(("127.0.0.1", 0))
    beside.listen()
    taken = int(beside.getsockname()[1])
    ports = iter([taken])
    program = program_of(
        tmp_path, fakerig.program(reuse_port=True), choose_port=lambda: next(ports, 0) or rigprogram.free_port()
    )
    try:
        port = await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    finally:
        beside.close()
    assert port != taken and ports_of(tmp_path)[-1] == port and program.running
    assert any(f"rigctld on port {taken}: another program listens" in r.getMessage() for r in caplog.records)


def test_a_listener_of_the_childs_own_child_is_ours_and_one_of_another_program_is_not() -> None:
    """On Windows a program started through a launcher (a virtual environment's python.exe) listens from the
    launcher's child, so the child's family is the child."""
    family = {10: 1, 12: 10, 13: 1}

    def state(*owners: int) -> str:
        found = [Listener(4600, "127.0.0.1", pid) for pid in owners]
        return rigprogram.listener_state(4600, 10, "win32", lambda *_: found, lambda: family)

    assert state(10) == "ours" and state(12) == "ours", "the child itself, or the launcher's child"
    assert state(13) == "foreign" and state(12, 13) == "foreign"
    assert state() == "", "nothing listens yet"


async def test_a_run_that_ends_by_itself_is_said_with_its_status_and_one_that_is_stopped_is_not(tmp_path: Path) -> None:
    program = program_of(tmp_path, fakerig.program(Behaviour.EXITS))
    ended: list[int] = []
    program.on_ended = ended.append
    port = await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(f"{IDENTITY}\nT 1\n".encode())
    assert await reader.readline() == f"rig_pathname={CAT}\n".encode()
    await until_started(lambda: ended)
    writer.close()
    assert ended == [fakerig.CRASH_STATUS]
    port = await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    await program.stop()
    assert ended == [fakerig.CRASH_STATUS]


@pytest.mark.parametrize("line", ["rts", "dtr"])
async def test_a_cat_port_whose_line_keys_is_parked_before_each_start_and_one_that_does_not_key_is_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, line: str
) -> None:
    parks: list[tuple[str, int]] = []
    monkeypatch.setattr(keyingport, "park", lambda device: parks.append((device, len(fakerig.runs(tmp_path)))) or True)
    program = program_of(tmp_path, fakerig.program())
    await program.start(models()[DUMMY], CAT, None, line, tmp_path)  # type: ignore[arg-type]
    await program.stop()
    await program.start(models()[DUMMY], CAT, None, line, tmp_path)  # type: ignore[arg-type]
    await program.stop()
    assert parks == [(CAT, 0), (CAT, 1)], "parked before the first start and before the restart"
    parks.clear()
    await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    await program.stop()
    assert parks == []


async def test_a_rigctld_an_earlier_daemon_left_is_ended_and_another_program_named_in_its_place_is_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On Linux a run is known by its -C value; on Windows by its program file, here the stand-in's interpreter
    in the shipped rigctld's place, and the other program is another interpreter file."""
    monkeypatch.setattr(hamlib, "expected_program", lambda tools=None: Path(sys.executable))
    left = subprocess.Popen(
        hamlib.command(fakerig.program(), models()[DUMMY], CAT, None, rigprogram.free_port(), ""),
        cwd=tmp_path,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = getattr(sys, "_base_executable", sys.executable)
    assert sys.platform != "win32" or Path(base) != Path(sys.executable), "a virtual environment's own python.exe"
    other = subprocess.Popen([base, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE)
    try:
        radios = tmp_path / "radios"
        for radio, process in (("3", left), ("4", other)):
            (radios / radio).mkdir(parents=True)
            (radios / radio / PID_FILE).write_text(str(process.pid))
        await asyncio.to_thread(rigprogram.end_left_behind, radios)
        assert left.wait(PATIENCE_SEC) is not None
        assert other.poll() is None, "only a rigctld NeoAPRS started is ended"
        assert not list(radios.glob(f"*/{PID_FILE}"))
    finally:
        for process in (left, other):
            process.kill()
            process.wait()


@pytest.mark.parametrize(
    ("image", "ours"),
    [
        ("shipped", True),
        ("SHIPPED", True),
        (r"C:\Program Files\hamlib-w64-4.7.2\bin\rigctld.exe", False),
        (None, False),
    ],
)
def test_on_windows_a_left_run_is_ours_only_as_the_shipped_rigctld_file_itself(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, image: str | None, ours: bool
) -> None:
    """The operator's own Hamlib has a rigctld.exe too."""
    shipped = tmp_path / "bin" / "hamlib" / "rigctld.exe"
    pid = 2**22 + 777  # (above Linux's largest process id: no /proc entry, so the Windows questions are asked)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(hamlib, "expected_program", lambda tools=None: shipped)
    monkeypatch.setattr(childprogram, "_running_windows", lambda pid: True)
    monkeypatch.setattr(childprogram, "windows_created", lambda pid: 100.0)
    named = {"shipped": str(shipped), "SHIPPED": str(shipped).upper()}.get(image or "", image)
    monkeypatch.setattr(childprogram, "_windows_image", lambda pid: named)
    assert rigprogram.is_ours(pid, 200.0) is ours


def test_the_daemon_ends_a_left_rigctld_before_it_starts_any_radio_and_so_any_keyer() -> None:
    source = inspect.getsource(controller.Controller.start)
    assert 0 < source.index("rigprogram.end_left_behind") < source.index("self.start_tnc()")


async def test_under_the_no_devices_switch_only_the_dummy_is_started(tmp_path: Path, under_the_switch: None) -> None:
    asked: list[int] = []

    def finder() -> list[str]:
        asked.append(1)
        return fakerig.program()

    program = RigProgram(finder)
    remember_stop(program.stop)
    with pytest.raises(FileNotFoundError):
        await program.start(models()[1040], "/dev/ttyUSB0", None, "", tmp_path)
    assert asked == [] and fakerig.runs(tmp_path) == []
    assert await program.start(models()[DUMMY], CAT, None, "", tmp_path) and asked == [1]


async def test_a_cat_port_rigctld_would_take_for_a_network_address_is_refused_before_anything_starts(
    tmp_path: Path,
) -> None:
    program = program_of(tmp_path, fakerig.program())
    for port in ("radio.local", "10.0.0.2:4532", "[::1]:4532"):
        with pytest.raises(RigFailed, match="not a serial port"):
            await program.start(models()[DUMMY], port, None, "", tmp_path)
    assert fakerig.runs(tmp_path) == []
    assert all(rigprogram.serial_name(port) for port in ("/dev/ttyUSB0", "COM3", "com12", "\\\\.\\COM10"))
    assert not any(
        rigprogram.serial_name(port) for port in ("socket://10.0.0.5:4532", "computer.lan:4532", "COM", "com")
    )


def test_a_rigctld_left_behind_is_ended_as_a_tree_on_windows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ended: list[list[str]] = []
    monkeypatch.setattr(rigprogram.sys, "platform", "win32")
    monkeypatch.setattr(childprogram, "windows_program", lambda name: name)
    monkeypatch.setattr(childprogram, "gone", lambda pid: True)
    monkeypatch.setattr(rigprogram, "is_ours", lambda pid, written: True)
    monkeypatch.setattr(childprogram.subprocess, "run", lambda argv, **kwargs: ended.append(argv))
    monkeypatch.setattr(childprogram.os, "kill", lambda pid, sig: pytest.fail("one process only"))
    (tmp_path / PID_FILE).write_text("4321", encoding="ascii")
    assert rigprogram.end_stale(tmp_path / PID_FILE)
    assert ended == [["taskkill.exe", "/PID", "4321", "/T", "/F"]]


def test_the_shipped_rigctld_is_known_in_every_form_windows_names_it_in() -> None:
    program = Path("C:/Program Files/NeoAPRS/bin/hamlib/rigctld.exe")
    for image in (
        "C:\\Program Files\\NeoAPRS\\bin\\hamlib\\rigctld.exe",
        "c:\\program files\\neoaprs\\BIN\\hamlib\\RIGCTLD.EXE",
        "\\\\?\\C:\\Program Files\\NeoAPRS\\bin\\hamlib\\rigctld.exe",
    ):
        assert childprogram.image_is(image, program), image
    assert not childprogram.image_is("C:\\Program Files\\Other\\rigctld.exe", program)


@pytest.mark.skipif(sys.platform != "win32", reason="short names are Windows' own")
def test_a_short_name_of_the_shipped_rigctld_is_the_same_file(tmp_path: Path) -> None:
    import ctypes

    program = tmp_path / "a long folder name" / "rigctld.exe"
    program.parent.mkdir()
    program.write_bytes(b"")
    buffer = ctypes.create_unicode_buffer(1024)
    if not ctypes.windll.kernel32.GetShortPathNameW(str(program), buffer, 1024):  # type: ignore[attr-defined]
        pytest.skip("this volume has no short names")
    assert buffer.value != str(program) or pytest.skip("this volume has no short names")
    assert childprogram.image_is(buffer.value, program)


async def test_a_folder_or_a_port_the_system_refuses_is_a_failed_start_to_be_tried_again(tmp_path: Path) -> None:
    def no_port() -> int:
        raise OSError(98, "Address already in use")

    program = program_of(tmp_path, fakerig.program(), choose_port=no_port)
    with pytest.raises(RigFailed):
        await program.start(models()[DUMMY], CAT, None, "", tmp_path)
    (tmp_path / "file").write_text("")
    program = program_of(tmp_path, fakerig.program())
    with pytest.raises(RigFailed):
        await program.start(models()[DUMMY], CAT, None, "", tmp_path / "file" / "radio")
    assert fakerig.runs(tmp_path) == []


def test_rigctld_is_given_longer_to_listen_than_one_open_of_a_silent_radio_takes() -> None:
    assert rigprogram.LISTEN_SEC > riglink.LINK_ANSWER_SEC
