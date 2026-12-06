"""Sked, the chat of the stations: one room on the project's server, a line is a call, a time and a text.

Nothing the server says is trusted: `chat_of` checks every line and drops a bad line alone.
`request_body` builds what the daemon posts, so both directions are defined here.
"""

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from neoaprs.skeds import NOTE_SPACE, our_call, when

CHAT_URL = "https://neo.oh2gba.eu/chat.json"
ENDPOINT_PATH = "/api/v1/chat.php"
# a settings row (not a setting): the id of the newest line seen, so that a restart does not tell it again
SEEN_ROW = "update/chat_seen"
VERSION = 1
MAX_TEXT = 200
MARKS_RUN = 3  # combining marks in a row a line keeps
# the server's history: the newest lines
MAX_LINES = 100
MAX_ID = 2**53


@dataclass(frozen=True)
class Line:
    id: int
    at: datetime
    call: str
    text: str


@dataclass(frozen=True)
class Chat:
    """The lines oldest first, whether the chat is closed, and when the server wrote it."""

    closed: bool
    lines: tuple[Line, ...]
    written: datetime | None = None


EMPTY = Chat(False, ())


ZWJ = "\u200d"
TAG_BASE = "\U0001f3f4"
TAG_END = "\U000e007f"
MAX_TAGS = 8  # a real subdivision flag has 5 or 6; a longer run would carry hidden text
# blank letters and marks, and the braille blank, which the rule of the classes keeps: removed first
FILLERS = dict.fromkeys(map(ord, "\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0"))


# the blocks of emoji, Mahjong Tiles to Symbols and Pictographs Extended-A (Unicode's Blocks.txt)
EMOJI_BLOCKS = ("\U0001f000", "\U0001faff")


def _category(c: str) -> str:
    """The character's category; a code point of the emoji blocks this Python does not know is a newer emoji."""
    category = unicodedata.category(c)
    return "So" if category == "Cn" and EMOJI_BLOCKS[0] <= c <= EMOJI_BLOCKS[1] else category


def _tag(c: str) -> bool:
    return "\U000e0020" <= c <= "\U000e007e"


def _joins(text: str, i: int) -> bool:
    """Whether the joiner at `i` stands between two pictographs: the nearest non-mark before it
    is So or Sk, and the next character So."""
    k = i - 1
    while k >= 0 and unicodedata.category(text[k])[0] == "M":
        k -= 1
    return k >= 0 and _category(text[k]) in ("So", "Sk") and _category(text[i + 1 : i + 2] or " ") == "So"


def _tags_end(text: str, i: int) -> int:
    """The end of the tag run after the black flag at `i` when it has 1 to MAX_TAGS tags and closes with TAG_END,
    else 0."""
    j = i + 1
    while j < len(text) and _tag(text[j]):
        j += 1
    return j + 1 if 0 < j - i - 1 <= MAX_TAGS and text[j : j + 1] == TAG_END else 0


def _visible(text: str) -> str:
    """Drop the control, format, private and unassigned characters, but for an emoji's joiner and tags."""
    out: list[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == TAG_BASE and (end := _tags_end(text, i)):
            out.append(text[i:end])
            i = end
            continue
        if (c == ZWJ and _joins(text, i)) or _category(c)[0] != "C":
            out.append(c)
        i += 1
    return "".join(out)


def _few_marks(text: str) -> str:
    """Cut each run of combining marks to MARKS_RUN: a longer one paints over the lines beside it."""
    out: list[str] = []
    run = 0
    for c in text:
        run = run + 1 if unicodedata.category(c)[0] == "M" else 0
        if run <= MARKS_RUN:
            out.append(c)
    return "".join(out)


def clean_text(text: str, limit: int = MAX_TEXT) -> str:
    """Make a line of the chat as the server does: the fillers go, white space becomes one space, control and
    invisible characters go but inside an emoji, cut to `limit` characters.

    The cut may break an emoji sequence; what is left of it goes as it would anywhere else."""
    kept = _few_marks(_visible(NOTE_SPACE.sub(" ", text.translate(FILLERS))))
    return _visible(re.sub(" {2,}", " ", kept).strip(" ")[:limit]).strip(" ")


def plain_text(text: object) -> bool:
    """Whether a text is a line as the server writes it: cleaned already and not empty."""
    return isinstance(text, str) and text != "" and clean_text(text) == text


def shown_text(text: object) -> bool:
    """Whether a text is shown as the server wrote it: one line, trimmed, not empty, no control character.

    The server's table of characters may be newer than this Python's: what it kept stays."""
    return (
        isinstance(text, str)
        and 0 < len(text) <= MAX_TEXT
        and text.strip(" ") == text
        and not any(unicodedata.category(c) in ("Cc", "Cs") for c in text)
    )


def line_of(entry: object) -> Line | None:
    """The line of an entry of the chat, or None for a bad one."""
    if not isinstance(entry, dict):
        return None
    ident, call, text, at = entry.get("id"), entry.get("call"), entry.get("text"), when(entry.get("at"))
    if not (isinstance(ident, int) and not isinstance(ident, bool) and 0 < ident < MAX_ID):
        return None
    if at is None or not isinstance(call, str) or not call:
        return None
    if our_call(call) != call or not shown_text(text):
        return None
    return Line(ident, at, call, str(text))


def chat_of(data: Any) -> Chat | None:
    """Return the chat in a JSON value, or None if it is malformed; a bad line is dropped alone.

    The newest MAX_LINES lines by id are kept, oldest first; an id given twice is kept once."""
    if (
        not isinstance(data, dict)
        or data.get("v") != VERSION
        or isinstance(data.get("v"), bool)
        or not isinstance(data.get("lines"), list)
        or not isinstance(data.get("closed", False), bool)
    ):
        return None
    found: dict[int, Line] = {}
    for entry in data["lines"][: MAX_LINES * 10]:
        if (line := line_of(entry)) is not None:
            found.setdefault(line.id, line)
    lines = sorted(found.values(), key=lambda line: line.id)[-MAX_LINES:]
    return Chat(data.get("closed", False), tuple(lines), when(data.get("written")))


def parse_chat(body: bytes | str) -> Chat | None:
    try:
        return chat_of(json.loads(body))
    except (ValueError, RecursionError):  # RecursionError: JSON nested thousands deep
        return None


def request_body(token: str, call: str, text: str, key: str) -> bytes:
    """The post of a line; `key` names it in this installation, so that the server keeps a line said again once."""
    body = {"action": "say", "token": token, "call": call, "text": text, "key": key}
    return json.dumps(body, ensure_ascii=False).encode("utf-8")


def seen_of(text: str | None) -> int | None:
    """The id kept in SEEN_ROW, or None when there is none."""
    return int(text) if text is not None and text.isascii() and text.isdigit() and 0 < int(text) < MAX_ID else None
