"""Tests for the desktop app logic without a window or tray: which addresses stay in the window, the
tray menu, attach-or-start, remembered state, shell choice and fallbacks.
"""

import json
import logging
import subprocess
import threading
import types
from pathlib import Path
from typing import Any

import pytest

from neoaprs.desktop import appstate, links, shell, shellchoice
from neoaprs.desktop.autostart import AutoStartError
from neoaprs.desktop.menu import AUTOSTART, BROWSER, KEEPS_RUNNING, OPEN, QUIT, SUPPORT, AppActions, Item
from neoaprs.desktop.session import Daemon, DaemonWatch, NoPage, Session, open_session, stop_owned
from tests.support.fakeshell import FakeFrame

PAGE = "http://127.0.0.1:7303/"


# ---- which addresses stay in the window


@pytest.mark.parametrize(
    "url, where",
    [
        (PAGE, "window"),
        ("http://127.0.0.1:7303/#/stations?x=1", "window"),
        ("http://127.0.0.1:7303/ws", "window"),
        ("HTTP://127.0.0.1:7303/", "window"),
        ("about:blank", "window"),
        ("blob:http://127.0.0.1:7303/3f6a", "window"),
        ("http://127.0.0.1:7304/", "browser"),
        ("https://127.0.0.1:7303/", "browser"),
        ("http://localhost:7303/", "browser"),
        ("http://127.0.0.1.example.org:7303/", "browser"),
        ("https://www.qrz.com/db/OH2GBA", "browser"),
        ("https://www.openstreetmap.org/copyright", "browser"),
        ("mailto:oh2gba@example.org", "browser"),
        ("blob:https://evil.example/3f6a", "block"),
        ("data:text/html,<b>x</b>", "block"),
        ("file:///etc/passwd", "block"),
        ("javascript:alert(1)", "block"),
        ("ftp://example.org/", "block"),
        ("", "block"),
        ("http://[::1", "block"),
        ("http://127.0.0.1:notaport/", "block"),
        ("http://127.0.0.1:7303@evil/", "browser"),
        ("http://127.0.0.1:7303.evil.example/", "block"),
    ],
)
def test_links_stay_in_the_window_only_when_they_are_the_daemons_page(url: str, where: str) -> None:
    assert links.route(url, PAGE) == where


@pytest.mark.parametrize(
    "url, where",
    [
        (PAGE, "window"),
        (PAGE + "#app", "window"),
        ("http://127.0.0.1:7303/?lang=fi#app", "window"),
        ("http://127.0.0.1:7303", "window"),
        ("http://127.0.0.1:7303/neoaprs-ca.crt", "window"),
        ("blob:http://127.0.0.1:7303/3f6a", "window"),
        ("http://127.0.0.1:7303/ws", "block"),
        ("http://127.0.0.1:7303/api/v1/support", "block"),
        ("http://127.0.0.1:7303/assets/index-3f6a.js", "block"),
        ("http://127.0.0.1:7303/index.html", "block"),
        ("http://127.0.0.1:7303/open/i8svj4V4g6UGHGm3w3iWRNkywzt9j3Sp#app", "window"),
        ("http://127.0.0.1:7303/open/short", "block"),
        ("http://127.0.0.1:7303/open", "block"),
        ("http://127.0.0.1:7304/open/i8svj4V4g6UGHGm3w3iWRNkywzt9j3Sp", "browser"),
        ("http://evil@127.0.0.1:7303/", "block"),
        ("about:blank", "block"),
        ("about:srcdoc", "block"),
        ("http://127.0.0.1:7303@evil/", "browser"),
        ("http://127.0.0.1:7303.evil.example/", "block"),
        ("https://www.qrz.com/db/OH2GBA", "browser"),
        ("blob:https://evil.example/3f6a", "block"),
        ("file:///etc/passwd", "block"),
    ],
)
def test_the_linux_and_mac_window_keeps_only_the_page_itself_and_its_downloads(url: str, where: str) -> None:
    assert links.in_window(url, PAGE) == where


def test_the_page_found_under_a_path_is_kept_at_that_path() -> None:
    page = "http://192.168.1.20:7303/neo/"
    assert links.in_window("http://192.168.1.20:7303/neo/#app", page) == "window"
    assert links.in_window("http://192.168.1.20:7303/", page) == "block"
    assert links.in_window("http://192.168.1.20:7303/neo/open/" + "t" * 32, page) == "window"
    assert links.in_window("http://192.168.1.20:7303/open/" + "t" * 32, page) == "block"
    assert links.asks_again("http://192.168.1.20:7303/neo/open", page)
    assert not links.asks_again("http://192.168.1.20:7303/open", page)


@pytest.mark.parametrize(
    "url, asks",
    [
        ("http://127.0.0.1:7303/open", True),
        ("http://127.0.0.1:7303/open#app", True),
        ("http://127.0.0.1:7303/", False),
        ("http://127.0.0.1:7303/open/" + "t" * 32, False),
        ("http://127.0.0.1:7304/open", False),
        ("https://neo.oh2gba.eu/open", False),
        ("about:blank", False),
    ],
)
def test_only_the_pages_own_open_address_asks_the_window_for_another_load(url: str, asks: bool) -> None:
    assert links.asks_again(url, PAGE) is asks


