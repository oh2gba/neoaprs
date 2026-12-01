"""Zoom of the web window: Ctrl + and Ctrl - (Cmd on the Mac) step it, Ctrl 0 makes it normal again.

The web view's own zoom, so the page is laid out again and the map's clicks stay where they point.
The level is kept in the window's state file. Each system has its part below; the toolkits are
imported inside the functions, and a web view that cannot zoom is logged once and left as it is."""

import importlib
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from . import appstate

log = logging.getLogger("neoaprs.desktop")

Key = Literal["in", "out", "normal"]

# The levels browsers step through
STEPS = (0.5, 0.67, 0.75, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
NEAR = 0.005

# GDK's key names, the Mac's characters, the page's KeyboardEvent.key (the keypad's give the same)
GTK_KEYS: dict[str, Key] = {
    "plus": "in",
    "equal": "in",
    "KP_Add": "in",
    "minus": "out",
    "KP_Subtract": "out",
    "0": "normal",
    "KP_0": "normal",
}
CHAR_KEYS: dict[str, Key] = {"+": "in", "=": "in", "-": "out", "0": "normal"}

# Windows: WebView2 hands these keys to the page (its browser keys are off), where this script
# passes them to `LinkApi.zoom`.
ZOOM_SCRIPT = """(function () {
  if (window.__neoaprsZoom) { return; }
  window.__neoaprsZoom = true;
  var keys = {'+': 'in', '=': 'in', '-': 'out', '0': 'normal'};
  document.addEventListener('keydown', function (e) {
    var key = keys[e.key];
    if (!key || !e.ctrlKey || e.altKey || e.metaKey) { return; }
    e.preventDefault();
    e.stopPropagation();
    if (window.pywebview && window.pywebview.api) { window.pywebview.api.zoom(key); }
  }, true);
})();"""


def stepped(level: float, key: Key) -> float:
    if key == "normal":
        return 1.0
    if key == "in":
        return next((s for s in STEPS if s > level + NEAR), STEPS[-1])
    return next((s for s in reversed(STEPS) if s < level - NEAR), STEPS[0])


class Zoom:
    """The window's zoom level: stepped by the keys, saved, and given to the web view by `setter`."""

    def __init__(self, data: Path) -> None:
        self.data = data
        self.level = appstate.load_zoom(data)
        self.setter: Callable[[float], None] | None = None
        self._told = False
        self._lock = threading.Lock()  # the level and its file
        self._keys = threading.Lock()  # one key at a time: the view and the file end on the last one

    def attach(self, setter: Callable[[float], None], now: bool = True) -> None:
        self.setter = setter
        if now:
            self.show()

    def show(self) -> None:
        """Give the web view the level (again: at its start and after each load)."""
        self._set(self.level)

    def press(self, key: Key) -> None:
        with self._keys:
            with self._lock:
                level = stepped(self.level, key)
                changed = abs(level - self.level) > NEAR / 10
                self.level = level
            self._set(level)
            if changed:
                self._save()

    def took(self, level: float) -> None:
        """The web view zoomed by itself (Ctrl and the mouse wheel on Windows): keep that level. Not under the
        keys' lock: on Windows it comes on the view's thread while a key waits there for its level to be set."""
        level = min(max(level, STEPS[0]), STEPS[-1])
        with self._lock:
            if abs(level - self.level) <= NEAR / 10:
                return
            self.level = level
        self._set(level)
        self._save()

    def _save(self) -> None:
        """Save the level as it is now, so that the file never ends on an older one."""
        with self._lock:
            appstate.save_zoom(self.data, self.level)

    def _set(self, level: float) -> None:
        if self.setter is None:
            return
        try:
            self.setter(level)
        except Exception:
            if not self._told:
                self._told = True
                log.warning("the window cannot zoom", exc_info=True)


def hook(window: Any, data: Path, system: str) -> Zoom:
    """Return the zoom of a window just made, attached when its view is (`attach`); on Windows the page
    is given ZOOM_SCRIPT after each load."""
    zoom = Zoom(data)
    window.events.before_show += lambda: attach(zoom, window, system)
    if system == "win32":
        window.events.loaded += lambda: window.evaluate_js(ZOOM_SCRIPT)
    return zoom


def attach(zoom: Zoom, window: Any, system: str) -> None:
    """Connect the keys and the level to the window's web view; in pywebview's `before_show`, where the
    view is made, on the toolkit's thread. Logged once and left when the view is not as expected."""
    try:
        if system == "linux":
            gtk_attach(zoom, window)
        elif system == "darwin":
            mac_attach(zoom, window)
        elif system == "win32":
            win_attach(zoom, window)
    except Exception:
        log.warning("the window cannot zoom", exc_info=True)


# Linux: WebKitGTK's view takes the keys before the page does.


def gtk_key(event: Any) -> Key | None:
    """The zoom key of a GDK key press: Ctrl with no Alt, Super or Meta."""
    gdk = importlib.import_module("gi.repository.Gdk")
    mods = gdk.ModifierType
    state = event.state
    if not state & mods.CONTROL_MASK or state & (mods.MOD1_MASK | mods.SUPER_MASK | mods.META_MASK):
        return None
    return GTK_KEYS.get(gdk.keyval_name(event.keyval) or "")


def gtk_attach(zoom: Zoom, window: Any) -> None:
    glib = importlib.import_module("gi.repository.GLib")
    view = importlib.import_module("webview.platforms.gtk").BrowserView.instances[window.uid].webview

    def pressed(_view: Any, event: Any) -> bool:
        key = gtk_key(event)
        if key is None:
            return False
        zoom.press(key)
        return True  # not passed on to the page

    def loaded() -> None:
        glib.idle_add(_once(zoom.show))

    zoom.attach(view.set_zoom_level)
    view.connect("key-press-event", pressed)
    window.events.loaded += loaded


# macOS: a local monitor of the app's key presses, before the menu and the view.

NS_KEY_DOWN_MASK = 1 << 10
NS_CONTROL = 1 << 18
NS_OPTION = 1 << 19
NS_COMMAND = 1 << 20
# the monitor, kept while the app runs
_mac_monitor: list[Any] = []


def mac_key(event: Any) -> Key | None:
    """The zoom key of an NSEvent: Cmd with no Control or Option."""
    flags = int(event.modifierFlags())
    if not flags & NS_COMMAND or flags & (NS_CONTROL | NS_OPTION):
        return None
    return CHAR_KEYS.get(str(event.charactersIgnoringModifiers() or ""))


def mac_attach(zoom: Zoom, window: Any) -> None:
    appkit = importlib.import_module("AppKit")
    helper = importlib.import_module("PyObjCTools.AppHelper")
    browser = importlib.import_module("webview.platforms.cocoa").BrowserView.instances[window.uid]
    view = browser.webview

    def pressed(event: Any) -> Any:
        try:
            key = mac_key(event) if event.window() == browser.window else None
            if key is None:
                return event
            zoom.press(key)
            return None  # not passed on
        except Exception:
            log.warning("a key of the window could not be read", exc_info=True)
            return event

    zoom.attach(view.setPageZoom_)
    _mac_monitor[:] = [appkit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(NS_KEY_DOWN_MASK, pressed)]
    window.events.loaded += lambda: helper.callAfter(zoom.show)


# Windows: WebView2's zoom factor; the keys come from the page's script (ZOOM_SCRIPT).


def win_attach(zoom: Zoom, window: Any) -> None:
    system = importlib.import_module("System")
    form = importlib.import_module("webview.platforms.winforms").BrowserView.instances[window.uid]
    control = form.webview

    def put(level: float) -> None:
        form.Invoke(system.Action(lambda: setattr(control, "ZoomFactor", level)))

    # from a navigation's start to its page's load the factor is WebView2's own (its default for another origin),
    # not the operator's: it is not kept
    navigating = [True]

    def starting(_sender: Any, _args: Any) -> None:
        navigating[0] = True

    def changed(sender: Any, _args: Any) -> None:
        if not navigating[0]:
            zoom.took(float(sender.ZoomFactor))

    def loaded() -> None:
        navigating[0] = False
        zoom.show()

    zoom.attach(put, now=False)  # given at each load, the first too: the engine is not up yet
    control.NavigationStarting += starting
    control.ZoomFactorChanged += changed
    window.events.loaded += loaded


def _once(call: Callable[[], None]) -> Callable[[], bool]:
    """`call` as a GLib idle function that runs once."""

    def idle() -> bool:
        call()
        return False

    return idle
