"""The path of a message, ack or answer to a station: the learned route and the wide path (design-notes, "One
rule for the path"). Pure code."""

from collections.abc import Hashable, Sequence
from datetime import datetime, timedelta

from neoaprs import ax25
from neoaprs.route import NO_GATE_MARKERS, UNKNOWN, Deliveries, is_alias, is_marker

LEARNED_WINDOW_MIN = 60
# The path an attempt by way of a hop goes on a Mercury radio after that hop.
MERCURY_WIDE = "WIDE2-2"
# The attempts of a message that take the learned route; the later ones take the wide path.
LEARNED_ATTEMPTS = 2
# Copies of one packet (a digipeater's repeat, a slow radio's after its random pause) come within this.
COPY_SEC = 60.0


def marks(path: Sequence[str]) -> tuple[str, ...]:
    """Return RFONLY and NOGATE of the path, in order."""
    return tuple(hop for hop in path if hop.rstrip("*") in NO_GATE_MARKERS)


def bare(path: Sequence[str]) -> tuple[str, ...]:
    """Return the path without RFONLY and NOGATE."""
    return tuple(hop for hop in path if hop.rstrip("*") not in NO_GATE_MARKERS)


def with_marks(path: Sequence[str], added: Sequence[str]) -> tuple[str, ...]:
    """Return the path with the marks of `added` it lacks put last."""
    return (*path, *(mark for mark in added if mark not in path))


def turned(hops: Sequence[str]) -> tuple[str, ...] | None:
    """Return the route turned round, the way back; None where a hop names no digipeater.

    An alias used right after a named hop is that digipeater's own mark and is left out."""
    named: list[str] = []
    for i, hop in enumerate(hops):
        if hop == UNKNOWN:
            if i == 0 or hops[i - 1] == UNKNOWN:
                return None
            continue
        if is_marker(hop):
            return None
        named.append(hop)
    if not named or len(named) >= ax25.MAX_PATH:
        return None
    return tuple(reversed(named))


def _packets(arrivals: Sequence[tuple[datetime, tuple[str, ...], Hashable]]) -> list[tuple[datetime, tuple[str, ...]]]:
    """Return one route per packet: its copies (one key within COPY_SEC) count as one, direct if any came direct, else by
    the first copy's route."""
    packets: list[tuple[datetime, tuple[str, ...], Hashable]] = []
    for at, hops, key in sorted(arrivals, key=lambda item: item[0]):
        first = next(
            (
                i
                for i, p in enumerate(packets)
                if key is not None and p[2] == key and (at - p[0]).total_seconds() <= COPY_SEC
            ),
            None,
        )
        if first is None:
            packets.append((at, hops, key))
        elif not hops:
            packets[first] = (packets[first][0], (), key)
    return [(at, hops) for at, hops, _ in packets]


def heard_route(deliveries: Deliveries | None, now: datetime) -> tuple[str, ...] | None:
    """Return the way back by which the station's packets come on one radio: () when most of those of the last
    hour came direct, else the latest route turned round; None when nothing usable was heard."""
    if deliveries is None:
        return None
    since = now - timedelta(minutes=LEARNED_WINDOW_MIN)
    recent = _packets([a for a in deliveries.arrivals if since <= a[0] <= now])
    if not recent:
        recent = [(kept[-1], hops) for hops, kept in deliveries.times.items() if kept and kept[-1] <= now]
    if not recent:
        return None
    if 2 * sum(1 for _, hops in recent if not hops) > len(recent):
        return ()
    for _, hops in sorted(recent, key=lambda item: item[0], reverse=True):
        if hops and (back := turned(hops)) is not None:
            return back
    return None


def wide_path(radio_path: Sequence[str], learned: Sequence[str] | None, mercury: bool) -> tuple[str, ...]:
    """Return the path of the later attempts: the radio's, joined on a Packet radio by the hop that first carried
    the station's packets; on a Mercury radio the gateway and WIDE2-2, or the radio's where the route names none."""
    route = bare(learned or ())
    if not route:
        return tuple(radio_path)
    if mercury:
        if is_alias(route[0]):
            return tuple(radio_path)
        return (route[0], MERCURY_WIDE, *marks(radio_path))
    first = route[-1]
    hops = bare(radio_path)
    if first in hops or len(hops) + 1 + len(marks(radio_path)) > ax25.MAX_PATH:
        return tuple(radio_path)
    return (*hops, first, *marks(radio_path))
