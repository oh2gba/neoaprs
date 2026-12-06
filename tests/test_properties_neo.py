"""Properties of the reader of Neo's chat file: any bytes, a real chat damaged above all, never raise, and
what is read is lines oldest first, each id once, each with its text or code."""

from typing import Any

from hypothesis import given
from hypothesis import strategies as st

from neoaprs.neo import parse_chat
from tests.support.mutation import json_bytes, mutated_bytes, mutated_json

REAL_CHAT = {
    "v": 1,
    "lines": [
        {"id": 1, "at": "2026-12-06T10:00:00Z", "from": "user", "text": "How do I add a radio?", "state": "done"},
        {"id": 2, "at": "2026-12-06T10:00:09Z", "from": "neo", "text": "Settings, then Add radio.\n\nThe type first."},
        {"id": 3, "at": "2026-12-06T10:01:00Z", "from": "user", "text": "Thanks", "state": "queued"},
    ],
}


def well_formed(body: bytes) -> None:
    lines = parse_chat(body)
    if lines is None:
        return
    ids = [line.id for line in lines]
    assert ids == sorted(set(ids))
    assert all(line.text or line.code for line in lines)


@given(mutated_json(REAL_CHAT, changes=4))
def test_a_damaged_chat_never_raises(chat: Any) -> None:
    well_formed(json_bytes(chat))


@given(st.one_of(st.binary(max_size=80), mutated_bytes(json_bytes(REAL_CHAT), changes=6)))
def test_any_bytes_as_a_chat_never_raise(body: bytes) -> None:
    well_formed(body)


def test_the_real_chat_reads_whole() -> None:
    lines = parse_chat(json_bytes(REAL_CHAT))
    assert lines is not None and [(line.id, line.sender) for line in lines] == [(1, "user"), (2, "neo"), (3, "user")]
