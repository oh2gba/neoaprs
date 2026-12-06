"""Rules for passing a packet between two radios of the station when its path asks for it."""

from collections.abc import Collection, Sequence
from dataclasses import replace

from neoaprs import ax25
from neoaprs.bulletin import board_slot
from neoaprs.callsign import CallsignError, format_call, is_amateur_call, parse_call
from neoaprs.message import is_query, is_telemetry_definition, same_call
from neoaprs.packet import Message, Packet
from neoaprs.radiotype import Limits
from neoaprs.route import INTERNET_MARKERS, NO_GATE_MARKERS, is_marker, parse_alias, used_path

# The hop after a gateway's call when the station reached it through a digipeater.
REPLY_WIDE = "WIDE2-1"


def spliced(raw: bytes, heard: ax25.Frame, frame: ax25.Frame) -> bytes:
    start = 2 * ax25.ADDRESS_LEN
    return raw[:start] + ax25.encode_path(frame.path) + raw[start + ax25.ADDRESS_LEN * len(heard.path) :]


def first_unused(frame: ax25.Frame) -> int | None:
    return next((i for i, hop in enumerate(frame.path) if not hop.repeated), None)


def pass_at(frame: ax25.Frame, call: tuple[str, int]) -> int | None:
    """Return where `call` is a hop still unused in the frame's path, the first such; None if it is none."""
    start = first_unused(frame)
    if start is None:
        return None
    return next((i for i, hop in enumerate(frame.path[start:], start) if (hop.call, hop.ssid) == call), None)


def cross(
    frame: ax25.Frame, call: tuple[str, int], ours: Collection[tuple[str, int]], repeated_by_us: bool = False
) -> ax25.Frame | None:
    """Return the frame as it goes out on the other radio of the gateway with call `call`, or None.

    The call must be a hop still unused; it and the hops before it are marked used and nothing else
    changes. A frame that shows the call used already does not cross, unless our digipeater has just
    put it there."""
    if not frame.is_ui or (frame.source.call, frame.source.ssid) in ours:
        return None
    path = frame.path
    used = not repeated_by_us and any(hop.repeated and (hop.call, hop.ssid) == call for hop in path)
    if used or any(hop.call in INTERNET_MARKERS for hop in path):
        return None
    at = pass_at(frame, call)
    if at is None:
        return None
    return replace(frame, path=tuple(replace(hop, repeated=True) for hop in path[: at + 1]) + path[at + 1 :])


def not_to_pass(packet: Packet, ours: Collection[str], onto_slow: bool) -> bool:
    """Return whether the packet is never passed: third-party, queries, messages to `ours`; a directed
    query not onto a slow radio either, whose channel the answers would hold."""
    if packet.third_party is not None or packet.info.startswith(b"?"):
        return True
    decoded = packet.decoded
    if not isinstance(decoded, Message):
        return False
    if any(same_call(decoded.addressee, call) for call in ours):
        return True
    asks = decoded.ack_id is None and decoded.rej_id is None and is_query(decoded.text)
    return asks and onto_slow


def answered_id(packet: Packet) -> str | None:
    """Return the message id an ack or rej answers; None for any other packet."""
    decoded = packet.decoded
    if not isinstance(decoded, Message):
        return None
    return decoded.ack_id if decoded.ack_id is not None else decoded.rej_id


def message_id(packet: Packet) -> str | None:
    """Return the id of a message an ack can answer, else None."""
    decoded = packet.decoded
    if not isinstance(decoded, Message) or not decoded.msg_id or not decoded.text:
        return None
    if decoded.ack_id is not None or decoded.rej_id is not None:
        return None
    if board_slot(decoded.addressee) is not None or is_telemetry_definition(decoded.text):
        return None
    return decoded.msg_id


def slow_channel(limits: Limits) -> bool:
    """Return whether a frame onto the radio holds its shared channel for seconds (HF, LoRa)."""
    return limits.retry_jitter_sec > 0


def _is_call(hop: str) -> bool:
    """Return whether the hop is an amateur call; an alias, a marker or a word of old paths (CITY, SGATE) is not."""
    if parse_alias(hop) is not None or is_marker(hop):
        return False
    try:
        base, _ = parse_call(hop)
    except CallsignError:
        return False
    return is_amateur_call(base)


def _is_digipeater(hop: str, ours: Collection[str]) -> bool:
    """Return whether the hop names one digipeater: a call, with or without an SSID, that is none of ours."""
    return _is_call(hop) and not any(same_call(hop, call) for call in ours)


