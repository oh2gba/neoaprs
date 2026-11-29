"""The doctor's check of the AppImage's window and tray icon, as the app would find them."""

from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from neoaprs.desktop.shellchoice import Choice

# (status, text, fix), as doctor.Finding takes them
Found = tuple[str, str, str]


def window_choice() -> "Choice":
    """What the app would choose here: the same probe, with the AppImage's carried pieces in place."""
    from neoaprs.desktop import shellchoice

    return shellchoice.choose("linux")


def desktop_shows_tray() -> bool:
    from neoaprs.desktop import shellchoice

    return shellchoice.tray_host("linux")


# what the tray takes from the system as the window does (pystray's backends are GTK's)
TRAY_SHARES = ("gi", "GObject introspection", "GTK 3")


def check_window(
    kind: str,
    program: str = "",
    choose: Callable[[], "Choice"] = window_choice,
    host: Callable[[], bool] = desktop_shows_tray,
) -> list[Found]:
    """The AppImage's window and tray icon as the app would find them, with the package that gives each."""
    if kind != "appimage":
        return []
    from neoaprs.desktop.appstate import LOG_NAME
    from neoaprs.desktop.gtkenv import TRAY_HOST_PACKAGE

    choice = choose()
    if not choice.display:
        return [
            (
                "warn",
                "no display here: the app shows no window and no tray icon here, only the page's address",
                "run doctor in a terminal of the desktop to see whether the window opens there",
            )
        ]
    found: list[Found] = []
    install = f"install {choice.fix}" if choice.fix else "; ".join(choice.why)
    if choice.window:
        found.append(("ok", "the desktop window: GTK and the system's WebKitGTK load", ""))
    else:
        found.append(("warn", f"the desktop window cannot open: it needs {choice.lacks}", install))
    shows = choice.tray and host()
    if not choice.tray and choice.lacks in TRAY_SHARES:
        found.append(("warn", f"the tray icon cannot be made: it needs {choice.lacks}", install))
    elif not choice.tray:
        found.append(
            (
                "warn",
                "the tray icon cannot be made: its own library does not load",
                f"the app's log, {LOG_NAME}, says why",
            )
        )
    elif shows:
        found.append(("ok", "the tray icon: this desktop shows it", ""))
    else:
        quits = "; until then closing the window quits NeoAPRS" if choice.window else ""
        found.append(
            (
                "warn",
                "this desktop shows no tray icons",
                f"on GNOME install {TRAY_HOST_PACKAGE} and turn it on in Extensions{quits}",
            )
        )
    if not choice.window and not shows:
        found.append(
            (
                "warn",
                "neither a window nor a tray icon: each start of NeoAPRS opens the page in the browser",
                f"`{program or 'neoaprs'} app --quit` ends it",
            )
        )
    return found
