"""What the web shell (webshell.py) asks of the desktop on Linux and macOS.

Tray presence, colour scheme, screens, close button and tray loop. Toolkits are imported inside
each function; what cannot be asked gets the answer that keeps the window usable."""

import importlib
import logging
import os
import threading
from collections.abc import Callable
from typing import Any, Protocol

from . import appstate, gtkenv, splash
from .menu import QUIT, AppActions
from .shell import TRAY_POLL_SEC, TRAY_WAIT_SEC
from .shellchoice import BUS_WAIT_MS as BUS_WAIT_MS
from .shellchoice import gio_and_glib
from .shellchoice import tray_host as tray_host
from .sizekeep import SizeKeeper

log = logging.getLogger("neoaprs.desktop")


class WebFrame(Protocol):
    """What this file needs of the web shell's frame (webshell.WebFrame)."""

    icon: Any
    sizes: SizeKeeper | None
    actions: AppActions | None
    quitting: threading.Event
    done: threading.Event
    closed: bool
    lock: threading.Lock
    stop_loop: Callable[[], None] | None

    def tray_shows(self) -> bool: ...
    def show_window(self) -> None: ...


def on_main(system: str, call: Callable[[], object]) -> None:
    """Call the tray toolkit from any thread: queued to the main thread on macOS, direct elsewhere."""
    if system == "darwin":
        importlib.import_module("PyObjCTools.AppHelper").callAfter(call)
    else:
        call()


def portal_dark() -> bool:
    """Return whether the settings portal reports the dark scheme (1); False if unreadable."""
    try:
        gio, glib = gio_and_glib()
        bus = gio.bus_get_sync(gio.BusType.SESSION, None)
        reply = bus.call_sync(
            "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.Settings",
            "Read",
            glib.Variant("(ss)", ("org.freedesktop.appearance", "color-scheme")),
            None,
            gio.DBusCallFlags.NONE,
            BUS_WAIT_MS,
            None,
        )
        return bool(int(reply.unpack()[0]) == 1)
    except Exception:
        log.debug("the desktop's colour scheme could not be read", exc_info=True)
        return False


def mac_dark() -> bool:
    """Return whether `AppleInterfaceStyle` is Dark; False if unreadable."""
    try:
        defaults = importlib.import_module("Foundation").NSUserDefaults.standardUserDefaults()
        return bool(defaults.stringForKey_("AppleInterfaceStyle") == "Dark")
    except Exception:
        log.debug("the colour scheme of macOS could not be read", exc_info=True)
        return False


def plain_font_name() -> None:
    """Give GTK's font name to WebKitGTK in the form it reads, before the web view is made (Linux).

    KDE writes `Noto Sans,  10`: Pango reads it as Noto Sans, WebKitGTK asks for the family `Noto Sans, `,
    which no font has, so the page's system-ui is not the desktop's font."""
    try:
        gi = importlib.import_module("gi")
        gi.require_version("Pango", "1.0")
        settings = importlib.import_module("gi.repository.Gtk").Settings.get_default()
        name = settings.props.gtk_font_name
        if not name:
            return
        plain = importlib.import_module("gi.repository.Pango").FontDescription.from_string(name).to_string()
        if plain == name:
            return
        settings.props.gtk_font_name = plain
    except Exception:
        log.debug("the desktop's font name is left as it is", exc_info=True)
        return
    log.info("the desktop's font name %r is given to the web view as %r", name, plain)


SCHEME_KEY = ("org.freedesktop.appearance", "color-scheme")
_DARK_ENDS = ("-dark", "-Dark", ":dark")  # the theme names WebKitGTK takes as dark
_scheme_bus: list[Any] = []  # the bus follow_scheme listens on, kept for the life of the app


def take_scheme(settings: Any, dark: bool) -> None:
    """Give GTK's settings the scheme in the two places WebKitGTK reads it: the wish for dark and the theme's name."""
    name = settings.props.gtk_theme_name or ""
    end = next((e for e in _DARK_ENDS if name.endswith(e)), "")
    if not dark and end:
        settings.props.gtk_theme_name = name[: -len(end)]
    if bool(settings.props.gtk_application_prefer_dark_theme) != dark:
        settings.props.gtk_application_prefer_dark_theme = dark


def follow_scheme() -> None:
    """Linux: follow the desktop from light to dark and back while the app runs (the settings portal's signal).

    GTK 3 reads the scheme at its start only, so without this the page changes at the next start."""
    try:
        gio, _ = gio_and_glib()
        settings = importlib.import_module("gi.repository.Gtk").Settings.get_default()
        bus = gio.bus_get_sync(gio.BusType.SESSION, None)

        def changed(*signal: Any) -> None:
            try:
                space, key, value = signal[5].unpack()
                if (space, key) == SCHEME_KEY:
                    take_scheme(settings, int(value) == 1)
            except Exception:
                log.debug("a change of the desktop's colour scheme could not be taken", exc_info=True)

        bus.signal_subscribe(
            "org.freedesktop.portal.Desktop",
            "org.freedesktop.portal.Settings",
            "SettingChanged",
            "/org/freedesktop/portal/desktop",
            None,
            gio.DBusSignalFlags.NONE,
            changed,
        )
        _scheme_bus[:] = [bus]
    except Exception:
        log.debug("the desktop's colour scheme is not followed", exc_info=True)


