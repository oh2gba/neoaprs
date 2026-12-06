"""Our own objects and the email gateway with two radios (services/sender.py, ownobjects.py): the
sender sees the radios by id; an object goes out on the radios its choice names while they are on,
else on the one that is on.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs import ax25
from neoaprs.beaconrule import beacon_radios
from neoaprs.message import EMAIL_GATEWAY
from neoaprs.ownlog import OwnLog
from neoaprs.ownobject import OwnObject
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.services.ownobjects import OwnObjects
from neoaprs.services.sender import Sender
from tests.support.clock import FixedClock
from tests.support.env import remember_stop
from tests.support.mercuryworld import World
from tests.support.rig import OwnRig
from tests.support.seamshapes import LiveShape, RegistryShape
from tests.support.storedb import log_at
from tests.support.stubtnc import StubTnc
from tests.support.testair import hf_frames


def frames_of(radio: object) -> list[ax25.Frame]:
    """The frames a station's radio was handed, the packets of a packed Mercury frame each."""
    return [frame for payload in getattr(radio, "frames_in") for frame in hf_frames(payload)]  # noqa: B009


async def test_an_object_goes_out_on_the_radio_it_was_given_and_on_both_when_asked(tmp_path: Path) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OH2A", 60.17, 24.94, fm=True, hf=True)
    await w.start()
    radios = a.ctl.sender.radios
    assert [r.id for r in radios.enabled()] == [FM_ID, HF_ID] == [r.id for r in radios.senders()]
    assert [r.id for r in a.ctl.sender.radios_for((HF_ID,))] == [HF_ID] and [
        r.id for r in a.ctl.sender.radios_for((FM_ID, HF_ID))
    ] == [FM_ID, HF_ID]
    a.ctl.ownobjects.set("FMONLY", "object", 60.2, 24.9, "/", ">", "on FM", radios=(FM_ID,))
    a.ctl.ownobjects.set("HFONLY", "object", 60.3, 24.8, "/", "-", "over HF", radios=(HF_ID,))
    a.ctl.ownobjects.set("BOTH", "object", 60.4, 24.7, "/", "r", "on both", radios=(FM_ID, HF_ID))
    await w.until(
        lambda: (
            len([f for f in frames_of(a.radio) if b";" in f.info]) >= 2
            and len([f for f in frames_of(a.hf_radio) if b";" in f.info]) >= 2
        ),
        10.0,
    )
    fm_names = {f.info[1:10].rstrip() for f in frames_of(a.radio) if f.info.startswith(b";")}
    hf_names = {f.info[1:10].rstrip() for f in frames_of(a.hf_radio) if f.info.startswith(b";")}
    assert fm_names == {b"FMONLY", b"BOTH"} and hf_names == {b"HFONLY", b"BOTH"}
    assert {f.path_text for f in frames_of(a.hf_radio)} == {"WIDE1-1"}, "over HF every frame goes by the radio's path"
    assert a.ctl.ownobjects.get("HFONLY") is not None and a.ctl.ownobjects.get("HFONLY").radios == (HF_ID,)  # type: ignore[union-attr]
    assert [a.ctl.ownobjects.get(name).radios for name in ("FMONLY", "HFONLY", "BOTH")] == [
        (FM_ID,),
        (HF_ID,),
        (FM_ID, HF_ID),
    ]  # type: ignore[union-attr]
    with pytest.raises(Exception, match="not the radios of an object"):
        a.ctl.ownobjects.set("BAD", "object", 60.4, 24.7, "/", "r", "x", radios=(0,))