@pytest.mark.parametrize(
    "url, given",
    [
        ("mailto:neo@oh2gba.eu", "mailto:neo@oh2gba.eu"),
        (
            "mailto:neo@oh2gba.eu?subject=NeoAPRS%200.29&body=Hello",
            "mailto:neo@oh2gba.eu?subject=NeoAPRS%200.29&body=Hello",
        ),
        ("mailto:neo@oh2gba.eu?attach=/home/oh2gba/.ssh/id_ed25519&Subject=x", "mailto:neo@oh2gba.eu?Subject=x"),
        ("mailto:neo@oh2gba.eu?cc=a@example.org&bcc=b@example.org&to=c@example.org", "mailto:neo@oh2gba.eu"),
        ("mailto:neo@oh2gba.eu?body=a+b#frag", "mailto:neo@oh2gba.eu?body=a+b"),
        ("MAILTO:neo@oh2gba.eu", "mailto:neo@oh2gba.eu"),
        ("mailto:neo@oh2gba.eu?body=" + "x" * 2000, None),
        ("https://www.qrz.com/db/OH2GBA", "https://www.qrz.com/db/OH2GBA"),
    ],
)
def test_a_mail_link_reaches_the_opener_with_its_address_subject_and_body_only_and_never_too_long(
    url: str, given: str | None
) -> None:
    assert links.outward(url) == given


def test_the_window_loads_the_page_with_the_mark_that_says_it_is_the_app_and_it_still_stays_in_the_window() -> None:
    assert links.window_url(PAGE) == PAGE + "#app"
    assert links.window_url(PAGE + "#old") == PAGE + "#app", "one fragment, ours"
    assert links.route(links.window_url(PAGE), PAGE) == "window"


def test_the_port_the_page_was_found_on_is_the_one_that_counts() -> None:
    assert links.route("http://127.0.0.1:7304/", "http://127.0.0.1:7304/") == "window"
    assert links.route("http://127.0.0.1:7303/", "http://127.0.0.1:7304/") == "browser"
    assert links.route("http://127.0.0.1/", "http://127.0.0.1:80/") == "window", "the default port is the port"


