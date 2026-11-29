"""Three stations on one Mercury channel, each with its digipeater ticked and the second with a pair
to its Packet radio, hand each other every frame they send (neoaprs/services/digipeater.py,
passrows.py): no station sends a packet twice, nothing comes back, nothing is both crossed and
repeated, and each stays within its budget.
"""

from collections import Counter
from dataclasses import dataclass, replace

import pytest

from neoaprs import ax25
from neoaprs.coded import Reason
from neoaprs.mercury import FRAME_SEC
from neoaprs.packet import DuplicateKey, duplicate_key
from neoaprs.pairsetting import PairSpec
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.services.passlimits import SLOW_PASS_MAX, SLOW_PASS_WINDOW_SEC, SLOW_REPEAT_MAX
from tests.support.clock import FixedClock
from tests.test_digipeater import Rig, frame, hf_rig
from tests.test_pass_rows import msg

A, B, C = "OH2AAA", "OH2BBB", "OH2CCC"
STEP_SEC = 0.1
FRAME_STEPS = round(FRAME_SEC / STEP_SEC)
LAG_STEPS = 7  # the busy detector's lag, about 0.7 s (docs/mercury.md)
KEYED = Reason("the radio is transmitting", "radio.transmitting")
BUSY = Reason("the channel is busy", "radio.channel_busy")


@dataclass(frozen=True)
class Sent:
    at: float  # seconds after the first frame
    station: str
    radio: str  # "Mercury" or "Packet"
    line: str


def key(f: ax25.Frame) -> DuplicateKey:
    return duplicate_key(str(f.source), str(f.destination), f.info)


class Channel:
    """The three stations on one clock and one channel. A frame on Mercury is on the air for a
    frame-time: its sender's radio is keyed, the others' channel is busy from the detector's lag
    on, and at its end every other station decodes it unless another frame overlapped it."""

    def __init__(self, mode: str = "fillin") -> None:
        self.clock = FixedClock()
        self.start = self.clock()
        self.mode = mode
        self.stations: dict[str, Rig] = {
            call: hf_rig(
                *((PairSpec(FM_ID, HF_ID, True, 12),) if call == B else ()),
                slot=None,
                station_call=call,
                clock=self.clock,
            )
            for call in (A, B, C)
        }
        for rig in self.stations.values():
            rig.set(
                radios=tuple(
                    replace(r, settings={**r.settings, "digipeat": mode}) if r.id == HF_ID else r
                    for r in rig.config.radios
                )
            )
        self.trace: list[Sent] = []
        self._read = {(call, radio): 0 for call in self.stations for radio in (FM_ID, HF_ID)}
        self._step = 0
        # (first step, step after the last, sender, frame)
        self._air: list[tuple[int, int, str, ax25.Frame]] = []

    def hear(self, f: ax25.Frame, by: tuple[str, ...] = (A, B, C), radio: int = HF_ID) -> None:
        """A frame of a station outside the three, heard by those named."""
        for call in by:
            self.stations[call].hear(f, radio_id=radio)

    def run(self, seconds: float = 60) -> None:
        for _ in range(round(seconds / STEP_SEC)):
            self.clock.advance(STEP_SEC)
            self._step += 1
            self._decode()
            for call, rig in self.stations.items():
                rig.hf.held = self._held(call)
                rig.digi.passer.tick()
            self._collect()

    def _held(self, call: str) -> str:
        now = self._step
        if any(first <= now < after and sender == call for first, after, sender, _ in self._air):
            return KEYED
        if any(first + LAG_STEPS <= now < after for first, after, _, _ in self._air):
            return BUSY
        return ""

    def _decode(self) -> None:
        for first, after, sender, f in [a for a in self._air if a[1] == self._step]:
            overlapped = {
                s for b, e, s, _ in self._air if b < after and first < e and (b, e, s) != (first, after, sender)
            }
            for call, rig in self.stations.items():
                if call != sender and not overlapped:
                    rig.hear(f, radio_id=HF_ID)

    def _collect(self) -> None:
        for call, rig in self.stations.items():
            for radio, line in ((HF_ID, rig.hf), (FM_ID, rig.tnc)):
                for f in line.sent[self._read[(call, radio)] :]:
                    at = round(self._step * STEP_SEC, 1)
                    self.trace.append(Sent(at, call, "Mercury" if radio == HF_ID else "Packet", f.tnc2()))
                    rig.hear(f, "out", radio_id=radio)
                    if radio == HF_ID:
                        self._air.append((self._step, self._step + FRAME_STEPS, call, f))
                self._read[(call, radio)] = len(line.sent)

    def check(self) -> None:
        """No station sends a packet twice on a radio, no packet is both crossed and repeated, no frame
        shows two of the stations' calls used, and each keeps its budget."""
        frames = {
            (call, radio): rig.line(radio).sent for call, rig in self.stations.items() for radio in (FM_ID, HF_ID)
        }
        for (call, _radio), sent in frames.items():
            assert max(Counter(key(f) for f in sent).values(), default=0) <= 1, f"{call} sent a packet twice"
        crossed = {key(f) for f in frames[(B, FM_ID)]} | {
            key(f) for f in frames[(B, HF_ID)] if any(h.repeated and (h.call, h.ssid) == (B, 12) for h in f.path)
        }
        repeated = {
            key(f)
            for (call, radio), sent in frames.items()
            for f in sent
            if radio == HF_ID and any(h.repeated and h.call == call and h.ssid == 0 for h in f.path)
        }
        assert not crossed & repeated, "nothing is both crossed and repeated"
        ours = {(A, 0), (B, 0), (C, 0), (B, 12)}
        for sent in frames.values():
            for f in sent:
                used = Counter((h.call, h.ssid) for h in f.path if h.repeated and (h.call, h.ssid) in ours)
                assert max(used.values(), default=0) <= 1, f"{f.tnc2()} came back"
                assert self.mode == "wide" or sum(used.values()) <= 1, f"{f.tnc2()} went through two fill-ins"
        for call in self.stations:
            times: list[tuple[float, bool]] = [
                (s.at, f"{call}*" in s.line.split(":")[0])
                for s in self.trace
                if (s.station, s.radio) == (call, "Mercury")
            ]
            for at, _ in times:
                window = [repeat for t, repeat in times if at <= t < at + SLOW_PASS_WINDOW_SEC]
                assert len(window) <= SLOW_PASS_MAX and sum(window) <= SLOW_REPEAT_MAX, f"{call} went over its budget"


