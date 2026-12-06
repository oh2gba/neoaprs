"""The messages, acks and rejs of the gateway: the way back to an addressee, the ack of a passed message
sent back once and given again for a further copy, and the gateway's own retry of a message it passed."""

import logging
import random
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from neoaprs import ax25
from neoaprs.callsign import format_call
from neoaprs.crossrule import (
    REPLY_WIDE,
    answered_id,
    back_path,
    came_by,
    marks_after,
    message_id,
    nothing_after,
    rest_of,
    retraced,
    spliced,
    with_rest,
)
from neoaprs.packet import Message, Packet
from neoaprs.pairsetting import own_calls
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiotype import RadioId
from neoaprs.route import INTERNET_MARKERS, is_marker
from neoaprs.services.common import ConfigSource
from neoaprs.services.passback import Answer, Answers, Passed, PassedMessages, Since, Turns, Ways, turn_of
from neoaprs.services.passlimits import source_name
from neoaprs.services.passoffer import Offer, PairRow, calls_of, offer_key, rows_in_force
from neoaprs.services.radioset import RadioPick

log = logging.getLogger("neoaprs.digipeater")

RETRY_KEEP_MAX = 50  # the oldest go first
RouteTo = Callable[[str, RadioId], tuple[str, ...] | None]
Key = tuple[str, str, str]


@dataclass(frozen=True)
class Retry:
    offer: Offer
    due: datetime | None  # None: the pass waits in its radio's door; the clock starts when it leaves
    wait_sec: float = 0.0


def _old_reply(frame: ax25.Frame) -> bool:
    """Whether only WIDE2-1 and markers follow the gateway: the reply path of a station before 0.40, which
    left the way back to the gateway."""
    hops = [format_call(hop.call, hop.ssid) for hop in rest_of(frame)]
    return [hop for hop in hops if not is_marker(hop)] == [REPLY_WIDE]


def _turn(source: str, message: Message, msg_id: str) -> Key:
    return source_name(source), source_name(message.addressee), msg_id


