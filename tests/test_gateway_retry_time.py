"""The gateway's retry of a passed message waits until the addressee's ack has had its chance on HF.

Seen on GitHub's real modems: the addressee's channel read busy long after the gateway's frame, its ack went
when the busy hold gave up, and the gateway's retry keyed in the same second; neither was heard, every time.
"""

import random
from datetime import timedelta

import pytest

from neoaprs import ax25
from neoaprs.aprsmessage import format_message
from neoaprs.busyhold import HoldBudget
from neoaprs.mercury import BUSY_FLOOR_SEC, BUSY_HOLD_MAX_SEC, FRAME_SEC
from neoaprs.radiospec import FM_ID, HF_ID
from neoaprs.services.passmessages import Relay
from neoaprs.services.passoffer import Offer, PairRow, offer_key
from neoaprs.services.passrows import ACK_LATEST_SEC, GATEWAY_RETRY_SEC
from neoaprs.txdoor import TxDoor
from tests.support.weather import T0, heard

STEP_SEC = 0.01


class Longest(random.Random):
    """Every draw at its longest."""

    def uniform(self, a: float, b: float) -> float:
        return max(a, b)


def ack_ends_at() -> float:
    """When the addressee's ack ends, counted from the start of the gateway's frame, with its channel read
    busy from the detector's lag on and never clear again."""
    hold, door = HoldBudget(), TxDoor[str](FRAME_SEC, True, Longest())
    hold.busy(True, BUSY_FLOOR_SEC - FRAME_SEC)
    now = FRAME_SEC  # the message is decoded as the gateway's frame ends
    hold.heard(now)
    door.put("ack", "ack", now)
    while door.take(now, hold.holds(now)) is None:
        now += STEP_SEC
    return now + FRAME_SEC


def test_the_addressees_ack_held_by_a_busy_channel_ends_before_the_gateways_earliest_retry() -> None:
    ends = ack_ends_at()
    assert ends <= ACK_LATEST_SEC + 2 * STEP_SEC
    assert ends < GATEWAY_RETRY_SEC, (
        f"the ack ends {ends:.1f} s after the pass began, the retry may key at {GATEWAY_RETRY_SEC:g} s"
    )


def relay_with_pass(waits: bool) -> tuple[Relay, Offer]:
    relay = Relay(lambda radio: None, lambda: None, lambda radio: None, lambda offer, now: None, random.Random(1))  # type: ignore[arg-type,return-value]
    packet = heard(b":" + format_message("OH2BB", "Moi", "01"), "OH2AA")
    frame = ax25.decode(packet.raw)
    offer = Offer(PairRow(FM_ID, HF_ID, ("OH2GW", 0)), frame, packet.raw, packet, offer_key(packet), frame.path_text)
    relay.remember(offer, T0, GATEWAY_RETRY_SEC, waits)
    return relay, offer


@pytest.mark.parametrize("door_sec", [0.0, 5.0, BUSY_HOLD_MAX_SEC + FRAME_SEC])
def test_the_retry_of_a_pass_that_waited_in_the_gateways_door_is_timed_from_when_it_left(door_sec: float) -> None:
    relay, offer = relay_with_pass(waits=True)
    left = T0 + timedelta(seconds=door_sec)
    assert relay.due(left + timedelta(seconds=GATEWAY_RETRY_SEC)) == [], "no retry while the pass waits"
    relay.left_door(HF_ID, offer.frame.info, left)
    assert relay.due(left + timedelta(seconds=ACK_LATEST_SEC)) == [], "the addressee's ack has its chance"
    [retry] = relay.due(left + timedelta(seconds=GATEWAY_RETRY_SEC))
    assert retry.kind == "retry" and retry.frame.info == offer.frame.info


def test_on_a_radio_with_no_door_the_retry_is_timed_from_the_pass() -> None:
    relay, _ = relay_with_pass(waits=False)
    assert len(relay.due(T0 + timedelta(seconds=GATEWAY_RETRY_SEC))) == 1