async def test_with_one_radio_on_an_object_goes_on_that_radio_whatever_it_was_given(tmp_path: Path) -> None:
    w = World(tmp_path, frame_sec=0.2)
    c = await w.add("OH2C", 61.5, 23.8, fm=False, hf=True)
    await w.start()
    radios = c.ctl.sender.radios
    assert [r.id for r in radios.enabled()] == [HF_ID] == [r.id for r in radios.senders()]
    assert [r.id for r in c.ctl.sender.radios_for((FM_ID,))] == [HF_ID], (
        "radio 1 is off: the one radio that sends takes what was meant for it"
    )
    c.ctl.ownobjects.set("FMSAID", "object", 61.5, 23.9, "/", ">", "said fm", radios=(FM_ID,))
    await w.until(lambda: any(f.info.startswith(b";FMSAID") for f in frames_of(c.hf_radio)), 10.0)
    assert c.ctl.ownobjects.get("FMSAID").radios == (FM_ID,), "the choice is kept for the day the FM radio is on"  # type: ignore[union-attr]


async def test_the_email_gateway_is_the_fm_radios_and_the_mercury_radio_alone_carries_a_mail_too(
    tmp_path: Path,
) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OH2A", 60.17, 24.94, fm=True, hf=True)
    c = await w.add("OH2C", 61.5, 23.8, fm=False, hf=True)
    await w.start()
    await a.ctl.messaging.send(EMAIL_GATEWAY, "john@example.org hello")
    await w.until(lambda: any(b":EMAIL-2" in f.info for f in frames_of(a.radio)), 10.0)
    assert not any(b":EMAIL-2" in f.info for f in frames_of(a.hf_radio)), "a mail never goes over HF"
    await c.ctl.messaging.send(EMAIL_GATEWAY, "john@example.org hello")
    await w.until(lambda: any(b":EMAIL-2" in f.info for f in frames_of(c.hf_radio)), 10.0)
    assert c.radio is None, "the one radio that can send, of any kind: the mail that was refused before goes on it"


# ---- the rules of our objects with two radios, on the station's radios over stub lines


class Two(OwnRig):
    """Our objects on two radios, radio 1's line `tnc` and radio 2's `hf`; `switch` turns one on or
    off as the settings would, and the radios have it at once."""

    def __init__(self, log: OwnLog, clock: FixedClock, **changes: object) -> None:
        super().__init__(log, clock, **changes)
        self.hf = StubTnc()
        lines = {FM_ID: self.tnc, HF_ID: self.hf}
        self.shapes = [LiveShape(spec, self.config.radios, lines[spec.id]) for spec in self.config.radios]  # type: ignore[arg-type]
        self.sender = Sender(RegistryShape(self.shapes), lambda: self.config, clock, spacing_sec=10.0)
        self.objects = OwnObjects(self.sender, lambda: self.config, log, clock=clock, tick_sec=3600.0)

    async def start(self) -> "Two":
        await self.objects.start()
        remember_stop(self.objects.stop)
        return self

    def switch(self, **on: bool) -> None:
        self.set(**on)
        for shape in self.shapes:
            shape.spec, shape.specs = self.config.radio(shape.id) or shape.spec, self.config.radios

    def make(self, name: str, **values: object) -> OwnObject:
        return self.objects.set(name, "object", 60.2, 24.9, "/", ">", **{"comment": name.lower(), **values})  # type: ignore[arg-type]

    def run(self, seconds: int, step: int = 1) -> None:
        self.look(self.objects.tick, seconds, step)

    def timed(self, seconds: int) -> list[tuple[int, str, str]]:
        """Ticks once a second for this long, the first now: what went out, as (seconds from now,
        the line `fm` or `hf`, the object's name)."""
        out: list[tuple[int, str, str]] = []
        for t in range(seconds + 1):
            before = {"fm": len(self.tnc.sent), "hf": len(self.hf.sent)}
            self.objects.tick()
            for word, line in (("fm", self.tnc), ("hf", self.hf)):
                out += [(t, word, f.info[1:10].rstrip().decode()) for f in line.sent[before[word] :]]
            self.clock.advance(1)
        return out


async def two_at(tmp_path: Path, **changes: object) -> Two:
    log, _, clock = await log_at(tmp_path, OwnLog)
    return await Two(log, clock, **changes).start()


