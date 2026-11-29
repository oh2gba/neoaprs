"""What the digipeater and the gateways tell of each packet they dealt with: a row of the repeating
log (digilog.py) with the reason as a code, and one INFO line of the program's log in plain words."""

import logging
from collections.abc import Callable
from datetime import datetime

from neoaprs.digilog import DigiLog
from neoaprs.packet import Packet
from neoaprs.radiotype import RadioId
from neoaprs.services.passlimits import BURST_MAX, BURST_WINDOW_SEC
from neoaprs.services.repeatfilter import Held, what_of

log = logging.getLogger("neoaprs.digipeater")

WHAT_WORDS = {
    "position": "position",
    "weather": "weather report",
    "status": "status",
    "telemetry": "telemetry",
    "object": "object",
    "item": "item",
    "message": "message",
    "ack": "ack",
    "reject": "reject",
    "bulletin": "bulletin",
    "query": "query",
    "other": "packet",
    "unreadable": "packet",
}
FIXED_WORDS = {
    "internet": "it came from the Internet",
    "unreadable": "it could not be read",
    "query": "a query is answered by the station that hears it, not passed",
    "for_us": "it is a message to this station",
    "budget": "the radio sent again the most frames it sends again in 5 minutes",
    "repeats": "the radio repeated the most frames it repeats in 5 minutes",
    "share": "the station's share of messages or acks in 5 minutes went out",
    "floor": "a packet of the station that is no message went out within the radio's floor",
    "burst": f"the radio sent again the most it sends in a burst ({BURST_MAX} in {BURST_WINDOW_SEC:g} s)",
    "busy": "the radio was keyed or busy for too long, or another frame waits for it",
    "displaced": "a gateway's frame took its place",
    "heard_again": "another station's copy was heard first",
}


def _ago(minutes: object) -> str:
    return "under a minute ago" if minutes == 0 else f"{minutes} min ago"


def held_words(why: Held) -> str:
    """Return the reason in the English of the log."""
    p = why.values()
    match why.code:
        case "duplicate":
            return f"the same packet was on the air {p['sec']} s ago"
        case "position_soon":
            return f"its last position went on {_ago(p['min'])} ({p['every']} min between positions)"
        case "position_still":
            return (
                f"it has not moved {p['m']} m and its last position went on {_ago(p['min'])}"
                f" ({p['every']} min for a station that stands still)"
            )
        case "kind_soon":
            kind = WHAT_WORDS.get(str(p["kind"]), str(p["kind"]))
            return f"its last {kind} went on {_ago(p['min'])} ({p['every']} min between them)"
        case "station_full":
            return f"{p['call']} has had its share for now"
        case "too_long":
            return f"it is too long for the radio: {p['bytes']} bytes, the radio carries {p['most']}"
    return FIXED_WORDS[why.code]


def trapped_words(hops: int) -> str:
    return f"its path asked for {hops} hops: sent on once, the rest used up"


class RepeatTeller:
    """Writes the repeating log and the log lines; `name` gives a radio's name for the log."""

    def __init__(self, ring: DigiLog, name: Callable[[RadioId], str]) -> None:
        self.ring = ring
        self._name = name

    def repeated(
        self, now: datetime, radio: RadioId, packet: Packet, was: str, path: str, trapped: int | None = None
    ) -> None:
        if not packet.on_air:
            return
        tail = "" if trapped is None else f"; {trapped_words(trapped)}"
        log.info("digipeated %s>%s: the path %s is sent as %s%s", packet.source, packet.destination, was, path, tail)
        params = () if trapped is None else (("hops", trapped),)
        self.ring.add(
            now,
            "repeated",
            radio,
            radio,
            packet.source,
            was,
            path,
            what=what_of(packet)[0],
            reason=None if trapped is None else "trapped",
            params=params,
        )

    def passed(
        self, now: datetime, heard_on: RadioId, sent_on: RadioId, gateway: str, packet: Packet, was: str, path: str
    ) -> None:
        if not packet.on_air:
            return
        log.info(
            "passed %s>%s by the gateway %s from %s to %s: the path %s is sent as %s",
            packet.source,
            packet.destination,
            gateway,
            self._name(heard_on),
            self._name(sent_on),
            was,
            path,
        )
        self.ring.add(
            now, "passed", heard_on, sent_on, packet.source, was, path, what=what_of(packet)[0], gateway=gateway
        )

    def filtered(
        self, now: datetime, heard_on: RadioId, sent_on: RadioId, gateway: str, packet: Packet, was: str, why: Held
    ) -> None:
        """A packet that asked for the digipeater of `sent_on` (`gateway` empty) or for a gateway, left unsent."""
        if not packet.on_air:
            return
        what = what_of(packet)[0]
        if gateway:
            where = f"not passed by the gateway {gateway} from {self._name(heard_on)} to {self._name(sent_on)}"
        else:
            where = f"not repeated on {self._name(sent_on)}"
        log.info("%s: %s's %s: %s", where, packet.source, WHAT_WORDS[what], held_words(why))
        self.ring.add(
            now,
            "filtered",
            heard_on,
            sent_on,
            packet.source,
            was,
            "",
            what=what,
            gateway=gateway,
            reason=why.code,
            params=why.params,
        )
