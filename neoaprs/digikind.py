"""A digipeater's kind, fill-in or wide: from its own beacon and from what it was heard to do.

The overlays of the digipeater symbol `#` are the APRS symbol list's: `1` a WIDE1-1 fill-in; `S` (SSn-N),
`W` (WIDEn-N) and `L` (WIDEn-N with path length trapping) wide. In the New-N paradigm a fill-in answers
WIDE1-1 only, and a wide digipeater WIDE1-1 and WIDEn-N.
"""

import re
from typing import Literal

from .route import is_alias, is_marker, parse_alias
from .symbols import overlay, table_of

DigiKind = Literal["fillin", "wide"]
FILLIN: DigiKind = "fillin"
WIDE: DigiKind = "wide"
DIGIPEATER = "#"
_FILLIN_OVERLAYS = frozenset("1")
_WIDE_OVERLAYS = frozenset("SWL")
# a wide digipeater never calls itself a fill-in, and answers WIDE1-1 too
_FILLIN_NAMED = re.compile(r"\bfill-?in\b", re.IGNORECASE)
_WIDE_WORDS = re.compile(r"\bWIDEn-N\b|\bWIDE[2-7](?:-[1-7])?\b|\bwide\b", re.IGNORECASE)
_FILLIN_WORDS = re.compile(r"\bWIDE1-1\b|\bW1\b", re.IGNORECASE)


def kind_of(text: object) -> DigiKind | None:
    """Return a stored kind, None for anything else."""
    return FILLIN if text == FILLIN else WIDE if text == WIDE else None


def stronger(old: DigiKind | None, new: DigiKind) -> DigiKind:
    """Return the kind after more evidence: wide once seen."""
    return WIDE if WIDE in (old, new) else FILLIN


def beacon_kind(table: str, code: str, comment: str) -> DigiKind | None:
    """Return the kind a position's symbol and comment say; None for no digipeater symbol or a kind not said."""
    if code != DIGIPEATER or table_of(table) is None:
        return None
    mark = overlay(table)
    if mark in _FILLIN_OVERLAYS:
        return FILLIN
    if mark in _WIDE_OVERLAYS:
        return WIDE
    if _FILLIN_NAMED.search(comment):
        return FILLIN
    if _WIDE_WORDS.search(comment):
        return WIDE
    if _FILLIN_WORDS.search(comment):
        return FILLIN
    return None


def heard_kind(path: tuple[str, ...]) -> tuple[str, DigiKind] | None:
    """Return the digipeater a heard packet came from and what it did with the path; None when it does not show.

    The station heard is the last used call; a WIDEn after it that is used up is the alias it took the last hop of.
    It took a WIDEn-N of 2 or more (wide) when it used up WIDE2, or when it was not the first hop. As the first hop
    before an unused WIDEn-N, or with WIDE1 used up after it, it replaced WIDE1-1 (fill-in, or a wide one seen so).
    """
    hops = [hop for hop in path if not is_marker(hop)]
    used = [i for i, hop in enumerate(hops) if hop.endswith("*")]
    at = next((i for i in reversed(used) if not is_alias(hops[i])), None)
    if at is None:
        return None
    for i in used:
        if i > at and ((alias := parse_alias(hops[i])) is None or alias.prefix != "WIDE" or alias.left):
            return None
    call = hops[at].removesuffix("*")
    later = any(i < at for i in used)
    after = hops[at + 1] if at + 1 < len(hops) else ""
    alias = parse_alias(after) if after else None
    wide_n = alias is not None and alias.prefix == "WIDE" and alias.n is not None
    if wide_n and alias is not None and alias.n == 1:
        return (call, FILLIN) if after.endswith("*") and not later else None
    if wide_n and (after.endswith("*") or later):
        return call, WIDE
    if wide_n:
        return call, FILLIN
    return (call, WIDE) if later else None