def test_only_what_goes_to_the_browser_is_handed_to_it(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(links.webbrowser, "open", lambda url: opened.append(url) or True)
    assert links.open_external("https://www.qrz.com/db/OH2GBA", PAGE)
    assert (
        not links.open_external(PAGE, PAGE)
        and not links.open_external("file:///etc/passwd", PAGE)
        and not links.open_external("javascript:alert(1)", PAGE)
    )
    assert opened == ["https://www.qrz.com/db/OH2GBA"]
    monkeypatch.setattr(links.webbrowser, "open", lambda url: False)
    assert not links.open_external("https://example.org/", PAGE), (
        "a browser that could not be started is a failure the caller can say"
    )


def test_a_mail_link_the_windows_page_hands_over_keeps_only_its_address_subject_and_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opened: list[str] = []
    monkeypatch.setattr(links.webbrowser, "open", lambda url: opened.append(url) or True)
    api = links.LinkApi(PAGE)
    assert api.open_external("mailto:neo@oh2gba.eu?subject=Hi&attach=C:%5Csecret.txt&cc=x@example.org")
    assert not api.open_external("mailto:neo@oh2gba.eu?body=" + "x" * 3000)
    assert opened == ["mailto:neo@oh2gba.eu?subject=Hi"]


# ---- the tray menu is data


class FakeAutoStart:
    def __init__(self, on: bool = False, fail: str = "") -> None:
        self.on, self.fail = on, fail

    def enabled(self) -> bool:
        return self.on

    def enable(self) -> None:
        if self.fail:
            raise AutoStartError(self.fail)
        self.on = True

    def disable(self) -> None:
        self.on = False


class FakeDaemon(Daemon):
    """The daemons of the app as a script: `up` is whether one holds the folder, `stops` what was
    asked to stop, `page` what the wait finds."""

    def __init__(
        self,
        up: bool = False,
        page: str | None = PAGE,
        child_alive: bool = True,
        stops: bool = True,
        network: bool = True,
    ) -> None:
        self.up, self.page, self.child_alive, self.ends, self.served_to_network = up, page, child_alive, stops, network
        self.started: list[Path] = []
        self.stopped: list[Path] = []
        self.now = 0.0  # its clock: a pause moves it on at once
        super().__init__(
            running=lambda data: self.up,
            start=self._start,
            wait=lambda data, child, seconds: self.page,
            stop=self._stop,
            network=lambda data: self.served_to_network,
            clock=lambda: self.now,
            pause=self._pause,
        )

    def _pause(self, seconds: float) -> None:
        self.now += seconds

    def _start(self, data: Path) -> "subprocess.Popen[bytes]":
        self.started.append(data)
        self.up = True
        return types.SimpleNamespace(poll=lambda: None if self.child_alive else 2, returncode=2)  # type: ignore[return-value]

    def _stop(self, data: Path, seconds: float) -> bool:
        self.stopped.append(data)
        self.up = not self.ends
        return self.ends


def actions_for(
    owned: bool, window: bool = True, autostart: FakeAutoStart | None = None, daemon: FakeDaemon | None = None
) -> tuple[AppActions, FakeFrame, FakeDaemon, list[str]]:
    frame, daemon = FakeFrame(window), daemon or FakeDaemon()
    opened: list[str] = []
    actions = AppActions(Session(Path("data"), PAGE, owned), frame, autostart, daemon, lambda url: opened.append(url))
    return actions, frame, daemon, opened


def labels(items: list[Item]) -> list[str]:
    return [i.label for i in items if not i.separator]


def test_the_menu_of_an_app_that_started_the_daemon() -> None:
    actions, *_ = actions_for(owned=True, autostart=FakeAutoStart(on=True))
    assert actions.items() == [
        Item(OPEN, "Open NeoAPRS"),
        Item(BROWSER, "Open in browser"),
        Item(AUTOSTART, "Start at sign-in", checked=True),
        Item(SUPPORT, "Collect support logs"),
        Item("-", "-", separator=True),
        Item(QUIT, "Stop and quit"),
    ]


def test_the_menu_of_an_app_attached_to_a_service_says_the_service_keeps_running() -> None:
    actions, *_ = actions_for(owned=False, autostart=FakeAutoStart())
    assert (
        actions.items()[-1] == Item(QUIT, "Quit (NeoAPRS keeps running as a service)")
        and KEEPS_RUNNING in actions.items()[-1].label
    )
    assert actions.items()[2] == Item(AUTOSTART, "Start at sign-in", checked=False)


def test_without_a_window_open_is_the_browser_and_without_autostart_there_is_no_checkbox() -> None:
    actions, frame, _, opened = actions_for(owned=True, window=False, autostart=None)
    assert labels(actions.items()) == ["Open NeoAPRS", "Collect support logs", "Stop and quit"], (
        "Open in browser would only repeat Open"
    )
    actions.run(OPEN)
    assert opened == [PAGE] and frame.shown == 0


def test_open_in_browser_is_in_the_menu_only_while_the_page_is_served_to_the_network() -> None:
    actions, _, daemon, _ = actions_for(owned=True)
    assert BROWSER in [i.key for i in actions.items()]
    daemon.served_to_network = False
    assert labels(actions.items()) == ["Open NeoAPRS", "Collect support logs", "Stop and quit"], (
        "the window is the one way in"
    )
    daemon.served_to_network = True
    assert BROWSER in [i.key for i in actions.items()], "the menu follows the switch while the app runs"


def test_the_watch_tells_the_menu_when_the_page_goes_to_the_network_or_off_it_and_not_before() -> None:
    daemon = FakeDaemon(up=True, network=False)
    changed = threading.Semaphore(0)
    looked = threading.Semaphore(0)

    def served(data: Path) -> bool:
        looked.release()
        return daemon.served_to_network

    daemon.network = served
    watch = DaemonWatch(
        Session(DATA, PAGE, owned=False), lambda: None, daemon, every=0.02, network_moved=changed.release
    )
    watch.start()
    assert looked.acquire(timeout=60) and looked.acquire(timeout=60) and not changed.acquire(timeout=0.1), (
        "the first look only remembers"
    )
    daemon.served_to_network = True
    assert changed.acquire(timeout=60)
    daemon.served_to_network = False
    assert changed.acquire(timeout=60)
    watch.cancel()
    watch.thread.join(60)


def test_the_note_of_the_daemon_on_the_network_is_read_from_the_data_folder(tmp_path: Path) -> None:
    from neoaprs.cli.logfile import network_is_on, remove_page, write_network

    assert not network_is_on(tmp_path)
    write_network(tmp_path, True)
    assert network_is_on(tmp_path)
    write_network(tmp_path, False)
    assert not network_is_on(tmp_path)
    write_network(tmp_path, True)
    remove_page(tmp_path)
    assert not network_is_on(tmp_path), "a daemon that serves no page has no note"


def test_open_shows_the_window_and_open_in_browser_opens_the_browser() -> None:
    actions, frame, _, opened = actions_for(owned=True)
    actions.run(OPEN)
    actions.run(BROWSER)
    assert frame.shown == 1 and opened == [PAGE]


def test_the_checkbox_turns_start_at_sign_in_on_and_off_and_a_refusal_is_told() -> None:
    auto = FakeAutoStart()
    actions, frame, *_ = actions_for(owned=True, autostart=auto)
    actions.run(AUTOSTART)
    assert auto.on and frame.refreshed == 1
    actions.run(AUTOSTART)
    assert not auto.on and frame.refreshed == 2
    refusing = FakeAutoStart(fail="the Run entry NeoAPRS is not NeoAPRS's")
    actions, frame, *_ = actions_for(owned=True, autostart=refusing)
    actions.run(AUTOSTART)
    assert not refusing.on and frame.told == ["Start at sign-in could not be changed"] and frame.refreshed == 1


def test_stop_and_quit_stops_the_daemon_the_app_started_and_ends_the_app() -> None:
    actions, frame, daemon, _ = actions_for(owned=True)
    actions.run(QUIT)
    assert actions.thread is not None
    actions.thread.join(60)
    assert daemon.stopped == [Path("data")] and frame.quits == 1 and frame.told == []


def test_quit_leaves_a_daemon_that_was_already_running_alone() -> None:
    actions, frame, daemon, _ = actions_for(owned=False)
    actions.quit_now()
    assert daemon.stopped == [] and frame.quits == 1


def test_a_daemon_that_does_not_stop_is_told_and_the_app_ends_all_the_same() -> None:
    actions, frame, daemon, _ = actions_for(owned=True, daemon=FakeDaemon(stops=False))
    actions.quit_now()
    assert daemon.stopped and frame.quits == 1 and "did not stop" in frame.told[0]


def test_quit_is_done_once_whoever_asks() -> None:
    actions, frame, daemon, _ = actions_for(owned=True)
    actions.quit_now()
    actions.quit_now()
    actions.daemon_gone()
    assert frame.quits == 1 and len(daemon.stopped) == 1


def test_a_daemon_that_ended_by_itself_ends_the_app_without_a_stop() -> None:
    actions, frame, daemon, _ = actions_for(owned=True)
    actions.daemon_gone()
    assert frame.quits == 1 and daemon.stopped == []


# ---- attach or own

DATA = Path("somewhere")


def test_a_daemon_that_holds_the_folder_is_attached_to_and_not_owned() -> None:
    daemon = FakeDaemon(up=True)
    assert open_session(DATA, daemon) == Session(DATA, PAGE, owned=False)
    assert daemon.started == []


def test_with_no_daemon_one_is_started_and_owned() -> None:
    daemon = FakeDaemon(up=False)
    assert open_session(DATA, daemon) == Session(DATA, PAGE, owned=True)
    assert daemon.started == [DATA]


def test_a_daemon_that_started_first_wins_the_lock_and_the_one_we_started_is_not_ours() -> None:
    assert open_session(DATA, FakeDaemon(up=False, child_alive=False)).owned is False


def test_no_page_is_an_error_that_says_where_to_look() -> None:
    with pytest.raises(NoPage, match="neoaprs.log"):
        open_session(DATA, FakeDaemon(up=False, page=None), timeout=0.5)


def test_only_a_daemon_the_app_started_is_stopped() -> None:
    daemon = FakeDaemon(up=True)
    assert stop_owned(Session(DATA, PAGE, owned=False), daemon) and daemon.stopped == []
    assert stop_owned(Session(DATA, PAGE, owned=True), daemon) and daemon.stopped == [DATA]
    assert not stop_owned(Session(DATA, PAGE, owned=True), FakeDaemon(up=True, stops=False))


def test_the_watch_calls_when_the_owned_daemon_has_gone_twice_in_a_row_and_never_for_an_attached_one() -> None:
    gone = threading.Event()
    daemon = FakeDaemon(up=True)
    watch = DaemonWatch(Session(DATA, PAGE, owned=True), gone.set, daemon, every=0.02)
    watch.start()
    assert not gone.wait(0.2), "a daemon that is up is not gone"
    daemon.up = False
    assert gone.wait(60)
    attached = threading.Event()
    other = DaemonWatch(Session(DATA, PAGE, owned=False), attached.set, FakeDaemon(up=False), every=0.02)
    other.start()
    assert not attached.wait(0.3), "the daemon of a service is its manager's to stop and restart"
    other.cancel()


def test_a_daemon_that_blinks_once_is_not_gone() -> None:
    gone = threading.Event()
    daemon = FakeDaemon(up=True)
    answers = iter([False, True, True, True])
    daemon.running = lambda data: next(answers, True)
    watch = DaemonWatch(Session(DATA, PAGE, owned=True), gone.set, daemon, every=0.02)
    watch.start()
    assert not gone.wait(0.3)
    watch.cancel()


def test_a_daemon_that_restarts_as_a_new_version_is_waited_for_while_its_note_is_fresh() -> None:
    gone = threading.Event()
    daemon = FakeDaemon(up=False)
    note = [True]
    daemon.restarting = lambda data: note[0]
    watch = DaemonWatch(Session(DATA, PAGE, owned=True), gone.set, daemon, every=0.02)
    watch.start()
    assert not gone.wait(0.3), "Update now of an AppImage: the daemon ends and the new file starts"
    note[0] = False
    assert gone.wait(60), "a restart that did not come up is an end"


# where the daemon serves its page after a restart that could not have the port of PAGE
MOVED = "http://127.0.0.1:7310/"


@pytest.mark.parametrize("owned", [True, False])
def test_the_watch_follows_the_page_to_another_address_for_the_apps_own_daemon_and_for_one_it_attached_to(
    owned: bool,
) -> None:
    """The daemon started again and serves its page on another port (the one it had was taken): the
    file it writes says where, and the app is told once for each new address. The lock of a daemon
    the app does not own is never asked for it."""
    moved: list[str] = []
    told = threading.Event()
    daemon = FakeDaemon(up=True)
    asked: list[Path] = []
    if not owned:
        daemon.running = lambda data: bool(asked.append(data))
    where: list[str | None] = [PAGE]
    looked = threading.Semaphore(0)

    def address(data: Path) -> str | None:
        looked.release()
        return where[0]

    def follow(url: str) -> None:
        moved.append(url)
        told.set()

    def looks(times: int) -> bool:
        return all(looked.acquire(timeout=60) for _ in range(times))

    daemon.address = address
    watch = DaemonWatch(
        Session(DATA, PAGE, owned=owned), lambda: moved.append("gone"), daemon, every=0.02, moved=follow
    )
    watch.start()
    assert looks(2) and moved == [], "the address the app has: nothing to do"
    where[0] = None
    assert looks(2) and moved == [], "the daemon is away (it took its file with it): the window waits where it is"
    where[0] = MOVED
    assert told.wait(60) and moved == [MOVED]
    assert looks(3) and moved == [MOVED], "told once"
    told.clear()
    where[0] = PAGE
    assert told.wait(60) and moved == [MOVED, PAGE], "and back, at a later restart"
    watch.cancel()
    watch.thread.join(60)
    assert asked == []


@pytest.mark.parametrize(
    "elsewhere",
    [
        "http://example.org/",
        "http://example.org:7303/",
        "http://127.0.0.1:7310@example.org/",
        "https://127.0.0.1:7303/",
        "http://localhost:7310/",
        "http://127.0.0.1.example.org:7310/",
        "http://[::1]:7310/",
        "http://127.0.0.1:notaport/",
    ],
)
def test_the_watch_never_sends_the_window_to_another_host_whatever_the_daemons_file_says(
    elsewhere: str, caplog: pytest.LogCaptureFixture
) -> None:
    """The file in the data folder is read as an address (neoaprs/cli/logfile.py lets any host
    through); the window only ever follows the page to another port of the host it is on."""
    moved: list[str] = []
    told = threading.Event()
    looked = threading.Semaphore(0)
    where = [elsewhere]

    def address(data: Path) -> str | None:
        looked.release()
        return where[0]

    def follow(url: str) -> None:
        moved.append(url)
        told.set()

    daemon = FakeDaemon(up=True)
    daemon.address = address
    caplog.set_level(logging.WARNING, logger="neoaprs.desktop")
    watch = DaemonWatch(Session(DATA, PAGE, owned=False), lambda: None, daemon, every=0.02, moved=follow)
    watch.start()
    assert all(looked.acquire(timeout=60) for _ in range(3)) and moved == []
    assert caplog.text.count("the app stays where it is") == 1, "said once"
    where[0] = MOVED
    assert told.wait(60)
    watch.cancel()
    watch.thread.join(60)
    assert moved == [MOVED], "and the page on another port of its own host is followed all the same"


def test_a_watch_that_is_given_nothing_to_follow_runs_only_for_a_daemon_the_app_owns() -> None:
    attached = DaemonWatch(Session(DATA, PAGE, owned=False), lambda: None, FakeDaemon(up=True), every=0.02)
    attached.start()
    assert not attached.thread.is_alive()
    followed = DaemonWatch(
        Session(DATA, PAGE, owned=False), lambda: None, FakeDaemon(up=True), every=0.02, moved=lambda url: None
    )
    followed.start()
    assert followed.thread.is_alive()
    followed.cancel()
    followed.thread.join(60)


def test_a_page_that_moved_is_loaded_in_the_window_and_is_what_open_in_browser_opens() -> None:
    actions, frame, _, opened = actions_for(owned=True)
    actions.page_moved(MOVED)
    assert frame.loaded == [MOVED] and actions.session == Session(Path("data"), MOVED, True)
    actions.run(BROWSER)
    assert opened == [MOVED]
    bare, plain, _, opened = actions_for(owned=False, window=False)
    bare.page_moved(MOVED)
    bare.run(OPEN)
    assert opened == [MOVED], "with no window, Open is the browser's, at the address of now"
    actions.quitting = True
    actions.page_moved(PAGE)
    assert frame.loaded == [MOVED], "a window that is being closed is given nothing to load"


def test_the_app_follows_the_page_from_the_moment_it_is_ready(tmp_path: Path) -> None:
    from neoaprs.desktop.single import SingleApp

    ctx = shell.ShellContext(
        Session(tmp_path, PAGE, owned=False), False, True, None, SingleApp(tmp_path), FakeDaemon(up=True)
    )
    actions = ctx.actions_for(FakeFrame())
    ctx.ready(actions)
    try:
        assert ctx.watch is not None and ctx.watch.moved == actions.page_moved and ctx.watch.thread.is_alive(), (
            "also for a daemon the app attached to: a service restarts too"
        )
    finally:
        ctx.close()


def test_a_ready_that_comes_after_the_close_starts_no_watch(tmp_path: Path) -> None:
    from neoaprs.desktop.single import SingleApp

    ctx = shell.ShellContext(
        Session(tmp_path, PAGE, owned=False), False, True, None, SingleApp(tmp_path), FakeDaemon(up=True)
    )
    actions = ctx.actions_for(FakeFrame())
    ctx.close()
    ctx.ready(actions)
    assert ctx.watch is None, "the session thread can reach ready after the app has ended"


# ---- what the app remembers


def test_the_window_is_remembered_with_its_place_and_whether_it_is_maximized_and_a_bad_file_gives_the_default(
    tmp_path: Path,
) -> None:
    assert appstate.load_window(tmp_path) == appstate.WindowState(1280, 800, None, None, False)
    appstate.save_window(tmp_path, appstate.WindowState(1000, 700, -1920, 24, True))
    assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700, -1920, 24, True)
    appstate.save_window(tmp_path, appstate.WindowState(1000, 700))
    assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700), (
        "a window that was never moved has no place"
    )
    (tmp_path / appstate.STATE_NAME).write_text('{"width": 1000, "height": 700}', encoding="utf-8")
    assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700), (
        "the file of an earlier version, with the size alone"
    )
    for text in (
        "",
        "not json",
        "[]",
        '{"width": "wide", "height": 5}',
        '{"width": 10, "height": 10}',
        '{"width": 1000}',
        '{"width": true, "height": true}',
        '{"width": 99999, "height": 700}',
    ):
        (tmp_path / appstate.STATE_NAME).write_text(text, encoding="utf-8")
        assert appstate.load_window(tmp_path) == appstate.DEFAULT_WINDOW, text
    (tmp_path / appstate.STATE_NAME).write_text(
        '{"width": 1000, "height": 700, "x": "left", "y": 5, "maximized": "yes"}', encoding="utf-8"
    )
    assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700), (
        "a place that is not two numbers is none, and maximized is only true"
    )


