"""Whether the project's server takes a line of Sked or Neo from this installation: its owner may require
that he approves each installation first. The state comes from a write the server refused (`register`),
from asking (`register`) and, while the owner has not decided, from asking again at most every POLL_SEC
while a page shows it. An older server never refuses so; the switch of the project's server
(neoaprs/projectserver.py) and `NEOAPRS_UPDATE_CHECK=0` turn it all off."""

import json
import logging
import os
import time
from collections.abc import Awaitable, Callable, Mapping
from typing import Any, Literal
from urllib.parse import urljoin

from neoaprs import projectserver
from neoaprs.coded import CodedError
from neoaprs.services.common import ConfigSource
from neoaprs.services.updatecheck import ENV_SWITCH
from neoaprs.signal import Signal
from neoaprs.skeds import our_call
from neoaprs.tasks import TaskSet
from neoaprs.updatefetch import post_board

log = logging.getLogger("neoaprs.registration")

State = Literal["none", "asked", "refused"]
STATES: tuple[State, ...] = ("none", "asked", "refused")
# the server's words for a registration that is no longer in the way
CLEARED = ("not_needed", "approved")
# the reason of a refused write
REASON = "register"
REGISTER_PATH = "/api/v1/register.php"
# while the owner has not decided, the state is asked again at most this often
POLL_SEC = 60.0
MAX_BYTES = 4096
# (address, JSON body, version, platform, max bytes) -> (status, body)
Post = Callable[[str, bytes, str, str, int], Awaitable[tuple[int, bytes] | None]]


class RegistrationError(CodedError):
    """The server must approve this installation first, or could not be asked."""


def needed() -> RegistrationError:
    """The refusal of a write that waits for the owner's approval; the topics say where it stands."""
    return RegistrationError(
        "the project's server takes lines only from an approved installation", "registration.needed"
    )


class Registration:
    def __init__(
        self,
        version: str,
        platform: str,
        config: ConfigSource,
        install_id: Callable[[], Awaitable[str]],
        url: Callable[[], str],
        post: Post = post_board,
        environ: Mapping[str, str] = os.environ,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self.version, self.platform = version, platform
        self._config, self._install_id, self._url = config, install_id, url
        self._post, self._environ, self._monotonic = post, environ, monotonic
        self._state: State | None = None
        self._last: float | None = None  # when the server was last asked
        self.asked = 0
        self.changed: Signal[[]] = Signal("registration.changed")
        self._tasks = TaskSet(log, "registration")

    @property
    def enabled(self) -> bool:
        return self._environ.get(ENV_SWITCH) != "0" and projectserver.allowed()

    @property
    def state(self) -> State | None:
        """Where this installation stands while the server requires a registration; None when it does not."""
        return self._state if self.enabled else None

    async def stop(self) -> None:
        await self._tasks.cancel_all()

    def heard(self, answer: Mapping[str, Any]) -> bool:
        """Take a refused write's answer; whether it was refused for the registration."""
        if answer.get("reason") != REASON or not self.enabled:
            return False
        said = answer.get("registration")
        self._set(said if said in STATES else "none")
        return True

    def taken(self) -> None:
        """A write was taken: nothing is in the way."""
        self._set(None)

    def _set(self, state: State | None) -> None:
        if state != self._state:
            log.info("the registration of this installation is now %s", state or "not needed")
            self._state = state
            self.changed.emit()

    async def register(self) -> None:
        """Ask the owner to approve this installation under our call. Raise RegistrationError when the server could not be asked."""
        call = our_call(self._config().station_call)
        if not call:
            raise ValueError("a registration needs a call")  # the handler refuses first
        if not self.enabled:
            raise RegistrationError(
                "the project's server could not be reached just now; try again later", "registration.unreachable"
            )
        body = {"installation": await self._install_id(), "call": call, "version": self.version}
        self._last = self._monotonic()
        if not self._take(await self._ask(body)):
            raise RegistrationError(
                "the project's server could not be reached just now; try again later", "registration.unreachable"
            )

    def look(self) -> None:
        """A page shows a conversation that waits for approval: ask the server, at most every POLL_SEC."""
        now = self._monotonic()
        if self.state != "asked" or len(self._tasks) or (self._last is not None and now - self._last < POLL_SEC):
            return
        self._last = now
        self._tasks.spawn(self._check(), "registration")

    async def _check(self) -> None:
        self._take(await self._ask({"action": "state", "installation": await self._install_id()}))

    async def _ask(self, body: dict[str, str]) -> dict[str, Any]:
        self.asked += 1
        got = await self._post(
            urljoin(self._url(), REGISTER_PATH), json.dumps(body).encode(), self.version, self.platform, MAX_BYTES
        )
        if got is None:
            return {}
        try:
            data = json.loads(got[1])
        except (ValueError, RecursionError):
            data = None
        if not isinstance(data, dict) or data.get("ok") is not True:
            log.info("the registration was not answered (status %s)", got[0])
            return {}
        return data

    def _take(self, data: Mapping[str, Any]) -> bool:
        """Keep what the server said; whether it said where we stand."""
        said = data.get("registration")
        if said in CLEARED:
            self._set(None)
        elif said in STATES:
            self._set(said)
        else:
            return False
        return True
