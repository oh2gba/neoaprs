"""Choose what of the shell (`webshell`: pywebview and pystray) this computer can run.

`choose` probes by importing: a window, a tray, both or neither, and whether there is a display at
all. With neither the app only opens the page in the browser."""

import importlib
import logging
import os
import sys
import warnings
from collections.abc import Callable, Mapping, MutableMapping
from dataclasses import dataclass
from typing import Any

log = logging.getLogger("neoaprs.desktop")

WEBVIEW2_CLIENT = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
WEBVIEW2_KEYS = (
    ("HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients"),
    ("HKEY_LOCAL_MACHINE", r"SOFTWARE\Microsoft\EdgeUpdate\Clients"),
    ("HKEY_CURRENT_USER", r"SOFTWARE\Microsoft\EdgeUpdate\Clients"),
)
Importer = Callable[[str], Any]
WEB_SHELL = "neoaprs.desktop.webshell"
# The GLib program name: Wayland matches it to neoaprs.desktop to find the window's icon.
PROGRAM = "neoaprs"
TRAY_BACKEND = "PYSTRAY_BACKEND"
# The bus name a tray host owns (KDE, GNOME's AppIndicator extension, Xfce, ...).
TRAY_WATCHER = "org.kde.StatusNotifierWatcher"
BUS_WAIT_MS = 1000


@dataclass(frozen=True)
class Choice:
    """The chosen shell: its `module` (None: none can run), whether it has a `window` or a `tray`, and `why` for the log.

    `lacks` names what the window needs, `fix` the packages that give it; `display` is False where there is none."""

    module: str | None
    window: bool
    why: tuple[str, ...] = ()
    tray: bool = True
    lacks: str = ""
    fix: str = ""
    display: bool = True

    def describe(self) -> str:
        if not self.display:
            what = "no display: no window and no tray icon, only the page's address"
        elif self.module is None:
            what = "no window and no tray icon: the page is opened in the browser"
        elif self.window and not self.tray:
            what = f"window, no tray icon: closing the window quits ({self.module})"
        elif self.window:
            what = f"window and tray ({self.module})"
        else:
            what = f"no window, the tray and the browser ({self.module})"
        return what + (f" [{'; '.join(self.why)}]" if self.why else "")


@dataclass(frozen=True)
class Missing:
    """What keeps the window from opening: `text` for the log; `lacks`, `fix` and `display` as in Choice."""

    text: str
    lacks: str
    fix: str = ""
    display: bool = True


def _can_import(importer: Importer, *names: str) -> str | None:
    """Return None if every module imports, else what failed (any exception counts, not only ImportError)."""
    for name in names:
        try:
            importer(name)
        except Exception as e:
            return f"{name}: {type(e).__name__}: {e}"
    return None


def webview2_runtime(registry: Any = None) -> bool:
    """Return True if the WebView2 runtime is installed (a version in its registry keys)."""
    winreg = registry if registry is not None else importlib.import_module("winreg")
    for root, path in WEBVIEW2_KEYS:
        try:
            with winreg.OpenKey(getattr(winreg, root), path + "\\" + WEBVIEW2_CLIENT) as key:
                version, _kind = winreg.QueryValueEx(key, "pv")
        except OSError:
            continue
        if str(version).strip() not in ("", "0.0.0.0"):  # noqa: S104  (a version number meaning "not installed", not an address)
            return True
    return False


# WebKit2 with the Soup it is built on, in the order pywebview prefers them.
WEBKIT_APIS = (("4.1", "3.0"), ("4.0", "2.4"))


def webkit_api(gi: Any) -> tuple[str, str]:
    """Return the WebKit2 and Soup versions whose typelibs both exist; raise ValueError if none.

    Both are checked before either is required: gi keeps the first version required of a namespace."""
    repository = gi.Repository.get_default()
    for webkit, soup in WEBKIT_APIS:
        if webkit in repository.enumerate_versions("WebKit2") and soup in repository.enumerate_versions("Soup"):
            return webkit, soup
    raise ValueError("no typelibs of WebKit2 4.1 with Soup 3.0, nor of WebKit2 4.0 with Soup 2.4")


def _lacking(lacks: str, error: Exception, names: tuple[str, str, str]) -> Missing:
    from . import gtkenv

    fix = gtkenv.packages(names)
    return Missing(f"no {lacks}: {type(error).__name__}: {error} (the window needs the system's; {fix})", lacks, fix)


def none_named(environ: Mapping[str, str]) -> Missing | None:
    """Return Missing when the environment names no display (an SSH session, a service), else None."""
    if environ.get("WAYLAND_DISPLAY") or environ.get("DISPLAY"):
        return None
    return Missing("no display: neither DISPLAY nor WAYLAND_DISPLAY is set", "a display", display=False)


def no_display(gtk: Any, environ: Mapping[str, str]) -> Missing | None:
    """Return why GTK has no display to draw on (an SSH session, a service), or None."""
    named = environ.get("WAYLAND_DISPLAY") or environ.get("DISPLAY")
    if not named:
        return none_named(environ)
    opened = gtk.init_check()
    if not (opened[0] if isinstance(opened, tuple) else opened):
        return Missing(f"no display: GTK cannot open {named}", "a display", display=False)
    return None


OLDEST_WEBKIT = (2, 40)