def test_the_windows_placement_is_kept_beside_the_size_and_a_placement_that_is_nonsense_is_none(tmp_path: Path) -> None:
    placed = appstate.WindowState(1000, 700, None, None, True, (-1700, 60, -700, 760))
    appstate.save_window(tmp_path, placed)
    assert appstate.load_window(tmp_path) == placed
    assert json.loads((tmp_path / appstate.STATE_NAME).read_text(encoding="utf-8")) == {
        "width": 1000,
        "height": 700,
        "maximized": True,
        "normal": [-1700, 60, -700, 760],
    }
    for normal in (
        "[0, 0, 1000]",
        '[0, 0, 1000, "700"]',
        "[0, 0, true, 700]",
        "[0, 0, 100, 100]",
        "[0, 0, 99999, 700]",
        "[-40000, 0, -39000, 700]",
        '{"left": 0}',
        "null",
    ):
        (tmp_path / appstate.STATE_NAME).write_text(
            '{"width": 1000, "height": 700, "maximized": true, "normal": %s}' % normal, encoding="utf-8"
        )
        assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700, None, None, True), normal
    appstate.save_window(tmp_path, appstate.WindowState(1000, 700, None, None, False, (0, 0, 10, 10)))
    assert "normal" not in json.loads((tmp_path / appstate.STATE_NAME).read_text(encoding="utf-8")), (
        "a rectangle that is nonsense is not written"
    )


