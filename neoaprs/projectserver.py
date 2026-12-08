"""The one switch for all contact with the project's server: the setting `update/server`, on by default.

Off, nothing is asked of or sent to it: the update check, the release notes, the suggested frequencies, the
satellites file, Sked, its test board, Neo and the registration. Every request to the server passes `check`
(neoaprs/updatefetch.py); the parts that ask on their own also look at `allowed` first."""

import errno
import logging
from collections.abc import Callable

log = logging.getLogger("neoaprs.update")


def _on() -> bool:
    return True


_setting: Callable[[], bool] = _on


def follow(setting: Callable[[], bool] | None) -> None:
    """Read the switch from `setting` from now on; None puts it back on."""
    global _setting
    _setting = _on if setting is None else setting


def allowed() -> bool:
    return _setting()


def check(url: str) -> None:
    """Raise ConnectionRefusedError while the switch is off."""
    if not allowed():
        log.debug("not asked while contact with the project's server is off: %s", url.split("?", 1)[0])
        raise ConnectionRefusedError(errno.ECONNREFUSED, "contact with the project's server is off")
