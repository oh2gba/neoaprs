"""Ships from Open Waters AIS, asked without an account.

One WebSocket while a page looks at the layer, for the box round the map's circle, subscribed after
the welcome that says the area allowed (the box is made smaller where it is larger); a changed box
is subscribed again, at most once a second.
Reconnects back off with jitter; an error or a close with the server's words backs off longer."""

import asyncio
import logging
import random
import ssl
from urllib.parse import urlsplit

from neoaprs import nodevices
from neoaprs.aisdecode import AisPosition
from neoaprs.httpstrust import https_context
from neoaprs.layerthing import (
    AIS_RETRY_SEC,
    LIMIT,
    OPENWATERS_AGENT,
    SHIPS_AGE_SEC,
    TELL_EVERY_SEC,
    Thing,
    Upstream,
    nearest,
    within,
)
from neoaprs.openwaters import AREA_LIMIT, Box, Heard, Refused, Welcome, fitted, read_message, subscription
from neoaprs.shiptable import ShipTable
from neoaprs.tasks import TaskSet
from neoaprs.websocketclient import WebSocketClient, WebSocketError

from .layerasked import SourceContext

log = logging.getLogger("neoaprs.layers")

NAME = "Open Waters"
CONNECT_SEC = 45.0
FOLLOW_SEC = 1.0  # the least time between two subscriptions
WELCOME_SEC = 5.0  # a connection with no welcome by then subscribes with the area known before
PING_SEC = 30.0
# Nothing at all for this long, not even the answer to a ping, is a stalled connection.
STALL_SEC = 90.0
# a table of ships this large is cut to the newest (the box is larger than the circle)
BOUND = 4 * LIMIT
# After an error, or a close the server gave a reason for (a limit), the wait starts here and doubles.
LIMITED_RETRY_SEC = (60.0, 3600.0)
# A connection that lasted this long with ships resets the back-off.
STEADY_SEC = 60.0


