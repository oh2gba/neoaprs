"""The tray icon's image files and its quiet notifier, for the web shell's pystray icon."""

import logging
from importlib import resources
from pathlib import Path
from typing import Any

log = logging.getLogger("neoaprs.desktop")


def icon_path() -> Path:
    return Path(str(resources.files("neoaprs.desktop").joinpath("icon.png")))


def ico_path() -> Path:
    return Path(str(resources.files("neoaprs.desktop").joinpath("icon.ico")))


class IcoFile:
    """The tray icon image for pystray on Windows: the bytes of icon.ico, written as they are.

    The file is read at construction, so a missing file fails here, not in pystray's thread."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = ico_path() if path is None else path
        self.data = self.path.read_bytes()

    def save(self, fp: Any, format: str | None = None) -> None:
        if format is not None and format.upper() != "ICO":
            raise ValueError(f"the tray icon is an ICO file and cannot be written as {format}")
        fp.write(self.data)


class QuietNotifier:
    """pystray's desktop notifier, whose calls fail where no notification service runs (pystray's own exit
    hides the notice through it and prints the error): each failure is a debug line."""

    def __init__(self, notifier: Any) -> None:
        self._notifier = notifier

    def notify(self, *args: Any) -> None:
        try:
            self._notifier.notify(*args)
        except Exception as e:
            log.debug("tray: no notification service, the notice is not shown: %s", e)

    def hide(self) -> None:
        try:
            self._notifier.hide()
        except Exception as e:
            log.debug("tray: no notification service, nothing to hide: %s", e)
