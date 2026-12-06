"""Tests for the state hub (neoaprs/web/hub.py) with list pages: patches, lagging pages, and the
packet window and publisher (neoaprs/web/topics.py, outbound.py). Real topics are in
tests/test_web.py."""

import asyncio
import json
import logging
from types import SimpleNamespace
from typing import Any

import pytest

from neoaprs.clock import utc
from neoaprs.message import MessageRecord
from neoaprs.packet import Packet, Position
from neoaprs.tasks import TaskSet
from neoaprs.web import outbound
from neoaprs.web.api import Api
from neoaprs.web.topics import Topics
from neoaprs.web.hub import BEHIND, StateHub, Topic
from neoaprs.web.outbound import MAX_MESSAGE, ProtocolViolation, Publisher
from neoaprs.web.session import Connection, error_message
from neoaprs.web.packetwindow import PacketWindow
from tests.support.env import idle_for, until


class Page:
    """A page as the hub sees it: a list of frames, and how much its socket holds."""

    def __init__(self) -> None:
        self.frames: list[dict[str, Any]] = []
        self.held = 0

    def send_text(self, text: str) -> None:
        self.frames.append(json.loads(text))

    def buffered(self) -> int:
        return self.held


class Seconds:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def hub_of() -> tuple[StateHub, dict[str, dict[str, Any]], Seconds]:
    """A hub with a table topic (`rows`) and a whole topic (`one`, at most every 0.25 s)."""
    clock = Seconds()
    rows: dict[str, dict[str, Any]] = {}
    hub = StateHub(clock=clock)
    hub.add(Topic("rows", lambda: dict(rows), rows.get))
    hub.add(Topic("one", lambda: {"n": 0}, interval=0.25))
    return hub, rows, clock


# ---- what a patch holds --------------------------------------------------------------------------


def test_nothing_is_built_for_a_topic_nobody_follows() -> None:
    built: list[str] = []
    hub = StateHub(clock=Seconds())
    hub.add(Topic("rows", lambda: built.append("whole") or {}, lambda key: built.append(key) or {"k": key}))
    hub.changed("rows", "a")
    hub.changed("rows")
    assert hub.flush() is None and built == [], "a daemon with no page open builds nothing"
    page = Page()
    hub.attach(page)
    hub.changed("rows", "b")
    hub.flush()
    assert built == ["whole", "b"] and page.frames[-1]["ops"] == [{"op": "set", "key": "b", "value": {"k": "b"}}]


def test_a_page_that_opens_is_sent_every_topic_whole() -> None:
    hub, rows, _ = hub_of()
    rows["a"] = {"x": 1}
    page = Page()
    hub.attach(page)
    assert [(f["type"], f["topic"], f["rev"]) for f in page.frames] == [("state", "rows", 0), ("state", "one", 0)]
    assert page.frames[0]["value"] == {"a": {"x": 1}} and page.frames[1]["value"] == {"n": 0}


def test_a_burst_of_changes_to_a_key_is_one_op_and_the_item_is_looked_up_when_the_patch_is_made() -> None:
    hub, rows, _ = hub_of()
    page = Page()
    hub.attach(page)
    page.frames.clear()
    for n in range(50):
        rows["a"] = {"n": n}
        hub.changed("rows", "a")
    rows["b"] = {"n": 1}
    hub.changed("rows", "b")
    assert hub.flush() is None
    assert page.frames == [
        {
            "type": "patch",
            "topic": "rows",
            "rev": 1,
            "ops": [{"op": "set", "key": "a", "value": {"n": 49}}, {"op": "set", "key": "b", "value": {"n": 1}}],
        }
    ]
    assert hub.flush() is None and len(page.frames) == 1, "nothing changed: nothing is told"


