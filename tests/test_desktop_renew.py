"""Tests for the desktop app after an AppImage update (neoaprs/desktop/renew.py): the app that owns
its daemon restarts from the new file and keeps owning it; an attached app is left alone. The exec,
the toolkits and the daemons are stand-ins."""

import os
import signal
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest

from neoaprs import selfreplace, stopfile
from neoaprs.desktop import cmd, endafter, renew, splash
from neoaprs.desktop.menu import QUIT, KEEPS_RUNNING
from neoaprs.desktop.session import RESTART_POLL_SEC, DaemonWatch, NoPage, Session, open_session
from neoaprs.desktop.shell import Launch
from neoaprs.desktop.single import SingleApp
from tests.support import fakeshell
from tests.support.ptyline import SIGKILL
from tests.test_desktop_cmd import World
from tests.test_desktop_logic import PAGE, FakeDaemon, actions_for

DATA = Path("somewhere")


def new_file(path: Path, content: bytes) -> None:
    """A new file in the place of `path`, as Update now puts it there: written beside it and renamed
    over it."""
    part = path.with_name(path.name + ".part")
    part.write_bytes(content)
    os.replace(part, path)


# ---- the app's own file


def test_outside_an_appimage_there_is_no_file_to_watch(tmp_path: Path) -> None:
    assert renew.AppFile.of(None) is None and renew.AppFile.of("") is None
    assert renew.AppFile.of(str(tmp_path / "gone.AppImage")) is None


def test_the_file_is_replaced_once_another_one_is_in_its_place_and_the_same_at_two_looks_in_a_row(
    tmp_path: Path,
) -> None:
    image = tmp_path / "NeoAPRS-x86_64.AppImage"
    image.write_bytes(b"0.20.2")
    app_file = renew.AppFile.of(str(image))
    assert app_file is not None
    assert not app_file.replaced() and not app_file.replaced(), "the file the app started from"
    new_file(image, b"0.20.3")
    assert not app_file.replaced(), "seen once: it may still be being written"
    assert app_file.replaced()
    image.unlink()
    assert not app_file.replaced(), "no file is no new version"


def test_a_file_that_changes_between_looks_is_not_started(tmp_path: Path) -> None:
    image = tmp_path / "NeoAPRS-x86_64.AppImage"
    image.write_bytes(b"0.20.2")
    app_file = renew.AppFile.of(str(image))
    assert app_file is not None
    # (a copy by hand over the file: it grows at every look)
    for size in range(1, 5):
        with image.open("ab") as grows:
            grows.write(b"x" * size)
        os.utime(image, ns=(size, size))
        assert not app_file.replaced()
    assert app_file.replaced(), "once it has stopped changing"


def test_the_app_starts_again_from_the_same_file_on_the_same_folder_as_the_owner_of_its_daemon_with_its_flags() -> None:
    # (as this system writes a path: the app is an AppImage's, the test runs everywhere)
    data, folder = Path("/home/ham/.local/share/neoaprs"), str(Path("/d"))
    assert renew.argv("/home/ham/NeoAPRS.AppImage", data, False, False) == [
        "/home/ham/NeoAPRS.AppImage",
        "app",
        "--data",
        str(data),
        "--owns-daemon",
    ]
    assert renew.argv("/a/N.AppImage", Path("/d"), True, True) == [
        "/a/N.AppImage",
        "app",
        "--data",
        folder,
        "--owns-daemon",
        "--encryption",
        "--debug",
    ]
    args = cmd.parser().parse_args(renew.argv("/a/N.AppImage", Path("/d"), True, True)[2:])
    assert (args.data, args.owns_daemon, args.encryption, args.debug, args.tray) == (folder, True, True, True, False), (
        "the window comes back shown, as after the installer of Windows"
    )
    assert "--owns-daemon" not in cmd.parser().format_help(), "the flag is the app's own, not the operator's"
    assert splash.window_now(["--owns-daemon"]) is not None