def test_the_size_of_a_window_that_is_hidden_or_minimised_is_not_saved_and_a_place_that_is_nonsense_is_left_out(
    tmp_path: Path,
) -> None:
    appstate.save_window(tmp_path, appstate.WindowState(1000, 700, 10, 20))
    appstate.save_window(tmp_path, appstate.WindowState(0, 0, 10, 20))
    appstate.save_window(tmp_path, appstate.WindowState(160, 28, 10, 20))
    assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700, 10, 20)
    # (where Windows puts a minimised window)
    appstate.save_window(tmp_path, appstate.WindowState(1000, 700, -32000, -32000))
    assert appstate.load_window(tmp_path) == appstate.WindowState(1000, 700)


def test_the_web_engine_gets_its_storage_in_the_data_folder(tmp_path: Path) -> None:
    folder = appstate.profile_dir(tmp_path / "data")
    assert folder == tmp_path / "data" / "webview" and folder.is_dir()


# ---- which shell this computer can run


def importer(missing: set[str]) -> Any:
    def load(name: str) -> object:
        if name in missing or any(name.startswith(m + ".") for m in missing):
            raise ModuleNotFoundError(f"No module named {name!r}")
        return types.ModuleType(name)

    return load


def test_a_toolkit_that_is_installed_and_broken_is_a_fallback_and_not_a_crash() -> None:
    def broken(name: str) -> object:
        raise OSError("libEGL.so.1: cannot open shared object file")

    choice = shell.choose("win32", broken, lambda: True)
    assert choice.module is None and "libEGL" in choice.describe()


