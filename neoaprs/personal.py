"""The user's and the computer's names taken out of a text, for the log and the support bundle.

A home folder becomes `~`: the forms of the three systems (`C:\\Users\\name` with either slash, also behind a share
`\\\\HOST\\c$`, `/Users/name`, `/home/name`, in any case, also written as an address writes it: `%2Fhome%2Fname`) and
this account's own home wherever it is; only this account's own home may hold a space. The account's name as a folder
of a path becomes `<user>`, and so does the name as a word where `words` asks for it (a fix the doctor states), and
the value of `USER=`, `LOGNAME=` and `USERNAME=` always. The computer's name, short or long, as a word in any case,
becomes `<computer>`, but not as a part of a longer host name (`aprs.fi`) or a folder of a path. A name that is an
amateur call (also with an SSID or more after a dash) or made of ordinary and ham words stays: the bundle names the
station's call anyway, and a packet's call or words must not be lost."""

import getpass
import logging
import os
import re
import socket
from collections.abc import Iterable
from functools import cache
from pathlib import Path

HOME = "~"
USER = "<user>"
COMPUTER = "<computer>"
# a folder's name ends at a slash, a space or a full stop that ends a sentence
_NAME = r"""[^\\/\s"'<>|:*?,;()\[\]]*[^\\/\s"'<>|:*?,;()\[\].]"""
# one or more slashes of either kind (a doubled backslash of JSON too), in one way only so that it stays linear
_SLASH = r"[\\/]+"
# each form opens with a lookahead of its first characters, which fails fast where none is
_HOMES = (
    rf"(?=[\\/]{{2}})(?<![\w.\\/])[\\/]{{2,}}[^\\/\s]+{_SLASH}[A-Za-z]\${_SLASH}Users{_SLASH}{_NAME}",
    rf"(?=[A-Za-z]:)(?<![\w.])[A-Za-z]:{_SLASH}Users{_SLASH}{_NAME}",
    rf"(?=/)(?<![\w.~])(?:/var)?/(?:home|Users)/{_NAME}",
    r"(?=%)(?<![\w.~])(?:%2Fvar)?%2F(?:home|Users)%2F[^%\\/\s\"'<>|:*?,;()\[\]&=#]+",
)
_ENVIRONMENT = re.compile(r"(?=[UL])\b(USER|LOGNAME|USERNAME)=(?!<user>)[^\s\"',;&]+")
# names that are not this account's or this computer's own, so that nothing ordinary is lost
_ORDINARY = frozenset(
    {
        "",
        "root",
        "user",
        "users",
        "home",
        "localhost",
        "computer",
        "admin",
        "neoaprs",
        "aprs",
        "direwolf",
        "mercury",
        "radio",
        "station",
        "default",
        "guest",
        "public",
        "shared",
        "test",
        "app",
        "docker",
        "container",
        "linux",
        "windows",
        "ubuntu",
        "debian",
        "raspberrypi",
        "raspberry",
        "rpi",
        "pi",
        "pc",
        "laptop",
        "desktop",
        "server",
        "node",
        "shack",
        "hamshack",
        "ham",
        "igate",
        "digi",
        "digipeater",
        "gateway",
        "tnc",
        "wx",
        "beacon",
        "packet",
    }
)
_SHORTEST = 2
_CALL = re.compile(r"[A-Z0-9]{1,3}[0-9][A-Z]{1,4}(?:-[A-Z0-9]{1,2})?", re.IGNORECASE)
_PARTS = re.compile(r"[-_]")


def _kept(name: str) -> bool:
    """Whether the name is left in the text: too short, a call (with an SSID), a call with more after a dash, or made
    only of ordinary words, each perhaps with a number (`pi4`, `shack-pc`). In doubt it stays: a packet's call or word
    lost from a fault report is worse than a host name in it."""
    if len(name) < _SHORTEST or _CALL.fullmatch(name) is not None:
        return True
    parts = _PARTS.split(name.lower())
    return _CALL.fullmatch(parts[0]) is not None or all(part.rstrip("0123456789") in _ORDINARY for part in parts)


def _word(name: str) -> str:
    return rf"(?<![\w.-]){re.escape(name)}(?![\w-])"


def _host(name: str) -> str:
    """The name as a word that is not a part of a longer host name or a folder of a path (`//host` is a host)."""
    return rf"(?<![\w.\\-])(?<![^/]/)(?<!\A/){re.escape(name)}(?![\w-]|\.[A-Za-z])"


class Personal:
    """Takes out the home folder, the account's name and the computer's name; the same for every text."""

    def __init__(self, home: str = "", user: str = "", computer: str | Iterable[str] = "") -> None:
        own = home.rstrip("\\/")
        forms = {own, own.replace("\\", "/"), own.replace("\\", "\\\\")} if len(own) > 1 else set()
        forms |= {form.replace("/", "%2F") for form in forms if form.startswith("/")}
        ends = r"(?![\w-]|\.\w)"
        parts = [*(re.escape(form) + ends for form in sorted(forms, key=len, reverse=True)), *_HOMES]
        self._homes = re.compile("|".join(parts), re.IGNORECASE)
        user = "" if _kept(user) else user
        self._segment = (
            re.compile(rf"(?<=[\\/]){re.escape(user)}(?=[\\/]|$|[\s\"',;)])", re.IGNORECASE) if user else None
        )
        self._user = re.compile(_word(user)) if user else None
        given = [computer] if isinstance(computer, str) else list(computer)
        names = {name for full in given for name in (full, full.split(".")[0]) if not _kept(name)}
        first = "".join(sorted({c for name in names for c in (name[0].lower(), name[0].upper())}))
        self._computer = (
            re.compile(
                f"(?=[{re.escape(first)}])(?:{'|'.join(_host(n) for n in sorted(names, key=len, reverse=True))})",
                re.IGNORECASE,
            )
            if names
            else None
        )

    def sub(self, text: str, words: bool = False) -> str:
        """The text without the home folder, the computer's name and the account's name in a path; with `words` also
        without the account's name as a word."""
        text = self._homes.sub(HOME, text)
        if "=" in text:
            text = _ENVIRONMENT.sub(rf"\1={USER}", text)
        if self._segment is not None:
            text = self._segment.sub(USER, text)
        if words and self._user is not None:
            text = self._user.sub(USER, text)
        return text if self._computer is None else self._computer.sub(COMPUTER, text)


def _user() -> str:
    try:
        return os.environ.get("USER") or os.environ.get("USERNAME") or getpass.getuser()
    except (OSError, KeyError, ImportError):
        return ""


def _home() -> str:
    try:
        return str(Path.home())
    except (OSError, RuntimeError, KeyError):
        return ""


def _computers() -> tuple[str, ...]:
    """The computer's short name (Windows' COMPUTERNAME) and its host name, which may be the long one."""
    return tuple(name for name in (os.environ.get("COMPUTERNAME", ""), socket.gethostname()) if name)


@cache
def here() -> Personal:
    """The names of this account and this computer."""
    return Personal(_home(), _user(), _computers())


class LogFormatter(logging.Formatter):
    """A log formatter that leaves out the home folder, the account's and the computer's names."""

    def format(self, record: logging.LogRecord) -> str:
        return here().sub(super().format(record))