def test_the_start_again_puts_nothing_back_when_the_new_file_cannot_be_started(tmp_path: Path) -> None:
    image = tmp_path / "NeoAPRS.AppImage"
    image.write_bytes(b"new version")
    (tmp_path / "NeoAPRS.AppImage.old").write_bytes(b"old version")
    tried: list[list[str]] = []

    def refused(path: str, argv: list[str]) -> None:
        tried.append(argv)
        raise OSError("exec format error")

    renew.start_again(
        [str(image), "app"],
        lambda argv, put_back: selfreplace.reexec(argv, refused, close=lambda: None, environ={}, put_back=put_back),
    )
    assert tried == [[str(image), "app"]], "tried once, the new file only"
    assert (
        image.read_bytes() == b"new version" and (tmp_path / "NeoAPRS.AppImage.old").read_bytes() == b"old version"
    ), "the daemon runs the new file: nothing is put back"


# ---- the owner of the daemon it finds


def test_an_app_started_again_owns_the_daemon_it_attaches_to() -> None:
    daemon = FakeDaemon(up=True)
    assert open_session(DATA, daemon, owns=True) == Session(DATA, PAGE, owned=True)
    assert daemon.started == []
    assert open_session(DATA, FakeDaemon(up=True)) == Session(DATA, PAGE, owned=False), "without the flag, as always"


def notes(daemon: FakeDaemon, fresh: int, then_up: bool = True) -> list[str]:
    """The note of a restart for the first `fresh` looks at it, the old daemon holding the folder until then
    and the new one after it if `then_up`; what was looked at, in order."""
    looks: list[str] = []
    left = [fresh]

    def restarting(data: Path) -> bool:
        looks.append("note")
        left[0] -= 1
        if left[0] < 0:
            daemon.up = then_up
        return left[0] >= 0

    def running(data: Path) -> bool:
        looks.append("lock")
        return daemon.up

    daemon.restarting, daemon.running = restarting, running
    return looks


def test_an_app_started_again_while_the_daemon_restarts_waits_for_the_new_daemon_without_looking_at_the_lock() -> None:
    """The old daemon may still hold the folder and serve the page: attaching to it would show the old page."""
    daemon = FakeDaemon(up=True)
    looks = notes(daemon, fresh=5)
    assert open_session(DATA, daemon, owns=True) == Session(DATA, PAGE, owned=True)
    assert looks == ["note"] * 6 + ["lock"] and daemon.started == []
    assert daemon.now == 4 * RESTART_POLL_SEC


def test_an_app_started_again_whose_new_daemon_never_comes_starts_one_of_its_own_once_the_note_is_stale() -> None:
    daemon = FakeDaemon(up=False)
    daemon.restarting = lambda data: True
    assert open_session(DATA, daemon, owns=True) == Session(DATA, PAGE, owned=True)
    assert daemon.started == [DATA] and daemon.now >= stopfile.RESTART_FRESH_SEC
    failing = FakeDaemon(up=False, page=None)
    failing.restarting = lambda data: True
    with pytest.raises(NoPage):
        open_session(DATA, failing, owns=True)


def test_an_app_started_again_after_the_new_daemon_is_up_attaches_at_once() -> None:
    daemon = FakeDaemon(up=True)
    looks = notes(daemon, fresh=0)
    assert open_session(DATA, daemon, owns=True) == Session(DATA, PAGE, owned=True)
    assert looks == ["note", "lock"] and daemon.now == 0


def test_an_app_started_again_that_finds_no_daemon_starts_one_and_does_not_own_one_that_won_the_folder_from_it() -> (
    None
):
    daemon = FakeDaemon(up=False)
    assert open_session(DATA, daemon, owns=True).owned and daemon.started == [DATA]
    assert open_session(DATA, FakeDaemon(up=False, child_alive=False), owns=True).owned is False