# ---- the web window on Linux and macOS


def gtk_importer(
    missing: set[str],
    typelibs: set[tuple[str, str]],
    named: list[str] | None = None,
    display: bool = True,
    broken: dict[str, Exception] | None = None,
    webkit: tuple[int, int] = (2, 50),
) -> Any:
    """`importer` with a `gi` whose require_version knows the namespaces and versions of `typelibs`
    (a ValueError for any other, as gi says it) and, as gi does, keeps the first version required of
    a namespace and refuses another one after it; its repository lists the versions of `typelibs`;
    a GLib that writes down the program's name; a Gtk whose init_check answers as PyGObject's does,
    (`display`, argv); and `broken` modules, whose import raises what is given."""
    plain = importer(missing)
    required: dict[str, str] = {}

    def require_version(namespace: str, version: str) -> None:
        if required.get(namespace, version) != version:
            raise ValueError(f"Namespace {namespace} already requires version {required[namespace]}")
        if (namespace, version) not in typelibs:
            raise ValueError(f"Namespace {namespace} not available for version {version}")
        required[namespace] = version

    repository = types.SimpleNamespace(
        enumerate_versions=lambda namespace: [v for n, v in sorted(typelibs) if n == namespace]
    )

    def load(name: str) -> object:
        if broken and name in broken:
            raise broken[name]
        module = plain(name)
        if name == "gi":
            module.require_version = require_version  # type: ignore[attr-defined]
            module.Repository = types.SimpleNamespace(get_default=lambda: repository)  # type: ignore[attr-defined]
        elif name == "gi.repository.GLib":
            module.set_prgname = (named if named is not None else []).append  # type: ignore[attr-defined]
        elif name == "gi.repository.Gtk":
            module.init_check = lambda: (display, [])  # type: ignore[attr-defined]
            module.get_major_version = lambda: 3  # type: ignore[attr-defined]
        elif name == "gi.repository.WebKit2":
            module.get_major_version = lambda: webkit[0]  # type: ignore[attr-defined]
            module.get_minor_version = lambda: webkit[1]  # type: ignore[attr-defined]
        return module

    return load


GTK = {("Gtk", "3.0"), ("WebKit2", "4.1"), ("Soup", "3.0")}
WEB: dict[str, str] = {"DISPLAY": ":0"}


