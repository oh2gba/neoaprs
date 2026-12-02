"""The messages the gateway passed lately: the ack of one answers it once, on the radio it was sent on,
within ten minutes; the ack that went back, kept for a further copy; the way each answer's first copy went."""

from datetime import datetime, timedelta

from neoaprs import ax25
from neoaprs.packet import Message
from neoaprs.services.passback import (
    PASS_BACK_SEC,
    PASSED_KEEP_MAX,
    WAYS_KEEP_MAX,
    Answer,
    Answers,
    Passed,
    PassedMessages,
    Turn,
    Turns,
    Ways,
    turn_of,
)
from tests.support.clock import FixedClock


def passed(at: datetime, msg_id: str = "12", source: str = "OH3ABC-9", addressee: str = "OH2XYZ-1") -> Passed:
    return Passed(source, addressee, msg_id, heard_on=1, sent_on=2, at=at, text="hi")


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


# ---- the way the first copy of an answer passed back went


def ack(addressee: str, id: str) -> Message:
    return Message(addressee, "", ack_id=id)


def key(source: str, message: Message) -> Turn:
    turn = turn_of(source, message)
    assert turn is not None
    return turn


def msg(id: str) -> Turn:
    return key("HG7WHD", Message("OH2DPN", "Moi", id))


WAY = (ax25.Address("OH2RCH", 2), ax25.Address("OH2RDK", 7))
WIDE = (ax25.Address("WIDE2", 1),)


def test_the_way_the_first_copy_went_is_kept_ten_minutes_for_the_same_message_only() -> None:
    clock = FixedClock()
    turns = Turns()
    turn = key("hg7whd", ack("OH2DPN-0", "BX"))
    assert turn == key("HG7WHD", ack("OH2DPN", "BX"))
    assert turns.rest(turn, clock.now) is None, "never passed"
    turns.note(turn, WAY, 1, clock.now)
    assert turns.rest(turn, clock.now + timedelta(seconds=PASS_BACK_SEC - 1)) == WAY
    for other in (
        Message("OH2DPN", "Moi", "BX"),
        Message("OH2DPN", "", rej_id="BX"),
        ack("OH2DPN", "BY"),
        ack("OH2DPN-1", "BX"),
    ):
        assert turns.rest(key("HG7WHD", other), clock.now) is None, other
    assert turns.rest(key("OH2DPN", ack("HG7WHD", "BX")), clock.now) is None
    turns.note(turn, WIDE, 1, clock.now)
    assert turns.rest(turn, clock.now) == WAY, "a later copy does not change the way"
    assert turns.rest(turn, clock.now, since=lambda radio: clock.now + timedelta(seconds=1)) is None, (
        "its radio left the band"
    )
    turns.note(turn, WAY, 1, clock.now)
    assert turns.rest(turn, clock.now + timedelta(seconds=PASS_BACK_SEC)) is None
    assert len(turns) == 0, "an old entry is dropped when it is looked for"


def test_the_oldest_ways_go_first_when_too_many_are_kept() -> None:
    clock = FixedClock()
    turns = Turns()
    for n in ("0", *(str(n) for n in range(1, WAYS_KEEP_MAX)), "new"):
        turns.note(msg(n), WAY, 1, clock.now)
    assert len(turns) == WAYS_KEEP_MAX
    assert turns.rest(msg("0"), clock.now) is None and turns.rest(msg("1"), clock.now) == WAY


# ---- the ack that went back, given again


def answer(at: datetime, sent_on: int = 1) -> Answer:
    frame = ax25.Frame(ax25.Address("APZNEO"), ax25.Address("OH2XYZ", 1), (), info=b":OH3ABC-9 :ack12")
    return Answer(sent_on, frame, ax25.encode(frame), None, "", at, "hi")  # type: ignore[arg-type]


def test_the_ack_of_a_message_is_kept_ten_minutes_for_a_copy_heard_on_the_radio_the_message_came_on() -> None:
    clock = FixedClock()
    answers = Answers()
    kept = answer(clock.now)
    answers.note("OH3ABC-9", "OH2XYZ-1", "12", kept)
    assert answers.of("oh3abc-9", "OH2XYZ-1", "12", "hi", 1, clock.now) == kept
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "12", "hi", 1, clock.now) == kept, "for every copy"
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "12", "hi", 2, clock.now) is None, "another radio"
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "13", "hi", 1, clock.now) is None, "another message"
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "12", "other", 1, clock.now) is None, "another text with the id"
    assert answers.of("OH2XYZ-1", "OH3ABC-9", "12", "hi", 1, clock.now) is None, "the other way"
    assert (
        answers.of("OH3ABC-9", "OH2XYZ-1", "12", "hi", 1, clock.now, lambda radio: clock.now + timedelta(seconds=1))
        is None
    )
    answers.note("OH3ABC-9", "OH2XYZ-1", "12", kept)
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "12", "hi", 1, clock.now + timedelta(seconds=PASS_BACK_SEC)) is None
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "12", "hi", 1, clock.now) is None, (
        "an old entry is dropped when looked for"
    )


def test_at_most_so_many_acks_are_kept_the_oldest_go_first() -> None:
    clock = FixedClock()
    answers = Answers()
    for n in range(PASSED_KEEP_MAX + 1):
        answers.note("OH3ABC-9", "OH2XYZ-1", str(n), answer(clock.now))
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "0", "hi", 1, clock.now) is None
    assert answers.of("OH3ABC-9", "OH2XYZ-1", "1", "hi", 1, clock.now) is not None


def test_a_message_without_an_id_has_no_turn() -> None:
    assert turn_of("HG7WHD", Message("OH2DPN", "Moi", None)) is None
    assert turn_of("HG7WHD", Message("OH2DPN", "Moi", "")) is None


def test_an_entry_not_taken_stays_until_it_is_forgotten_and_forgetting_it_again_is_nothing() -> None:
    clock = FixedClock()
    book = PassedMessages()
    note = passed(clock.now)
    book.note(note)
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, clock.now, take=False) == note
    book.forget(passed(clock.now, source="oh3abc-9"))
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "12", 2, clock.now) is None
    book.forget(note)


def test_a_message_passed_again_is_the_newest() -> None:
    clock = FixedClock()
    book = PassedMessages()
    book.note(passed(clock.now, msg_id="0"))
    for n in range(1, PASSED_KEEP_MAX):
        book.note(passed(clock.now, msg_id=str(n)))
    book.note(passed(clock.now, msg_id="0"))
    book.note(passed(clock.now, msg_id="new"))
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "0", 2, clock.now) is not None
    assert book.answer("OH2XYZ-1", "OH3ABC-9", "1", 2, clock.now) is None
