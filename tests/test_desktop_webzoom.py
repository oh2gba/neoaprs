"""Tests for the web window's zoom (neoaprs/desktop/webzoom.py): the steps and their limits, the level
kept beside the window's size, and each system's web view against stand-ins for WebKitGTK and GDK,
AppKit and WKWebView, and WinForms' WebView2."""

import enum
import json
import logging
import sys
import threading
import time
import types
from pathlib import Path
from typing import Any

import pytest

from neoaprs.desktop import appstate, webzoom
from neoaprs.desktop.links import LinkApi


class Hook:
    """pywebview's event, and WinForms' event: `+=` adds a handler."""

    def __init__(self) -> None:
        self.handlers: list[Any] = []

    def __iadd__(self, handler: Any) -> "Hook":
        self.handlers.append(handler)
        return self

    def fire(self, *args: Any) -> None:
        for handler in self.handlers:
            handler(*args)


def window(uid: str = "master") -> Any:
    return types.SimpleNamespace(uid=uid, events=types.SimpleNamespace(loaded=Hook()))


@pytest.mark.parametrize(
    "level, key, then",
    [
        (1.0, "in", 1.1),
        (1.0, "out", 0.9),
        (2.5, "in", 3.0),
        (3.0, "in", 3.0),
        (0.67, "out", 0.5),
        (0.5, "out", 0.5),
        (1.3, "in", 1.5),
        (1.3, "out", 1.25),
        (2.0, "normal", 1.0),
        (0.5, "normal", 1.0),
    ],
)
def test_the_keys_step_through_the_levels_browsers_have_from_half_to_three_times(
    level: float, key: webzoom.Key, then: float
) -> None:
    assert webzoom.stepped(level, key) == then


def test_the_level_is_kept_beside_the_size_and_neither_save_loses_the_other(tmp_path: Path) -> None:
    assert appstate.load_zoom(tmp_path) == 1.0
    appstate.save_window(tmp_path, appstate.WindowState(1000, 700, 10, 20, True))
    appstate.save_zoom(tmp_path, 1.5)
    appstate.save_window(tmp_path, appstate.WindowState(900, 600, 30, 40))
    assert appstate.load_zoom(tmp_path) == 1.5
    assert appstate.load_window(tmp_path) == appstate.WindowState(900, 600, 30, 40)
    appstate.save_zoom(tmp_path, 0.75)
    assert appstate.load_window(tmp_path) == appstate.WindowState(900, 600, 30, 40)


@pytest.mark.parametrize("saved", ["2", 7.0, 0.1, True, None, [1.5]])
def test_a_level_that_does_not_hold_is_the_normal_one(tmp_path: Path, saved: object) -> None:
    (tmp_path / appstate.STATE_NAME).write_text(json.dumps({"width": 900, "height": 600, "zoom": saved}))
    assert appstate.load_zoom(tmp_path) == 1.0
    appstate.save_window(tmp_path, appstate.WindowState(900, 600))
    assert "zoom" not in json.loads((tmp_path / appstate.STATE_NAME).read_text())


def test_a_file_that_is_not_the_apps_gives_the_normal_level_and_the_zoom_is_still_saved(tmp_path: Path) -> None:
    (tmp_path / appstate.STATE_NAME).write_text("[1, 2")
    assert appstate.load_zoom(tmp_path) == 1.0
    appstate.save_zoom(tmp_path, 1.1)
    assert appstate.load_zoom(tmp_path) == 1.1 and appstate.load_window(tmp_path) == appstate.DEFAULT_WINDOW


def test_a_level_pressed_is_given_to_the_view_saved_and_given_again_at_the_next_start(tmp_path: Path) -> None:
    levels: list[float] = []
    zoom = webzoom.Zoom(tmp_path)
    zoom.attach(levels.append)
    for key in ("in", "in", "out", "in", "in"):
        zoom.press(key)  # type: ignore[arg-type]
    assert levels == [1.0, 1.1, 1.25, 1.1, 1.25, 1.5]
    later: list[float] = []
    webzoom.Zoom(tmp_path).attach(later.append)
    assert later == [1.5]
    zoom.press("normal")
    assert appstate.load_zoom(tmp_path) == 1.0


