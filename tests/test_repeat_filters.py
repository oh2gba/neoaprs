"""The filters of the digipeater and the gateways (neoaprs/services/repeatfilter.py), each from both
sides on a held clock: what goes on and what is held, per radio sent on and per station; the
exemptions, the one rule the other way, the buckets, a bounded memory and a clock set back.
"""

import pytest

from neoaprs import ax25
from neoaprs.packet import Packet, duplicate_key
from neoaprs.policy import (
    REPEAT_BUCKET,
    REPEAT_BUCKET_EVERY_SEC,
    REPEAT_KIND_SEC,
    REPEAT_MESSAGE_BUCKET,
    REPEAT_POSITION_SEC,
    REPEAT_POSITION_SLOW_SEC,
    REPEAT_STILL_SEC,
)
from neoaprs.recent import Recent
from neoaprs.services.repeatfilter import Filters, duplicate, from_internet, held, repeated_since, what_of
from neoaprs.tncmode import packet_of
from tests.support.clock import FixedClock

HERE = b"!6010.20N/02456.40E-"
# about 185 m north of HERE (0.1' of latitude)
MOVED = b"!6010.30N/02456.40E-"
# about 55 m north (0.03')
NEAR = b"!6010.23N/02456.40E-"


def packet(info: bytes, source: str = "OH2XYZ", path: str = "WIDE1-1", clock: FixedClock | None = None) -> Packet:
    f = ax25.Frame(
        ax25.Address.parse("APRS"),
        ax25.Address.parse(source),
        tuple(ax25.Address.parse(p) for p in path.split(",") if p),
        info=info,
    )
    return packet_of("in", ax25.encode(f), f, (clock or FixedClock())(), radio_id=1)


def named(n: int) -> bytes:
    """A frame no time rule holds before another of its kind: an object of a name of its own."""
    return b";N%-8d*211500z6010.20N/02456.40E>" % n


class Bench:
    def __init__(self) -> None:
        self.clock = FixedClock()
        self.filters = Filters()

    def go(self, info: bytes, source: str = "OH2XYZ", radio: int = 1, slow: bool = False) -> object:
        """Check the packet; send it when nothing holds it; return the reason's code, or None."""
        p = packet(info, source, clock=self.clock)
        why = self.filters.check(radio, slow, p, self.clock())
        if why is None:
            self.filters.sent(radio, p, self.clock())
        return None if why is None else (why.code, why.values())

    def later(self, seconds: float) -> None:
        self.clock.advance(seconds)


@pytest.mark.parametrize(
    ("info", "what"),
    [
        (HERE, ("position", "")),
        (b"@291200z6010.20N/02456.40E_090/005g010t030", ("weather", "")),
        (b"_10090556c220s004g005t077", ("weather", "")),
        (b">QRV 145.500", ("status", "")),
        (b"T#001,1,2,3,4,5,00000000", ("telemetry", "")),
        (b":OH2XYZ   :PARM.Volts", ("telemetry", "PARM")),
        (b";LEADER   *211500z6010.20N/02456.40E>", ("object", "LEADER")),
        (b")AID #2!6010.20N/02456.40E-", ("item", "AID #2")),
        (b":OH2GAX   :hello{1", ("message", "")),
        (b":OH2GAX   :ack1", ("ack", "")),
        (b":OH2GAX   :rej1", ("reject", "")),
        (b":BLN1     :net tonight", ("bulletin", "")),
        (b":OH2GAX   :?APRSP", ("query", "")),
        (b"?APRS?", ("query", "")),
        (b"!garbage", ("unreadable", "")),
        (b"!!0000005D00000000000000000000000000000000", ("weather", "")),
        (b"$ULTW0000000001FF000427C70002CCD30001026E003A050F00040000", ("weather", "")),
        (b"T#garbage", ("telemetry", "")),
        (b"$GPRMC,garbage", ("other", "nmea")),
        (b"{{user", ("other", "user-defined")),
        (b"Zsomething", ("other", "")),
    ],
)
def test_what_a_packet_is_to_the_filters(info: bytes, what: tuple[str, str]) -> None:
    assert what_of(packet(info)) == what