WIDE = frame("WIDE1-1", source="OH3XYZ", info=b">hello")


def test_a_wide1_1_frame_heard_by_all_three_is_repeated_once_by_the_earliest_slot_and_the_others_keep_quiet() -> None:
    air = Channel()
    air.hear(WIDE)
    air.run()
    air.check()
    assert air.trace == [Sent(11.4, A, "Mercury", "OH3XYZ>APRS,OH2AAA*:>hello")]
    assert [rig.hf.stats.digipeat_held for rig in air.stations.values()] == [0, 0, 0], "dropped on hearing it, not held"


def test_two_stations_that_draw_the_same_slot_both_send_and_the_third_sends_after_the_clear() -> None:
    air = Channel()
    air.hear(frame("WIDE1-1", source="OH3XYZ", info=b">hello 13"))
    air.run()
    air.check()
    assert air.trace == [
        Sent(3.8, B, "Mercury", "OH3XYZ>APRS,OH2BBB*:>hello 13"),
        Sent(3.8, C, "Mercury", "OH3XYZ>APRS,OH2CCC*:>hello 13"),
        Sent(15.2, A, "Mercury", "OH3XYZ>APRS,OH2AAA*:>hello 13"),
    ], "the two overlap, so none decodes either; each sends its copy once"


def test_a_wide1_1_frame_heard_by_one_station_only_is_repeated_by_it_and_its_copy_by_nobody() -> None:
    air = Channel()
    air.hear(WIDE, by=(A,))
    air.run()
    air.check()
    assert air.trace == [Sent(11.4, A, "Mercury", "OH3XYZ>APRS,OH2AAA*:>hello")]


