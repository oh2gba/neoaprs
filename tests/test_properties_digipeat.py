"""Property of the fill-in rule: repeat() gives None or a frame as long as the one heard whose path
differs in exactly one hop, and repeating that frame again gives None.
"""

from hypothesis import given, strategies as st

from neoaprs.ax25 import Address, Frame, encode
from neoaprs.crossrule import spliced
from neoaprs.services.digipeater import repeat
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


@given(heard())
def test_a_repeat_is_none_or_as_long_with_one_hop_changed_and_is_never_repeated_again(frame: Frame) -> None:
    out = repeat(frame, OURS)
    if out is None:
        return
    assert len(out.path) == len(frame.path)
    assert sum(a != b for a, b in zip(frame.path, out.path, strict=True)) == 1
    assert (out.source, out.destination, out.info, out.control, out.pid) == (
        frame.source,
        frame.destination,
        frame.info,
        frame.control,
        frame.pid,
    )
    raw = encode(frame)
    assert len(spliced(raw, frame, out)) == len(raw)
    assert repeat(out, OURS) is None