def test_the_menu_of_the_app_started_again_is_stop_and_quit() -> None:
    actions, frame, daemon, _ = actions_for(owned=open_session(DATA, FakeDaemon(up=True), owns=True).owned)
    assert actions.items()[-1].label == "Stop and quit" and KEEPS_RUNNING not in actions.items()[-1].label
    actions.quit_now()
    assert daemon.stopped == [Path("data")] and frame.quits == 1


# ---- the watch


class Replaced(renew.AppFile):
    """An app's file that is another one from the `after`th look on; steady at the look after that."""

    def __init__(self, after: int = 1) -> None:
        super().__init__("/home/ham/NeoAPRS.AppImage", (0, 0, 0, 0))
        self.looks, self.after = 0, after

    def replaced(self, at_once: bool = False) -> bool:
        self.looks += 1
        return self.looks >= self.after + (0 if at_once else 1)


def looking(
    owned: bool, daemon: FakeDaemon, app_file: renew.AppFile | None, data: Path = DATA
) -> tuple[DaemonWatch, list[str]]:
    """The watch as the app makes it, looked through by hand (`_look`); what it told."""
    told: list[str] = []
    daemon.address = lambda data: None
    w = DaemonWatch(
        Session(data, PAGE, owned),
        lambda: told.append("gone"),
        daemon,
        moved=lambda url: None,
        app_file=app_file,
        renewed=lambda: told.append("renewed"),
    )
    return w, told


def test_the_app_starts_again_at_the_first_look_that_finds_the_daemon_restarting_into_its_new_file() -> None:
    """One step: the window goes while the old daemon ends, before the new one serves a page."""
    daemon = FakeDaemon(up=True)
    note = [False]
    daemon.restarting = lambda data: note[0]
    w, told = looking(True, daemon, Replaced(after=2))
    assert not w._look() and told == [], "the file the app started from"
    note[0] = True
    assert w._look() and told == ["renewed"], "the new file is in place before the note is written"


def test_the_app_never_looks_at_the_lock_while_the_daemon_restarts() -> None:
    """A look at the lock takes it for a moment: the new daemon that takes it in that moment finds
    it held and ends, and no daemon is left (work/par/r3/appe2e, risk 3)."""
    daemon = FakeDaemon(up=False)
    looks = notes(daemon, fresh=3)
    w, told = looking(True, daemon, Replaced(after=99))
    for _ in range(3):
        assert not w._look()
    assert looks == ["note"] * 3 and told == []
    assert not w._look() and looks[-2:] == ["note", "lock"] and told == []


def test_a_restart_that_leaves_the_apps_file_as_it_was_never_starts_the_app_again(tmp_path: Path) -> None:
    """A daemon that ends and comes back, with or without the note of a restart: the app's file is the one it
    runs, so the app stays."""
    image = tmp_path / "NeoAPRS-x86_64.AppImage"
    image.write_bytes(b"0.33.0")
    daemon = FakeDaemon(up=True)
    note = [True]
    daemon.restarting = lambda data: note[0]
    w, told = looking(True, daemon, renew.AppFile.of(str(image)))
    assert not w._look() and not w._look()
    note[0] = False
    daemon.up = False
    assert not w._look()
    daemon.up = True
    assert not w._look() and not w._look()
    assert told == []


def test_without_the_note_the_app_starts_again_once_the_new_file_is_steady_and_the_daemon_runs_it() -> None:
    """The note was missed between two looks (a daemon quick to start again): the earlier rule."""
    daemon = FakeDaemon(up=True)
    daemon.restarting = lambda data: False
    w, told = looking(True, daemon, Replaced(after=1))
    assert not w._look() and told == [], "seen once: it may still be being written"
    assert w._look() and told == ["renewed"]


def test_two_restarts_in_a_row_start_the_app_again_once_and_the_new_app_only_for_another_new_file() -> None:
    daemon = FakeDaemon(up=True)
    daemon.restarting = lambda data: True
    w, told = looking(True, daemon, Replaced(after=1))
    assert w._look() and told == ["renewed"], "the watch is over: a second restart is the new app's"
    again, told_again = looking(True, daemon, Replaced(after=99))
    assert not again._look() and not again._look() and told_again == [], "the file the new app started from"
    newer, told_newer = looking(True, daemon, Replaced(after=2))
    assert not newer._look() and newer._look() and told_newer == ["renewed"], "a second update"


