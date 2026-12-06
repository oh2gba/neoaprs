"""An older NeoAPRS on the Mercury radio drops a packed frame as damaged, without a fault, and still reads
every plain frame. The older reader is the one of master at f69cebe5 (0.36.0 and after): its ax25.py,
kiss.py and framedamage.py verbatim from `git show f69cebe5:neoaprs/<file>` in
tests/fixtures/master-f69cebe5, run in the order its Tnc._handle and tncmode.read_frame used them."""

import sys
import types
from pathlib import Path
from typing import Any

from hypothesis import given, strategies as st

from neoaprs import TOCALL, airpack, ax25
from neoaprs.airpack import Packed
from neoaprs.aprsmessage import format_ack, format_message
from tests.test_airpack import frames

OLD = Path(__file__).parent / "fixtures" / "master-f69cebe5"


def _old_modules() -> tuple[Any, Any, Any]:
    package = types.ModuleType("neoaprs_f69cebe5")
    package.__path__ = []
    sys.modules[package.__name__] = package
    loaded = {}
    for name in ("ax25", "kiss", "framedamage"):
        module = types.ModuleType(f"{package.__name__}.{name}")
        module.__package__ = package.__name__
        sys.modules[module.__name__] = module
        setattr(package, name, module)
        exec(
            compile((OLD / f"{name}.py.txt").read_text(encoding="utf-8"), f"{name}.py@f69cebe5", "exec"),
            module.__dict__,
        )
        loaded[name] = module
    return loaded["ax25"], loaded["kiss"], loaded["framedamage"]


OLD_AX25, OLD_KISS, OLD_DAMAGE = _old_modules()


def old_reader(payload: bytes) -> str | Any:
    """What the older Tnc made of a frame on the KISS line: "damaged", "rejected", or the frame."""
    (kiss_frame,) = OLD_KISS.KissDecoder().feed(OLD_KISS.encode(payload))
    if OLD_DAMAGE.damage(kiss_frame):
        return "damaged"
    try:
        frame = OLD_AX25.decode(kiss_frame.payload)
    except OLD_AX25.Ax25Error:
        return "rejected"
    return frame if frame.is_ui else "rejected"


@given(st.lists(frames(), min_size=1, max_size=2))
def test_an_older_neoaprs_drops_every_packed_frame_without_a_fault(packets: list[ax25.Frame]) -> None:
    try:
        data = airpack.pack([Packed(f) for f in packets])
    except airpack.PackError:
        return
    assert old_reader(data) in ("damaged", "rejected")


def test_an_older_neoaprs_still_reads_every_plain_frame_a_mercury_station_sends() -> None:
    path = tuple(ax25.Address.parse(p) for p in ("WIDE1-1", "WIDE2-1"))
    for info in (b":" + format_message("OH2XYZ", "Moi", "A1"), b":" + format_ack("OH2XYZ", "A1"), b">Listening"):
        frame = ax25.Frame(ax25.Address(TOCALL), ax25.Address("OH2GBA", 7), path, info=info)
        heard = old_reader(airpack.air_bytes([airpack.fit(ax25.encode(frame), frame, 123)]))  # type: ignore[list-item]
        assert not isinstance(heard, str) and heard.tnc2() == frame.tnc2()
