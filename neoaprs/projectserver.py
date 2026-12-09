"""The one switch for all contact with the project's server: the setting `update/server`, on by default.

Off, nothing is asked of or sent to it: the update check, the release notes, the suggested frequencies, the
satellites file, Sked, its test board, Neo and the registration. Every request to the server passes `check`
(neoaprs/updatefetch.py); the parts that ask on their own also look at `allowed` first. Until the station is set up
(it has a call: the setup guide saves it with the switch at Finish) the switch counts as off, so a first run that
unticks it has asked nothing."""

import errno
import logging
from collections.abc import Callable

log = logging.getLogger("neoaprs.update")


def _on() -> bool:
    return True


_setting: Callable[[], bool] = _on
_set_up: Callable[[], bool] = _on


def follow(setting: Callable[[], bool] | None, set_up: Callable[[], bool] | None = None) -> None:
    """Read the switch from `setting` and whether the station is set up from `set_up` from now on; None puts
    each back on."""
    global _setting, _set_up
    _setting = _on if setting is None else setting
    _set_up = _on if set_up is None else set_up


def allowed() -> bool:
    return _set_up() and _setting()


def waits_for_setup() -> bool:
    """Whether the switch is on but the station is not set up yet."""
    return _setting() and not _set_up()


def check(url: str) -> None:
    """Raise ConnectionRefusedError while the switch is off or the station is not set up."""
    if not allowed():
        log.debug("not asked while contact with the project's server is off: %s", url.split("?", 1)[0])
        raise ConnectionRefusedError(errno.ECONNREFUSED, "contact with the project's server is off")