def names(line: StubTnc) -> list[str]:
    return [f.info[1:10].rstrip().decode() for f in line.sent if f.info.startswith(b";")]


@pytest.mark.parametrize(("fm", "hf"), [(False, True), (True, False)])
async def test_an_object_none_of_whose_radios_is_on_goes_on_the_one_radio_that_is_and_has_its_own_again_once_one_is_on(
    tmp_path: Path, fm: bool, hf: bool
) -> None:
    rig = await two_at(tmp_path, fm_enabled=fm, hf_enabled=hf)
    on, off = (rig.tnc, rig.hf) if fm else (rig.hf, rig.tnc)
    for name, radios in (("FMOBJ", (FM_ID,)), ("HFOBJ", (HF_ID,)), ("BOTHOBJ", (FM_ID, HF_ID))):
        rig.make(name, radios=radios)
    rig.run(30)
    assert sorted(names(on)) == ["BOTHOBJ", "FMOBJ", "HFOBJ"] and names(off) == [], (
        "one radio on: every object goes on it, as before the radios were by id"
    )
    assert [rig.objects.get(name).radios for name in ("FMOBJ", "HFOBJ", "BOTHOBJ")] == [
        (FM_ID,),
        (HF_ID,),
        (FM_ID, HF_ID),
    ], "each keeps its own radios"  # type: ignore[union-attr]
    rig.switch(fm_enabled=True, hf_enabled=True)
    assert [
        [r.id for r in rig.sender.radios_for(rig.objects.get(name).radios)] for name in ("FMOBJ", "HFOBJ", "BOTHOBJ")
    ] == [[FM_ID], [HF_ID], [FM_ID, HF_ID]]  # type: ignore[union-attr]
    rig.tnc.sent.clear()
    rig.hf.sent.clear()
    rig.run(120)
    assert set(names(rig.tnc)) == {"FMOBJ", "BOTHOBJ"} and set(names(rig.hf)) == {"HFOBJ", "BOTHOBJ"}, (
        "with both on, each goes on its own radios again"
    )


async def test_a_new_object_is_ticked_as_the_one_saved_last_and_a_changed_one_keeps_its_own(tmp_path: Path) -> None:
    rig = await two_at(tmp_path, fm_enabled=False, hf_enabled=True)
    assert rig.make("NEW").radios == (HF_ID,), "no radio named: the one radio that can send, here the HF one"
    assert rig.make("SAID", radios=(FM_ID,)).radios == (FM_ID,), "a radio named (the page names one) is kept as named"
    assert rig.make("IDS", radios=(FM_ID, HF_ID)).radios == (FM_ID, HF_ID)
    rig.switch(fm_enabled=True, hf_enabled=True)
    assert rig.make("NEW", comment="moved").radios == (HF_ID,), "a change that names no radio keeps the object's"
    assert rig.make("NEWER").radios == (FM_ID, HF_ID), "both on: as the object saved last with radios named"
    assert (
        rig.make("ONFM", radios=(FM_ID,)).radios == (FM_ID,)
        and rig.make("NEWEST").radios == (FM_ID,)
        and rig.objects.new_radios() == (FM_ID,)
    )


async def test_the_pause_between_our_frames_is_each_radios_own(tmp_path: Path) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    rig.make("FMONE", radios=(FM_ID,))
    rig.make("FMTWO", radios=(FM_ID,))
    rig.make("HFONE", radios=(HF_ID,))
    sent = rig.timed(12)
    assert [(t, line) for t, line, _ in sent] == [(0, "fm"), (1, "hf"), (10, "fm")], (
        "two objects on one radio go ten seconds apart; one due on the other radio does not wait for that pause"
    )
    assert {name for _, line, name in sent if line == "fm"} == {"FMONE", "FMTWO"} and [
        name for _, line, name in sent if line == "hf"
    ] == ["HFONE"]