def way_back(came: Sequence[str], ours: Collection[str], to: str, sender: str = "") -> tuple[str, ...]:
    """Return the hops a packet came by (the sender's end first) in reverse order, to station `to`.

    `to`, the `sender` and a digipeater already on the way are left out. From the first hop that names
    no digipeater on, WIDE2-1 stands for the rest."""
    back: list[str] = []
    for hop in reversed(came):
        if same_call(hop, to) or (sender and same_call(hop, sender)) or any(same_call(hop, seen) for seen in back):
            continue
        if not _is_digipeater(hop, ours):
            return (*back, REPLY_WIDE)
        back.append(hop)
    return tuple(back)


def reply_path(last_path: Sequence[str], ours: Collection[str], to: str) -> tuple[str, ...]:
    """Return the path of our message or ack to station `to` on a Mercury radio by its gateway, or ().

    The gateway (the last used hop) first, then the way the packet came to it, in reverse."""
    used = [hop[:-1] for hop in used_path(tuple(last_path)) if hop.endswith("*") and not is_marker(hop)]
    if not used or not _is_call(used[-1]) or any(same_call(used[-1], call) for call in (*ours, to)):
        return ()
    gateway = used[-1]
    path = (gateway, *way_back(used[:-1], ours, to))
    # one address is left for RFONLY
    return path if len(path) < ax25.MAX_PATH else (gateway, REPLY_WIDE)


def shortened(path: Sequence[str]) -> tuple[str, ...] | None:
    """Return the gateway and WIDE2-1 (markers kept) for a reply path of more than two hops, else None."""
    hops = [hop for hop in path if not is_marker(hop)]
    if len(hops) <= 2:
        return None
    return (hops[0], REPLY_WIDE, *(hop for hop in path if is_marker(hop)))


def came_by(frame: ax25.Frame) -> tuple[str, ...]:
    """Return the used hops before the frame's first unused one."""
    at = first_unused(frame)
    return tuple(format_call(hop.call, hop.ssid) for hop in frame.path[:at])


def retraced(frame: ax25.Frame, came: Sequence[str], ours: Collection[str], to: str) -> ax25.Frame | None:
    """Return the frame to station `to` with its unused hops, when none is a call, replaced by the way
    back of `came`.

    Markers stay after it. None where a call is named, or the path would be too long."""
    at = max((i for i, hop in enumerate(frame.path) if hop.repeated), default=-1)
    rest = [format_call(hop.call, hop.ssid) for hop in frame.path[at + 1 :]]
    if any(not is_marker(hop) and parse_alias(hop) is None for hop in rest):
        return None
    sender = format_call(frame.source.call, frame.source.ssid)
    hops = (*way_back(came, ours, to, sender), *(hop for hop in rest if is_marker(hop)))
    if at + 1 + len(hops) > ax25.MAX_PATH:
        return None
    return replace(frame, path=frame.path[: at + 1] + tuple(ax25.Address.parse(hop) for hop in hops))


def rest_of(frame: ax25.Frame) -> tuple[ax25.Address, ...]:
    """Return the hops after the frame's last used one."""
    at = max((i for i, hop in enumerate(frame.path) if hop.repeated), default=-1)
    return frame.path[at + 1 :]


def with_rest(frame: ax25.Frame, rest: Sequence[ax25.Address]) -> ax25.Frame:
    """Return the frame with `rest` after its last used hop; as it is where the path would be too long."""
    at = max((i for i, hop in enumerate(frame.path) if hop.repeated), default=-1)
    if at + 1 + len(rest) > ax25.MAX_PATH:
        return frame
    return replace(frame, path=frame.path[: at + 1] + tuple(rest))


def back_path(path: Sequence[ax25.Address], call: tuple[str, int]) -> tuple[ax25.Address, ...]:
    """Return the used hops, the call used, and RFONLY or NOGATE of the path as they were."""
    marks = (hop for hop in path if not hop.repeated and hop.call in NO_GATE_MARKERS)
    return (*(hop for hop in path if hop.repeated), ax25.Address(call[0], call[1], repeated=True), *marks)


def nothing_after(frame: ax25.Frame) -> bool:
    """Return whether no hop but a marker follows the frame's last used hop."""
    return all(is_marker(format_call(hop.call, hop.ssid)) for hop in rest_of(frame))


def marks_after(frame: ax25.Frame, rest: Sequence[ax25.Address]) -> tuple[ax25.Address, ...]:
    """Return `rest` with the markers after the frame's last used hop that it lacks put last."""
    have = {(hop.call, hop.ssid) for hop in rest}
    return (*rest, *(hop for hop in rest_of(frame) if hop.call in NO_GATE_MARKERS and (hop.call, hop.ssid) not in have))
