"""The radio a message of ours goes out on (neoaprs/messagerule.py), as a table: the operator's
choice while its radio is on, the radio of the station's latest message to us, the radios that heard
it direct, the radio heard most recently within six hours, and the fallbacks.
"""

from datetime import datetime, timedelta

import pytest

from neoaprs.clock import utc
from neoaprs.messagerule import REPLY_WINDOW_SEC, message_radio, stood_in
from neoaprs.policy import MESSAGE_RADIO_RECENT_HOURS
from neoaprs.radiospec import FM_ID, HF_ID, RadioHeard, RadioId, RadioSpec, unheard_radio

NOW = utc(2026, 11, 14, 18, 0)
FM2, LORA = 3, 4


def ago(hours: float) -> datetime:
    return NOW - timedelta(hours=hours)


MONITOR = 5


def radios(
    *off: RadioId, removed: tuple[RadioId, ...] = (), order: tuple[RadioId, ...] = (FM_ID, HF_ID, FM2, LORA)
) -> tuple[RadioSpec, ...]:
    """FM (1), HF (2), a second FM radio (3), a LoRa radio (4) and a monitor that only receives (5,
    where `order` names it), by position in `order`; those in `off` not enabled, those in `removed`
    removed."""
    kinds = {
        FM_ID: ("fm", "kiss"),
        HF_ID: ("hf", "mercury"),
        FM2: ("fm", "kiss"),
        LORA: ("lora", "dummy-lora"),
        MONITOR: ("fm", "tnc-text"),
    }
    return tuple(
        RadioSpec(
            id, kinds[id][0], kinds[id][1], "", id not in off, order.index(id) + 1, ago(100) if id in removed else None
        )
        for id in order
    )


def heard(**by: float | None) -> dict[RadioId, RadioHeard]:
    """What each radio heard, by name (fm, hf, fm2, lora): hours ago, or None for heard with no
    time."""
    ids = {"fm": FM_ID, "hf": HF_ID, "fm2": FM2, "lora": LORA}
    return {ids[name]: RadioHeard(3, None if hours is None else ago(hours)) for name, hours in by.items()}


def pick(choice: RadioId | None, seen: dict[RadioId, RadioHeard], specs: tuple[RadioSpec, ...]) -> RadioId | None:
    return message_radio(choice, seen, specs, NOW)


ALL = radios()
FM_HF = radios(FM2, LORA)

