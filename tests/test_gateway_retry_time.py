"""The gateway's retry of a passed message waits until the addressee's ack has had its chance on HF.

Seen on GitHub's real modems: the addressee's channel read busy long after the gateway's frame, its ack went
when the busy hold gave up, and the gateway's retry keyed in the same second; neither was heard, every time.
"""

import random

from neoaprs.busyhold import HoldBudget
from neoaprs.mercury import BUSY_FLOOR_SEC, FRAME_SEC
from neoaprs.services.passrows import ACK_LATEST_SEC, GATEWAY_RETRY_SEC
from neoaprs.txdoor import TxDoor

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
