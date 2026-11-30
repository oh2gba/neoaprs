"""What the inbox remembers of messages heard (neoaprs/services/heard.py): a flood of distinct messages, or of
forged calls, is remembered up to HEARD_MAX, the earliest let go first."""

from datetime import timedelta

from neoaprs.message import MessageRecord
from neoaprs.services.heard import HEARD_MAX, Heard
from tests.support.clock import FixedClock


def message(n: int) -> MessageRecord:
    return MessageRecord(
        0, FixedClock()(), "in", f"OH{n % 10}F{n:05d}", "OH2GBA", "flood", f"{n % 100000:05d}", "received"
    )


def test_a_flood_of_distinct_messages_is_remembered_up_to_the_bound_the_earliest_let_go() -> None:
    heard, clock = Heard(), FixedClock()
    for n in range(HEARD_MAX + 50):
        record = message(n)
        assert heard.note(record, clock()) and heard.ack_due(record, clock())
        heard.owe_reply(record.from_call, record.msg_id or "", clock())
        clock.advance(1)
    assert len(heard._at) == len(heard._acked) == len(heard._reply) == HEARD_MAX
    latest = message(HEARD_MAX + 49)
    assert not heard.note(latest, clock()), "the latest is still known"
    assert heard.reply_for(latest.from_call, clock()) == latest.msg_id
    assert heard.note(message(0), clock() - timedelta(seconds=1)), "the earliest was let go"
