"""What NeoAPRS 0.36 and older send to the project's support/send.php, which the server keeps for them: the
note and the address for a reply as those versions cleaned them, and their sending, for the tests of
send.php. The program itself sends to Neo now (neoaprs/services/neo.py)."""

import json
import re
from dataclasses import dataclass
from typing import Any

from neoaprs.updatefetch import post

MAX_NOTE = 2000
MAX_EMAIL = 254
MAX_SEND_BYTES = 10 * 1024 * 1024
_NOT_KEPT = re.compile("[^\t\n\x20-\x7e\xa0-\U0010ffff]")
_NOT_IN_ADDRESS = re.compile(
    r"[\x00-\x20\x7f-\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff\ud800-\udfff]"
)
REFERENCE = re.compile(r"^NEO-\d{8}-\d{4}-[0-9A-F]{4,8}$")
# the reasons those versions had words for; any other refusal was `refused`
REASONS = ("rate", "too_large")
SUPPORT_NOTES = ["\x00", "\x00\x07 \x1b", "help\x00", "\r\nok\r", "\x85a\x7f", "  \t ", "ä\tö\nx", "\u2003word\u2003"]
REPLY_ADDRESSES = [
    "ham@example.org",
    "oh2xyz+aprs@mail.example.fi",
    "pää@esimerkki.fi",
    "a@b",
    "",
    "@example.org",
    "ham@",
    "ham@@example.org",
    "ham@example@org",
    "no address",
    "ham @example.org",
    "ham@example.org ",
    "ham@exa\tmple.org",
    "ham@example.org\n",
    "ham@exam\u00a0ple.org",
    "ham@exam\u2028ple.org",
    "ham@exam\ufeffple.org",
    "ham@exam\x7fple.org",
    "ham@exam\x85ple.org",
    "ham@\U0001f4e1.example",
    "ham@exam\ud800ple.org",
    "h" * 244 + "@example.o",
    "h" * 245 + "@example.o",
]


def support_note(text: str) -> str:
    text = text.encode("utf-8", "replace").decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return _NOT_KEPT.sub("", text)[:MAX_NOTE].strip(" \t\n\r\0\x0b")


def reply_address(value: object) -> str:
    if not isinstance(value, str) or len(value) > MAX_EMAIL or _NOT_IN_ADDRESS.search(value):
        return ""
    local, at, domain = value.partition("@")
    return value if at and local and domain and "@" not in domain else ""


def words(note: object, file: object) -> tuple[str, bool]:
    """The note and whether a file goes, as the old dialog let them through; ValueError for what it refused."""
    if not isinstance(note, str) or not isinstance(file, bool):
        raise ValueError("a note is text and the file yes or no")
    note = support_note(note)
    if file is False and note == "":
        raise ValueError("a note without the file has words")
    return note, file


@dataclass(frozen=True)
class Sent:
    ok: bool
    ref: str = ""
    reason: str = ""


def answer_of(status: int, body: bytes) -> Sent:
    try:
        said = json.loads(body)
    except ValueError:
        return Sent(False, reason="refused")
    if not isinstance(said, dict):
        return Sent(False, reason="refused")
    ref = said.get("ref")
    if said.get("ok") is True and status == 200 and isinstance(ref, str) and REFERENCE.match(ref):
        return Sent(True, ref=ref)
    reason = said.get("reason")
    return Sent(False, reason=reason if reason in REASONS else "refused")


async def send_bundle(
    url: str, bundle: tuple[str, bytes] | None, note: str, email: str, call: str, version: str, platform: str
) -> Sent:
    if bundle is not None and len(bundle[1]) > MAX_SEND_BYTES:
        return Sent(False, reason="too_large")
    fields: dict[str, Any] = {"note": note, "email": email, "call": call, "version": version, "platform": platform}
    got = await post(url, fields, {} if bundle is None else {"bundle": bundle}, version, platform)
    return Sent(False, reason="offline") if got is None else answer_of(*got)