def before_window() -> None:
    """Linux, before the web view is made: the font name it can read, and the desktop's scheme followed."""
    plain_font_name()
    follow_scheme()


def on_a_screen(system: str, x: int, y: int) -> bool:
    """Return whether the title bar of a frame at (x, y) is on a screen (only Linux checks)."""
    if system != "linux":
        return True
    try:
        gdk = importlib.import_module("gi.repository.Gdk")
        px, py = x + appstate.TITLE_POINT[0], y + appstate.TITLE_POINT[1]
        area = gdk.Display.get_default().get_monitor_at_point(px, py).get_geometry()
        return bool(area.x <= px < area.x + area.width and area.y <= py < area.y + area.height)
    except Exception:
        log.debug("the screens could not be asked for", exc_info=True)
        return False


def screen_origin(system: str) -> tuple[int, int]:
    """Return the first monitor's top left corner, which pywebview's GTK window adds to a place."""
    if system != "linux":
        return 0, 0
    try:
        area = importlib.import_module("gi.repository.Gdk").Display.get_default().get_monitor(0).get_geometry()
        return int(area.x), int(area.y)
    except Exception:
        log.debug("the first monitor could not be asked for", exc_info=True)
        return 0, 0


def frame_moved(window: Any, sizes: SizeKeeper) -> Callable[..., None]:
    """Return the Linux move handler: pywebview reports the inside's place, GTK places by the frame."""
    glib = importlib.import_module("gi.repository.GLib")

    def read() -> bool:
        try:
            x, y = window.native.get_position()
        except Exception:
            log.debug("the window's place could not be asked for", exc_info=True)
            return False
        sizes.event("moved", x, y)
        # GLib repeats an idle function while it returns True; this must run once.
        return False

    def handler(*args: object) -> None:
        glib.idle_add(read)

    return handler


def wayland(environ: Any = os.environ) -> bool:
    """Return whether GTK draws on Wayland, where apps cannot learn or set their place."""
    return bool(environ.get("WAYLAND_DISPLAY")) and environ.get("GDK_BACKEND", "") != "x11"


def keep_size(frame: WebFrame, window: Any, sizes: SizeKeeper, system: str) -> None:
    """Connect the window's events to the size keeper.

    Close hides the window while a tray can restore it, else quits; the close itself is always cancelled."""
    frame.sizes = sizes

    def closing() -> bool:
        log.debug("window: event closing [%s]", threading.current_thread().name)
        if frame.quitting.is_set():
            return True
        sizes.save()
        window.hide()
        if frame.tray_shows():
            return False
        with frame.lock:
            actions = frame.actions
            frame.closed = actions is None
        if actions is None:
            log.info(
                "the window was closed before the page came and this desktop has no tray: the app ends when the page is there"
            )
        else:
            log.info("the window was closed and this desktop has no tray: the app ends")
            actions.run(QUIT)
        return False

    window.events.closing += closing
    window.events.shown += splash.done
    for name in ("maximized", "minimized", "restored", "resized", "moved"):
        hook = getattr(window.events, name)
        hook += (
            frame_moved(window, sizes)
            if name == "moved" and system == "linux" and sizes.keep_place
            else sizes.told(name)
        )


def await_tray(frame: WebFrame) -> None:
    """Wait up to TRAY_WAIT_SEC for a tray host (the panel may start late), else show the window."""
    if frame.icon is not None:
        waited, wait_sec, poll_sec = 0.0, TRAY_WAIT_SEC, TRAY_POLL_SEC
        while not frame.tray_shows():
            if waited >= wait_sec:
                log.warning("this desktop has no system tray: the window stays")
                break
            if frame.done.wait(poll_sec):
                return
            waited += poll_sec
        else:
            return
    else:
        log.info("no tray icon: the window is shown")
    frame.show_window()


def nothing_shown(frame: WebFrame, hidden: bool, fix: str, open_page: Callable[[], object]) -> None:
    """With no window: if no tray host comes (waited for only at sign-in), say so and open the page at sign-in."""
    waited = 0.0
    while not frame.tray_shows():
        if hidden and waited < TRAY_WAIT_SEC:
            if frame.done.wait(TRAY_POLL_SEC):
                return
            waited += TRAY_POLL_SEC
            continue
        log.warning(
            "neither a window nor a tray icon: this desktop shows no tray icons (GNOME: %s) and the window needs %s;"
            " a second start of NeoAPRS opens the page in the browser, `app --quit` ends it",
            gtkenv.TRAY_HOST_PACKAGE,
            fix or "WebKitGTK",
        )
        if hidden:
            open_page()
        return


def tray_loop(system: str, frame: WebFrame) -> None:
    """Run the tray on the main thread until Quit when there is no window loop (`frame.stop_loop` ends it)."""
    if system == "win32":
        frame.done.wait()
        return
    if system == "darwin":
        helper = importlib.import_module("PyObjCTools.AppHelper")
        frame.stop_loop = lambda: helper.callAfter(helper.stopEventLoop)
        if not frame.done.is_set():
            helper.runEventLoop()
        return
    glib = importlib.import_module("gi.repository.GLib")
    loop = glib.MainLoop.new(None, False)
    frame.stop_loop = lambda: glib.idle_add(loop.quit)
    if not frame.done.is_set():
        loop.run()