@pytest.fixture
def ground(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """gtkenv's ground stood in for (it would set the variables of this process): how often it was
    laid."""
    laid: list[int] = []
    monkeypatch.setattr(
        "neoaprs.desktop.gtkenv.prepare", lambda: laid.append(1) or ["the carried typelibs of girepository-tray"]
    )
    return laid


def test_linux_has_the_web_window_and_its_tray_and_the_program_is_named_first(
    ground: list[int],
) -> None:
    named: list[str] = []
    environ = dict(WEB)
    choice = shell.choose("linux", gtk_importer(set(), GTK, named), environ=environ)
    assert (
        choice == shell.Choice("neoaprs.desktop.webshell", True, (), True)
        and "window and tray (neoaprs.desktop.webshell)" in choice.describe()
    )
    assert named == ["neoaprs"] and ground == [1]
    assert environ["PYSTRAY_BACKEND"] == "appindicator", (
        "pystray's other backends show nothing on Wayland, and its gtk one is never wanted"
    )


def test_the_webkitgtk_4_0_api_of_ubuntu_22_04_is_taken_when_4_1_is_not_there(ground: list[int]) -> None:
    choice = shell.choose(
        "linux", gtk_importer(set(), {("Gtk", "3.0"), ("WebKit2", "4.0"), ("Soup", "2.4")}), environ=dict(WEB)
    )
    assert (choice.module, choice.window, choice.tray) == ("neoaprs.desktop.webshell", True, True)


def test_webkit_4_1_without_its_soup_3_typelib_takes_the_4_0_api_that_is_there(ground: list[int]) -> None:
    typelibs = {("Gtk", "3.0"), ("WebKit2", "4.1"), ("WebKit2", "4.0"), ("Soup", "2.4")}
    choice = shell.choose("linux", gtk_importer(set(), typelibs), environ=dict(WEB))
    assert (choice.module, choice.window) == ("neoaprs.desktop.webshell", True), choice.describe()


def test_a_webkitgtk_older_than_2_40_is_no_window_since_pywebview_runs_scripts_by_its_newer_call(
    ground: list[int],
) -> None:
    # pywebview's GTK backend calls WebKitWebView.evaluate_javascript, new in 2.40 (Ubuntu 22.04 as released: 2.36)
    choice = shell.choose("linux", gtk_importer(set(), GTK, webkit=(2, 36)), environ=dict(WEB))
    assert (choice.module, choice.window, choice.tray) == ("neoaprs.desktop.webshell", False, True)
    assert "WebKitGTK 2.36 is older than 2.40" in choice.describe()
    choice = shell.choose("linux", gtk_importer(set(), GTK, webkit=(2, 40)), environ=dict(WEB))
    assert choice.window


def test_without_webkitgtk_it_is_the_tray_and_the_browser_and_the_log_names_the_package(
    ground: list[int], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("neoaprs.desktop.gtkenv.CARRIED", tmp_path)  # (the AppImage)
    choice = shell.choose("linux", gtk_importer(set(), {("Gtk", "3.0")}), environ=dict(WEB))
    assert (choice.module, choice.window, choice.tray) == ("neoaprs.desktop.webshell", False, True)
    assert (
        "no WebKitGTK" in choice.describe()
        and "libwebkit2gtk-4.1-0" in choice.describe()
        and "no window, the tray and the browser" in choice.describe()
    )


def test_a_tray_that_does_not_load_leaves_the_window_without_one(ground: list[int]) -> None:
    def broken_tray(name: str) -> object:
        if name == "pystray":
            # (what pystray's import ends with when the typelib is missing)
            raise ValueError("Namespace AyatanaAppIndicator3 not available")
        return gtk_importer(set(), GTK)(name)

    choice = shell.choose("linux", broken_tray, environ=dict(WEB))
    assert (choice.module, choice.window, choice.tray) == ("neoaprs.desktop.webshell", True, False)
    assert (
        "window, no tray icon: closing the window quits" in choice.describe()
        and "AyatanaAppIndicator3" in choice.describe()
    )


def test_with_neither_the_web_window_nor_its_tray_it_is_the_browser_only(ground: list[int]) -> None:
    # (pystray's backends need gi too)
    choice = shell.choose("linux", gtk_importer({"gi", "pystray"}, GTK), environ=dict(WEB))
    assert (
        choice.module is None
        and not choice.window
        and not choice.tray
        and "gi: ModuleNotFoundError" in choice.describe()
    )


@pytest.mark.parametrize(
    "environ, display",
    [
        ({}, True),  # an SSH session, a service, cron: neither variable
        ({"WAYLAND_DISPLAY": "", "DISPLAY": ""}, True),
        ({"DISPLAY": ":0"}, False),  # given, but GTK cannot open it
    ],
)
def test_with_no_display_it_is_the_browser_only_and_no_window_or_tray_is_tried(
    ground: list[int], environ: dict[str, str], display: bool
) -> None:
    tried: list[str] = []

    def load(name: str) -> object:
        tried.append(name)
        return gtk_importer(set(), GTK, display=display)(name)

    choice = shell.choose("linux", load, environ=dict(environ))
    assert (choice.module, choice.window, choice.tray) == (None, False, False), choice
    assert not choice.display
    assert choice.describe().startswith("no display: no window and no tray icon"), choice.describe()
    assert "pystray" not in tried, "no tray that could only die is made"


@pytest.mark.parametrize(
    "missing, typelibs",
    [({"gi", "pystray"}, GTK), (set(), set()), (set(), {("Gtk", "3.0")})],
    ids=["no gi", "no GTK", "no WebKitGTK"],
)
def test_with_no_display_and_no_window_libraries_it_is_the_browser_only_with_no_advice_to_install_them(
    ground: list[int], missing: set[str], typelibs: set[tuple[str, str]]
) -> None:
    choice = shell.choose("linux", gtk_importer(missing, typelibs), environ={})
    assert (choice.module, choice.window, choice.tray, choice.display) == (None, False, False, False), choice
    assert choice.describe().startswith("no display: no window and no tray icon"), choice.describe()
    assert (choice.lacks, choice.fix) == ("a display", ""), choice


def test_a_tray_backend_the_operator_set_is_kept(ground: list[int]) -> None:
    environ = {**WEB, "PYSTRAY_BACKEND": "xorg"}
    shell.choose("linux", gtk_importer(set(), GTK), environ=environ)
    assert environ["PYSTRAY_BACKEND"] == "xorg"


NO_GIREPOSITORY = ImportError("libgirepository-1.0.so.1: cannot open shared object file: No such file or directory")
# (gi's words, from Debian 13 with the piece removed: work/par/r22/h2-gi-errors.txt)
NO_GTK_LIBRARY = AssertionError()
WEBKIT_PARTS = {("WebKit2", "4.1"), ("Soup", "3.0")}


class NoLibrary(Exception):
    """GLib.Error as gi raises it for a function of a typelib whose library is not there."""


def no_symbol(namespace: str) -> Any:
    def fail() -> int:
        raise NoLibrary(f"g-invoke-error-quark: Could not locate {namespace}_get_major_version: undefined symbol (1)")

    return fail


@pytest.mark.parametrize(
    "typelibs, broken, lacks, debian, fedora, what",
    [
        (
            GTK,
            {"gi": NO_GIREPOSITORY},
            "GObject introspection",
            "libgirepository-1.0-1",
            "gobject-introspection",
            "GObject introspection's library, libgirepository-1.0",
        ),
        (WEBKIT_PARTS, {}, "GTK 3", "gir1.2-gtk-3.0", "gtk3", "GTK 3's GObject introspection files"),
        (GTK, {"gi.repository.Gtk": NO_GTK_LIBRARY}, "GTK 3", "gir1.2-gtk-3.0", "gtk3", "GTK 3's GObject"),
        ({("Gtk", "3.0")}, {}, "WebKitGTK", "gir1.2-webkit2-4.1", "webkit2gtk4.1", "WebKitGTK 4.1's GObject"),
        (GTK, {"webkit library": NoLibrary()}, "WebKitGTK", "gir1.2-webkit2-4.1", "webkit2gtk4.1", "WebKitGTK 4.1's"),
    ],
)
def test_each_missing_piece_of_the_window_is_named_with_its_package_and_no_other(
    ground: list[int],
    typelibs: set[tuple[str, str]],
    broken: dict[str, Exception],
    lacks: str,
    debian: str,
    fedora: str,
    what: str,
) -> None:
    load = gtk_importer(set(), typelibs, broken={k: v for k, v in broken.items() if k.startswith("gi")})

    def importer(name: str) -> object:
        module = load(name)
        if name == "gi.repository.WebKit2" and "webkit library" in broken:
            module.get_major_version = no_symbol("webkit")  # type: ignore[attr-defined]
        return module

    choice = shell.choose("linux", importer, environ=dict(WEB))
    assert not choice.window and choice.lacks == lacks, choice
    assert debian in choice.fix and fedora in choice.fix and debian in choice.describe(), choice
    assert f"elsewhere the package that has {what}" in choice.fix, "another distribution is told what to look for"
    others = {"libgirepository-1.0-1", "gir1.2-gtk-3.0", "libwebkit2gtk-4.1-0", "gir1.2-webkit2-4.1"} - {debian}
    assert not [p for p in others if p in choice.describe()], "only what is missing is named"


def test_in_the_appimage_the_missing_webkit_is_its_library_whose_typelib_the_file_carries(
    ground: list[int], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("neoaprs.desktop.gtkenv.CARRIED", tmp_path)
    choice = shell.choose("linux", gtk_importer(set(), {("Gtk", "3.0")}), environ=dict(WEB))
    assert choice.fix.startswith("libwebkit2gtk-4.1-0 (Debian, Ubuntu) or webkit2gtk4.1 (Fedora); elsewhere"), (
        choice.fix
    )
    assert "WebKitGTK 4.1's library, libwebkit2gtk-4.1" in choice.fix


def test_macos_has_the_web_window_on_wkwebview_and_the_tray_in_the_menu_bar(ground: list[int]) -> None:
    assert shell.choose("darwin", importer(set()), environ=dict(WEB)) == shell.Choice(
        "neoaprs.desktop.webshell", True, (), True
    )
    assert shell.choose("darwin", importer({"PyObjCTools"}), environ=dict(WEB)).tray is False
    assert shell.choose("darwin", importer({"WebKit"}), environ=dict(WEB)).window is False
    assert ground == [], "GTK's ground is Linux's"


def test_windows_has_the_window_and_the_tray_when_webview2_is_there() -> None:
    assert shell.choose("win32", importer(set()), lambda: True) == shell.Choice("neoaprs.desktop.webshell", True)
    assert shell.choose("win32", importer({"PIL"}), lambda: True) == shell.Choice("neoaprs.desktop.webshell", True), (
        "the tray needs no Pillow: the app does not ship it"
    )


@pytest.mark.parametrize(
    "missing, runtime, module, window",
    [
        # no WebView2 runtime: pywebview would fall back to the old Internet Explorer engine, which
        # cannot show the page
        (set(), False, "neoaprs.desktop.webshell", False),
        ({"webview"}, True, "neoaprs.desktop.webshell", False),  # pywebview is not installed
        ({"pystray"}, True, None, False),
    ],
)
def test_windows_falls_back_to_the_tray_or_the_browser(
    missing: set[str], runtime: bool, module: str | None, window: bool
) -> None:
    choice = shell.choose("win32", importer(missing), lambda: runtime)
    assert (choice.module, choice.window) == (module, window) and choice.why


def test_the_webview2_runtime_is_looked_for_where_its_updater_writes_it() -> None:
    keys: dict[tuple[str, str], str] = {}
    registry = types.ModuleType("winreg")
    registry.HKEY_LOCAL_MACHINE = "HKLM"  # type: ignore[attr-defined]
    registry.HKEY_CURRENT_USER = "HKCU"  # type: ignore[attr-defined]

    class Key:
        def __init__(self, version: str) -> None:
            self.version = version

        def __enter__(self) -> "Key":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

    def open_key(root: str, path: str) -> Key:
        if (root, path) not in keys:
            raise FileNotFoundError(path)
        return Key(keys[(root, path)])

    registry.OpenKey = open_key  # type: ignore[attr-defined]
    registry.QueryValueEx = lambda key, name: (key.version, 1)  # type: ignore[attr-defined]
    assert not shellchoice.webview2_runtime(registry)
    clients = r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients" + "\\" + shellchoice.WEBVIEW2_CLIENT
    keys[("HKLM", clients)] = "0.0.0.0"
    assert not shellchoice.webview2_runtime(registry), "a key with no version is not an installation"
    keys[("HKLM", clients)] = "126.0.2592.87"
    assert shellchoice.webview2_runtime(registry)
    keys.clear()
    keys[("HKCU", r"SOFTWARE\Microsoft\EdgeUpdate\Clients" + "\\" + shellchoice.WEBVIEW2_CLIENT)] = "126.0.2592.87"
    assert shellchoice.webview2_runtime(registry), "a per-user install counts"


def test_a_switch_flipped_after_the_menu_was_built_and_before_the_first_look_is_told() -> None:
    daemon = FakeDaemon(up=True, network=False)
    changed = threading.Semaphore(0)
    watch = DaemonWatch(
        Session(DATA, PAGE, owned=False), lambda: None, daemon, every=0.3, network_moved=changed.release
    )
    watch.start()
    daemon.served_to_network = True
    assert changed.acquire(timeout=60)
    watch.cancel()
    watch.thread.join(60)