async def test_an_object_on_both_goes_on_both_in_one_tick_and_its_kill_goes_where_it_went(tmp_path: Path) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    rig.make("HFONLY", radios=(HF_ID,))
    rig.run(1)
    assert (names(rig.tnc), names(rig.hf)) == (["BOTH"], ["BOTH"]), (
        "the round of an object on both radios goes on each at once"
    )
    rig.run(12)
    rig.tnc.sent.clear()
    rig.hf.sent.clear()
    rig.objects.kill("HFONLY")
    rig.run(240)
    killed = [f for f in rig.hf.sent if f.info.startswith(b";HFONLY   _")]
    assert len(killed) == 3 and not any(f.info.startswith(b";HFONLY") for f in rig.tnc.sent), (
        "the kill goes three times on the radio the object went on"
    )


async def test_the_kill_also_goes_on_a_radio_that_carried_the_object_while_its_own_was_off(tmp_path: Path) -> None:
    rig = await two_at(tmp_path, fm_enabled=False, hf_enabled=True)
    rig.make("AAA", radios=(FM_ID,))
    rig.run(30)
    assert names(rig.hf) == ["AAA"] and names(rig.tnc) == [], "FM off: the object on FM went on the HF radio"
    rig.switch(fm_enabled=True, hf_enabled=True)
    rig.run(120)
    assert "AAA" in names(rig.tnc) and names(rig.hf) == ["AAA"], "FM on again: it goes on its own radio alone"
    rig.tnc.sent.clear()
    rig.hf.sent.clear()
    rig.objects.kill("AAA")
    rig.run(240)
    for line in (rig.tnc, rig.hf):
        assert [f.info[:11] for f in line.sent] == [b";AAA      _"] * 3, (
            "the stations that heard it on HF are told it is gone too, three times, and nothing else goes"
        )
    assert rig.objects.get("AAA") is None


async def test_a_removed_radio_leaves_the_objects_in_memory_and_an_object_on_it_alone_keeps_it(tmp_path: Path) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    rig.make("HFONLY", radios=(HF_ID,))
    rig.objects.forget_radio(HF_ID)
    assert (rig.objects.get("BOTH").radios, rig.objects.get("HFONLY").radios) == ((FM_ID,), (HF_ID,)), (
        "as the removal's transaction leaves their rows"
    )  # type: ignore[union-attr]
    rig.objects.forget_radio(7)
    assert rig.objects.get("BOTH").radios == (FM_ID,), "a radio no object is on changes nothing"  # type: ignore[union-attr]


def offsets(sent: list[tuple[int, str, str]], line: str, name: str | None = None) -> list[int]:
    """The seconds at which something (the object `name`, when it is given) went out on the line
    `fm` or `hf`."""
    return [t for t, word, what in sent if word == line and name in (None, what)]


async def test_a_radio_that_is_connected_but_never_takes_a_frame_holds_an_objects_round_for_a_minute_at_most(
    tmp_path: Path,
) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    # connected, never usable (a LoRa board left in text, a TNC that does not answer KISS ON)
    rig.hf.held = "the board sends text lines: set it to KISS"
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    sent = rig.timed(3600)
    assert offsets(sent, "fm") == [0, 120, 240, 480, 960, 1920] and offsets(sent, "hf") == [], (
        "FM repeats it on its decay (the round ends a minute after FM took it; a round that ends within its slot's pause keeps the slots), held to HF's floor of 30 minutes"
    )
    rig.objects.kill("BOTH")
    sent = rig.timed(600)
    assert [t for t, word, _ in sent if word == "fm"] == [0, 120, 240] and offsets(sent, "hf") == [], (
        "the kill goes three times on FM"
    )
    assert rig.objects.get("BOTH") is None, "and the object is forgotten (before: never)"


