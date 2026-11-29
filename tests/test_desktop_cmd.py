"""Tests for `neoaprs app` end to end with a fake shell and daemon (tests/support/fakeshell.py): a
second app, window fallbacks, a page that does not come up, a failing shell, and `--quit`.
"""

import subprocess
import sys
import threading
import types
from pathlib import Path

import pytest

from neoaprs.desktop import cmd
from neoaprs.desktop.session import NoPage, Session
from neoaprs.desktop.shell import Choice
from neoaprs.desktop.single import PID_NAME, SingleApp
from tests.support import fakeshell

PAGE = "http://127.0.0.1:7303/"
FAKE = Choice("tests.support.fakeshell", True)


class World:
    """What the app was asked to do outside itself: the browser, the messages for the user, the
    daemons it opened a session on."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.data = tmp_path / "data"
        self.data.mkdir()
        self.browser: list[str] = []
        self.said: list[str] = []
        self.sessions: list[Path] = []
        # (what was asked with --encryption: the session's daemon, the start at sign-in)
        self.encryption: list[tuple[str, bool]] = []
        self.owned = True
        # (what each session was asked: the owner of the daemon it finds)
        self.owns: list[bool] = []
        self.page_fails = False
        self.choice = FAKE
        fakeshell.FRAMES.clear()
        fakeshell.STEPS.clear()
        monkeypatch.setattr(cmd.webbrowser, "open", lambda url: self.browser.append(url) or True)
        monkeypatch.setattr(cmd, "open_session", self.open_session)
        monkeypatch.setattr(cmd.shell, "choose", lambda: self.choice)
        monkeypatch.setattr(cmd.shell, "lay_ground", lambda: [])
        monkeypatch.setattr(
            cmd, "autostart_for", lambda data, encryption=False: self.encryption.append(("autostart", encryption))
        )
        monkeypatch.setattr(cmd.opencmd, "tell_the_user", self.said.append)
        monkeypatch.setattr(cmd, "say", self.said.append)

    def open_session(self, data: Path, timeout: float = 60.0, encryption: bool = False, owns: bool = False) -> Session:
        self.sessions.append(data)
        self.owns.append(owns)
        self.encryption.append(("daemon", encryption))
        if self.page_fails:
            raise NoPage("no page came up")
        return Session(data, PAGE, self.owned)

    def run(self, *flags: str) -> int:
        return cmd.run(cmd.parser().parse_args(["--data", str(self.data), *flags]))


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return World(tmp_path, monkeypatch)


def test_the_app_started_with_encryption_starts_its_daemon_so_and_start_at_sign_in_too(world: World) -> None:
    world.choice = Choice(None, False)
    # (the daemon is opened in a thread of its own, beside the rest)
    assert world.run("--tray") == 0 and sorted(world.encryption) == [("autostart", False), ("daemon", False)]
    world.encryption.clear()
    assert world.run("--tray", "--encryption") == 0 and sorted(world.encryption) == [
        ("autostart", True),
        ("daemon", True),
    ], "OH2GAX, 4 Nov 2026: Windows had no way to start the daemon with it"


def test_with_no_shell_the_page_goes_to_the_browser_and_the_daemon_is_left_running(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.choice = Choice(None, False, ("webview: ModuleNotFoundError: No module named 'webview'",))
    assert world.run() == 0
    assert world.browser == [PAGE] and capsys.readouterr().out.strip() == PAGE
    assert any("neoaprs stop" in line for line in world.said), (
        "the app started the daemon and is about to be gone: it says how to end it"
    )
    assert any("neoaprs[app]" in line and "webview" in line for line in world.said), (
        "it says what is missing and how to get it"
    )
    assert not SingleApp(world.data).running(), "the app lets go of the folder"


APPIMAGE = "/home/op/NeoAPRS-0.29.0-x86_64.AppImage"


def test_in_the_appimage_no_window_names_the_package_and_never_pip_nor_the_librarys_words(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cmd, "appimage_file", lambda: APPIMAGE)
    world.choice = Choice(
        None,
        False,
        ("GTK 3: ValueError: Namespace Gtk not available", "pystray: ValueError: Namespace Gtk not available"),
        tray=False,
        lacks="GTK 3",
        fix="gir1.2-gtk-3.0 (Debian, Ubuntu) or gtk3 (Fedora)",
    )
    assert world.run() == 0 and world.browser == [PAGE]
    said = " ".join(world.said)
    assert "gir1.2-gtk-3.0" in said and "gtk3" in said, said
    assert "pip" not in said and "Namespace" not in said and "ValueError" not in said, said


def test_with_no_display_the_address_is_given_and_no_browser_is_started(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    """(A console browser would take over the terminal of an SSH session.)"""
    world.choice = Choice(None, False, ("no display: neither DISPLAY nor WAYLAND_DISPLAY is set",), display=False)
    assert world.run() == 0
    assert world.browser == [] and capsys.readouterr().out.strip() == PAGE
    assert any("no display" in line and PAGE in line for line in world.said), world.said
    assert not any("pip" in line for line in world.said)


def test_the_web_windows_ground_is_laid_after_the_lock_and_before_the_app_has_a_thread_or_a_daemon(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    order: list[str] = []
    threads = threading.active_count()
    monkeypatch.setattr(
        cmd.shell,
        "lay_ground",
        lambda: order.append(f"ground, {threading.active_count() - threads} threads more") or [],
    )
    open_session = world.open_session
    monkeypatch.setattr(
        SingleApp, "_listen", lambda self, _listen=SingleApp._listen: order.append("listen") or _listen(self)
    )
    monkeypatch.setattr(cmd, "open_session", lambda *a, **k: order.append("daemon") or open_session(*a, **k))
    world.choice = Choice(None, False)
    assert world.run("--tray") == 0
    assert order == ["ground, 0 threads more", "listen", "daemon"], order


def test_in_the_tray_the_browser_is_not_opened_at_start(world: World) -> None:
    world.choice = Choice(None, False)
    world.owned = False
    assert world.run("--tray") == 0
    assert world.browser == [] and world.said == []


def test_a_page_that_does_not_come_up_is_said_and_is_exit_code_1(world: World) -> None:
    world.page_fails = True
    assert world.run() == 1
    assert "did not come up" in world.said[0] and "neoaprs.log" in world.said[0]
    assert not SingleApp(world.data).running()


def test_the_shell_is_given_the_session_and_runs_until_it_is_quit_through_a_second_app(world: World) -> None:
    told: list[bool] = []

    def second_app(frame: fakeshell.FakeFrame) -> None:
        assert SingleApp(world.data).tell_the_other("show")
        for _ in range(500):
            if frame.shown:
                break
            threading.Event().wait(0.02)
        told.append(frame.shown == 1)
        assert SingleApp(world.data).tell_the_other("quit")

    fakeshell.STEPS.append(second_app)
    assert world.run() == 0
    frame = fakeshell.FRAMES[-1]
    assert told == [True] and frame.quits == 1 and frame.has_window
    assert not SingleApp(world.data).running()


def test_a_shell_without_a_window_is_told_so(world: World) -> None:
    world.choice = Choice("tests.support.fakeshell", False)
    fakeshell.STEPS.append(lambda frame: SingleApp(world.data).tell_the_other("quit"))
    assert world.run("--tray") == 0
    assert not fakeshell.FRAMES[-1].has_window


def test_a_second_app_raises_the_first_ones_window_and_starts_nothing(world: World) -> None:
    first = SingleApp(world.data)
    assert first.acquire()
    heard: list[str] = []
    got = threading.Event()
    first.handle(lambda command: (heard.append(command), got.set()))
    assert world.run() == 0
    assert got.wait(10) and heard == ["show"] and world.sessions == [], "no second daemon, no second window"
    first.close()


def test_a_second_app_does_not_lay_the_windows_ground(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    laid: list[bool] = []
    monkeypatch.setattr(cmd.shell, "lay_ground", lambda: laid.append(True) or [])
    first = SingleApp(world.data)
    assert first.acquire()
    try:
        assert world.run("--tray") == 0
    finally:
        first.close()
    assert laid == [], "the sandbox trial is for the app that makes the window"


def test_a_second_app_that_is_the_one_of_start_at_sign_in_does_not_raise_the_window(world: World) -> None:
    first = SingleApp(world.data)
    assert first.acquire()
    heard: list[str] = []
    first.handle(heard.append)
    assert world.run("--tray") == 0
    threading.Event().wait(0.3)
    assert heard == [] and world.sessions == []
    first.close()


@pytest.mark.expects_errors
def test_a_shell_that_cannot_start_is_said_and_the_page_goes_to_the_browser(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = types.ModuleType("neoaprs_test_broken_shell")

    def run(ctx: object) -> int:
        raise RuntimeError("qt.qpa.plugin: could not connect to any display")

    broken.run = run  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "neoaprs_test_broken_shell", broken)
    world.choice = Choice("neoaprs_test_broken_shell", True)
    assert world.run() == 1
    assert world.browser == [PAGE] and any("window could not be started" in line for line in world.said)
    assert not SingleApp(world.data).running()


def test_quit_with_no_app_running_is_fine(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cmd.main(["--quit", "--data", str(tmp_path / "never-made")]) == 0
    assert "not running" in capsys.readouterr().err


def test_quit_tells_the_app_and_waits_until_it_has_let_go_of_the_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = SingleApp(tmp_path)
    assert app.acquire()
    app.handle(lambda command: threading.Timer(0.3, app.close).start() if command == "quit" else None)
    # (the app here is this process, which does not end: the id of one that has)
    (tmp_path / PID_NAME).write_text(f"{_ended_pid()}\n", encoding="ascii")
    assert cmd.main(["--quit", "--data", str(tmp_path)]) == 0
    assert "has ended" in capsys.readouterr().err and not app.running()


def test_quit_that_is_not_obeyed_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cmd, "QUIT_WAIT_SEC", 0.5)
    app = SingleApp(tmp_path)
    assert app.acquire()
    assert cmd.main(["--quit", "--data", str(tmp_path)]) == 1
    assert "did not end" in capsys.readouterr().err
    app.close()


def test_the_command_is_neoaprs_app_and_neoaprs_app_runs_the_same(capsys: pytest.CaptureFixture[str]) -> None:
    from neoaprs import cli

    assert "app" in cli.COMMANDS and cli.HANDLERS["app"] is cli._app
    with pytest.raises(SystemExit) as stop:
        cli.main(["app", "--help"])
    assert stop.value.code == 0 and "--tray" in capsys.readouterr().out


def test_quit_waits_for_the_process_of_the_app_not_only_for_its_lock(tmp_path: Path) -> None:
    """The lock goes before the process (the window's engine unloads after it): `--quit` says the
    app has ended only when its process is gone, so that an uninstaller or an update finds no file
    in use."""
    app = SingleApp(tmp_path)
    assert app.acquire()
    app.handle(lambda command: app.close())
    try:
        assert cmd.quit_the_app(tmp_path, 1.0) == 1, "this process, whose id the app wrote, is still here"
        assert app.acquire()
        app.handle(lambda command: app.close())
        (tmp_path / PID_NAME).write_text(f"{_ended_pid()}\n", encoding="ascii")
        assert cmd.quit_the_app(tmp_path, 5.0) == 0
    finally:
        app.close()


def _ended_pid() -> int:
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


# ---- the edges: no browser to open the page in, the whole command line, and the program with no
# console


def test_with_no_shell_and_no_browser_the_address_is_printed_and_the_person_is_told_to_open_it(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world.choice = Choice(None, False)
    monkeypatch.setattr(cmd.webbrowser, "open", lambda url: False)
    assert world.run() == 0
    assert capsys.readouterr().out == PAGE + "\n" and any(
        "no browser could be started" in text and PAGE in text for text in world.said
    )


def test_the_command_line_makes_the_data_folder_sets_up_the_log_and_the_hook_for_what_nothing_caught_and_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, object] = {}
    monkeypatch.setattr(cmd.appstate, "setup_logging", lambda data, debug: seen.update(logging=(data, debug)))
    monkeypatch.setattr(cmd.uncaught, "install", lambda log, chain=False: seen.update(hook=chain))
    monkeypatch.setattr(cmd, "run", lambda args: seen.update(run=(args.tray, args.debug)) or 5)
    data = tmp_path / "new" / "data"
    assert cmd.main(["--data", str(data), "--tray", "--debug"]) == 5
    assert data.is_dir() and seen == {"logging": (data.resolve(), True), "hook": True, "run": (True, True)}


def test_the_program_with_no_console_gets_streams_that_swallow_what_is_printed_and_runs_the_same_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setattr(cmd, "main", lambda: 3)
    try:
        assert cmd.gui_main() == 3
        print("nowhere", file=sys.stderr)  # (neither stream is there to fail)
        print("nothing")
    finally:
        for stream in (sys.stdout, sys.stderr):
            if stream is not None:
                stream.close()