def test_a_position_goes_on_every_two_minutes_on_a_fast_radio_and_every_five_on_a_slow_one() -> None:
    bench = Bench()
    assert bench.go(HERE) is None and bench.go(HERE, radio=2, slow=True) is None
    bench.later(REPEAT_POSITION_SEC - 1)
    assert bench.go(MOVED) == ("position_soon", {"min": 1, "every": 2})
    assert bench.go(MOVED, radio=2, slow=True) == ("position_soon", {"min": 1, "every": 5})
    bench.later(1)
    assert bench.go(MOVED) is None, "two minutes after the last one went on, a position that moved goes"
    bench.later(REPEAT_POSITION_SLOW_SEC - REPEAT_POSITION_SEC - 1)
    assert bench.go(MOVED, radio=2, slow=True) == ("position_soon", {"min": 4, "every": 5})
    bench.later(1)
    assert bench.go(MOVED, radio=2, slow=True) is None


def test_a_position_held_does_not_become_the_last_one() -> None:
    bench = Bench()
    bench.go(HERE)
    bench.later(30)
    assert bench.go(MOVED) is not None
    bench.later(REPEAT_POSITION_SEC - 30)
    assert bench.go(NEAR) == ("position_still", {"min": 2, "every": 15, "m": 100}), (
        "55 m from the last one that went on: the one held in between does not count"
    )


def test_a_station_that_stands_still_goes_on_every_fifteen_minutes() -> None:
    bench = Bench()
    bench.go(HERE)
    bench.later(7 * 60)
    assert bench.go(NEAR) == ("position_still", {"min": 7, "every": 15, "m": 100})
    assert bench.go(MOVED) is None, "one that moved 100 m or more goes"
    bench.later(REPEAT_STILL_SEC - 1)
    assert bench.go(MOVED) == ("position_still", {"min": 14, "every": 15, "m": 100})
    bench.later(1)
    assert bench.go(MOVED) is None


@pytest.mark.parametrize(
    ("info", "kind"),
    [
        (b"_10090556c220s004g005t077", "weather"),
        (b">QRV 145.500", "status"),
        (b"T#001,1,2,3,4,5,00000000", "telemetry"),
        (b";LEADER   *211500z6010.20N/02456.40E>", "object"),
    ],
)
def test_one_of_each_kind_per_station_in_fifteen_minutes(info: bytes, kind: str) -> None:
    bench = Bench()
    assert bench.go(info) is None
    bench.later(4 * 60)
    assert bench.go(info) == ("kind_soon", {"kind": kind, "min": 4, "every": 15})
    assert bench.go(info, source="OH2ABC") is None, "another station's is its own"
    assert bench.go(HERE) is None, "a position is no weather report, status or object"
    bench.later(REPEAT_KIND_SEC - 4 * 60)
    assert bench.go(info) is None


@pytest.mark.parametrize(
    ("info", "kind"),
    [
        (b"!!0000005D00000000000000000000000000000000", "weather"),
        (b"T#garbage", "telemetry"),
        (b"$GPRMC,garbage", "other"),
        (b"{{user", "other"),
        (b"Zsomething", "other"),
    ],
)
def test_what_did_not_decode_is_under_the_rule_of_its_kind_and_what_has_none_under_one_of_its_own(
    info: bytes, kind: str
) -> None:
    """An Ultimeter sends its raw weather every few seconds."""
    bench = Bench()
    assert bench.go(info) is None
    bench.later(5)
    assert bench.go(info) == ("kind_soon", {"kind": kind, "min": 0, "every": 15})
    bench.later(REPEAT_KIND_SEC - 5)
    assert bench.go(info) is None


def test_two_kinds_that_did_not_decode_are_each_their_own() -> None:
    bench = Bench()
    assert bench.go(b"{{user") is None and bench.go(b",test") is None and bench.go(b"$GPRMC,garbage") is None
    assert bench.go(b"{{other") is not None


def test_an_object_or_item_is_kept_by_its_name_and_a_kill_always_goes() -> None:
    bench = Bench()
    assert bench.go(b";LEADER   *211500z6010.20N/02456.40E>") is None
    assert bench.go(b";TAIL     *211500z6010.20N/02456.40E>") is None, "another name"
    assert bench.go(b";LEADER   *211501z6010.30N/02456.40E>") is not None
    assert bench.go(b";LEADER   _211502z6010.30N/02456.40E>") is None, "the kill"
    assert bench.go(b")AID #2!6010.20N/02456.40E-") is None and bench.go(b")AID #2_6010.20N/02456.40E-") is None


@pytest.mark.parametrize(
    "info",
    [b":OH2GAX   :hello{1", b":OH2GAX   :ack1", b":OH2GAX   :rej1", b":BLN1     :net tonight", b":OH2GAX   :?APRSP"],
)
def test_messages_acks_rejects_bulletins_and_queries_are_held_by_no_time_rule(info: bytes) -> None:
    bench = Bench()
    for _ in range(5):
        assert bench.go(info) is None