CASES = [
    # (what the case is, the choice, what was heard, the radios, the radio)
    ("the choice, while its radio is on", HF_ID, heard(fm=0.1), FM_HF, HF_ID),
    ("the choice of a radio that is off: the rule", HF_ID, heard(fm=0.1, hf=0.05), radios(HF_ID, LORA), FM_ID),
    ("the choice of a radio that is removed: the rule", FM2, heard(hf=1), radios(LORA, removed=(FM2,)), HF_ID),
    ("heard on HF alone", None, heard(hf=2), FM_HF, HF_ID),
    ("heard on FM alone", None, heard(fm=30), FM_HF, FM_ID),
    ("both within six hours: FM, a local kind, though HF heard it later", None, heard(fm=5.9, hf=0.01), FM_HF, FM_ID),
    ("FM over six hours ago, HF within: HF", None, heard(fm=MESSAGE_RADIO_RECENT_HOURS + 0.5, hf=1), FM_HF, HF_ID),
    ("neither within six hours: the radio heard last at all", None, heard(fm=9, hf=7), FM_HF, HF_ID),
    ("neither within six hours, FM later", None, heard(fm=7, hf=9), FM_HF, FM_ID),
    ("two local radios within the time: the one heard later", None, heard(fm=3, fm2=1, hf=0.1), radios(LORA), FM2),
    ("LoRa is a local kind too", None, heard(lora=2, hf=0.1), radios(FM_ID, FM2), LORA),
    (
        "at the same moment: a local kind first",
        None,
        {FM_ID: RadioHeard(1, ago(1)), HF_ID: RadioHeard(1, ago(1))},
        FM_HF,
        FM_ID,
    ),
    (
        "at the same moment over six hours ago, HF first by position: a local kind first",
        None,
        {FM_ID: RadioHeard(1, ago(8)), HF_ID: RadioHeard(1, ago(8))},
        radios(FM2, LORA, order=(HF_ID, FM_ID, FM2, LORA)),
        FM_ID,
    ),
    (
        "at the same moment on two FM radios: the first by position",
        None,
        heard(fm=1, fm2=1),
        radios(HF_ID, LORA, order=(FM2, FM_ID, HF_ID, LORA)),
        FM2,
    ),
    ("heard with no time: heard, but not lately", None, heard(fm=None, hf=8), FM_HF, HF_ID),
    ("heard on no radio with a time", None, heard(fm=None, hf=None), FM_HF, FM_ID),
    ("never heard: the first radio that can send, in the order of the boxes", None, {}, FM_HF, FM_ID),
    ("never heard, HF's box the first", None, {}, radios(FM2, LORA, order=(HF_ID, FM_ID, FM2, LORA)), HF_ID),
    (
        "never heard, the first box off: the next that is on",
        None,
        {},
        radios(HF_ID, order=(HF_ID, LORA, FM_ID, FM2)),
        LORA,
    ),
    (
        "never heard, the first box removed: the next that is on",
        None,
        {},
        radios(removed=(FM2,), order=(FM2, HF_ID, FM_ID, LORA)),
        HF_ID,
    ),
    (
        "never heard, the first box a monitor that only receives: the first that can send",
        None,
        {},
        radios(FM2, order=(MONITOR, LORA, FM_ID, HF_ID, FM2)),
        LORA,
    ),
    ("heard only on a radio that is off: as never heard", None, heard(hf=0.1), radios(HF_ID, LORA), FM_ID),
    ("one enabled radio: that one, whatever is chosen", HF_ID, heard(hf=0.1), radios(HF_ID, FM2, LORA), FM_ID),
    ("one enabled radio: that one, whatever heard the station", None, heard(fm=0.1), radios(FM_ID, FM2, LORA), HF_ID),
    ("no radio enabled: none", FM_ID, heard(fm=0.1), radios(FM_ID, HF_ID, FM2, LORA), None),
]


@pytest.mark.parametrize(("case", "choice", "seen", "specs", "expected"), CASES, ids=[case[0] for case in CASES])
def test_the_radio_of_a_message(
    case: str,
    choice: RadioId | None,
    seen: dict[RadioId, RadioHeard],
    specs: tuple[RadioSpec, ...],
    expected: RadioId | None,
) -> None:
    assert pick(choice, seen, specs) == expected, case


def test_the_radio_of_a_call_no_radio_heard_is_the_first_that_can_send_in_the_order_of_the_boxes() -> None:
    """`radiospec.unheard_radio`, which the daemon tells the page as `status.unheard_radio` (Route's
    "Automatic: NAME" before Send)."""
    boxes = radios(FM2, order=(MONITOR, LORA, FM_ID, HF_ID, FM2))
    assert unheard_radio(boxes) == LORA
    assert unheard_radio(radios(FM_ID, HF_ID, FM2, LORA)) is None and unheard_radio(()) is None, (
        "no radio that can send: none"
    )
    for specs in (ALL, FM_HF, boxes):
        assert pick(None, {}, specs) == unheard_radio(specs), "a call never heard, by the rule"