def test_a_view_that_cannot_zoom_is_logged_once_and_nothing_is_raised(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    def refused(level: float) -> None:
        raise AttributeError("setPageZoom_")

    zoom = webzoom.Zoom(tmp_path)
    zoom.attach(refused)
    zoom.press("in")
    zoom.show()
    assert [r.getMessage() for r in caplog.records] == ["the window cannot zoom"]
    assert appstate.load_zoom(tmp_path) == 1.1


def test_a_system_whose_view_is_not_there_is_logged_and_the_window_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    for name in ("webview.platforms.gtk", "webview.platforms.cocoa", "webview.platforms.winforms"):
        monkeypatch.setitem(sys.modules, name, None)
    for system in ("linux", "darwin", "win32"):
        webzoom.attach(webzoom.Zoom(tmp_path), window(), system)
    webzoom.attach(webzoom.Zoom(tmp_path), window(), "freebsd")
    assert [r.getMessage() for r in caplog.records] == ["the window cannot zoom"] * 3


# Linux


class Mods(enum.IntFlag):
    SHIFT_MASK = 1
    CONTROL_MASK = 4
    MOD1_MASK = 8  # Alt
    MOD2_MASK = 16  # Num Lock
    SUPER_MASK = 1 << 26
    META_MASK = 1 << 28


class GtkView:
    def __init__(self, zooms: bool = True) -> None:
        self.signals: dict[str, Any] = {}
        self.levels: list[float] = []
        if zooms:
            self.set_zoom_level = self.levels.append

    def connect(self, signal: str, handler: Any) -> None:
        self.signals[signal] = handler


@pytest.fixture
def gtk(monkeypatch: pytest.MonkeyPatch) -> Any:
    names = {65451: "KP_Add", 65453: "KP_Subtract", 65456: "KP_0", 43: "plus", 45: "minus", 48: "0", 61: "equal"}
    names |= {97: "a", 95: "underscore"}
    gdk = types.ModuleType("gi.repository.Gdk")
    gdk.ModifierType = Mods  # type: ignore[attr-defined]
    gdk.keyval_name = names.get  # type: ignore[attr-defined]
    glib = types.ModuleType("gi.repository.GLib")
    glib.idle_add = lambda call: call()  # type: ignore[attr-defined]
    rig = types.SimpleNamespace(instances={}, codes={name: code for code, name in names.items()})
    gtk = types.ModuleType("webview.platforms.gtk")
    gtk.BrowserView = rig  # type: ignore[attr-defined]
    for name, module in (("gi.repository.Gdk", gdk), ("gi.repository.GLib", glib), ("webview.platforms.gtk", gtk)):
        monkeypatch.setitem(sys.modules, name, module)
    return rig


def key(gtk: Any, view: GtkView, name: str, state: int = Mods.CONTROL_MASK) -> bool:
    return bool(view.signals["key-press-event"](view, types.SimpleNamespace(keyval=gtk.codes[name], state=Mods(state))))


def test_on_linux_ctrl_and_the_keys_zoom_the_web_view_and_never_reach_the_page(gtk: Any, tmp_path: Path) -> None:
    view, win = GtkView(), window()
    gtk.instances[win.uid] = types.SimpleNamespace(webview=view)
    appstate.save_zoom(tmp_path, 1.25)
    webzoom.attach(webzoom.Zoom(tmp_path), win, "linux")
    assert view.levels == [1.25], "the saved level is given before the first page"
    ctrl, shift, numlock = Mods.CONTROL_MASK, Mods.SHIFT_MASK, Mods.MOD2_MASK
    assert key(gtk, view, "plus", ctrl | shift) and key(gtk, view, "equal") and key(gtk, view, "KP_Add", ctrl | numlock)
    assert view.levels == [1.25, 1.5, 1.75, 2.0]
    assert key(gtk, view, "minus") and key(gtk, view, "KP_Subtract")
    assert view.levels[-1] == 1.5 and appstate.load_zoom(tmp_path) == 1.5
    assert key(gtk, view, "0") and view.levels[-1] == 1.0
    assert key(gtk, view, "KP_0") and view.levels[-1] == 1.0
    win.events.loaded.fire()
    assert view.levels[-1] == 1.0 and len(view.levels) == 9, "each load (a reload too) is given the level"


@pytest.mark.parametrize(
    "name, state",
    [
        ("plus", 0),
        ("minus", Mods.SHIFT_MASK),
        ("0", 0),
        ("0", Mods.CONTROL_MASK | Mods.MOD1_MASK),
        ("plus", Mods.CONTROL_MASK | Mods.SUPER_MASK),
        ("minus", Mods.CONTROL_MASK | Mods.META_MASK),
        ("a", Mods.CONTROL_MASK),
        ("underscore", Mods.CONTROL_MASK | Mods.SHIFT_MASK),
    ],
)
def test_on_linux_other_keys_go_to_the_page_as_they_are(gtk: Any, tmp_path: Path, name: str, state: int) -> None:
    view, win = GtkView(), window()
    gtk.instances[win.uid] = types.SimpleNamespace(webview=view)
    webzoom.attach(webzoom.Zoom(tmp_path), win, "linux")
    assert not key(gtk, view, name, state)
    assert view.levels == [1.0]


def test_on_linux_a_webkit_that_cannot_zoom_takes_no_key(
    gtk: Any, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    view, win = GtkView(zooms=False), window()
    gtk.instances[win.uid] = types.SimpleNamespace(webview=view)
    webzoom.attach(webzoom.Zoom(tmp_path), win, "linux")
    assert view.signals == {} and win.events.loaded.handlers == []
    assert [r.getMessage() for r in caplog.records] == ["the window cannot zoom"]


# macOS

COMMAND, OPTION, CONTROL, SHIFT = webzoom.NS_COMMAND, webzoom.NS_OPTION, webzoom.NS_CONTROL, 1 << 17


class MacView:
    def __init__(self, zooms: bool = True) -> None:
        self.levels: list[float] = []
        if zooms:
            self.setPageZoom_ = self.levels.append


class MacEvent:
    def __init__(self, chars: str, flags: int, window: object) -> None:
        self.chars, self.flags, self.win = chars, flags, window

    def modifierFlags(self) -> int:
        return self.flags

    def charactersIgnoringModifiers(self) -> str:
        return self.chars

    def window(self) -> object:
        return self.win


@pytest.fixture
def mac(monkeypatch: pytest.MonkeyPatch) -> Any:
    rig = types.SimpleNamespace(instances={}, monitors=[], later=[])

    def monitor(mask: int, handler: Any) -> str:
        rig.monitors.append((mask, handler))
        return "monitor"

    appkit = types.ModuleType("AppKit")
    appkit.NSEvent = types.SimpleNamespace(addLocalMonitorForEventsMatchingMask_handler_=monitor)  # type: ignore[attr-defined]
    helper = types.ModuleType("PyObjCTools.AppHelper")
    helper.callAfter = rig.later.append  # type: ignore[attr-defined]
    cocoa = types.ModuleType("webview.platforms.cocoa")
    cocoa.BrowserView = rig  # type: ignore[attr-defined]
    for name, module in (("AppKit", appkit), ("PyObjCTools.AppHelper", helper), ("webview.platforms.cocoa", cocoa)):
        monkeypatch.setitem(sys.modules, name, module)
    return rig


def test_on_the_mac_cmd_and_the_keys_zoom_the_page_of_the_window_and_are_taken(mac: Any, tmp_path: Path) -> None:
    view, ns_window, win = MacView(), object(), window()
    mac.instances[win.uid] = types.SimpleNamespace(webview=view, window=ns_window)
    webzoom.attach(webzoom.Zoom(tmp_path), win, "darwin")
    ((mask, pressed),) = mac.monitors
    assert mask == webzoom.NS_KEY_DOWN_MASK and view.levels == [1.0]
    for chars, flags in (("=", COMMAND), ("+", COMMAND | SHIFT), ("+", COMMAND), ("-", COMMAND)):
        assert pressed(MacEvent(chars, flags, ns_window)) is None
    assert view.levels == [1.0, 1.1, 1.25, 1.5, 1.25] and appstate.load_zoom(tmp_path) == 1.25
    win.events.loaded.fire()
    (again,) = mac.later
    again()
    assert view.levels[-1] == 1.25
    assert pressed(MacEvent("0", COMMAND, ns_window)) is None and view.levels[-1] == 1.0


@pytest.mark.parametrize(
    "chars, flags, other_window",
    [("=", 0, False), ("-", COMMAND | OPTION, False), ("0", COMMAND | CONTROL, False), ("c", COMMAND, False)]
    + [("=", COMMAND, True)],
)
def test_on_the_mac_other_keys_and_other_windows_keys_pass(
    mac: Any, tmp_path: Path, chars: str, flags: int, other_window: bool
) -> None:
    view, ns_window, win = MacView(), object(), window()
    mac.instances[win.uid] = types.SimpleNamespace(webview=view, window=ns_window)
    webzoom.attach(webzoom.Zoom(tmp_path), win, "darwin")
    ((_mask, pressed),) = mac.monitors
    event = MacEvent(chars, flags, object() if other_window else ns_window)
    assert pressed(event) is event and view.levels == [1.0]


def test_on_a_mac_before_big_sur_the_keys_are_left_alone(
    mac: Any, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    win = window()
    mac.instances[win.uid] = types.SimpleNamespace(webview=MacView(zooms=False), window=object())
    webzoom.attach(webzoom.Zoom(tmp_path), win, "darwin")
    assert mac.monitors == [] and [r.getMessage() for r in caplog.records] == ["the window cannot zoom"]


# Windows


class Control:
    """WinForms' WebView2: ZoomFactor, and its event when the user zooms (Ctrl and the wheel)."""

    def __init__(self) -> None:
        self.ZoomFactorChanged = Hook()
        self.NavigationStarting = Hook()
        self.set: list[float] = []

    @property
    def ZoomFactor(self) -> float:
        return self.set[-1] if self.set else 1.0

    @ZoomFactor.setter
    def ZoomFactor(self, level: float) -> None:
        self.set.append(level)


@pytest.fixture
def winforms(monkeypatch: pytest.MonkeyPatch) -> Any:
    rig = types.SimpleNamespace(instances={}, invoked=0)

    def invoke(action: Any) -> None:
        rig.invoked += 1
        action()

    rig.invoke = invoke
    system = types.ModuleType("System")
    system.Action = lambda call: call  # type: ignore[attr-defined]
    forms = types.ModuleType("webview.platforms.winforms")
    forms.BrowserView = rig  # type: ignore[attr-defined]
    for name, module in (("System", system), ("webview.platforms.winforms", forms)):
        monkeypatch.setitem(sys.modules, name, module)
    return rig


def test_on_windows_the_level_is_given_at_each_load_on_the_forms_thread_and_a_wheel_zoom_is_kept(
    winforms: Any, tmp_path: Path
) -> None:
    control, win = Control(), window()
    winforms.instances[win.uid] = types.SimpleNamespace(webview=control, Invoke=winforms.invoke)
    appstate.save_zoom(tmp_path, 1.5)
    zoom = webzoom.Zoom(tmp_path)
    webzoom.attach(zoom, win, "win32")
    assert control.set == [], "nothing before the engine is up"
    win.events.loaded.fire()
    assert control.set == [1.5] and winforms.invoked == 1
    api = LinkApi(zoom=zoom.press)
    api.zoom("in")
    api.zoom("location.reload()")
    assert control.set == [1.5, 1.75] and appstate.load_zoom(tmp_path) == 1.75
    control.set.append(1.33)  # Ctrl and the wheel: WebView2's own, for this page only
    control.ZoomFactorChanged.fire(control, None)
    assert control.set == [1.5, 1.75, 1.33, 1.33] and appstate.load_zoom(tmp_path) == 1.33
    control.ZoomFactorChanged.fire(control, None)
    assert len(control.set) == 4, "the level it was given is no change"
    win.events.loaded.fire()
    assert control.set[-1] == 1.33, "a reload, which WebView2 gives its default, gets the level"
    api.zoom("normal")
    assert control.set[-1] == 1.0 and appstate.load_zoom(tmp_path) == 1.0
    control.set.append(9.0)
    control.ZoomFactorChanged.fire(control, None)
    assert control.set[-1] == 3.0 and appstate.load_zoom(tmp_path) == 3.0


def test_on_windows_the_factor_webview2_gives_a_page_it_navigates_to_is_not_kept_and_the_level_comes_back(
    winforms: Any, tmp_path: Path
) -> None:
    control, win = Control(), window()
    winforms.instances[win.uid] = types.SimpleNamespace(webview=control, Invoke=winforms.invoke)
    appstate.save_zoom(tmp_path, 1.5)
    zoom = webzoom.Zoom(tmp_path)
    webzoom.attach(zoom, win, "win32")
    control.set.append(1.0)  # the engine's own before the first page
    control.ZoomFactorChanged.fire(control, None)
    win.events.loaded.fire()  # the loading page
    assert control.set[-1] == 1.5
    control.NavigationStarting.fire(control, None)  # to the daemon's page, of another origin
    control.set.append(1.0)
    control.ZoomFactorChanged.fire(control, None)
    assert appstate.load_zoom(tmp_path) == 1.5 and zoom.level == 1.5, "WebView2's reset is not the operator's"
    win.events.loaded.fire()
    assert control.set[-1] == 1.5 and appstate.load_zoom(tmp_path) == 1.5
    control.set.append(1.75)  # Ctrl and the wheel on the page: kept
    control.ZoomFactorChanged.fire(control, None)
    assert appstate.load_zoom(tmp_path) == 1.75


def test_two_quick_keys_end_with_the_view_and_the_file_on_the_last_level(tmp_path: Path) -> None:
    zoom = webzoom.Zoom(tmp_path)
    given: list[float] = []
    second: list[threading.Thread] = []

    def setter(level: float) -> None:
        if not second:  # the first key's level is slow to reach the view; the second key comes meanwhile
            second.append(threading.Thread(target=zoom.press, args=("in",)))
            second[0].start()
            time.sleep(0.1)
        given.append(level)

    zoom.attach(setter, now=False)
    zoom.press("in")
    second[0].join(5)
    assert given == [1.1, 1.25] and appstate.load_zoom(tmp_path) == 1.25 == zoom.level


def test_on_windows_the_page_script_takes_only_ctrl_and_the_zoom_keys_and_keeps_them_from_the_page() -> None:
    script = webzoom.ZOOM_SCRIPT
    assert "e.ctrlKey" in script and "e.altKey" in script and "e.metaKey" in script
    assert "preventDefault()" in script and "pywebview.api.zoom(key)" in script
    for chars in webzoom.CHAR_KEYS:
        assert f"'{chars}': '{webzoom.CHAR_KEYS[chars]}'" in script


def test_the_zoom_logs_nothing_when_all_goes_well(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, "neoaprs.desktop")
    zoom = webzoom.Zoom(tmp_path)
    zoom.attach(lambda level: None)
    zoom.press("out")
    assert caplog.records == []


@pytest.mark.parametrize("system", ["win32", "linux", "darwin"])
def test_a_window_is_attached_when_its_view_is_made_and_only_windows_page_gets_the_script(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, system: str
) -> None:
    attached: list[tuple[webzoom.Zoom, Any, str]] = []
    monkeypatch.setattr(webzoom, "attach", lambda zoom, win, system: attached.append((zoom, win, system)))
    scripts: list[str] = []
    win = window()
    win.events.before_show = Hook()
    win.evaluate_js = scripts.append
    zoom = webzoom.hook(win, tmp_path, system)
    assert attached == []
    win.events.before_show.fire()
    win.events.loaded.fire()
    assert attached == [(zoom, win, system)]
    assert scripts == ([webzoom.ZOOM_SCRIPT] if system == "win32" else [])