def gtk_window_problem(importer: Importer, environ: Mapping[str, str] = os.environ) -> Missing | None:
    """Return None if gi, GTK 3, WebKitGTK, pywebview and a display are there, else what is missing; sets GLib's
    program name. Each library is called once: gi loads a typelib's library only at its first call."""
    from . import gtkenv

    try:
        gi = importer("gi")
    except Exception as e:
        if "libgirepository" in str(e):
            return _lacking("GObject introspection", e, gtkenv.GIREPOSITORY_PACKAGES)
        return Missing(f"gi: {type(e).__name__}: {e}", "gi")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # PyGObject's warning when GTK has no display: no_display says it
        try:
            importer("gi.repository.GLib").set_prgname(PROGRAM)
            gi.require_version("Gtk", "3.0")
            gtk = importer("gi.repository.Gtk")
            gtk.get_major_version()
        except Exception as e:
            return _lacking("GTK 3", e, gtkenv.GTK_PACKAGES)
        try:
            webkit, soup = webkit_api(gi)
            gi.require_version("Soup", soup)
            gi.require_version("WebKit2", webkit)
            webkit2 = importer("gi.repository.WebKit2")
            version = (webkit2.get_major_version(), webkit2.get_minor_version())
        except Exception as e:
            # (the AppImage carries the typelib and uses it where the system has the library)
            names = gtkenv.WEBKIT_PACKAGES if gtkenv.CARRIED.is_dir() else gtkenv.WEBKIT_TYPELIB_PACKAGES
            return _lacking("WebKitGTK", e, names)
        if version < OLDEST_WEBKIT:
            # pywebview runs its scripts by WebKitWebView.evaluate_javascript, new in 2.40
            fix = gtkenv.packages(gtkenv.WEBKIT_PACKAGES)
            return Missing(
                f"WebKitGTK {version[0]}.{version[1]} is older than {OLDEST_WEBKIT[0]}.{OLDEST_WEBKIT[1]}, which the"
                f" window needs (the system's updates bring it; {fix})",
                "WebKitGTK",
                fix,
            )
    problem = _can_import(importer, "webview")
    if problem is not None:
        return Missing(problem, "pywebview")
    return no_display(gtk, environ)


def lay_ground(environ: MutableMapping[str, str] | None = None, platform: str | None = None) -> list[str]:
    """Linux: set the web window's environment once (gtkenv's, and the tray's backend), before the app has a thread
    or a child that reads it; return what was done, for the log. A backend the operator set is kept."""
    if not (sys.platform if platform is None else platform).startswith("linux"):
        return []
    from . import gtkenv

    environ = os.environ if environ is None else environ
    backend = environ.setdefault(TRAY_BACKEND, "appindicator")
    said = gtkenv.prepare()
    if said and backend != "appindicator":
        said.append(f"{TRAY_BACKEND}={backend} as the environment has it")
    return said


def say_ground(said: list[str]) -> None:
    if said:
        log.info("the web window's ground: %s", "; ".join(said))


def choose_web(platform: str, importer: Importer, environ: Any) -> Choice:
    """Choose the web shell on Linux or macOS; its window and its tray are each present or not."""
    missing: Missing | None = None
    if platform == "darwin":
        window_problem = _can_import(importer, "webview", "WebKit")
        tray_problem = _can_import(importer, "pystray", "PIL.Image", "PyObjCTools.AppHelper")
    else:
        missing = none_named(environ)
        if missing is None:
            say_ground(lay_ground(environ, platform))
            missing = gtk_window_problem(importer, environ)
        if missing is not None and not missing.display:
            return Choice(None, False, (missing.text,), tray=False, lacks=missing.lacks, display=False)
        window_problem = None if missing is None else missing.text
        tray_problem = _can_import(importer, "pystray", "PIL.Image")
    why = tuple(p for p in (window_problem, tray_problem) if p)
    lacks, fix = ("", "") if missing is None else (missing.lacks, missing.fix)
    if window_problem is not None and tray_problem is not None:
        return Choice(None, False, why, tray=False, lacks=lacks, fix=fix)
    return Choice(WEB_SHELL, window_problem is None, why, tray=tray_problem is None, lacks=lacks, fix=fix)


def choose(
    platform: str | None = None,
    importer: Importer = importlib.import_module,
    runtime: Callable[[], bool] = webview2_runtime,
    environ: Any = None,
) -> Choice:
    platform = sys.platform if platform is None else platform
    environ = os.environ if environ is None else environ
    if platform != "win32":
        return choose_web(platform, importer, environ)
    tray_problem = _can_import(importer, "pystray")
    window_problem = _can_import(importer, "webview")
    if window_problem is None and not runtime():
        window_problem = "the WebView2 runtime is not installed"
    why = tuple(p for p in (window_problem, tray_problem) if p)
    if tray_problem is not None:
        return Choice(None, False, why)
    return Choice(WEB_SHELL, window_problem is None, why)


def gio_and_glib() -> tuple[Any, Any]:
    return importlib.import_module("gi.repository.Gio"), importlib.import_module("gi.repository.GLib")


def tray_host(system: str) -> bool:
    """Return whether the desktop shows tray icons (Linux: a tray host on the session bus)."""
    if system != "linux":
        return True
    try:
        gio, glib = gio_and_glib()
        bus = gio.bus_get_sync(gio.BusType.SESSION, None)
        reply = bus.call_sync(
            "org.freedesktop.DBus",
            "/org/freedesktop/DBus",
            "org.freedesktop.DBus",
            "NameHasOwner",
            glib.Variant("(s)", (TRAY_WATCHER,)),
            glib.VariantType.new("(b)"),
            gio.DBusCallFlags.NONE,
            BUS_WAIT_MS,
            None,
        )
        return bool(reply.unpack()[0])
    except Exception:
        log.debug("the tray host could not be asked for", exc_info=True)
        return False
