"""Tests for the fill-in digipeater (neoaprs/services/digipeater.py) on stub radio lines and a test
clock: WIDE1-1 becomes our call, nothing else is repeated, duplicate and burst limits are per radio.
The last tests run the whole daemon against a fake TCP server.
"""

import logging
import random
from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs import ax25
from neoaprs.config import Config
from neoaprs.packet import Packet
from neoaprs.pairsetting import PairSpec
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiospec import RadioSpec
from neoaprs.radiotype import FM_ID, HF_ID, RadioId
from neoaprs.services.digipeater import BURST_MAX, BURST_WINDOW_SEC, Digipeater
from neoaprs.services.passlimits import REPEAT_SLOTS
from neoaprs.source import Source
from neoaprs.tncmode import packet_of
from neoaprs.tncwatchdog import TncStats
from tests.support.air import on_air, said
from tests.support.env import ON_AIR, Env, until
from tests.support.rig import ServiceRig
from tests.support.seamshapes import LiveShape, RegistryShape
from tests.support.stubtnc import StubTnc

INFO = b"!6010.20N/02456.40E-test"
# a message: never held by the time rules, so that it can be heard again and again
MSG = b":OH2GAX   :hello{1"


def frame(
    path: str = "WIDE1-1,WIDE2-1", source: str = "OH2XYZ", info: bytes = INFO, destination: str = "APRS"
) -> ax25.Frame:
    return ax25.Frame(
        ax25.Address.parse(destination),
        ax25.Address.parse(source),
        tuple(ax25.Address.parse(p) for p in path.split(",") if p),
        info=info,
    )


class Line(StubTnc):
    """A stub line with the counters of a Tnc."""

    def __init__(self) -> None:
        super().__init__()
        self.stats = TncStats()


class Rig(ServiceRig):
    """The digipeater on the station's radios, each on a line of its own (`line(id)`): radio 1 on
    the line `tnc` (its counters `stats`), radio 2 on `hf`, any other on a new one (`specs` of a
    test's own make the radios other ones). A fast radio's Fill-in waits `wait_sec` (none: it sends
    at once, as a Wide one does). As the registry's radios do, the radios have the
    settings in force: a change of `config` is theirs at once (unless the test gave its own
    `specs`)."""

    def __init__(self, specs: tuple[RadioSpec, ...] | None = None, wait_sec: float = 0.0, **changes: object) -> None:
        self.radios = RegistryShape([])
        self.own_specs = specs is not None
        super().__init__(tnc=Line(), digi_enabled=True, hf_enabled=True, **changes)
        self.hf = Line()
        self.by_id: dict[RadioId, Line] = {FM_ID: self.tnc, HF_ID: self.hf}  # type: ignore[dict-item]
        specs = self.config.radios if specs is None else specs
        self.radios.radios = [LiveShape(spec, specs, self.line(spec.id)) for spec in specs]  # type: ignore[arg-type]
        self.stats: TncStats = self.tnc.stats  # type: ignore[attr-defined]
        self.digi = Digipeater(self.radios, lambda: self.config, self.clock, fill_in_wait_sec=wait_sec)

    @property
    def config(self) -> Config:
        return self._config

    @config.setter
    def config(self, config: Config) -> None:
        self._config = config
        for radio in [] if self.own_specs else self.radios.radios:
            radio.spec, radio.specs = config.radio(radio.id) or radio.spec, config.radios

    def line(self, id: RadioId) -> Line:
        return self.by_id.setdefault(id, Line())

    def hear(
        self, f: ax25.Frame, direction: str = "in", radio_id: RadioId | None = FM_ID, dummy: bool = False
    ) -> Packet:
        packet = packet_of(direction, ax25.encode(f), f, self.clock(), dummy, radio_id=radio_id)  # type: ignore[arg-type]
        self.digi.on_packet(packet)
        return packet


class Slot(random.Random):
    """Draws the slot given, whatever the seed."""

    def __init__(self, slot: int) -> None:
        self.slot = slot
        super().__init__()

    def seed(self, *args: object, **kwargs: object) -> None:
        pass

    def randint(self, a: int, b: int) -> int:
        assert (a, b) == (1, REPEAT_SLOTS)
        return self.slot