def test_a_station_has_ten_frames_at_once_and_one_more_every_thirty_seconds() -> None:
    bench = Bench()
    others = [named(n) for n in range(REPEAT_BUCKET + 2)]
    assert [bench.go(info) for info in others[:REPEAT_BUCKET]] == [None] * REPEAT_BUCKET
    assert bench.go(others[REPEAT_BUCKET]) == ("station_full", {"call": "OH2XYZ"})
    assert bench.go(others[REPEAT_BUCKET], source="OH2ABC") is None, "each station has its own"
    bench.later(REPEAT_BUCKET_EVERY_SEC - 1)
    assert bench.go(others[REPEAT_BUCKET]) is not None
    bench.later(1)
    assert bench.go(others[REPEAT_BUCKET]) is None and bench.go(others[REPEAT_BUCKET + 1]) is not None
    assert bench.go(b":OH2GAX   :hello{1") is None, "messages have a bucket of their own"


def test_messages_have_a_bucket_three_times_as_large() -> None:
    bench = Bench()
    texts = [b":OH2GAX   :hello{%d" % n for n in range(REPEAT_MESSAGE_BUCKET + 1)]
    assert [bench.go(t) for t in texts[:REPEAT_MESSAGE_BUCKET]] == [None] * REPEAT_MESSAGE_BUCKET
    assert bench.go(texts[-1]) == ("station_full", {"call": "OH2XYZ"})
    assert bench.go(named(0)) is None, "and the other kinds keep theirs"


def test_a_held_packet_takes_nothing_of_the_bucket() -> None:
    bench = Bench()
    bench.go(HERE)
    for _ in range(3 * REPEAT_BUCKET):
        assert bench.go(HERE) is not None
    assert [bench.go(named(n)) for n in range(REPEAT_BUCKET - 1)] == [None] * (REPEAT_BUCKET - 1)


def test_after_a_message_of_a_station_its_next_position_goes_once_whatever_the_fifteen_minutes_say() -> None:
    bench = Bench()
    bench.go(HERE)
    bench.later(REPEAT_POSITION_SEC)
    assert bench.go(HERE) is not None, "it has not moved"
    assert bench.go(b":OH2GAX   :hello{1") is None
    assert bench.go(HERE) is None, "the position that follows the message"
    assert bench.go(HERE) is not None, "once"
    assert bench.go(b">QRV") is None and bench.go(b">QRV") is not None, "a status is not let through by a message"


def test_a_message_every_minute_carries_no_position_every_minute() -> None:
    """The pass waives the fifteen minutes but not the two between positions, and is one in two minutes."""
    bench = Bench()
    bench.go(HERE)
    sent = []
    for n in range(10):
        bench.later(60)
        bench.go(b":OH2GAX   :hello{%d" % n)
        sent.append(bench.go(MOVED if n % 2 else HERE) is None)
    assert sent == [False, True] * 5
    bench.later(REPEAT_POSITION_SLOW_SEC)
    bench.go(HERE, radio=2, slow=True)
    bench.later(REPEAT_POSITION_SEC)
    bench.go(b":OH2GAX   :hello{99}", radio=2, slow=True)
    assert bench.go(MOVED, radio=2, slow=True) == ("position_soon", {"min": 2, "every": 5}), "five on a slow radio"


def test_a_directed_query_lets_the_answer_of_the_station_asked_through_once_in_two_minutes() -> None:
    bench = Bench()
    bench.go(HERE, source="OH2RDG")
    bench.go(b">QRV", source="OH2RDG")
    bench.later(10)
    assert bench.go(b">QRV", source="OH2RDG") is not None
    assert bench.go(b":OH2RDG   :?APRSS", source="OH2XYZ") is None
    assert bench.go(HERE, source="OH2RDG") is not None, "not its position within two minutes"
    assert bench.go(b">QRV", source="OH2RDG") is None, "its answer"
    assert bench.go(b">QRV", source="OH2RDG") is not None, "and nothing more"
    bench.later(10)
    assert bench.go(b":OH2RDG   :?APRSS", source="OH2ABC") is None
    assert bench.go(b">QRV", source="OH2RDG") is not None, "one pass in two minutes"
    bench.later(REPEAT_POSITION_SEC)
    assert bench.go(b":OH2RDG   :?APRSS", source="OH2ABC") is None
    assert bench.go(b">QRV", source="OH2RDG") is None