def test_a_frame_naming_one_stations_call_is_repeated_by_that_station_alone() -> None:
    air = Channel()
    air.hear(frame("OH2BBB", source="OH3XYZ", info=b">for B"))
    air.run()
    air.check()
    assert air.trace == [Sent(19.0, B, "Mercury", "OH3XYZ>APRS,OH2BBB*:>for B")]


def test_a_frame_for_the_pairs_call_crosses_once_and_is_repeated_by_nobody() -> None:
    air = Channel()
    air.hear(frame("OH2BBB-12", source="OH3XYZ", info=msg()))
    air.run()
    air.check()
    assert air.trace == [Sent(0.1, B, "Packet", f"OH3XYZ>APRS,OH2BBB-12*:{msg().decode()}")]


def test_a_frame_for_the_pairs_call_from_packet_crosses_onto_mercury_and_no_station_repeats_it() -> None:
    air = Channel()
    air.hear(frame("OH2BBB-12,WIDE2-1", source="OH3XYZ", info=msg()), by=(B,), radio=FM_ID)
    air.run()
    air.check()
    assert air.trace == [Sent(0.1, B, "Mercury", f"OH3XYZ>APRS,OH2BBB-12*,WIDE2-1:{msg().decode()}")]


def test_an_ack_with_wide1_1_is_repeated_once() -> None:
    air = Channel()
    air.hear(frame("WIDE1-1", source="OH3XYZ", info=b":OH2GAX   :ack12"))
    air.run()
    air.check()
    assert air.trace == [Sent(3.8, C, "Mercury", "OH3XYZ>APRS,OH2CCC*::OH2GAX   :ack12")]


@pytest.mark.parametrize("heard_by", [(A, B, C), (B,)])
def test_every_case_again_and_again_for_six_minutes_keeps_each_station_within_its_budget(
    heard_by: tuple[str, ...],
) -> None:
    air = Channel()
    for n in range(4):
        air.hear(frame("WIDE1-1", source=f"OH3AB{n}", info=b">hello"), by=heard_by)
        air.run(30)
        air.hear(frame("OH2BBB", source=f"OH3AC{n}", info=b">for B"))
        air.run(30)
        air.hear(frame("OH2BBB-12", source=f"OH3AD{n}", info=msg(n)), by=(B,), radio=FM_ID)
        air.run(30)
    air.check()
    held = air.stations[B].hf.stats
    assert held.digipeat_held > 0 and held.passed[FM_ID].held > 0, "B's budget held repeats and crossings"


# ---- three Wide digipeaters on the channel


def test_a_wide2_2_frame_heard_by_all_three_wide_stations_is_repeated_once_as_the_others_heard_it_already() -> None:
    air = Channel("wide")
    air.hear(frame("WIDE2-2", source="OH3XYZ", info=b">far"))
    air.run(120)
    air.check()
    assert air.trace == [Sent(3.8, B, "Mercury", "OH3XYZ>APRS,OH2BBB*,WIDE2-1:>far")], (
        "the earliest slot repeats; the others drop theirs on its copy, and its copy is a duplicate to them"
    )


def test_a_wide2_2_frame_heard_by_one_wide_station_goes_two_hops_through_the_others_and_ends() -> None:
    air = Channel("wide")
    air.hear(frame("WIDE2-2", source="OH3XYZ", info=b">far"), by=(A,))
    air.run(120)
    air.check()
    assert air.trace == [
        Sent(7.6, A, "Mercury", "OH3XYZ>APRS,OH2AAA*,WIDE2-1:>far"),
        Sent(22.8, B, "Mercury", "OH3XYZ>APRS,OH2AAA,OH2BBB*:>far"),
    ], "C drops its copy on B's, and nobody repeats B's: its path is used up"


def test_a_trapped_frame_goes_one_hop_among_three_wide_stations() -> None:
    air = Channel("wide")
    air.hear(frame("WIDE5-5", source="OH3XYZ", info=b">greedy"))
    air.run(120)
    air.check()
    assert air.trace == [Sent(19.0, C, "Mercury", "OH3XYZ>APRS,OH2CCC*:>greedy")]