class Relay:
    def __init__(
        self,
        radios: RadioPick,
        config: ConfigSource,
        since: Since,
        offer: Callable[[Offer, datetime], None],
        draws: random.Random,
    ) -> None:
        self._radios = radios
        self._config = config
        self._since = since
        self._send = offer
        self._draws = draws
        self.route_to: RouteTo = lambda call, radio: None
        self.passed = PassedMessages()
        self.ways = Ways()
        self.turns = Turns()
        self.answers = Answers()
        self._retries: dict[Key, Retry] = {}

    def again(self, row: PairRow, packet: Packet, fresh: bool, now: datetime) -> bool:
        """Send the ack or rej that went back for this message again in place of passing a copy of it,
        when the copy is no duplicate; return whether there was one."""
        decoded, msg_id = packet.decoded, message_id(packet)
        if msg_id is None or not isinstance(decoded, Message) or not packet.on_air:
            return False
        answer = self.answers.of(packet.source, decoded.addressee, msg_id, decoded.text, row.heard, now, self._since)
        if answer is None:
            return False
        if fresh:
            back = PairRow(row.sent, row.heard, row.call)
            again = Offer(back, answer.frame, answer.raw, answer.packet, offer_key(answer.packet), answer.was)
            # Digipeaters would drop it as a duplicate of the first within their time
            due = answer.at + timedelta(seconds=DIGI_DUPLICATE_SEC + 1) if rest_of(answer.frame) else None
            self._send(replace(again, kind="again", at=now, due=due), now)
        return True

    def way_back(
        self, row: PairRow, out: ax25.Frame, packet: Packet, own: Collection[str], now: datetime
    ) -> tuple[ax25.Frame, bool | None]:
        """Return the frame with the way back to its addressee when nothing but a marker follows the
        gateway's call, and whether it takes one (None: no way to choose).

        Every copy of a message, ack or rej goes the way its first copy went; else the way the
        addressee's packet came lately; else the route the station has heard the addressee by."""
        target, decoded = self._radios.get(row.sent), packet.decoded
        if target is None or not isinstance(decoded, Message) or not packet.on_air:
            return out, None
        if not (nothing_after(out) or _old_reply(out)):
            return out, None
        turn = turn_of(packet.source, decoded)
        if turn is not None and (rest := self.turns.rest(turn, now, self._since)) is not None:
            return with_rest(out, marks_after(out, rest)), True
        if (came := self.ways.way(decoded.addressee, row.sent, row.heard, now, self._since)) is not None:
            back = retraced(out, came, own, decoded.addressee)
            return (out, False) if back is None else (back, True)
        route = self.route_to(decoded.addressee, row.sent)
        if not route:
            return out, None
        try:
            hops = tuple(ax25.Address.parse(hop) for hop in route)
        except ax25.Ax25Error:
            return out, None
        routed = with_rest(out, marks_after(out, hops))
        return (routed, True) if routed is not out else (out, None)

    def back(self, heard_on: RadioId, heard: ax25.Frame, packet: Packet, now: datetime) -> None:
        """Send an ack or rej for a passed message back once to the radio it came from."""
        decoded, answered = packet.decoded, answered_id(packet)
        if not isinstance(decoded, Message) or answered is None or not packet.on_air:
            return
        # Not taken yet: only a copy that goes uses the entry up.
        passed = self.passed.answer(
            packet.source, decoded.addressee, answered, heard_on, now, take=False, since=self._since
        )
        if passed is None:
            return
        config = self._config()
        rows = rows_in_force(config, self._radios.senders())
        row = next((r for r in rows if (r.heard, r.sent) == (heard_on, passed.heard_on)), None)
        own = own_calls(config.station_call)
        if row is None or (heard.source.call, heard.source.ssid) in calls_of(own):
            return
        if any(
            hop.call in INTERNET_MARKERS or (hop.repeated and (hop.call, hop.ssid) == row.call) for hop in heard.path
        ):
            return
        path = back_path(heard.path, row.call)
        if len(path) > ax25.MAX_PATH:
            log.debug("the ack of %s is not passed back: its path would have %d hops", heard.source, len(path))
            return
        out, way = self.way_back(row, replace(heard, path=path), packet, own, now)
        # With no path the source carried the end-of-address mark, which must not stay.
        raw = spliced(packet.raw, heard, out) if heard.path else ax25.encode(out)
        self.passed.forget(passed)
        offer = Offer(
            row, out, raw, packet, offer_key(packet), heard.path_text, came_by(heard), way, answers=passed.text
        )
        self._send(offer, now)

    def remember(self, offer: Offer, now: datetime, retry_sec: float, waits: bool = False) -> None:
        """Keep the way the packet came, which way a message, ack or rej went, and a passed message for
        its ack and the gateway's retry; a passed ack or rej uses up the entry. `waits`: the pass may wait
        in its radio's door, and the retry's time counts from when it leaves (`left_door`)."""
        packet, decoded, row = offer.packet, offer.packet.decoded, offer.row
        self.ways.note(packet.source, row.heard, row.sent, offer.came, now)
        if isinstance(decoded, Message) and (turn := turn_of(packet.source, decoded)):
            self.turns.note(turn, rest_of(offer.frame), row.sent, now)
        if not isinstance(decoded, Message):
            return
        if (msg_id := message_id(packet)) is not None:
            self.passed.note(Passed(packet.source, decoded.addressee, msg_id, row.heard, row.sent, now, decoded.text))
            key = _turn(packet.source, decoded, msg_id)
            self._retries.pop(key, None)
            due = None if waits else now + timedelta(seconds=retry_sec)
            self._retries[key] = Retry(replace(offer, kind="retry"), due, retry_sec)
            while len(self._retries) > RETRY_KEEP_MAX:
                del self._retries[next(iter(self._retries))]
        elif (answered := answered_id(packet)) is not None:
            found = self.passed.answer(packet.source, decoded.addressee, answered, row.heard, now, since=self._since)
            text = found.text if found is not None else offer.answers
            if text is not None:
                answer = Answer(row.sent, offer.frame, offer.raw, packet, offer.was, now, text)
                self.answers.note(decoded.addressee, packet.source, answered, answer)

    def draw(self, base_sec: float, random_sec: float) -> float:
        return base_sec + self._draws.uniform(0.0, random_sec)

    def heard(self, packet: Packet, fresh: bool) -> bool:
        """Drop the retries a heard packet makes needless: any message, ack or rej from the addressee to
        the sender, or a further copy of the message from its sender that is no duplicate; return
        whether it was such a copy, which goes in place of the retry."""
        decoded = packet.decoded
        if not isinstance(decoded, Message) or not self._retries or not packet.on_air:
            return False
        source, addressee = source_name(packet.source), source_name(decoded.addressee)
        for key in [k for k in self._retries if k[:2] == (addressee, source)]:
            del self._retries[key]
        msg_id = message_id(packet)
        return fresh and msg_id is not None and self._retries.pop((source, addressee, msg_id), None) is not None

    def left_door(self, radio: RadioId, info: bytes, now: datetime) -> None:
        """A frame left the door of `radio`, written or not sent: the retry of that pass is timed from now."""
        for key, retry in self._retries.items():
            if retry.due is None and retry.offer.row.sent == radio and retry.offer.frame.info == info:
                self._retries[key] = replace(retry, due=now + timedelta(seconds=retry.wait_sec))
                return

    def due(self, now: datetime) -> list[Offer]:
        """Return and forget the retries due now."""
        found = [key for key, retry in self._retries.items() if retry.due is not None and retry.due <= now]
        return [self._retries.pop(key).offer for key in found]

    def drop(self) -> None:
        self._retries.clear()
