"""Neo, the help and feedback conversation, as the project's server keeps it for this installation.

The chat is read with the installation id and the chat's key in headers (neoaprs/neo.py), and with the fingerprints
of the last answer, so an unchanged one costs no body: every FAST_SEC for FAST_FOR_SEC after a line is said, else once
every SLOW_SEC for good, also at the start and when the page opens the conversation (`look`). Only an installation
that has a chat reads: the key is made, and kept in the database, with the first line said or when the update check
says that a chat waits here (`told`), so the project can still write first; a key the database did not take is never
used, and a line then goes without one. A chat the server keeps for another key (a data folder restored from an older
backup) is the state `key`: nothing more is read or said in this run, and the next start finds it again until
the operator writes to the project. A line the operator says goes with the
installation id, the key, the version, the page's language, the logs and the support bundle (`report`, given by the
web server); one the server could not take yet (no connection, the id too new on the server) stays here as sent and
is posted again, after RETRY_SEC and then twice as long each time; the support file goes once. A run that sends no
installation id (the source tree, a copy not counted) reads nothing and says nothing. The switch of the project's
server (neoaprs/projectserver.py) and `NEOAPRS_UPDATE_CHECK=0` turn it all off."""

import asyncio
import contextlib
import json
import logging
import os
import random
import secrets
import time
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urljoin

from neoaprs import projectserver
from neoaprs.chat import clean_text
from neoaprs.clock import utcnow
from neoaprs.coded import CodedError
from neoaprs.config import NEO_KEY
from neoaprs.neo import KEY_FORM, KEY_HEADER, LANG, MAX_TEXT, NEO_URL, READ_PATH, SAY_PATH, Line, Pending, parse_chat
from neoaprs.services.memory import Memory
from neoaprs.services.registration import Registration, needed
from neoaprs.services.updatecheck import ENV_SWITCH
from neoaprs.signal import Signal
from neoaprs.tasks import TaskSet
from neoaprs.updatefetch import ID_HEADER, Fresh, fetch_fresh, post
from neoaprs.versions import on_this_computer

log = logging.getLogger("neoaprs.neo")

FAST_SEC = 5.0
FAST_FOR_SEC = 300.0
SLOW_SEC = 3600.0
RETRY_SEC = 60.0  # the first wait before a line is posted again; it doubles up to RETRY_MAX_SEC
RETRY_MAX_SEC = 3600.0
MAX_BUNDLE = 10 * 1024 * 1024  # the server takes no larger support file
FIRST_SEC = 10.0  # the read at the start comes within this, so installations do not ask in step
JITTER = 0.1
MAX_BYTES = 1_048_576
# development and tests: a server on this computer, instead of NEO_URL
ENV_URL = "NEOAPRS_NEO_URL"
# what the server may say when it takes no line now, but will later
LATER = ("young", "unknown", "rate", "storage")
State = Literal["off", "connecting", "ok", "offline", "key"]
# (address, version, platform, etag, last modified, max bytes, headers) -> the answer
Fetch = Callable[[str, str, str, str, str, int, Mapping[str, str]], Awaitable[Fresh | None]]
# (address, fields, files, version, platform) -> (status, body)
Post = Callable[[str, dict[str, str], dict[str, tuple[str, bytes]], str, str], Awaitable[tuple[int, bytes] | None]]
# the logs as text and the support bundle (name, zip), for the page's facts
Report = Callable[[dict[str, Any]], Awaitable[tuple[str, tuple[str, bytes] | None]]]


class NeoError(CodedError):
    """A line cannot be said, for a reason the operator can do something about."""


