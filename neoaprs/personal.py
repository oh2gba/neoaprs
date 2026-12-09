"""The user's and the computer's names taken out of a text, for the log and the support bundle.

A home folder becomes `~`: the forms of the three systems (`C:\\Users\\name` with either slash, `/Users/name`,
`/home/name`, in any case) and this account's own home wherever it is. The account's name as a folder of a path
becomes `<user>`, and so does the name as a word where `words` asks for it (a fix the doctor states). The computer's
name, as a word written as the system gives it, becomes `<computer>`. A name that is an amateur call stays: the bundle names the station's call
anyway, and a packet's call must not be lost."""

import getpass
import os
import re
import socket
from functools import cache
from pathlib import Path

HOME = "~"
USER = "<user>"
COMPUTER = "<computer>"
# a folder's name ends at a slash or a space; a Windows one with spaces counts only when a slash follows it
_NAME = r"""[^\\/\s"'<>|:*?,;()\[\]]+"""
_HOMES = (
    rf"""(?<![\w.])[A-Za-z]:(?:\\\\|[\\/])+Users(?:\\\\|[\\/])+(?:[^\\/\r\n"'<>|:*?]+(?=[\\/])|{_NAME})""",
    rf"(?<![\w.~])(?:/var)?/(?:home|Users)/{_NAME}",
)
# names that are not this account's or this computer's own, so that nothing ordinary is lost
_ORDINARY = frozenset({"", "root", "user", "users", "home", "localhost", "computer", "admin"})
_SHORTEST = 2
_CALL = re.compile(r"[A-Z0-9]{1,3}[0-9][A-Z]{1,4}", re.IGNORECASE)


def _kept(name: str) -> bool:
    """Whether the name is left in the text: an ordinary word, too short or a call."""
    return name.lower() in _ORDINARY or len(name) < _SHORTEST or _CALL.fullmatch(name) is not None


def _word(name: str) -> str:
    return rf"(?<![\w.-]){re.escape(name)}(?![\w-])"


class Personal:
    """Takes out the home folder, the account's name and the computer's name; the same for every text."""

    def __init__(self, home: str = "", user: str = "", computer: str = "") -> None:
        own = home.rstrip("\\/")
        forms = {own, own.replace("\\", "/"), own.replace("\\", "\\\\")} if len(own) > 1 else set()
        parts = [*(re.escape(form) + r"(?![\w.-])" for form in sorted(forms, key=len, reverse=True)), *_HOMES]
        self._homes = re.compile("|".join(parts), re.IGNORECASE)
        user = "" if _kept(user) else user
        self._segment = (
            re.compile(rf"(?<=[\\/]){re.escape(user)}(?=[\\/]|$|[\s\"',;)])", re.IGNORECASE) if user else None
        )
        self._user = re.compile(_word(user)) if user else None
        names = {name for name in (computer, computer.split(".")[0]) if not _kept(name)}
        self._computer = re.compile("|".join(_word(n) for n in sorted(names, key=len, reverse=True))) if names else None

    def sub(self, text: str, words: bool = False) -> str:
        """The text without the home folder, the computer's name and the account's name in a path; with `words` also
        without the account's name as a word."""
        text = self._homes.sub(HOME, text)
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


@cache
def here() -> Personal:
    """The names of this account and this computer."""
    return Personal(_home(), _user(), os.environ.get("COMPUTERNAME") or socket.gethostname())
