"""The path of a packet the digipeater repeats: what its first unused hop asks of a Fill-in and of a
Wide digipeater, and the path it is sent with (docs/design-notes.md, "the digipeater")."""

import re
from dataclasses import dataclass, replace

from neoaprs import ax25
from neoaprs.policy import PATH_ENTRIES_MAX, WIDE_HOPS_MAX
from neoaprs.radiotypes.common import WIDE

FILL_IN_HOP = ("WIDE1", 1)
# WIDEn with n of 1 to 7, as Dire Wolf's WIDEn-N rule takes it; N is the SSID
_WIDE_N = re.compile(r"WIDE([1-7])")


@dataclass(frozen=True)
class Repeat:
    """The frame as we repeat it; `trapped` the hops its path asked for when it is sent on once and
    used up, else None."""

    frame: ax25.Frame
    trapped: int | None = None


def _put(path: tuple[ax25.Address, ...], at: int, *hops: ax25.Address) -> tuple[ax25.Address, ...]:
    return path[:at] + hops + path[at + 1 :]


def repeat_path(frame: ax25.Frame, ours: tuple[str, int], mode: str) -> Repeat | None:
    """Return the frame with the path we repeat it by, or None when its first unused hop asks
    nothing of a digipeater of this mode (`fillin`, `wide`). The path alone is looked at."""
    if not frame.is_ui:
        return None
    path = frame.path
    at = next((i for i, hop in enumerate(path) if not hop.repeated), None)
    if at is None:
        return None
    hop = path[at]
    used = ax25.Address(ours[0], ours[1], repeated=True)
    if (hop.call, hop.ssid) in (FILL_IN_HOP, ours):
        return Repeat(replace(frame, path=_put(path, at, used)))
    found = _WIDE_N.fullmatch(hop.call)
    if mode != WIDE or found is None or not 1 <= hop.ssid <= 7:
        return None
    n, left = int(found[1]), hop.ssid
    if n > WIDE_HOPS_MAX or left > n:
        return Repeat(replace(frame, path=_put(path, at, used)), trapped=max(n, left))
    if left == 1:
        return Repeat(replace(frame, path=_put(path, at, used)))
    down = replace(hop, ssid=left - 1)
    if len(path) >= PATH_ENTRIES_MAX:
        return Repeat(replace(frame, path=_put(path, at, down)))
    return Repeat(replace(frame, path=_put(path, at, used, down)))