def test_a_daemon_that_restarts_and_never_comes_up_ends_an_app_whose_file_is_unchanged() -> None:
    daemon = FakeDaemon(up=False)
    note = [True]
    daemon.restarting = lambda data: note[0]
    w, told = looking(True, daemon, Replaced(after=99))
    assert not w._look() and not w._look()
    note[0] = False
    assert not w._look() and w._look() and told == ["gone"]


@pytest.mark.parametrize("owned, replaced", [(False, True), (True, False)], ids=["attached", "outside an AppImage"])
def test_an_app_attached_to_a_daemon_or_outside_an_appimage_is_never_started_again(owned: bool, replaced: bool) -> None:
    daemon = FakeDaemon(up=True)
    note = [True]
    daemon.restarting = lambda data: note[0]
    w, told = looking(owned, daemon, Replaced() if replaced else None)
    assert not w._look()
    note[0] = False
    assert not w._look() and not w._look() and told == []


def test_a_file_with_nobody_to_tell_is_not_watched() -> None:
    unasked = DaemonWatch(Session(DATA, PAGE, True), lambda: None, FakeDaemon(up=True), app_file=Replaced())
    assert unasked.app_file is None, "a file with nobody to tell is not watched"


def test_the_watch_in_its_thread_says_renewed_once() -> None:
    renewed, gone = threading.Event(), threading.Event()
    daemon = FakeDaemon(up=True)
    daemon.restarting = lambda data: True
    daemon.address = lambda data: None
    w = DaemonWatch(Session(DATA, PAGE, True), gone.set, daemon, every=0.01, app_file=Replaced(), renewed=renewed.set)
    w.start()
    assert renewed.wait(60) and not gone.is_set()
    w.thread.join(60)
    assert not w.thread.is_alive(), "once: the watch is over"


def test_with_the_daemons_own_files_and_notes_the_app_starts_again_at_the_note_and_an_old_file_put_back_is_no_new_version(
    tmp_path: Path,
) -> None:
    """The steps of Update now as the daemon takes them (selfinstall.py and app.py: the old file
    kept as a hard link, the new one renamed over it, the note of the restart at once), on real
    files."""
    data, image = tmp_path / "data", tmp_path / "NeoAPRS-x86_64.AppImage"
    data.mkdir()
    image.write_bytes(b"0.20.2")
    app_file = renew.AppFile.of(str(image))
    assert app_file is not None
    daemon = FakeDaemon(up=True)
    daemon.restarting = stopfile.restarting
    w, told = looking(True, daemon, app_file, data)
    selfreplace.keep_old(image)
    new_file(image, b"0.20.3")
    assert selfreplace.restore(image)
    stopfile.mark_restart(data)
    if os.stat(image).st_ino == app_file.started[1]:
        assert not w._look() and told == [], (
            "the new file could not be started and the old one is back: the app is the version that runs"
        )
    stopfile.clear_restart(data)
    new_file(image, b"0.20.3")
    stopfile.mark_restart(data)
    assert w._look() and told == ["renewed"], "the daemon restarts into the new file"


# ---- what the app does then


def test_renew_ends_the_app_as_quit_would_and_leaves_the_daemon_running() -> None:
    actions, frame, daemon, _ = actions_for(owned=True)
    actions.renew()
    assert frame.quits == 1 and daemon.stopped == [] and actions.renewing
    actions.renew()
    actions.run(QUIT)
    if actions.thread is not None:
        actions.thread.join(60)
    assert frame.quits == 1 and daemon.stopped == [], "once, whoever asks"
    late, frame, _, _ = actions_for(owned=True)
    late.quit_now()
    late.renew()
    assert not late.renewing and frame.quits == 1, "an app that is quitting is not started again"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return World(tmp_path, monkeypatch)


