"""Neo, the help and feedback conversation: one chat per installation on the project's server.

The chat is read at READ_PATH with the installation id and the chat's key in headers, never in an address; the key is
a secret of this installation that nothing the update check sends gives (server/neo/private/neo.php).
Nothing the server says is trusted: `chat_of` checks every line and drops a bad line alone.
"""

import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from neoaprs.chat import clean_text
from neoaprs.skeds import our_call, when

NEO_URL = "https://neo.oh2gba.eu/neo/"
SAY_PATH = "say.php"
READ_PATH = "read.php"
KEY_HEADER = "X-NeoAPRS-Chat"
KEY_FORM = re.compile(r"[0-9a-f]{32}")
MAX_TEXT = 1000  # characters of a line the operator writes (say.php MAX_LINE)
MAX_REPLY = 4000  # characters of a line of Neo (neo.php MAX_REPLY)
MAX_LINES = 200  # lines the server keeps of a chat
MAX_ID = 2**53
LANG = re.compile(r"[a-z]{2,3}(-[A-Za-z]{2,4})?")
MAX_LOGS = 65536  # bytes of the logs' text that go with a line (say.php MAX_LOGS)
# the members of the support bundle that go with a line as text: whole ones, then the ends of those that grow
DIGEST_WHOLE = ("summary.txt", "doctor.txt")
DIGEST_ENDS = (("packets.txt", 14000), ("logs/neoaprs.log", MAX_LOGS))

From = Literal["user", "neo"]
# a line of the user: on the server's queue, being answered, answered
ServerState = Literal["queued", "working", "done"]
# a fixed line of Neo, said by the page in its own language
Code = Literal["", "received", "update"]
CODES: tuple[str, ...] = ("received", "update")
STATES: tuple[str, ...] = ("queued", "working", "done")


@dataclass(frozen=True)
class Line:
    id: int
    at: datetime
    sender: From
    text: str = ""
    code: Code = ""
    state: ServerState = "done"
    # the call of the project's owner on a line of Neo he wrote himself; empty for Neo's own
    by: str = ""


@dataclass
class Pending:
    """A line said here that the server has not taken yet; shown as sent, with a negative id."""

    id: int
    text: str
    lang: str
    page: dict[str, Any]
    at: datetime
    report: tuple[str, tuple[str, bytes] | None] | None = None
    due: float = 0.0
    tries: int = 0
    stuck: bool = False  # the server will never take it (the installation is blocked)
    sending: bool = field(default=False, compare=False)


def _reply_text(text: str) -> str:
    """A line of Neo as it is shown: printable text with its line breaks."""
    kept = "\n".join(clean_text(part, MAX_REPLY) for part in text.replace("\r\n", "\n").split("\n"))
    return re.sub("\n{3,}", "\n\n", kept).strip("\n")[:MAX_REPLY]


def line_of(entry: object) -> Line | None:
    if not isinstance(entry, dict):
        return None
    ident, at, sender = entry.get("id"), when(entry.get("at")), entry.get("from")
    if not isinstance(ident, int) or isinstance(ident, bool) or not 0 < ident < MAX_ID or at is None:
        return None
    text, code, state = entry.get("text"), entry.get("code", ""), entry.get("state", "done")
    if sender == "user" and isinstance(text, str) and state in STATES:
        shown = clean_text(text, MAX_TEXT)
        return Line(ident, at, "user", shown, state=state) if shown else None
    if sender == "neo" and code in CODES:
        return Line(ident, at, "neo", code=code)
    if sender == "neo" and isinstance(text, str):
        shown, by = _reply_text(text), entry.get("by", "")
        return (
            Line(ident, at, "neo", shown, by=by if isinstance(by, str) and our_call(by) == by else "")
            if shown
            else None
        )
    return None


def chat_of(data: Any) -> tuple[Line, ...] | None:
    """The lines oldest first, one id once; None when it is no chat of Neo."""
    if not isinstance(data, dict) or data.get("v") != 1 or not isinstance(data.get("lines"), list):
        return None
    lines: dict[int, Line] = {}
    for entry in data["lines"][-MAX_LINES:]:
        line = line_of(entry)
        if line is not None:
            lines[line.id] = line
    return tuple(sorted(lines.values(), key=lambda line: line.id))


def parse_chat(body: bytes) -> tuple[Line, ...] | None:
    try:
        return chat_of(json.loads(body))
    except (ValueError, RecursionError):
        return None


def digest_of(bundle: bytes) -> str:
    """The logs and the radio traffic as text, from the support bundle, at most MAX_LOGS bytes: its summary and
    the check of this computer whole, then the newest packets, then as much of the log's end as there is room for."""
    parts: list[str] = []
    left = MAX_LOGS
    try:
        with zipfile.ZipFile(io.BytesIO(bundle)) as made:
            names = set(made.namelist())
            for name, most in (*((name, MAX_LOGS) for name in DIGEST_WHOLE), *DIGEST_ENDS):
                head = f"=== {name}\n"
                room = min(most, left - len(head) - 2)
                if name not in names or room <= 0:
                    continue
                data = made.read(name)
                kept = data[:room] if name in DIGEST_WHOLE else data[-room:]
                # "ignore" drops the half of a character the cut left
                text = kept.decode("utf-8", "ignore")
                parts.append(head + text)
                left -= len(head) + len(text.encode()) + 2
    except (zipfile.BadZipFile, OSError, ValueError):
        return ""
    return "\n\n".join(parts)