def test_an_item_that_is_gone_when_the_patch_is_made_is_a_del_and_a_whole_change_forgets_the_keys() -> None:
    hub, rows, _ = hub_of()
    page = Page()
    hub.attach(page)
    page.frames.clear()
    rows["a"] = {"n": 1}
    hub.changed("rows", "a")
    del rows["a"]
    hub.changed("rows", "a")
    hub.changed("rows", "b")
    hub.flush()
    assert page.frames[0]["ops"] == [{"op": "del", "key": "a"}, {"op": "del", "key": "b"}]
    rows["c"] = {"n": 3}
    hub.changed("rows", "c")
    hub.changed("rows")  # all of it
    # (after a whole change the keys are not needed)
    hub.changed("rows", "d")
    hub.flush()
    assert page.frames[1]["ops"] == [{"op": "replace", "value": {"c": {"n": 3}}}] and page.frames[1]["rev"] == 2


def test_a_topic_may_ask_for_a_gap_between_two_patches() -> None:
    hub, _, clock = hub_of()
    page = Page()
    hub.attach(page)
    page.frames.clear()
    hub.changed("one")
    assert hub.flush() is None and len(page.frames) == 1
    hub.changed("one")
    wait = hub.flush()
    assert wait is not None and 0.2 < wait <= 0.25 and len(page.frames) == 1, "told again when the gap has passed"
    clock.now += 0.25
    assert hub.flush() is None and len(page.frames) == 2 and page.frames[1]["rev"] == 2


