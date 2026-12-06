"""What a shell is given to run (`Launch`, then `ShellContext`); `shellchoice.py` chooses the shell."""

import logging
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from neoaprs.cli import opencmd
from neoaprs.cli.logfile import LOG_NAME

from . import splash
from .autostart import AutoStart
from .menu import QUIT, AppActions, Frame
from .renew import AppFile
from .session import Daemon, DaemonWatch, NoPage, Opening, Session
from .traywords import ENGLISH
from .shellchoice import PROGRAM as PROGRAM
from .shellchoice import WEB_SHELL as WEB_SHELL
from .shellchoice import Choice as Choice
from .shellchoice import choose as choose
from .shellchoice import lay_ground as lay_ground
from .shellchoice import say_ground as say_ground
from .single import SingleApp

log = logging.getLogger("neoaprs.desktop")

# How long to look for a tray when the desktop has none yet (the panel may start later).
TRAY_WAIT_SEC = 60.0
TRAY_POLL_SEC = 2.0


@dataclass
class ShellContext:
    """What a shell is given to run; `ready(actions)` connects the app lock and the daemon watch to the actions."""

    session: Session
    hidden: bool
    window: bool
    autostart: AutoStart | None
    single: SingleApp
    daemon: Daemon = field(default_factory=Daemon)
    watch: DaemonWatch | None = None
    app_file: AppFile | None = None
    actions: AppActions | None = None
    words: Mapping[str, str] = field(default_factory=lambda: ENGLISH)
    closed: bool = False
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def actions_for(self, frame: Frame) -> AppActions:
        return AppActions(self.session, frame, self.autostart, self.daemon, words=self.words)

    def ready(self, actions: AppActions) -> None:
        self.actions = actions
        self.single.handle(lambda command: actions.show() if command == "show" else actions.run(QUIT))
        watch = DaemonWatch(
            self.session,
            actions.daemon_gone,
            self.daemon,
            moved=actions.page_moved,
            app_file=self.app_file,
            renewed=actions.renew,
            network_moved=actions.network_moved,
        )
        with self._lock:
            if self.closed:  # the session thread may come here after the app has ended
                return
            self.watch = watch
            watch.start()

    def renewing(self) -> bool:
        """Return True if the app ended to restart as the new version (renew.py)."""
        return self.actions is not None and self.actions.renewing

    def close(self) -> None:
        with self._lock:
            self.closed = True
            if self.watch is not None:
                self.watch.cancel()
        self.single.close()


@dataclass
class Launch:
    """What a shell starts with before the daemon's page is there.

    The shell shows its window at once and asks `context(session)` once `opening` has the session."""

    data: Path
    opening: Opening
    hidden: bool
    window: bool
    autostart: AutoStart | None
    single: SingleApp
    daemon: Daemon = field(default_factory=Daemon)
    describe: str = ""
    ctx: ShellContext | None = None
    tray: bool = True
    app_file: AppFile | None = None
    fix: str = ""  # the packages that give the window (Choice.fix)
    words: Mapping[str, str] = field(default_factory=lambda: ENGLISH)  # the tray's

    @classmethod
    def of(cls, ctx: ShellContext) -> "Launch":
        """Return the launch for a context whose session is already there."""
        return cls(
            ctx.session.data,
            Opening.opened(ctx.session),
            ctx.hidden,
            ctx.window,
            ctx.autostart,
            ctx.single,
            ctx.daemon,
            ctx=ctx,
            words=ctx.words,
        )

    def context(self, session: Session) -> ShellContext:
        if self.ctx is None:
            log.info(
                "NeoAPRS app on %s, page %s, %s daemon; %s",
                self.data,
                session.url,
                "its own" if session.owned else "a running",
                self.describe,
            )
            self.ctx = ShellContext(
                session,
                self.hidden,
                self.window,
                self.autostart,
                self.single,
                self.daemon,
                app_file=self.app_file,
                words=self.words,
            )
        return self.ctx

    def no_page(self, error: NoPage) -> int:
        """Release the data folder and report that no page came; return exit code 1."""
        self.single.close()
        splash.done()
        opencmd.tell_the_user(f"app: NeoAPRS did not come up: {error}. The log is {self.data / LOG_NAME}")
        return 1

    def close(self) -> None:
        if self.ctx is not None:
            self.ctx.close()
        else:
            self.single.close()
