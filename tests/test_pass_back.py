"""The messages a pair passed lately: the ack of one answers it once, on the radio it was sent on,
within ten minutes."""

from datetime import datetime, timedelta

from neoaprs.services.passback import PASS_BACK_SEC, PASSED_KEEP_MAX, WAYS_KEEP_MAX, Passed, PassedMessages, Ways
from tests.support.clock import FixedClock


def passed(at: datetime, msg_id: str = "12", source: str = "OH3ABC-9", addressee: str = "OH2XYZ-1") -> Passed:
    return Passed(source, addressee, msg_id, heard_on=1, sent_on=2, at=at)


def test_the_ack_answers_the_message_once_and_a_second_copy_answers_nothing() -> None:
    clock = FixedClock()
    book = PassedMessages()
    note = passed(clock.now)
    book.note(note)
    clock.advance(30)
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, clock.now) == note
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, clock.now) is None


def test_another_id_another_pair_of_stations_and_the_radio_it_was_not_sent_on_answer_nothing() -> None:
    clock = FixedClock()
    book = PassedMessages()
    book.note(passed(clock.now))
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "13", 2, clock.now) is None
    assert book.answer("OH3ABC-9", "OH2XYZ-1", "12", 2, clock.now) is None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 1, clock.now) is None


def test_the_wrong_radio_does_not_use_the_entry_up() -> None:
    clock = FixedClock()
    book = PassedMessages()
    book.note(passed(clock.now))
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 1, clock.now) is None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, clock.now) is not None


def test_after_ten_minutes_the_ack_answers_nothing_and_before_it_does() -> None:
    clock = FixedClock()
    book = PassedMessages()
    book.note(passed(clock.now))
    book.note(passed(clock.now, msg_id="13"))
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, clock.now + timedelta(seconds=PASS_BACK_SEC - 1)) is not None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "13", 2, clock.now + timedelta(seconds=PASS_BACK_SEC)) is None


def test_calls_are_compared_as_message_same_call_does() -> None:
    clock = FixedClock()
    book = PassedMessages()
    book.note(passed(clock.now, source="oh3abc-9", addressee="OH2XYZ-0"))
    assert book.answer("OH2XYZ", "OH3ABC-9", "12", 2, clock.now) is not None


def test_the_oldest_messages_go_first_when_too_many_are_kept() -> None:
    clock = FixedClock()
    book = PassedMessages()
    for n in range(PASSED_KEEP_MAX + 1):
        book.note(passed(clock.now, msg_id=str(n)))
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "0", 2, clock.now) is None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "1", 2, clock.now) is not None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", str(PASSED_KEEP_MAX), 2, clock.now) is not None


# ---- the way a station's passed packet came


def test_a_way_is_found_for_the_station_and_the_direction_it_crossed_within_ten_minutes() -> None:
    clock = FixedClock()
    ways = Ways()
    ways.note("oh2dpn", 1, 2, ("OH2RDK-7", "OH2RCH-2"), clock.now)
    assert ways.way("OH2DPN-0", 1, 2, clock.now + timedelta(seconds=PASS_BACK_SEC - 1)) == ("OH2RDK-7", "OH2RCH-2")
    assert ways.way("OH2DPN", 2, 1, clock.now) is None, "the other direction"
    assert ways.way("OH2DPN-1", 1, 2, clock.now) is None
    assert ways.way("OH2DPN", 1, 2, clock.now + timedelta(seconds=PASS_BACK_SEC)) is None
    assert ways.way("OH2DPN", 1, 2, clock.now) is None, "an old way is dropped when it is looked for"


def test_a_later_crossing_replaces_the_way_and_the_oldest_ways_go_first_when_too_many_are_kept() -> None:
    clock = FixedClock()
    ways = Ways()
    ways.note("OH2DPN", 1, 2, ("OH2RCH-2",), clock.now)
    for n in range(WAYS_KEEP_MAX - 1):
        ways.note(f"OH3A{n}", 1, 2, (), clock.now)
    ways.note("OH2DPN", 1, 2, ("OH2RCH-3",), clock.now)
    ways.note("OH3NEW", 1, 2, (), clock.now)
    assert ways.way("OH2DPN", 1, 2, clock.now) == ("OH2RCH-3",), "noted again, it is the newest"
    assert ways.way("OH3A0", 1, 2, clock.now) is None and ways.way("OH3A1", 1, 2, clock.now) == ()
    assert len(ways) == WAYS_KEEP_MAX