class NeoChat:
    def __init__(
        self,
        version: str,
        platform: str,
        install_id: Callable[[], Awaitable[str | None]],
        fetch: Fetch = fetch_fresh,
        send: Post = post,
        environ: Mapping[str, str] = os.environ,
        monotonic: Callable[[], float] = time.monotonic,
        draw: Callable[[float, float], float] = random.uniform,
        now: Callable[[], datetime] = utcnow,
        registration: Registration | None = None,
        memory: Memory | None = None,
    ) -> None:
        self.version, self.platform = version, platform
        self._install_id = install_id
        self._memory = memory
        self._key_value: str | None = None
        self._making_key = asyncio.Lock()
        self._polling = asyncio.Lock()
        self._registration = registration
        self._fetch, self._send = fetch, send
        self._environ, self._monotonic, self._draw, self._now = environ, monotonic, draw, now
        self.report: Report | None = None
        self._lines: tuple[Line, ...] = ()
        self._pending: list[Pending] = []
        self._next_pending = 0
        self._reached: bool | None = None
        self._lost = False  # the server keeps this chat for another key
        self._has_id = False
        self._etag = self._modified = ""
        self._read = False
        self._fast_until = 0.0
        self._wake = asyncio.Event()
        self.asked = 0
        self.changed: Signal[[]] = Signal("neo.changed")
        self.fresh: Signal[[list[Line]]] = Signal("neo.fresh")
        self._tasks = TaskSet(log, "neo")

    @property
    def enabled(self) -> bool:
        return self._environ.get(ENV_SWITCH) != "0" and projectserver.allowed()

    @property
    def for_this_run(self) -> bool:
        """Whether this run may ever ask: the setting can turn the asking on later."""
        return self._environ.get(ENV_SWITCH) != "0"

    @property
    def base(self) -> str:
        """Neo's folder on the server: the project's, or `NEOAPRS_NEO_URL` if that is on this host."""
        given = self._environ.get(ENV_URL, "").strip()
        return given if on_this_computer(given) and given.endswith("/") else NEO_URL

    @property
    def state(self) -> State:
        if not self.enabled or not self._has_id:
            return "off"
        if self._lost:
            return "key"
        return "connecting" if self._reached is None else "ok" if self._reached else "offline"

    @property
    def can_say(self) -> bool:
        return self.enabled and self._has_id and not self._lost

    def lines(self) -> tuple[Line, ...]:
        return self._lines if self.enabled else ()

    def pending(self) -> list[Pending]:
        return list(self._pending) if self.enabled else []

    async def start(self) -> None:
        if not self.for_this_run:
            return
        self._has_id = await self._id() is not None
        if not self._tasks:
            self._tasks.spawn(self._run(), "neo")

    def told(self) -> None:
        """The update check says a chat waits here: an installation with no chat yet makes its key and reads now."""
        if self.for_this_run and self._key_value is None:
            self._tasks.spawn(self._first_read(), "neo-told")

    async def _first_read(self) -> None:
        if await self._id() is not None and self.enabled:
            await self._key(make=True)
            self._wake.set()

    async def stop(self) -> None:
        await self._tasks.cancel_all()

    def look(self) -> None:
        """The page opened the conversation: read it now."""
        self._wake.set()

    def wait_sec(self) -> float:
        now = self._monotonic()
        waits = [FAST_SEC if now < self._fast_until else SLOW_SEC * (1.0 + self._draw(-JITTER, JITTER))]
        waits += [max(0.0, p.due - now) for p in self._pending if not p.stuck]
        return min(waits)

    async def _run(self) -> None:
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._wake.wait(), self._draw(0.0, FIRST_SEC))
        while True:
            self._wake.clear()
            try:
                await self.poll()
                await self.retry()
            except Exception:
                log.exception("reading Neo's chat failed")
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), self.wait_sec())

    async def _id(self) -> str | None:
        ident = await self._install_id()
        return ident if ident and len(ident) == 32 else None

    async def _key(self, make: bool) -> str | None:
        """The chat's key (32 hex characters), kept in the database; made when there is none and `make`."""
        async with self._making_key:
            if self._key_value is None and self._memory is not None:
                kept = await self._memory.setting(NEO_KEY)
                self._key_value = kept if kept is not None and KEY_FORM.fullmatch(kept) else None
            if self._key_value is None and make:
                made = secrets.token_hex(16)
                if self._memory is None or await self._memory.put_settings({NEO_KEY: made}):
                    self._key_value = made
                else:
                    log.warning("the key of Neo's chat could not be kept in the database; a line goes without one")
            return self._key_value

    # ---- reading
    async def poll(self) -> None:
        """Read the chat once, if there is one; 304 (unchanged) changes nothing, 404 is a chat with no line yet. One
        read at a time, so an older answer never follows a newer one."""
        async with self._polling:
            await self._poll()

    async def _poll(self) -> None:
        ident = await self._id()
        had = self._has_id
        self._has_id = ident is not None
        if ident is None or not self.enabled:
            if had != self._has_id:
                self.changed.emit()
            return
        if self._lost:
            return
        key = await self._key(make=False)
        if key is None:
            self._reached_again()  # no chat: nothing to read
            return
        self.asked += 1
        answer = await self._fetch(
            urljoin(self.base, READ_PATH),
            self.version,
            self.platform,
            self._etag,
            self._modified,
            MAX_BYTES,
            {ID_HEADER: ident, KEY_HEADER: key},
        )
        if not projectserver.allowed():
            # the switch went off while the answer was on its way: nothing of it is taken
            return
        if answer is not None and answer.status == 403 and _json(answer.body).get("reason") == "key":
            self._other_key()
            return
        if answer is None or answer.status not in (200, 304, 404):
            self._unreached(None if answer is None else answer.status)
            return
        if answer.status == 304:
            self._reached_again()
            return
        lines = () if answer.status == 404 else parse_chat(answer.body)
        if lines is None:
            self._unreached(answer.status)
            return
        self._etag, self._modified = answer.etag, answer.modified
        self._take(lines)

    def _unreached(self, status: int | None) -> None:
        """One line in the log for each change of state, never an error: the operator can do nothing about it."""
        if self._reached is not False:
            log.info("Neo's chat could not be read (%s)", status or "no answer")
            self._reached = False
            self.changed.emit()

    def _other_key(self) -> None:
        """The server keeps the chat for another key: once in the log, then nothing more in this run."""
        if not self._lost:
            log.warning("Neo's server keeps this installation's chat for another key; it is not read again in this run")
            self._lost = True
            for waiting in self._pending:
                waiting.stuck = True
            self.changed.emit()

    def _reached_again(self) -> None:
        if self._reached is not True:
            self._reached = True
            self.changed.emit()

    def _take(self, lines: tuple[Line, ...]) -> None:
        if not self.enabled:
            return
        before = {line.id for line in self._lines if line.sender == "neo"}
        moved = lines != self._lines
        self._lines = lines
        first, self._read = not self._read, True
        fresh = [line for line in lines if line.sender == "neo" and line.id not in before]
        if moved or self._reached is not True:
            self._reached = True
            self.changed.emit()
        if fresh and not first:
            self.fresh.emit(fresh)

    # ---- saying
    async def say(self, text: str, lang: str, page: dict[str, Any]) -> None:
        """Send a line. Raise NeoError when the server will not take it; a line it cannot take yet waits here."""
        line = clean_text(text, MAX_TEXT)
        if not line:
            raise ValueError("a line of Neo has a text")  # the page sends none: a page bug, so the log has it
        if not self.can_say or await self._id() is None:
            raise NeoError("this copy of NeoAPRS cannot send lines to Neo", "neo.off")
        self._next_pending -= 1
        waiting = Pending(self._next_pending, line, lang if LANG.fullmatch(lang) else "en", page, self._now())
        self._pending.append(waiting)
        self.changed.emit()
        await self._post(waiting, first=True)

    async def retry(self) -> None:
        if not self.enabled:
            return
        now = self._monotonic()
        if self._lost:
            return
        for waiting in [p for p in self._pending if not p.stuck and not p.sending and p.due <= now]:
            await self._post(waiting, first=False)

    async def _made(self, waiting: Pending) -> tuple[str, tuple[str, bytes] | None]:
        if waiting.report is None:
            try:
                waiting.report = ("", None) if self.report is None else await self.report(waiting.page)
            except Exception:
                log.exception("the logs for a line of Neo could not be made; it goes without them")
                waiting.report = ("", None)
            logs, bundle = waiting.report
            if bundle is not None and len(bundle[1]) > MAX_BUNDLE:
                log.info(
                    "the support file for a line of Neo is %d bytes; the line goes with the logs alone", len(bundle[1])
                )
                waiting.report = logs, None
        return waiting.report

    async def _post(self, waiting: Pending, first: bool) -> None:
        if waiting.sending:
            return
        waiting.sending = True
        waiting.due = self._monotonic() + min(RETRY_SEC * 2**waiting.tries, RETRY_MAX_SEC)
        waiting.tries += 1
        try:
            ident = await self._id()
            if ident is None:
                return
            key = await self._key(make=True)
            logs, bundle = await self._made(waiting)
            fields = {
                "id": ident,
                **({"chat": key} if key else {}),
                "version": self.version,
                "platform": self.platform,
                "lang": waiting.lang,
                "text": waiting.text,
                "logs": logs,
            }
            got = await self._send(
                urljoin(self.base, SAY_PATH),
                fields,
                {} if bundle is None else {"bundle": bundle},
                self.version,
                self.platform,
            )
            if got is not None:
                waiting.report = logs, None  # the support file goes with the first post the server answers
            if got is None:
                self._unreached(None)
                return
            status, body = got
            data = _json(body)
            if data.get("ok") is True:
                if self._registration is not None:
                    self._registration.taken()
                self._fast_until = self._monotonic() + FAST_FOR_SEC
                await self.poll()
                if waiting in self._pending:
                    self._pending.remove(waiting)
                self.changed.emit()
                self._wake.set()
                return
        finally:
            waiting.sending = False
        if self._registration is not None and self._registration.heard(data):
            self._unregistered(waiting, first)
            return
        self._refused(waiting, data.get("reason"), status, first)

    def _unregistered(self, waiting: Pending, first: bool) -> None:
        """The operator's line goes back to the page's box; one that waited here stays as sent."""
        if not first:
            waiting.stuck = True
            self.changed.emit()
            return
        if waiting in self._pending:
            self._pending.remove(waiting)
        self.changed.emit()
        raise needed()

    def _refused(self, waiting: Pending, reason: object, status: int, first: bool) -> None:
        if reason in LATER or status >= 500 or (reason == "day" and not first):  # a waiting line goes another day
            log.info("Neo's server takes the line later (%s, status %s); it is sent again", reason, status)
            return
        if reason == "key":
            self._other_key()
            return
        if reason == "blocked":
            log.warning("Neo's server refuses the lines of this installation")
            waiting.stuck = True
            self.changed.emit()
            return
        log.info("Neo's server did not take a line (status %s, reason %r)", status, reason)
        if reason != "day":
            waiting.stuck = True
            self.changed.emit()
            return
        if waiting in self._pending:
            self._pending.remove(waiting)
        self.changed.emit()
        raise NeoError("twenty lines were sent to Neo today; try again tomorrow", "neo.day")


def _json(body: bytes) -> dict[str, Any]:
    try:
        data = json.loads(body)
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}
