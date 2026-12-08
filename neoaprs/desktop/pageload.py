"""The daemon's page in the window: loaded now, or at the window's next `shown` when the engine is not ready,
and loaded again a bounded number of times when the daemon shut it out of this computer's data."""

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

log = logging.getLogger("neoaprs.desktop")

# A page shut out of this computer's data is loaded again through a fresh ticket, this often within REOPEN_SEC.
REOPEN_TRIES = 3
REOPEN_SEC = 60.0
REOPEN_CLOCK: Callable[[], float] = time.monotonic


def load_page(window: Any, url: str) -> None:
    """Load the daemon's page in the window, or at the next `shown` if load_url times out."""
    done = threading.Event()

    def load() -> None:
        if not done.is_set():
            done.set()
            window.load_url(url)

    try:
        window.load_url(url)
        done.set()
    except Exception as e:
        log.warning("window: the page is loaded when the window is shown (%s)", e)
        window.events.shown += load


class Reopens:
    """The times the page was loaded again, so that a page that is shut out every time is not loaded for ever."""

    def __init__(self) -> None:
        self.times: list[float] = []

    def take(self) -> bool:
        """Count one more load if fewer than REOPEN_TRIES were made within REOPEN_SEC; return whether it was."""
        now = REOPEN_CLOCK()
        self.times = [t for t in self.times if now - t < REOPEN_SEC]
        if len(self.times) >= REOPEN_TRIES:
            return False
        self.times.append(now)
        return True