def test_the_six_hours_are_counted_from_now_to_the_minute() -> None:
    inside, outside = MESSAGE_RADIO_RECENT_HOURS - 1 / 60, MESSAGE_RADIO_RECENT_HOURS + 1 / 60
    assert pick(None, heard(fm=inside, hf=0.1), FM_HF) == FM_ID
    assert pick(None, heard(fm=outside, hf=0.1), FM_HF) == HF_ID
    six = NOW - timedelta(hours=MESSAGE_RADIO_RECENT_HOURS)
    assert pick(None, {FM_ID: RadioHeard(1, six), HF_ID: RadioHeard(1, ago(0.1))}, FM_HF) == FM_ID, (
        "heard six hours ago to the second: within"
    )
    assert (
        pick(None, {FM_ID: RadioHeard(1, six - timedelta(seconds=1)), HF_ID: RadioHeard(1, ago(0.1))}, FM_HF) == HF_ID
    ), "a second more: not"
    assert (
        pick(None, {FM_ID: RadioHeard(1, NOW + timedelta(minutes=5)), HF_ID: RadioHeard(1, ago(0.1))}, FM_HF) == FM_ID
    ), "a time after now (a clock that stepped back) is recent"


def test_today_two_radios_choose_as_before_while_the_station_was_heard_lately() -> None:
    """The station of FM and HF, heard within the time: what the two radios of before chose (FM
    unless heard on HF alone; the operator's choice; a station never heard on FM, the first box)."""
    for fm in (None, 0.5):
        for hf in (None, 0.2):
            seen = heard(**{name: hours for name, hours in (("fm", fm), ("hf", hf)) if hours is not None})
            before = HF_ID if hf is not None and fm is None else FM_ID
            assert pick(None, seen, FM_HF) == before, (fm, hf)
            assert pick(HF_ID, seen, FM_HF) == HF_ID and pick(FM_ID, seen, FM_HF) == FM_ID


STOOD_IN = [
    # (what the case is, the radio the message was given, the choice, what was heard, when the
    # station was first in the book, the radio stood in)
    ("HF given while FM, which heard the station, was off: a stand-in", HF_ID, None, heard(fm=1), ago(2), True),
    ("HF heard the station too: the rule's choice", HF_ID, None, heard(fm=1, hf=3), ago(4), False),
    ("Route names HF: the operator's choice", HF_ID, HF_ID, heard(fm=1), ago(2), False),
    ("Route names another radio: HF still stood in", HF_ID, FM2, heard(fm=1), ago(2), True),
    ("never heard by any radio: the first that can send, the rule's choice", HF_ID, None, {}, None, False),
    ("in the book from the internet alone: as never heard", HF_ID, None, {}, ago(2), False),
    (
        "first heard after the radio was given: the radio of a station never heard then",
        HF_ID,
        None,
        heard(fm=0.5),
        ago(0.5),
        False,
    ),
    ("first heard when the radio was given, to the second: heard by then", HF_ID, None, heard(fm=1), ago(1), True),
    ("heard on a radio of any kind: FM stood in for LoRa", FM_ID, None, heard(lora=3), ago(3), True),
    ("a count of 0 is not heard", HF_ID, None, {FM_ID: RadioHeard(0, ago(2))}, ago(2), False),
]


@pytest.mark.parametrize(
    ("case", "radio", "choice", "seen", "known", "expected"), STOOD_IN, ids=[case[0] for case in STOOD_IN]
)
def test_a_radio_that_only_stood_in_for_the_stations_own(
    case: str,
    radio: RadioId,
    choice: RadioId | None,
    seen: dict[RadioId, RadioHeard],
    known: datetime | None,
    expected: bool,
) -> None:
    """The radio a message was given an hour ago (messagerule.stood_in), from what each radio heard
    of the station and when the station was first in the book."""
    assert stood_in(radio, choice, seen, known, ago(1)) is expected, case


def direct(hours: float, relayed: float | None = None) -> RadioHeard:
    """Heard direct `hours` ago; last heard `relayed` hours ago by a copy that was not direct."""
    return RadioHeard(3, ago(hours if relayed is None else relayed), (), ago(hours))


def test_a_radio_that_heard_the_station_direct_comes_before_one_that_heard_it_later_through_others() -> None:
    """Tier 1 against tier 2: a radio with no direct hearing loses to one with any."""
    seen = {FM_ID: RadioHeard(3, ago(0.1), ("OH2RCH-2*",)), HF_ID: direct(0.2)}
    assert pick(None, seen, FM_HF) == HF_ID, "direct on Mercury beats a later relayed copy on Packet"
    assert pick(None, {FM_ID: RadioHeard(3, ago(0.1)), HF_ID: direct(8)}, FM_HF) == HF_ID, (
        "direct long ago is still direct: tier 1 is never left for tier 2"
    )