class Started(BaseException):
    """The exec: nothing after it runs in this process (not an Exception, which a failed exec is)."""


@pytest.fixture
def renewing(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[World, Path, list[Launch], list[tuple[list[str], bool]]]:
    """`neoaprs app` in an AppImage, with the scripted shell; what was started in its place and
    whether the app held the data folder then."""
    image = tmp_path / "NeoAPRS-x86_64.AppImage"
    image.write_bytes(b"0.20.2")
    monkeypatch.setattr(cmd, "appimage_file", lambda: str(image))
    launches: list[Launch] = []

    class Kept(Launch):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            launches.append(self)

    monkeypatch.setattr(cmd, "Launch", Kept)
    started: list[tuple[list[str], bool]] = []

    def start(argv: list[str]) -> None:
        started.append((argv, SingleApp(world.data).running()))
        raise Started

    monkeypatch.setattr(renew, "start_again", start)
    monkeypatch.setattr(
        renew,
        "end_helpers",
        lambda pids=None: (
            pids is None and started.append((["the web engine's processes ended"], SingleApp(world.data).running()))
        ),
    )
    return world, image, launches, started


def test_the_app_lets_go_of_the_data_folder_and_is_started_again_from_the_new_file(
    renewing: tuple[World, Path, list[Launch], list[tuple[list[str], bool]]],
) -> None:
    world, image, launches, started = renewing
    fakeshell.STEPS.append(lambda frame: launches[0].ctx.actions.renew())  # type: ignore[union-attr]
    with pytest.raises(Started):
        world.run("--encryption")
    assert started == [
        (["the web engine's processes ended"], False),
        ([str(image), "app", "--data", str(world.data), "--owns-daemon", "--encryption"], False),
    ], "the one-app lock and its port are let go of, and the web engine's processes ended, before the exec"
    assert not (world.data / "neoaprs-app.port").exists()
    assert world.owns == [False], "the first app was not started again"
    assert (
        launches[0].ctx is not None and launches[0].ctx.watch is not None and launches[0].ctx.watch.app_file is not None
    )
    assert launches[0].ctx.watch.app_file.path == str(image)


def test_an_app_hidden_in_the_tray_is_started_again_with_its_window(
    renewing: tuple[World, Path, list[Launch], list[tuple[list[str], bool]]],
) -> None:
    world, image, launches, started = renewing
    fakeshell.STEPS.append(lambda frame: launches[0].ctx.actions.renew())  # type: ignore[union-attr]
    with pytest.raises(Started):
        world.run("--tray")
    assert started[-1] == ([str(image), "app", "--data", str(world.data), "--owns-daemon"], False)


def test_an_app_that_quits_is_not_started_again(
    renewing: tuple[World, Path, list[Launch], list[tuple[list[str], bool]]],
) -> None:
    world, _, _, started = renewing
    fakeshell.STEPS.append(lambda frame: SingleApp(world.data).tell_the_other("quit"))
    assert world.run() == 0 and started == []


def test_the_app_started_again_asks_to_own_its_daemon(
    renewing: tuple[World, Path, list[Launch], list[tuple[list[str], bool]]],
) -> None:
    world, _, _, _ = renewing
    fakeshell.STEPS.append(lambda frame: SingleApp(world.data).tell_the_other("quit"))
    assert world.run("--owns-daemon") == 0 and world.owns == [True]


def test_when_the_new_file_cannot_be_started_the_daemon_no_app_owns_now_is_stopped(
    renewing: tuple[World, Path, list[Launch], list[tuple[list[str], bool]]], monkeypatch: pytest.MonkeyPatch
) -> None:
    world, _, launches, started = renewing
    monkeypatch.setattr(renew, "start_again", lambda argv: started.append((argv, False)))
    stopped: list[Session] = []
    monkeypatch.setattr(cmd, "stop_owned", lambda session, daemon=None: stopped.append(session) or True)
    fakeshell.STEPS.append(lambda frame: launches[0].ctx.actions.renew())  # type: ignore[union-attr]
    assert world.run() == 1
    assert len(started) == 2 and stopped == [Session(world.data, PAGE, True)]
    assert any("could not be started" in line for line in world.said)


def broken_exec(argv: list[str]) -> None:
    raise RuntimeError("the AppImage's mount went away")


@pytest.mark.parametrize("start", [lambda argv: None, broken_exec], ids=["returns", "raises"])
def test_an_exec_that_fails_watches_the_end_again_before_the_daemon_is_stopped(
    renewing: tuple[World, Path, list[Launch], list[tuple[list[str], bool]]],
    monkeypatch: pytest.MonkeyPatch,
    start: Any,
) -> None:
    world, _, launches, _ = renewing
    monkeypatch.setattr(renew, "start_again", start)
    steps: list[str] = []
    monkeypatch.setattr(endafter, "watch_again", lambda seconds: steps.append(f"watched {seconds}") or True)
    monkeypatch.setattr(cmd, "wait_restarted", lambda data, daemon: steps.append("restart waited for"))
    monkeypatch.setattr(cmd, "stop_owned", lambda session, daemon=None: steps.append("stopped") or True)
    fakeshell.STEPS.append(lambda frame: launches[0].ctx.actions.renew())  # type: ignore[union-attr]
    assert world.run() == 1
    assert steps == [f"watched {endafter.END_SEC}", "restart waited for", "stopped"], (
        "the app ends while the daemon restarts: a stop asked before the new daemon runs would be cleared by it"
    )
    assert any("could not be started" in line for line in world.said)


# ---- the web engine's processes


def proc_entry(proc: Path, pid: int, line: str) -> None:
    (proc / str(pid)).mkdir()
    (proc / str(pid) / "stat").write_text(line, encoding="utf-8")


def test_the_web_engines_processes_are_the_children_of_the_app_by_the_engines_program_names(tmp_path: Path) -> None:
    proc = tmp_path / "proc"
    proc.mkdir()
    proc_entry(proc, 501, "501 (WebKitWebProces) S 500 500 500 0 -1")
    proc_entry(proc, 502, "502 (WebKitNetworkPr) Z 500 500 500 0 -1")
    proc_entry(proc, 503, "503 (python3) S 500 503 503 0 -1")  # (the daemon the app started)
    # (a renderer, the child of the engine's own process)
    proc_entry(proc, 504, "504 (WebKitWebProces) S 501 500 500 0 -1")
    proc_entry(proc, 505, "505 (WebKitWebProces) S 900 900 900 0 -1")  # (another app's)
    proc_entry(proc, 506, "506 (a) (WebKitWebProces) S 500 500 500 0 -1")  # (a name of brackets of its own)
    # (WebKitGTK's web process in its sandbox)
    proc_entry(proc, 508, "508 (bwrap) S 500 500 500 0 -1")
    # (the web process itself, inside the sandbox)
    proc_entry(proc, 509, "509 (WebKitWebProces) S 510 500 500 0 -1")
    proc_entry(proc, 511, "511 (xdg-dbus-proxy) Z 500 500 500 0 -1")
    (proc / "self").mkdir()
    (proc / "self" / "stat").write_text("500 (python3) S 1 500 500 0 -1", encoding="utf-8")
    # (one that ended while the folder was listed)
    (proc / "507").mkdir()
    assert renew.helpers(str(proc), parent=500) == [501, 502, 508, 511]
    assert renew.helpers(str(tmp_path / "no proc"), parent=500) == []


class Helpers:
    """The kill and the wait of the web engine's processes, in virtual time: `stubborn` ones end
    only when killed."""

    def __init__(self, stubborn: set[int]) -> None:
        self.stubborn, self.now = stubborn, 0.0
        self.signals: list[tuple[int, int]] = []
        self.ended: set[int] = set()

    def kill(self, pid: int, sig: int) -> None:
        self.signals.append((pid, sig))
        if sig == SIGKILL or pid not in self.stubborn:
            self.ended.add(pid)

    def waited_for(self, pid: int, block: bool = False) -> bool:
        return pid in self.ended

    def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.mark.skipif(sys.platform == "win32", reason="the installer ends the app on Windows")
def test_the_web_engines_processes_are_asked_to_end_and_those_that_do_not_are_killed() -> None:
    h = Helpers(stubborn={602})
    renew.end_helpers([601, 602], kill=h.kill, waited_for=h.waited_for, seconds=5, clock=lambda: h.now, sleep=h.sleep)
    assert h.signals == [(601, signal.SIGTERM), (602, signal.SIGTERM), (602, SIGKILL)] and h.ended == {601, 602}
    assert 5 <= h.now < 5.5, "the stubborn one was given its seconds"
    quick = Helpers(stubborn=set())
    renew.end_helpers([601], kill=quick.kill, waited_for=quick.waited_for, clock=lambda: quick.now, sleep=quick.sleep)
    assert quick.signals == [(601, signal.SIGTERM)] and quick.now == 0
    renew.end_helpers([], kill=quick.kill)
    assert quick.signals == [(601, signal.SIGTERM)], "none: nothing is done"


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the AppImage is Linux's, and so is /proc")
def test_a_real_child_named_as_the_web_engine_is_ended_and_waited_for_and_the_daemon_beside_it_is_left() -> None:
    """For real: two children of this process, one named as Qt's web engine names its process, the
    other as a daemon is named. The engine's ends and is waited for (no process is left that nobody
    waits for); the daemon runs on."""
    program = (
        "import sys\nopen('/proc/self/comm', 'w').write(sys.argv[1])\nprint('ready', flush=True)\nsys.stdin.read()"
    )
    started = [
        subprocess.Popen(
            [sys.executable, "-c", program, name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        )
        for name in ("WebKitWebProcess", "neoaprs-daemon")
    ]
    engine, daemon = started
    try:
        for child in started:
            assert child.stdout is not None and child.stdout.readline() == "ready\n"
        found = renew.helpers()
        assert engine.pid in found and daemon.pid not in found
        renew.end_helpers([engine.pid])
        with pytest.raises(ChildProcessError):
            os.waitpid(engine.pid, 0)  # (waits, were it not waited for already)
        assert daemon.poll() is None, "the daemon is not the engine's"
    finally:
        for child in started:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=30)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the AppImage is Linux's, and so is /proc")
def test_the_watchdog_a_quit_started_is_ended_with_the_web_engine_before_the_exec_and_when_the_new_version_starts() -> (
    None
):
    """For real: Update now quits the window, whose watchdog (endafter.py) would end this process 8 s on; the exec
    keeps the process, so the new version would be ended. 0.28.0 and older leave it running into the new version."""
    from neoaprs.desktop import endafter

    started = [
        subprocess.Popen(endafter.argv_for(os.getpid(), 60, frozen=False), stdin=subprocess.DEVNULL) for _ in range(2)
    ]
    try:
        renew.end_helpers()
        assert [child.poll() is not None for child in started] == [True, True], "the watchdogs run on"
        assert renew.watchdogs() == []
        later = subprocess.Popen(endafter.argv_for(os.getpid(), 60, frozen=False), stdin=subprocess.DEVNULL)
        started.append(later)
        assert renew.watchdogs() == [later.pid]
    finally:
        for child in started:
            if child.poll() is None:
                child.kill()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the AppImage is Linux's, and so is /proc")
def test_the_new_version_ends_the_watchdog_an_older_version_left_running_into_its_process(world: World) -> None:
    from neoaprs.desktop import endafter

    left = subprocess.Popen(endafter.argv_for(os.getpid(), 60, frozen=False), stdin=subprocess.DEVNULL)
    try:
        fakeshell.STEPS.append(lambda frame: SingleApp(world.data).tell_the_other("quit"))
        assert world.run("--owns-daemon") == 0
        assert left.poll() is not None, "the older version's watchdog runs on"
    finally:
        if left.poll() is None:
            left.kill()