class OpenWatersShips:
    """The source of the Ships layer while Open Waters is chosen; asked only while a page looks."""

    def __init__(self, ctx: SourceContext, url: str) -> None:
        self.ctx, self.url = ctx, url
        self.table = ShipTable(ctx.clock, BOUND)
        self.receiving = False
        self.connections = 0
        self.area_limit = AREA_LIMIT
        self._failures = 0
        self._limits = 0
        self._limited = False
        self._not_before = 0.0
        self._sent: tuple[Box, ...] | None = None
        self._subscribed_at = -FOLLOW_SEC
        self._opened = 0.0
        self._upstreams: dict[str, Upstream] = {}
        self._last_told: float | None = None
        self._timer: asyncio.TimerHandle | None = None

    @property
    def away(self) -> bool:
        return not self.receiving or not self.ctx.services_on

    def things(self) -> tuple[Thing, ...]:
        position = self.ctx.where()
        if position is None:
            return ()
        ships = self.table.things(self.ctx.clock(), SHIPS_AGE_SEC)
        return tuple(nearest(within(ships, position, self.ctx.config().map_radius_km), position))

    def credits(self, things: tuple[Thing, ...]) -> tuple[Upstream, ...]:
        """Return the upstream sources of these ships, each once, in a fixed order."""
        found = {self._upstreams[thing.id] for thing in things if thing.id in self._upstreams}
        return tuple(sorted(found))

    def receiver(self) -> None:
        return None

    def wait_sec(self) -> float | None:
        if not self.ctx.services_on or self.ctx.where() is None:
            return None
        return max(0.0, self._not_before - self.ctx.monotonic())

    async def start(self) -> None:
        pass

    async def stop(self) -> None:
        pass

    async def ask(self) -> bool:
        """Run one connection to its end (a page stopping to look cancels it); then wait a while."""
        heard, began = False, self.ctx.monotonic()
        self._limited = False
        try:
            heard = await self._connection()
        except (OSError, TimeoutError, WebSocketError, ssl.SSLError) as e:
            log.debug("%s: %r", NAME, e)
        finally:
            self._set_receiving(False)
        steady = heard and self.ctx.monotonic() - began >= STEADY_SEC
        self._failures = 0 if steady else self._failures + 1
        if self._limited:
            self._limits += 1
            wait = min(LIMITED_RETRY_SEC[0] * 2 ** min(self._limits - 1, 10), LIMITED_RETRY_SEC[1])
        else:
            self._limits = 0 if steady else self._limits
            wait = min(AIS_RETRY_SEC[0] * 2 ** min(self._failures, 10), AIS_RETRY_SEC[1])
        self._not_before = self.ctx.monotonic() + wait * random.uniform(0.5, 1.0)  # noqa: S311 (a jitter)
        return True

    def _areas(self) -> tuple[Box, ...] | None:
        position = self.ctx.where()
        return None if position is None else fitted(*position, self.ctx.config().map_radius_km, self.area_limit)

    async def _connection(self) -> bool:
        """Return whether a ship came over the connection."""
        parts = urlsplit(self.url)
        nodevices.check_host(parts.hostname or "", NAME)
        secure = parts.scheme == "wss"
        ws = await WebSocketClient.connect(
            parts.hostname or "",
            parts.port or (443 if secure else 80),
            parts.path or "/",
            CONNECT_SEC,
            https_context() if secure else None,
            deflate=True,
            agent=OPENWATERS_AGENT.format(version=self.ctx.version),
        )
        self.connections += 1
        tasks = TaskSet(log, NAME)
        heard = False
        self._sent, self._opened = None, self.ctx.monotonic()
        try:
            if self.ctx.where() is None:
                return False
            tasks.spawn(self._follow(ws), "openwaters-follow")
            while (message := await ws.recv()) is not None:
                found = read_message(message[1], self.ctx.clock())
                if isinstance(found, Heard):
                    heard = self._heard(found) or heard
                elif isinstance(found, Welcome):
                    self.area_limit = found.area
                    if self._sent is None and (areas := self._areas()) is not None:
                        await self._subscribe(ws, areas)
                    self._set_receiving(True)
                elif isinstance(found, Refused):
                    log.info("%s answered: %s", NAME, found.words)
                    self._limited = True
                    return heard
            if ws.close_reason:
                log.info("%s closed the connection: %s", NAME, ws.close_reason[:120])
                self._limited = True
            else:
                log.info("%s: the server closed the connection", NAME)
            return heard
        finally:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            await tasks.cancel_all()
            ws.close()

    def _heard(self, found: Heard) -> bool:
        """Keep a report; return whether it was a position."""
        if not isinstance(found.report, AisPosition):
            self.table.static(found.report)
            return False
        self.table.position(found.report)
        key = str(found.report.mmsi)
        if found.upstream is None:
            self._upstreams.pop(key, None)
        else:
            self._upstreams[key] = found.upstream
        if len(self._upstreams) > 2 * BOUND:
            held = {thing.id for thing in self.table.things(self.ctx.clock(), SHIPS_AGE_SEC)}
            self._upstreams = {mmsi: name for mmsi, name in self._upstreams.items() if mmsi in held}
        self._set_receiving(True)
        self._tell_soon()
        return True

    async def _subscribe(self, ws: WebSocketClient, areas: tuple[Box, ...]) -> None:
        await ws.send_text(subscription(areas))
        self._sent, self._subscribed_at = areas, self.ctx.monotonic()

    async def _follow(self, ws: WebSocketClient) -> None:
        """Subscribe again when the box changes; ping, and close a connection that has stalled."""
        loop = asyncio.get_running_loop()
        pinged = loop.time()
        while True:
            await asyncio.sleep(FOLLOW_SEC)
            areas = self._areas()
            waited = self._sent is not None or self.ctx.monotonic() - self._opened >= WELCOME_SEC
            if (
                areas is not None
                and areas != self._sent
                and waited
                and self.ctx.monotonic() - self._subscribed_at >= FOLLOW_SEC
            ):
                if self._sent is not None:
                    log.info("%s: the area changed, subscribing again", NAME)
                await self._subscribe(ws, areas)
            if loop.time() - ws.heard > STALL_SEC:
                log.info("%s: nothing came for %d s, connecting again", NAME, STALL_SEC)
                ws.close()
                return
            if loop.time() - pinged >= PING_SEC:
                pinged = loop.time()
                await ws.ping()

    def _set_receiving(self, on: bool) -> None:
        if on != self.receiving:
            self.receiving = on
            self.ctx.tell()

    def _tell_soon(self) -> None:
        """Tell the pages, at most every TELL_EVERY_SEC: what came between is told at the end of it."""
        if self._timer is not None:
            return
        loop = asyncio.get_running_loop()
        due = 0.0 if self._last_told is None else max(0.0, self._last_told + TELL_EVERY_SEC - loop.time())
        self._timer = loop.call_later(due, self._tell_now)

    def _tell_now(self) -> None:
        self._timer = None
        self._last_told = asyncio.get_running_loop().time()
        self.ctx.tell()