async def test_the_minute_a_connected_radio_holds_the_round_runs_from_the_first_radio_that_took_it_not_from_the_first_try(
    tmp_path: Path,
) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    rig.hf.held = "the board sends text lines: set it to KISS"
    # FM is ready but refuses the write (settling after KISS ON) for a minute and a half
    rig.tnc.takes = False
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    assert rig.timed(89) == []
    rig.tnc.takes = True
    sent = rig.timed(300)
    assert offsets(sent, "fm") == [0, 120, 240] and offsets(sent, "hf") == [], (
        "HF holds the round a minute after FM took it (the round ends at 60, the next at 60 + 60, then in its slot at 120 + 120); from the first try it would have ended at once: [0, 60, 180]"
    )


async def test_a_live_object_on_hf_repeats_no_more_often_than_hfs_beacon_floor_and_one_on_fm_keeps_its_net_cycle(
    tmp_path: Path,
) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    rig.make("HFONLY", radios=(HF_ID,))
    rig.make("FMONLY", radios=(FM_ID,))
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    sent = rig.timed(7200)
    assert offsets(sent, "hf", "HFONLY") == [0, 60, 180, 420, 900, 1860, 3660, 5460], (
        "the decay of the first sends (1, 2, 4, 8, 16 minutes), then every 30 (before: every 10 after the decay)"
    )
    assert offsets(sent, "fm", "FMONLY") == [1, 61, 181, 421, 901, 1861, 3061, 4261, 5461, 6661], (
        "on FM the decay up to the net cycle of its path, 20 minutes, as before"
    )
    assert (offsets(sent, "fm", "BOTH"), offsets(sent, "hf", "BOTH")) == (
        [11, 71, 191, 431, 911, 1871, 3671, 5471],
        [10, 71, 191, 431, 911, 1871, 3671, 5471],
    ), "the round is one for both radios: on FM too at HF's pace"


async def test_an_objects_radios_are_in_force_as_the_beacons_are_by_position(tmp_path: Path) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    # The HF radio first by position
    rig.set(
        radios=tuple(
            replace(spec, position={FM_ID: 1, HF_ID: 0}.get(spec.id, spec.position)) for spec in rig.config.radios
        )
    )
    rig.switch()
    assert (
        [r.id for r in rig.sender.radios_for((FM_ID, HF_ID))]
        == [HF_ID, FM_ID]
        == list(beacon_radios(rig.config.radios))
    ), "radiospec.in_force_set, as the beacon's (before: by id)"
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    sent = rig.timed(0)
    assert sorted((t, line) for t, line, _ in sent) == [(0, "fm"), (0, "hf")], "the round goes on both in one tick"


async def test_with_no_radio_on_a_new_object_is_ticked_for_the_first_radio_there_is_not_for_a_removed_one(
    tmp_path: Path,
) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    # Radio 1 removed, radio 2 off
    rig.set(
        radios=tuple(
            replace(spec, removed_at=rig.clock()) if spec.id == FM_ID else replace(spec, enabled=False)
            for spec in rig.config.radios
        )
    )
    rig.switch()
    assert rig.sender.radios.senders() == []
    assert rig.make("NOMAIN").radios == (HF_ID,), "the radio that will be on again (before: radio 1, removed for good)"


async def test_a_pause_in_a_round_one_radio_took_resumes_no_sooner_than_a_minute_after_that_packet(
    tmp_path: Path,
) -> None:
    rig = await two_at(tmp_path, fm_enabled=True, hf_enabled=True)
    rig.hf.held = "the board sends text lines: set it to KISS"
    rig.make("BOTH", radios=(FM_ID, HF_ID))
    assert offsets(rig.timed(19), "fm") == [0], "FM took it, HF holds the round"
    rig.objects.pause("BOTH")
    rig.clock.advance(10)
    rig.objects.resume("BOTH")
    sent = rig.timed(120)
    assert offsets(sent, "fm") and offsets(sent, "fm")[0] >= 60 - 30, "a minute after FM's packet at the earliest"