def test_a_query_a_station_sends_itself_or_one_that_was_held_lets_nothing_through() -> None:
    bench = Bench()
    bench.go(b">QRV")
    bench.later(10)
    assert bench.go(b":OH2XYZ   :?APRSS") is None
    assert bench.go(b">QRV") is not None, "a station cannot open its own time rules by asking itself"
    for n in range(REPEAT_BUCKET):
        bench.go(named(n), source="OH2ABC")
    assert bench.go(b":OH2XYZ   :?APRSS", source="OH2ABC") is not None, "the query is held"
    assert bench.go(b">QRV") is not None, "a query held lets nothing through"


def test_the_memory_is_per_radio_sent_on() -> None:
    bench = Bench()
    bench.go(HERE, radio=1)
    assert bench.go(HERE, radio=3) is None and bench.go(HERE, radio=1) is not None


def test_the_memory_keeps_the_stations_seen_last() -> None:
    bench = Bench()
    bench.filters = Filters(kept=3)
    for call in ("OH3AAA", "OH3BBB", "OH3CCC", "OH3DDD"):
        bench.go(HERE, source=call)
    assert len(bench.filters) == 3
    assert bench.go(HERE, source="OH3AAA") is None, "the one seen longest ago was forgotten"
    assert bench.go(HERE, source="OH3DDD") is not None


def test_a_check_records_nothing_so_packets_of_made_up_calls_push_no_station_out() -> None:
    bench = Bench()
    bench.filters = Filters(kept=3)
    bench.go(HERE, source="OH3AAA")
    for n in range(10):
        assert bench.filters.check(1, False, packet(HERE, f"OH9Z{n:02d}"), bench.clock()) is None
    assert len(bench.filters) == 1
    assert bench.go(HERE, source="OH3AAA") is not None, "its last position is remembered"


def test_a_station_of_ever_new_object_names_keeps_only_those_of_the_last_fifteen_minutes() -> None:
    bench = Bench()
    for n in range(100):
        assert bench.go(named(n)) is None
        bench.later(REPEAT_BUCKET_EVERY_SEC)
    kinds = bench.filters._radios[1]["OH2XYZ"].kinds
    assert len(kinds) <= REPEAT_KIND_SEC // REPEAT_BUCKET_EVERY_SEC + 1 and ("object", "N99") in kinds


def test_a_clock_set_back_an_hour_blocks_no_station() -> None:
    bench = Bench()
    for n in range(REPEAT_BUCKET):
        bench.go(named(n))
    bench.go(HERE)
    bench.go(b">QRV")
    bench.later(-3600)
    assert bench.go(NEAR) is None, "a last position stamped later than now is none"
    assert bench.go(b">QRV") is None and bench.go(named(99)) is None


def test_the_duplicate_rule_says_how_long_ago_and_ignores_trailing_spaces() -> None:
    clock = FixedClock()
    table: Recent[object] = Recent(30)
    a, b = packet(b">hello"), packet(b">hello   ", path="OH2RCH*")
    key_a = duplicate_key(a.source, a.destination, a.info)
    table.note(key_a, clock())
    clock.advance(12)
    found = duplicate(table, duplicate_key(b.source, b.destination, b.info), clock())
    assert found == held("duplicate", sec=12)
    clock.advance(18)
    assert duplicate(table, key_a, clock()) is None


def test_a_copy_cancels_a_wait_only_when_another_station_repeated_it() -> None:
    held_packet = packet(b">x", path="WIDE1-1,WIDE2-1")
    assert repeated_since(held_packet, packet(b">x", path="OH2RCH*,WIDE2-1"))
    assert not repeated_since(held_packet, packet(b">x", path="WIDE1-1,WIDE2-1")), "the source's own retry"
    assert not repeated_since(held_packet, held_packet)
    through = packet(b">x", path="OH2RCH*,WIDE1-1")
    assert not repeated_since(through, packet(b">x", path="OH2RCH*,WIDE1-1")), "the same hops as the one held"
    assert repeated_since(through, packet(b">x", path="OH2RCH,OH2RDK*"))


@pytest.mark.parametrize(
    ("path", "internet"),
    [("TCPIP*,WIDE1-1", True), ("WIDE1-1,TCPXX*", True), ("QAR,WIDE1-1", True), ("NOGATE,WIDE1-1", False)],
)
def test_a_path_from_the_internet(path: str, internet: bool) -> None:
    f = ax25.Frame(
        ax25.Address.parse("APRS"), ax25.Address.parse("OH2XYZ"), tuple(ax25.Address.parse(p) for p in path.split(","))
    )
    assert from_internet(f) is internet