def test_an_item_that_cannot_be_built_is_left_out_of_the_patch_and_logged_once_and_the_other_keys_are_told(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def item(key: str) -> dict[str, Any] | None:
        if key == "odd":
            raise ValueError("a packet the view cannot read")
        return {"k": key}

    topic = Topic("rows", dict, item)
    for key in ("a", "odd", "b"):
        topic.touch(key)
    assert topic.take() == [
        {"op": "set", "key": "a", "value": {"k": "a"}},
        {"op": "set", "key": "b", "value": {"k": "b"}},
    ]
    assert not topic.pending and topic.take() == [], "the key that failed is not asked for again until it changes"
    assert len([r for r in caplog.records if r.exc_info]) == 1 and "the item odd of rows" in caplog.text
    topic.touch("odd")
    assert topic.take() == []
    assert len([r for r in caplog.records if r.exc_info]) == 1 and len(caplog.records) == 2, (
        "the second time is a line without the traceback"
    )


def test_a_topic_that_cannot_be_built_is_dropped_and_the_topics_after_it_are_still_told(
    caplog: pytest.LogCaptureFixture,
) -> None:
    broken = False

    def build() -> dict[str, Any]:
        if broken:
            raise RuntimeError("the view fails")
        return {"n": 0}

    hub = StateHub(clock=Seconds())
    first = hub.add(Topic("first", build))
    hub.add(Topic("second", lambda: {"n": 1}))
    page = Page()
    hub.attach(page)
    page.frames.clear()
    broken = True
    hub.changed("first")
    hub.changed("second")
    assert hub.flush() is None, "nothing is left to retry"
    assert [(f["type"], f["topic"]) for f in page.frames] == [("patch", "second")]
    assert not first.pending and "the topic first" in caplog.text
    assert hub.flush() is None and len(page.frames) == 1


def test_a_topic_whose_whole_cannot_be_built_is_left_out_of_an_open_a_subscribe_and_a_catch_up_and_the_rest_go(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def broken() -> dict[str, Any]:
        raise ValueError("a row the views cannot build")

    hub = StateHub(clock=Seconds())
    hub.add(Topic("a", lambda: {"n": 0}, lambda key: {"k": key}))
    hub.add(Topic("stations", broken, lambda key: {"k": key}))
    hub.add(Topic("config", lambda: {"n": 1}))
    page = Page()
    hub.attach(page)
    assert [f["topic"] for f in page.frames] == ["a", "config"] and "the topic stations" in caplog.text
    page.frames.clear()
    assert hub.subscribe(page, ["config", "stations", "a"]) == []
    assert [f["topic"] for f in page.frames] == ["config", "a"]
    page.frames.clear()
    page.held = BEHIND + 1
    hub.changed("a", "x")
    hub.changed("stations", "y")
    hub.flush()
    page.held = 0
    assert hub.flush() is None, "a page that caught up is not behind for good"
    assert [(f["type"], f["topic"]) for f in page.frames] == [("state", "a")]


async def test_the_tick_tells_the_pages_by_itself_and_stops_with_the_hub() -> None:
    hub, rows, _ = hub_of()
    page = Page()
    hub.attach(page)
    page.frames.clear()
    rows["a"] = {"n": 1}
    hub.changed("rows", "a")
    assert page.frames == [], "not at once: a burst is one patch"
    await until(lambda: page.frames)  # (the burst is told when the hub's pause is over)
    assert [f["type"] for f in page.frames] == ["patch"]
    hub.changed("rows", "a")
    hub.stop()
    await idle_for(0.25)
    assert len(page.frames) == 1, "a stopped hub tells nobody"


# ---- the pages -----------------------------------------------------------------------------------


def test_subscribe_sends_the_topic_again_and_names_the_topics_that_are_not_there_and_unsubscribe_stops_the_patches() -> (
    None
):
    hub, rows, _ = hub_of()
    page, other = Page(), Page()
    hub.attach(page)
    hub.attach(other)
    page.frames.clear()
    assert hub.subscribe(page, ["rows", "nothing", "weather"]) == ["nothing", "weather"]
    assert [f["topic"] for f in page.frames] == ["rows"]
    hub.unsubscribe(page, ["rows", "never-followed"])
    rows["a"] = {"n": 1}
    hub.changed("rows", "a")
    hub.flush()
    assert [f["type"] for f in page.frames] == ["state"] and other.frames[-1]["type"] == "patch"
    assert hub.following("rows") == 1 and hub.following("one") == 2
    hub.detach(other)
    assert hub.following("rows") == 0 and hub.subscribe(other, ["rows"]) == [], "a page that left is not followed again"


def test_a_page_that_is_behind_is_sent_no_patch_and_the_whole_topic_when_it_has_read_down() -> None:
    hub, rows, _ = hub_of()
    slow, quick = Page(), Page()
    hub.attach(slow)
    hub.attach(quick)
    for page in (slow, quick):
        page.frames.clear()
    slow.held = BEHIND + 1
    rows["a"] = {"n": 1}
    hub.changed("rows", "a")
    assert hub.flush() is not None, "the tick goes on while a page is behind"
    assert slow.frames == [] and [f["type"] for f in quick.frames] == ["patch"]
    rows["b"] = {"n": 2}
    hub.changed("rows", "b")
    hub.flush()
    assert slow.frames == [] and len(quick.frames) == 2
    slow.held = 0
    assert hub.flush() is None
    assert [(f["type"], f["topic"], f["rev"]) for f in slow.frames] == [("state", "rows", 2)] and set(
        slow.frames[0]["value"]
    ) == {"a", "b"}
    rows["c"] = {"n": 3}
    hub.changed("rows", "c")
    hub.flush()
    assert slow.frames[-1]["type"] == "patch" and slow.frames[-1]["rev"] == 3, "patches again"


def test_a_page_that_was_behind_is_sent_the_topics_it_missed_in_the_order_of_the_hello() -> None:
    """The whole of each topic it missed, in the order the hub has them (as a page that opens is
    sent them: the radios before the settings), not by name."""
    hub, rows = StateHub(clock=Seconds()), {"a": {"n": 1}}
    for name in ("zebra", "rows", "alpha"):
        hub.add(Topic(name, lambda: dict(rows), rows.get))
    page = Page()
    hub.attach(page)
    assert [f["topic"] for f in page.frames] == ["zebra", "rows", "alpha"]
    page.frames.clear()
    page.held = BEHIND + 1
    for name in ("alpha", "zebra", "rows"):
        hub.changed(name, "a")
    hub.flush()
    page.held = 0
    hub.flush()
    assert [(f["type"], f["topic"]) for f in page.frames] == [("state", "zebra"), ("state", "rows"), ("state", "alpha")]


def test_a_socket_that_cannot_say_how_much_it_holds_is_behind() -> None:
    hub, rows, _ = hub_of()

    class Broken(Page):
        def buffered(self) -> int:
            raise RuntimeError("closed")

    page = Broken()
    hub.attach(page)
    page.frames.clear()
    rows["a"] = {"n": 1}
    hub.changed("rows", "a")
    hub.flush()
    assert page.frames == []


@pytest.mark.expects_errors
def test_a_page_whose_socket_fails_does_not_stop_the_others() -> None:
    hub, rows, _ = hub_of()

    class Failing(Page):
        def send_text(self, text: str) -> None:
            raise OSError("broken pipe")

    bad, good = Failing(), Page()
    hub.attach(good)
    hub.attach(bad)
    good.frames.clear()
    rows["a"] = {"n": 1}
    hub.changed("rows", "a")
    hub.flush()
    assert [f["type"] for f in good.frames] == ["patch"]


def test_a_topic_is_added_once() -> None:
    hub, _, _ = hub_of()
    with pytest.raises(ValueError, match="rows"):
        hub.add(Topic("rows", dict))


# ---- the window of packets -----------------------------------------------------------------------


def packet(n: int) -> Packet:
    return Packet(
        heard_at=utc(2026, 10, 21, 12, 0, n % 60),
        direction="in",
        raw=b"",
        source=f"OH2T{n}",
        destination="APRS",
        path=(),
        info=b"",
        decoded=Position(60.0, 24.0, "/", ">"),
    )


def test_the_window_counts_the_packets_up_and_forgets_the_oldest() -> None:
    window = PacketWindow(size=3)
    assert [window.add(packet(n)) for n in range(1, 6)] == [[1], [2], [3], [4, 1], [5, 2]]
    assert (
        list(window.whole()) == ["3", "4", "5"]
        and window.item("4") == window.rows[4]
        and window.item("1") is None
        and window.item("x") is None
        and window.item("-1") is None
    )


def test_the_window_starts_with_the_packets_the_database_kept_oldest_first() -> None:
    window = PacketWindow(size=3)
    # (the newest first, as the log gives them; two fall out)
    window.load([packet(n) for n in (9, 8, 7, 6, 5)])
    assert [r["source"] for r in window.whole().values()] == ["OH2T7", "OH2T8", "OH2T9"] and list(window.whole()) == [
        "3",
        "4",
        "5",
    ]
    assert window.add(packet(10)) == [6, 3]


def from_net(n: int) -> Packet:
    return Packet(
        heard_at=utc(2026, 10, 21, 12, 0, n % 60),
        direction="in",
        raw=b"",
        source=f"OH2N{n}",
        destination="APRS",
        path=(),
        info=b"",
        decoded=Position(60.0, 24.0, "/", ">"),
        via="is",
    )


def test_the_window_shows_the_latest_of_all_or_the_latest_that_were_not_from_the_internet_and_keeps_both() -> None:
    window = PacketWindow(size=3)
    window.add(packet(1))
    for n in range(2, 7):
        window.add(from_net(n))
    assert list(window.whole()) == ["4", "5", "6"] and window.item("1") is None and window.item("5") == window.rows[5]
    window.internet = False
    assert list(window.whole()) == ["1"] and window.item("1") == window.rows[1] and window.item("5") is None, (
        "the radio's packet the internet pushed out is shown again"
    )
    assert window.add(from_net(7)) == [7, 4] and list(window.whole()) == ["1"]
    window.add(packet(8))
    assert list(window.whole()) == ["1", "8"]
    window.internet = True
    assert list(window.whole()) == ["6", "7", "8"]


def test_the_window_forgets_the_packets_heard_and_keeps_the_ones_we_sent() -> None:
    window = PacketWindow(size=5)
    window.add(packet(1))
    window.add(
        Packet(
            heard_at=utc(2026, 10, 21, 12, 0, 2),
            direction="out",
            raw=b"",
            source="OH2GBA",
            destination="APRS",
            path=(),
            info=b"",
            decoded=Position(60.0, 24.0, "/", ">"),
        )
    )
    window.add(from_net(3))
    window.drop_heard()
    assert [r["direction"] for r in window.whole().values()] == ["out"] and list(window.whole()) == ["2"]
    window.internet = False
    assert list(window.whole()) == ["2"]


# ---- the publisher -------------------------------------------------------------------------------


class Socket:
    def __init__(self) -> None:
        self.frames: list[str] = []

    def send_json(self, text: str) -> None:
        self.frames.append(text)

    def send_binary(self, data: bytes) -> None: ...

    def buffered(self) -> int:
        return 0


@pytest.mark.expects_errors
def test_a_message_that_does_not_fit_the_protocol_is_found_when_the_check_is_on() -> None:
    out = Publisher(validate_out=True)
    # (the tests run with the switch on)
    out.raise_on_invalid = False
    socket = Socket()
    conn = out.open(socket, "127.0.0.1")
    conn.send({"type": "pong", "now": "2026-10-21T12:00:00Z"})
    assert outbound.VIOLATIONS == []
    try:
        conn.send({"type": "pong", "now": "yesterday"})
        conn.send({"type": "pong", "now": "2026-10-21T12:00:00Z", "extra": 1})
        conn.send({"type": "state", "topic": "gps", "rev": 0, "value": {"state": "fix"}})
        conn.send({"type": "state", "topic": "weather", "rev": 0, "value": {}})
        conn.send(
            {
                "type": "patch",
                "topic": "stations",
                "rev": 1,
                "ops": [{"op": "set", "key": "OH2X", "value": {"call": "OH2X"}}],
            }
        )
        found = list(outbound.VIOLATIONS)
    finally:
        outbound.VIOLATIONS.clear()
    assert len(found) == 5 and all(line.split(":")[0] in ("pong", "state", "patch") for line in found)
    assert (
        "now" in found[0]
        and "extra" in found[1]
        and "the value of gps" in found[2]
        and "reason: Field required" in found[2]
        and "weather" in found[3]
    )
    assert "the item OH2X of stations" in found[4] and "kind: Field required" in found[4]
    assert len(socket.frames) == 6, "a message that does not fit is sent all the same (the check is for the tests)"


def test_with_the_raise_switch_a_message_that_does_not_fit_raises() -> None:
    out = Publisher(validate_out=True)
    out.raise_on_invalid = True
    conn = out.open(Socket(), "127.0.0.1")
    try:
        with pytest.raises(ProtocolViolation, match="pong"):
            conn.send({"type": "pong", "now": 5})
    finally:
        outbound.VIOLATIONS.clear()


def test_the_check_is_off_by_default_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NEOAPRS_VALIDATE_OUT")
    out = Publisher()
    assert not out.validate_out
    out.open(Socket(), "127.0.0.1").send({"type": "nonsense"})
    assert outbound.VIOLATIONS == []
    monkeypatch.setenv("NEOAPRS_VALIDATE_OUT", "1")
    assert Publisher().validate_out


def test_a_message_too_big_to_send_is_replaced_by_an_error_that_says_so(caplog: pytest.LogCaptureFixture) -> None:
    out = Publisher(validate_out=True)
    socket = Socket()
    conn = out.open(socket, "127.0.0.1")
    conn.send_text(json.dumps({"type": "state", "topic": "stations", "rev": 1, "value": "x" * (MAX_MESSAGE + 1)}))
    (frame,) = socket.frames
    assert json.loads(frame)["type"] == "error" and json.loads(frame)["params"]["kind"] == "state" and len(frame) < 300
    assert any("was not sent" in r.getMessage() for r in caplog.records)


def test_a_closed_connection_is_written_nothing_and_a_broadcast_reaches_the_rest() -> None:
    out = Publisher(validate_out=True)
    a, b = Socket(), Socket()
    conn_a, _ = out.open(a, "127.0.0.1"), out.open(b, "127.0.0.2")
    out.close(a)
    conn_a.send(error_message("late"))
    out.broadcast(error_message("to all"))
    assert a.frames == [] and len(b.frames) == 1 and conn_a.closed
    out.close(a)  # again: harmless


def test_every_connection_is_a_link_of_the_hub_and_asks_the_socket_how_much_it_holds() -> None:
    socket = Socket()
    conn: Connection = Publisher(validate_out=False).open(socket, "127.0.0.1")
    hub = StateHub()
    hub.add(Topic("one", lambda: {"n": 0}))
    hub.attach(conn)
    assert json.loads(socket.frames[0])["topic"] == "one" and conn.buffered() == 0


def test_a_topic_named_twice_in_one_subscribe_is_sent_once_in_the_order_given() -> None:
    hub, _, _ = hub_of()
    page = Page()
    hub.attach(page)
    page.frames.clear()
    assert hub.subscribe(page, ["one", "rows", "one", "nothing", "rows", "nothing"] * 3) == ["nothing"]
    assert [f["topic"] for f in page.frames] == ["one", "rows"]


def test_a_number_that_is_not_finite_goes_out_as_null_with_one_line_for_each_kind_of_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    outbound.NOT_FINITE_SEEN.clear()
    socket = Socket()
    conn = Publisher(validate_out=False).open(socket, "127.0.0.1")
    for value in (float("nan"), float("inf"), -float("inf")):
        conn.send(
            {"type": "state", "topic": "gps", "rev": 1, "value": {"speed": value, "track": [1.5, value], "ok": 2.5}}
        )
    conn.send({"type": "pong", "now": "2026-10-21T12:00:00Z"})
    # (what a browser's JSON.parse does with NaN)
    strict = json.JSONDecoder(parse_constant=lambda word: (_ for _ in ()).throw(ValueError(word)))
    frames = [strict.decode(text) for text in socket.frames]
    assert (
        all(f["value"] == {"speed": None, "track": [1.5, None], "ok": 2.5} for f in frames[:3])
        and frames[3]["type"] == "pong"
    )
    assert len([r for r in caplog.records if "not finite" in r.getMessage()]) == 1 and "state gps" in caplog.text
    outbound.NOT_FINITE_SEEN.clear()


async def test_many_packets_sent_at_once_make_one_status_broadcast_and_one_more_after_it_began() -> None:
    api = Api.__new__(Api)
    told: list[object] = []
    counted = asyncio.Event()

    async def status() -> dict[str, Any]:
        await counted.wait()  # the count of the packet log takes its time
        return {"type": "status"}

    api.clients, api.tasks, api._status_due = {object(): None}, TaskSet(logging.getLogger("test"), "web"), False  # type: ignore[assignment,dict-item]
    api.out, api.status = SimpleNamespace(broadcast=told.append), status  # type: ignore[assignment,method-assign]
    for _ in range(20):
        api._packet_sent()
    await idle_for(0.01)
    for _ in range(20):
        api._packet_sent()
    counted.set()
    await asyncio.gather(*api.tasks)
    assert len(told) == 2


def test_a_packet_the_igate_gates_rebuilds_no_message_and_a_change_of_its_way_rebuilds_those_on_their_way() -> None:
    changed: list[tuple[str, str | None]] = []
    carries = [False]
    sending = MessageRecord(7, utc(2026, 12, 6), "out", "OH2GBA", "EMAIL-2", "hi", "1", "sending")
    topics = Topics.__new__(Topics)
    topics.hub = SimpleNamespace(changed=lambda name, key=None: changed.append((name, key)))  # type: ignore[assignment]
    topics.ctl = SimpleNamespace(  # type: ignore[assignment]
        igate=SimpleNamespace(carries_messages=lambda: carries[0]),
        messaging=SimpleNamespace(records=lambda: [sending]),
    )
    topics._carries = None
    topics._igate_changed()
    changed.clear()
    for _ in range(5):
        topics._igate_changed()
    assert changed == [("igate", None)] * 5
    carries[0] = True
    topics._igate_changed()
    assert changed[-2:] == [("igate", None), ("messages", "7")]