def test_among_the_radios_that_heard_it_direct_a_recent_local_one_comes_first_then_the_latest() -> None:
    assert pick(None, {FM_ID: direct(3), HF_ID: direct(0.5)}, FM_HF) == FM_ID, "local first within six hours"
    assert pick(None, {FM_ID: direct(7), HF_ID: direct(0.5)}, FM_HF) == HF_ID, "only Mercury recent"
    assert pick(None, {FM_ID: direct(9), HF_ID: direct(7)}, FM_HF) == HF_ID, "none recent: the latest direct one"
    assert pick(None, {FM_ID: direct(7, relayed=0.1), HF_ID: direct(0.5)}, FM_HF) == HF_ID, (
        "the time of the direct hearing counts, not of the last packet"
    )


def test_with_no_direct_hearing_the_rule_is_that_of_the_last_packet_and_with_no_hearing_the_first_sender() -> None:
    assert pick(None, {FM_ID: RadioHeard(3, ago(0.1)), HF_ID: RadioHeard(3, ago(0.05))}, FM_HF) == FM_ID
    assert pick(None, {FM_ID: RadioHeard(3, ago(7)), HF_ID: RadioHeard(3, ago(0.05))}, FM_HF) == HF_ID
    assert pick(None, {}, radios(FM2, LORA, order=(HF_ID, FM_ID, FM2, LORA))) == HF_ID, "tier 3: unheard_radio"


def test_a_reply_goes_on_the_radio_the_message_came_in_on_before_local_first_but_not_before_the_choice() -> None:
    seen = {FM_ID: direct(0.2), HF_ID: direct(0.3)}
    within = NOW - timedelta(seconds=REPLY_WINDOW_SEC)
    assert pick(None, seen, FM_HF) == FM_ID, "without a message: local first"
    assert message_radio(None, seen, FM_HF, NOW, (HF_ID, within)) == HF_ID, "the reply window beats local first"
    assert message_radio(FM_ID, seen, FM_HF, NOW, (HF_ID, within)) == FM_ID, "the operator's choice beats it"
    assert message_radio(None, seen, radios(HF_ID), NOW, (HF_ID, within)) == FM_ID, (
        "a radio that is off is no reply radio"
    )


def test_outside_the_reply_window_the_message_radio_does_not_count() -> None:
    seen = {FM_ID: direct(0.2), HF_ID: direct(0.6)}
    late = NOW - timedelta(seconds=REPLY_WINDOW_SEC + 1)
    assert REPLY_WINDOW_SEC == 1800
    assert message_radio(None, seen, FM_HF, NOW, (HF_ID, late)) == FM_ID
    assert message_radio(None, {FM_ID: direct(0.2)}, FM_HF, NOW, (HF_ID, NOW)) == FM_ID, (
        "a radio that never heard it direct is no reply radio"
    )


def test_a_station_no_radio_heard_goes_on_the_radio_last_talked_on_if_it_can_send() -> None:
    heard = {FM_ID: RadioHeard(4, ago(1))}
    assert message_radio(None, {}, radios(), NOW, talked=HF_ID) == HF_ID
    assert message_radio(None, {}, radios(), NOW) == FM_ID == unheard_radio(radios())
    assert message_radio(None, {}, radios(HF_ID), NOW, talked=HF_ID) == FM_ID, "that radio is off"
    assert message_radio(None, {}, radios(order=(FM_ID, HF_ID, MONITOR)), NOW, talked=MONITOR) == FM_ID, (
        "a radio that only receives"
    )
    assert message_radio(FM2, {}, radios(), NOW, talked=HF_ID) == FM2, "the operator's choice comes first"
    assert message_radio(None, heard, radios(), NOW, talked=HF_ID) == FM_ID, "a radio hears it: that decides"
