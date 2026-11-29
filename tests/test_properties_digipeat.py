"""Property of the digipeater's paths: repeat_path() gives None or the frame heard with only its path
changed, eight hops at most, the used hops kept and our call used or a hop counted down; what is
left to ask goes down with each repeat, so a packet dies after its hops, and a Fill-in's repeat
shows our call used.
"""

import re

from hypothesis import given, strategies as st

from neoaprs.ax25 import Address, Frame, encode
from neoaprs.crossrule import spliced
from neoaprs.services.repeatfilter import ours_already
from neoaprs.services.repeatpath import repeat_path
from tests.test_properties_ax25 import digipeaters, frames, plain_addresses

OURS = ("OH2GBA", 7)
# Hops the rule looks at, beside any address at all
NAMED = st.sampled_from(
    [
        Address("WIDE1", 1),
        Address("WIDE1", 1, repeated=True),
        Address(*OURS),
        Address(*OURS, repeated=True),
        Address("OH2GBA", 0),
        Address("WIDE2", 1),
        Address("WIDE2", 2),
        Address("WIDE3", 3),
        Address("WIDE4", 4),
        Address("WIDE2", 5),
        Address("WIDE1", 2),
        Address("WIDE2", 0),
        Address("TRACE2", 2),
        Address("TCPIP", 0),
        Address("OH2RCH", 2, repeated=True),
    ]
)


@st.composite
def heard(draw: st.DrawFn) -> Frame:
    frame = draw(frames())
    path = tuple(draw(st.lists(st.one_of(NAMED, digipeaters), max_size=8)))
    source = draw(st.one_of(plain_addresses, st.just(Address(*OURS))))
    return Frame(frame.destination, source, path, frame.control, frame.pid, frame.info)


def left(frame: Frame) -> int:
    """What the path still asks: one for each unused hop, N for an unused WIDEn-N."""
    return sum(hop.ssid if re.fullmatch(r"WIDE[1-7]", hop.call) else 1 for hop in frame.path if not hop.repeated)


@given(heard(), st.sampled_from(["fillin", "wide"]))
def test_a_repeat_changes_only_the_path_keeps_the_used_hops_and_asks_less(frame: Frame, mode: str) -> None:
    found = repeat_path(frame, OURS, mode)
    if found is None:
        return
    out = found.frame
    assert (out.source, out.destination, out.info, out.control, out.pid) == (
        frame.source,
        frame.destination,
        frame.info,
        frame.control,
        frame.pid,
    )
    assert len(frame.path) <= len(out.path) <= max(len(frame.path), 8)
    at = next(i for i, hop in enumerate(frame.path) if not hop.repeated)
    assert out.path[:at] == frame.path[:at], "the hops used before stay as they were"
    assert left(out) < left(frame), "each repeat asks for less: the packet dies after its hops"
    assert ours_already(out, {OURS}) or len(out.path) == 8, "our call is used, unless the path is full"
    raw = encode(frame)
    assert len(spliced(raw, frame, out)) == len(raw) + 7 * (len(out.path) - len(frame.path))
    if mode == "fillin":
        assert len(out.path) == len(frame.path) and ours_already(out, {OURS}), "never ours to repeat again"