def hf_rig(*pairs: PairSpec, slot: int | None = 1, **changes: object) -> Rig:
    """Radio 1 (Packet) without its fill-in and radio 2 (Mercury) with it, the pairs given; the
    pause is `slot` frame-times (None: drawn as the daemon draws it)."""
    rig = Rig(**changes)
    radios = tuple(
        replace(r, settings={**r.settings, "digipeat": "fillin"}) if r.id == HF_ID else r for r in rig.config.radios
    )
    rig.set(radios=radios, pairs=pairs, digi_enabled=False)
    if slot is not None:
        rig.digi.draws = Slot(slot)
    return rig


def ticks(rig: Rig, seconds: float, step: float = 0.1) -> None:
    """Moves the clock on by `step` and runs the digipeater's timer at each, for `seconds`."""
    for _ in range(round(seconds / step)):
        rig.clock.advance(step)
        rig.digi.passer.tick()


def test_wide1_1_becomes_our_call_marked_as_used_and_the_rest_of_the_path_stays() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    assert rig.lines() == [f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{INFO.decode()}"]
    [sent] = rig.tnc.sent
    assert [(a.call, a.ssid, a.repeated) for a in sent.path] == [("OH2GBA", 0, True), ("WIDE2", 1, False)]
    assert rig.stats.digipeated == 1 and rig.stats.digipeated_at == rig.clock()


def test_wide1_1_alone_and_after_a_used_hop_is_the_first_unused_hop() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1", info=b">one"))
    rig.hear(frame("OH2RCH*,WIDE1-1,WIDE2-1", source="OH2ABC", info=b">two"))
    assert rig.lines() == ["OH2XYZ>APRS,OH2GBA*:>one", "OH2ABC>APRS,OH2RCH,OH2GBA*,WIDE2-1:>two"]


def test_our_own_call_in_the_path_is_marked_used_where_it_stands() -> None:
    rig = Rig(station_call="OH2GBA-7")
    rig.hear(frame("OH2GBA-7,WIDE2-1"))
    rig.hear(frame("OH2GBA-7", info=b">other"))
    assert rig.lines() == [f"OH2XYZ>APRS,OH2GBA-7*,WIDE2-1:{INFO.decode()}", "OH2XYZ>APRS,OH2GBA-7*:>other"]


def test_another_ssid_of_ours_and_another_stations_call_are_not_ours_to_repeat() -> None:
    rig = Rig(station_call="OH2GBA-7")
    rig.hear(frame("OH2GBA,WIDE2-1", info=b">a"))
    rig.hear(frame("OH2GBA-9", info=b">b"))
    rig.hear(frame("OH2RCH-2", info=b">c"))
    assert rig.tnc.sent == []


@pytest.mark.parametrize(
    "path",
    [
        "WIDE2-1",
        "WIDE2-2",
        "WIDE2-1,WIDE1-1",
        "WIDE1-2",
        "WIDE1-1*",
        "WIDE1-1*,WIDE2-1*",
        "OH2RCH*,WIDE2-1",
        "TRACE2-2",
        "",
    ],
)
def test_a_path_whose_first_unused_hop_is_not_wide1_1_or_our_call_is_not_repeated(path: str) -> None:
    rig = Rig()
    rig.hear(frame(path))
    assert rig.tnc.sent == [] and rig.stats.digipeated == 0


def test_our_own_packets_are_not_repeated_and_neither_is_one_that_shows_our_call_as_used() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1,WIDE2-1", source="OH2GBA", info=b">a"))
    rig.hear(frame("OH2GBA*,WIDE1-1", info=b">b"))
    rig.hear(frame("OH2RCH*,OH2GBA*,WIDE1-1", info=b">c"))
    assert rig.tnc.sent == []


def test_the_same_packet_is_repeated_again_only_after_thirty_seconds_whatever_the_path() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1,WIDE2-1", info=MSG))
    rig.clock.advance(DIGI_DUPLICATE_SEC - 1)
    rig.hear(frame("WIDE1-1", info=MSG))  # (a copy by another path)
    assert len(rig.tnc.sent) == 1
    # (more than 30 s after the copy that was heard last)
    rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
    rig.hear(frame("WIDE1-1", info=MSG))
    assert len(rig.tnc.sent) == 2 and rig.stats.digipeated == 2


def test_a_packet_that_differs_in_source_destination_or_text_is_another_packet() -> None:
    rig = Rig()
    rig.hear(frame(info=MSG))
    rig.hear(frame(source="OH2ABC", info=MSG))
    rig.hear(frame(destination="APZNEO", info=MSG))
    rig.hear(frame(info=MSG + b"!"))
    assert len(rig.tnc.sent) == 4


def test_a_packet_we_sent_lately_is_a_duplicate_of_one_heard_after_it() -> None:
    rig = Rig()
    # (the digipeater's own copy, as the Tnc reports it)
    rig.hear(frame("OH2GBA*,WIDE2-1", source="OH2XYZ", info=b">x"), "out")
    rig.clock.advance(5)
    # (the same packet heard again by another digipeater)
    rig.hear(frame("OH2RCH*,WIDE1-1", source="OH2XYZ", info=b">x"))
    assert rig.tnc.sent == []


def test_a_packet_that_came_from_the_internet_is_not_repeated() -> None:
    rig = Rig()
    rig.hear(frame("TCPIP*,WIDE1-1", info=b">a"))
    rig.hear(frame("WIDE1-1,TCPXX*", info=b">b"))
    assert rig.tnc.sent == []


def test_a_packet_heard_on_the_hf_radio_is_repeated_nowhere_and_is_not_held_against_the_same_heard_on_fm() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    assert rig.tnc.sent == [] and rig.hf.sent == [] and rig.hf.stats.digipeated == 0  # type: ignore[attr-defined]
    rig.hear(frame("WIDE1-1"))
    assert len(rig.tnc.sent) == 1 and rig.hf.sent == [], (
        "the same on FM is repeated, on FM: what the HF radio hears goes into no table"
    )


def test_what_the_hf_radio_hears_takes_nothing_of_the_fm_radios_burst_or_its_table() -> None:
    rig = Rig()
    for n in range(BURST_MAX + 2):
        rig.hear(frame(source=f"OH3AB{n}", info=f">{n}".encode()), radio_id=HF_ID)
    assert len(rig.digi.seen_on(FM_ID)) == 0 and len(rig.digi.seen_on(HF_ID)) == 0, (
        "the HF radio does not digipeat: what it hears is in no table"
    )
    for n in range(BURST_MAX):
        rig.hear(frame(source=f"OH3AB{n}", info=f">{n}".encode()))
    assert len(rig.tnc.sent) == BURST_MAX and rig.stats.digipeat_held == 0


@pytest.mark.parametrize("second", ["fillin", "off"])
def test_a_second_radio_that_may_repeat_repeats_on_itself_while_its_own_digipeater_is_on(second: str) -> None:
    specs = (
        RadioSpec(FM_ID, "fm", "kiss", "", True, 1, settings={"digipeat": "fillin"}),
        RadioSpec(HF_ID, "fm", "kiss", "", True, 2, settings={"digipeat": second}),
    )
    rig = Rig(specs)
    # (radio 2, here of an FM type that is allowed a digipeater)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    assert rig.tnc.sent == [], "what radio 2 hears is never sent on radio 1 (no row from one radio to another)"
    assert len(rig.hf.sent) == (1 if second == "fillin" else 0), (
        "radio 2 repeats on itself while its own digipeater is on (rule 3.4)"
    )
    assert rig.hf.stats.digipeated == len(rig.hf.sent) and rig.stats.digipeated == 0, "each radio counts its own"  # type: ignore[attr-defined]
    rig.hear(frame("WIDE1-1"))
    assert len(rig.tnc.sent) == 1


def test_two_radios_that_repeat_each_keep_their_own_duplicate_table_and_burst() -> None:
    specs = (
        RadioSpec(FM_ID, "fm", "kiss", "", True, 1, settings={"digipeat": "fillin"}),
        RadioSpec(HF_ID, "fm", "kiss", "", True, 2, settings={"digipeat": "fillin"}),
    )
    rig = Rig(specs)
    rig.hear(frame("WIDE1-1"))
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    assert len(rig.tnc.sent) == 1 and len(rig.hf.sent) == 1, (
        "the same frame within 30 s is repeated on each radio that heard it"
    )
    for n in range(BURST_MAX):
        rig.hear(frame(source=f"OH3AB{n}", info=b">%d" % n))
    assert len(rig.tnc.sent) == BURST_MAX and rig.stats.digipeat_held == 1, "radio 1's burst is full"
    rig.hear(frame(source="OH3ABC", info=b">on 2"), radio_id=HF_ID)
    assert len(rig.hf.sent) == 2 and rig.hf.stats.digipeat_held == 0, "radio 1's burst does not hold radio 2's frame"  # type: ignore[attr-defined]


def test_a_third_party_packet_an_igate_puts_on_the_air_is_repeated_the_tcpip_inside_it_does_not_count() -> None:
    rig = Rig()
    info = b"}OH2XYZ>APRS,TCPIP,OH7JHF-1*::OH2GBA-7 :hi{12"
    rig.hear(frame("WIDE1-1", source="OH7JHF-1", info=info))
    assert rig.lines() == [f"OH7JHF-1>APRS,OH2GBA*:{info.decode()}"]


def test_nogate_and_rfonly_keep_a_packet_off_the_internet_not_off_the_radio() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1,NOGATE", info=b">a"))
    rig.hear(frame("WIDE1-1,RFONLY", source="OH2ABC", info=b">b"))
    assert rig.lines() == ["OH2XYZ>APRS,OH2GBA*,NOGATE:>a", "OH2ABC>APRS,OH2GBA*,RFONLY:>b"]


def test_nothing_is_repeated_while_the_digipeater_is_off() -> None:
    rig = Rig()
    rig.config = replace(rig.config, digi_enabled=False)
    rig.hear(frame())
    assert rig.tnc.sent == [] and rig.stats.digipeated == 0
    rig.config = replace(rig.config, digi_enabled=True)
    rig.hear(frame())
    assert len(rig.tnc.sent) == 1, "(a packet heard while it was off is not held against the next copy)"


def test_the_default_settings_digipeat_nothing() -> None:
    rig = Rig()
    rig.config = ON_AIR
    rig.hear(frame())
    assert rig.tnc.sent == []


@pytest.mark.parametrize("call", ["", "N0CALL", "not a call"])
def test_nothing_is_repeated_without_a_call_and_the_log_says_so_once(
    call: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, "neoaprs.interlock")
    rig = Rig(station_call=call)
    rig.hear(frame(info=b">a"))
    rig.hear(frame(info=b">b"))
    assert rig.tnc.sent == [] and len([r for r in caplog.records if r.getMessage().startswith("no digipeat sent")]) == 1


@pytest.mark.parametrize(
    "state", [Source.State.SILENT, Source.State.WAITING, Source.State.CONNECTING, Source.State.STOPPED]
)
def test_nothing_is_repeated_while_the_radio_is_not_usable(state: Source.State) -> None:
    rig = Rig()
    rig.tnc.state = state
    rig.hear(frame())
    assert rig.tnc.sent == [] and rig.stats.digipeated == 0


def test_a_tnc_that_does_not_take_the_frame_counts_nothing(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, "neoaprs.digipeater")
    rig = Rig()
    rig.tnc.takes = False
    rig.hear(frame())
    assert rig.stats.digipeated == 0 and rig.stats.digipeat_held == 0
    assert [r.getMessage() for r in caplog.records] == [
        "the digipeated frame of OH2XYZ was not sent: the TNC would not take it"
    ]


def test_a_packet_on_the_air_that_names_no_radio_is_one_heard_on_radio_1() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1"), radio_id=None)
    assert rig.lines() == [f"OH2XYZ>APRS,OH2GBA*:{INFO.decode()}"]


def test_only_the_path_differs_from_the_frame_that_was_heard() -> None:
    rig = Rig()
    heard = ax25.Frame(
        ax25.Address.parse("APZ123"),
        ax25.Address.parse("OH2XYZ-9"),
        (ax25.Address.parse("WIDE1-1"), ax25.Address.parse("WIDE2-1")),
        info=bytes(range(32, 256)) + b"\x00\xff",
    )
    raw = ax25.encode(heard)
    rig.hear(heard)
    [sent] = rig.tnc.sent
    out = ax25.encode(sent)
    assert (sent.source, sent.destination, sent.info, sent.control, sent.pid) == (
        heard.source,
        heard.destination,
        heard.info,
        heard.control,
        heard.pid,
    )
    assert out[:14] == raw[:14] and out[-len(heard.info) - 2 :] == raw[-len(heard.info) - 2 :], (
        "destination, source, control, PID and information field are the bytes that came"
    )
    assert len(out) == len(raw) and out != raw
    assert ax25.decode(out) == sent


def _address(call: str, ssid: int, flags: int) -> bytes:
    return bytes(ord(c) << 1 for c in call.ljust(6)) + bytes([flags | (ssid << 1)])


def test_the_address_flag_bits_of_the_destination_and_the_source_go_out_as_they_came() -> None:
    rig = Rig()
    info = b">test"
    # (C bits of a response, reserved bits clear)
    raw = _address("APRS", 0, 0x00) + _address("OH2XYZ", 0, 0x80) + _address("WIDE1", 1, 0x01) + b"\x03\xf0" + info
    heard = ax25.decode(raw)
    rig.digi.on_packet(packet_of("in", raw, heard, rig.clock()))
    [out] = rig.tnc.raw
    assert out[:14] == raw[:14], (
        "the destination and the source are the bytes that came, not those encode() would write"
    )
    assert out[14:21] == _address("OH2GBA", 0, 0xE1), "only the path is encoded again: our call, used, last"
    assert out[21:] == raw[21:]


def test_the_duplicate_check_counts_the_destination_without_its_ssid() -> None:
    rig = Rig()
    rig.hear(frame("WIDE1-1", destination="APRS"))
    rig.clock.advance(5)
    rig.hear(frame("WIDE1-1", destination="APRS-1"))
    assert len(rig.tnc.sent) == 1, (
        "the same source, destination call and information field is the same packet (WB2OSZ's digipeater algorithm)"
    )


def test_not_more_than_a_few_frames_go_out_in_a_burst_and_it_goes_on_when_the_window_has_passed() -> None:
    rig = Rig()
    for n in range(BURST_MAX + 3):
        rig.hear(frame(source=f"OH3AB{n}", info=f">{n}".encode()))
    assert len(rig.tnc.sent) == BURST_MAX and rig.stats.digipeat_held == 3
    rig.clock.advance(BURST_WINDOW_SEC)
    rig.hear(frame(source="OH3ABL", info=b">later"))
    assert len(rig.tnc.sent) == BURST_MAX + 1 and rig.stats.digipeated == BURST_MAX + 1


def test_a_digipeated_frame_is_told_in_the_log_at_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = Rig()
    rig.hear(frame("WIDE1-1,WIDE2-1"))
    assert [r.getMessage() for r in caplog.records] == [
        "digipeated OH2XYZ>APRS: the path WIDE1-1,WIDE2-1 is sent as OH2GBA*,WIDE2-1"
    ]


# ---- the whole daemon: a fake radio on the loopback


async def test_a_packet_that_asks_for_wide1_1_comes_back_on_the_line_with_our_call_used(tmp_path: Path) -> None:
    e = Env(tmp_path, settings={"digi/enabled": "wide"})
    await e.start()
    e.feed(on_air("OH2XYZ", INFO, path="WIDE1-1,WIDE2-1"))
    [out] = await said(e)
    assert out.tnc2() == f"OH2XYZ>APRS,OH2GBA*,WIDE2-1:{INFO.decode()}"
    await until(lambda: e.tnc.stats.digipeated == 1)
    sent = [p for p in await e.packets() if p.direction == "out"]
    assert [p.path for p in sent] == [("OH2GBA*", "WIDE2-1")]
    await e.stop()


async def test_the_daemon_digipeats_nothing_with_the_default_settings(tmp_path: Path) -> None:
    e = Env(tmp_path)
    await e.start()
    e.feed(on_air("OH2XYZ", INFO, path="WIDE1-1,WIDE2-1"))
    await until(lambda: e.tnc.stats.packets == 1)
    assert await said(e, 1, 0.3) == [] and e.tnc.stats.digipeated == 0
    await e.stop()


# ---- the edges: bytes that are no frame, a table that grows, no counters


def test_bytes_that_do_not_decode_as_a_frame_are_not_repeated_and_not_an_error() -> None:
    rig = Rig()
    good = rig.hear(frame())
    rig.tnc.sent.clear()
    rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
    # (heard on the radio, but the parser of the Tnc and ours do not agree: nothing is sent)
    rig.digi.on_packet(replace(good, raw=b"\x01\x02\x03"))
    assert rig.tnc.sent == []


def test_the_table_of_what_was_heard_is_cleared_of_the_old_when_it_grows_too_large() -> None:
    rig = Rig()
    rig.digi.seen_on(FM_ID).keep_max = 5
    # (six packets that are not ours to repeat, heard at the same minute)
    for n in range(6):
        rig.hear(frame("WIDE2-1", info=b">%d" % n))
    rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
    # (the seventh: the six old ones are over the window and are dropped)
    rig.hear(frame("WIDE2-1", info=b">late"))
    assert len(rig.digi.seen_on(FM_ID)) == 1
    # (a packet heard long ago is a new one again)
    rig.hear(frame("WIDE1-1", info=b">0"))
    assert len(rig.tnc.sent) == 1


# ---- a Mercury radio with its digipeater ticked: the same rule, the slow channel's care


def mercury(tick: bool = True) -> Rig:
    """Radio 1 (Packet) with its fill-in on and radio 2 (Mercury) with it `tick`, a pause of one
    frame-time; `send` runs the timer past it."""
    rig = hf_rig()
    rig.set(digi_enabled=True)
    if not tick:
        rig.set(radios=tuple(replace(r, settings={**r.settings, "digipeat": "off"}) for r in rig.config.radios))
    return rig


def send(rig: Rig) -> None:
    ticks(rig, 10)


@pytest.mark.parametrize(
    ("path", "out"),
    [
        ("WIDE1-1", "OH2GBA*"),
        ("WIDE1-1,WIDE2-1", "OH2GBA*,WIDE2-1"),
        ("OH2RCH*,OH2GBA,WIDE2-1", "OH2RCH,OH2GBA*,WIDE2-1"),
    ],
)
def test_on_mercury_wide1_1_and_our_call_are_repeated_with_the_hop_marked_used_byte_for_byte(
    path: str, out: str
) -> None:
    rig = mercury()
    heard = rig.hear(frame(path), radio_id=HF_ID)
    send(rig)
    assert rig.hf.lines() == [f"OH2XYZ>APRS,{out}:{INFO.decode()}"] and rig.tnc.sent == []
    [raw] = rig.hf.raw
    assert (
        len(raw) == len(heard.raw)
        and raw[:14] == heard.raw[:14]
        and raw[-len(INFO) - 2 :] == heard.raw[-len(INFO) - 2 :]
    )


def test_on_mercury_with_the_tick_off_nothing_is_repeated() -> None:
    rig = mercury(tick=False)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    send(rig)
    assert rig.hf.sent == [] and rig.hf.stats.digipeated == rig.hf.stats.digipeat_held == 0


def test_a_third_party_frame_is_not_repeated_on_mercury_and_still_is_on_packet() -> None:
    rig = mercury()
    info = b"}OH2XYZ>APRS,TCPIP,OH7JHF-1*::OH2GBA-7 :hi{12"
    rig.hear(frame("WIDE1-1", source="OH7JHF-1", info=info), radio_id=HF_ID)
    rig.hear(frame("WIDE1-1", source="OH7JHF-1", info=info))
    send(rig)
    assert rig.hf.sent == [] and rig.tnc.lines() == [f"OH7JHF-1>APRS,OH2GBA*:{info.decode()}"]


@pytest.mark.parametrize(
    "info", [b":OH2GBA   :for us{3", b":OH2GBA-12:for our pair{3", b":OH2GAX   :?APRSP", b"?APRS?"]
)
def test_a_message_to_us_and_a_query_are_not_repeated_on_mercury_and_still_are_on_packet(info: bytes) -> None:
    rig = mercury()
    rig.set(pairs=(PairSpec(FM_ID, HF_ID, True, 12),))
    rig.hear(frame("WIDE1-1", info=info), radio_id=HF_ID)
    rig.hear(frame("WIDE1-1", info=info))
    send(rig)
    assert rig.hf.sent == [] and len(rig.tnc.sent) == 1 and rig.hf.stats.digipeat_held == 0


@pytest.mark.parametrize(
    ("path", "source"),
    [("TCPIP*,WIDE1-1", "OH2XYZ"), ("WIDE1-1,TCPXX*", "OH2XYZ"), ("WIDE1-1", "OH2GBA"), ("OH2GBA*,WIDE1-1", "OH2XYZ")],
)
def test_on_mercury_internet_packets_our_own_and_a_frame_we_repeated_are_never_repeated(path: str, source: str) -> None:
    rig = mercury()
    rig.hear(frame(path, source=source), radio_id=HF_ID)
    send(rig)
    assert rig.hf.sent == []


def test_on_mercury_a_packet_heard_again_within_thirty_seconds_is_not_repeated_again() -> None:
    rig = mercury()
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    send(rig)
    rig.hear(frame("WIDE1-1"), radio_id=HF_ID)
    send(rig)
    assert len(rig.hf.sent) == 1 and len(rig.digi.seen_on(HF_ID)) == 0, "the Passer's table alone"
