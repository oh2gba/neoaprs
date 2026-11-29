"""Tests for the digipeater rows (neoaprs/services/digipeater.py `DigiRow`, `digi_rows`): one row
for each enabled radio that may repeat and has its digipeater on (Mercury too), none for an off radio, and
the rows between radios of a pair (neoaprs/services/passrows.py `rows_in_force`)."""

from dataclasses import replace

import pytest

from neoaprs import ax25
from neoaprs.config import Config
from neoaprs.radiospec import RadioSpec
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.radiotypes.common import FM_ALLOWED
from neoaprs.pairsetting import PairSpec
from neoaprs.services.digipeater import DigiRow, Digipeater, digi_rows, repeats
from neoaprs.services.passrows import PairRow, rows_in_force
from neoaprs.tncmode import packet_of
from tests.support.env import ON_AIR
from tests.support.seamshapes import FrozenAir, LiveShape, RegistryShape, frozen_air
from tests.support.stubtnc import StubTnc

ON, OFF = {"digipeat": "fillin"}, {"digipeat": "off"}


def radio(
    id: int,
    settings: dict[str, str],
    kind: str = "fm",
    type: str = "kiss",
    enabled: bool = True,
    position: int | None = None,
) -> RadioSpec:
    return RadioSpec(id, kind, type, "", enabled, id if position is None else position, settings=settings)  # type: ignore[arg-type]


def airs(*specs: RadioSpec) -> list[FrozenAir]:
    return [frozen_air(spec) for spec in specs]


def test_the_default_settings_have_no_row() -> None:
    assert digi_rows(airs(*ON_AIR.radios)) == ()


def test_radio_1_with_digi_enabled_is_one_row_heard_on_it_sent_on_it() -> None:
    config = replace(ON_AIR, digi_enabled=True, hf_enabled=True)
    assert digi_rows(airs(*config.radios)) == (DigiRow(FM_ID, FM_ID),), "the Mercury radio's tick is off"


def test_each_radio_that_may_repeat_and_has_its_digipeater_on_is_a_row_of_its_own_in_the_order_given() -> None:
    specs = (
        radio(3, ON),
        radio(1, ON),
        radio(2, {}, "hf", "mercury"),
        radio(4, OFF),
        radio(5, ON, type="kiss-tcp"),
        radio(6, ON, type="dummy"),
        radio(7, ON, "hf", "mercury"),
        radio(8, ON, "hf", "dummy-hf"),
        radio(9, ON, "lora", "lora-tcp"),
    )
    assert digi_rows(airs(*specs)) == (
        DigiRow(3, 3),
        DigiRow(1, 1),
        DigiRow(5, 5),
        DigiRow(6, 6),
        DigiRow(7, 7),
        DigiRow(8, 8),
    ), "LoRa is allowed none"
    assert all(row.heard == row.sent for row in digi_rows(airs(*specs))), (
        "only A to A: nothing heard on one radio goes out on another"
    )


def test_a_radio_that_is_not_allowed_or_cannot_say_repeats_nothing() -> None:
    lora = frozen_air(radio(3, ON, "lora", "lora-tcp"))
    assert not repeats(lora), "LoRa: the network's iGates repeat"
    # (allowed to, but its kind has no digipeat setting)
    odd = replace(lora, allowed=FM_ALLOWED)
    assert not repeats(odd)


@pytest.mark.parametrize("type", ["mercury", "mercury-own", "dummy-hf"])
def test_every_mercury_type_has_the_digipeat_field_off_by_default(type: str) -> None:
    hf = frozen_air(radio(HF_ID, {}, "hf", type))
    assert hf.allowed.digipeat and "digipeat" in {f.key for f in hf.spec.rtype.fields}
    assert not repeats(hf) and repeats(frozen_air(radio(HF_ID, ON, "hf", type)))


def test_the_digipeaters_rows_are_the_enabled_radios_and_follow_the_settings_in_force() -> None:
    lines = {1: StubTnc(), 3: StubTnc()}
    shapes = [LiveShape(radio(1, ON), (), lines[1]), LiveShape(radio(3, OFF), (), lines[3])]  # type: ignore[arg-type]
    config: Config = replace(ON_AIR, digi_enabled=True)
    digi = Digipeater(RegistryShape(shapes), lambda: config, fill_in_wait_sec=0)
    assert digi.rows() == (DigiRow(1, 1),)
    shapes[1].spec = radio(3, ON)
    assert digi.rows() == (DigiRow(1, 1), DigiRow(3, 3)), "radio 3's digipeater turned on"
    shapes[0].spec = radio(1, ON, enabled=False)
    assert digi.rows() == (DigiRow(3, 3),), "a radio that is off repeats nothing"
    heard = ax25.Frame(
        ax25.Address.parse("APRS"), ax25.Address.parse("OH2XYZ"), (ax25.Address.parse("WIDE1-1"),), info=b">hi"
    )
    digi.on_packet(packet_of("in", ax25.encode(heard), heard, digi.clock(), radio_id=3))
    digi.on_packet(packet_of("in", ax25.encode(heard), heard, digi.clock(), radio_id=1))
    assert (len(lines[3].sent), len(lines[1].sent)) == (1, 0), "a packet goes through the rows of the radio it came on"


# ---- the rows between two radios of a pair

FOUR = (
    radio(1, {}, type="kenwood-tnc2"),
    radio(2, {}, "hf", "mercury"),
    radio(3, {}, "lora", "lora-tcp"),
    radio(4, {}, type="kiss"),
)


def rows(*pairs: PairSpec, specs: tuple[RadioSpec, ...] = FOUR, call: str = "OH2GBA") -> tuple[PairRow, ...]:
    config = replace(ON_AIR, radios=specs, pairs=pairs, station_call=call)
    return rows_in_force(config, RegistryShape([LiveShape(spec, specs, StubTnc()) for spec in specs]).senders())  # type: ignore[arg-type]


def test_each_pair_that_passes_is_both_its_directions_in_the_order_of_the_pairs() -> None:
    found = rows(PairSpec(2, 3, True, 11), PairSpec(1, 2, True, 12), PairSpec(1, 4, False, 10))
    assert found == (
        PairRow(1, 2, ("OH2GBA", 12)),
        PairRow(2, 1, ("OH2GBA", 12)),
        PairRow(2, 3, ("OH2GBA", 11)),
        PairRow(3, 2, ("OH2GBA", 11)),
    ), "a pair that is off has none"
    assert rows(PairSpec(1, 4, True, 9)) == (PairRow(1, 4, ("OH2GBA", 9)), PairRow(4, 1, ("OH2GBA", 9))), (
        "two FM radios are a pair like any other"
    )


def test_a_pair_with_a_radio_off_removed_or_receive_only_has_no_row() -> None:
    off = tuple(replace(s, enabled=s.id != 2) for s in FOUR)
    assert rows(PairSpec(1, 2, True, 12), specs=off) == ()
    receive_only = tuple(replace(s, type="tnc-text") if s.id == 4 else s for s in FOUR)
    assert rows(PairSpec(1, 4, True, 12), specs=receive_only) == ()
    assert rows(PairSpec(1, 5, True, 12)) == (), "a radio the station does not have"


def test_a_dummy_radio_facing_a_real_one_has_no_row_and_two_dummies_have() -> None:
    dummies = (radio(1, {}, type="dummy"), radio(2, {}, "hf", "dummy-hf"), radio(3, {}, type="kiss"))
    assert rows(PairSpec(1, 3, True, 12), specs=dummies) == ()
    assert len(rows(PairSpec(1, 2, True, 12), specs=dummies)) == 2


@pytest.mark.parametrize("call", ["OH2GBA-12", "", "not a call"])
def test_a_station_call_that_has_the_pairs_ssid_or_does_not_parse_gives_no_row(call: str) -> None:
    assert rows(PairSpec(1, 2, True, 12), call=call) == ()


def test_two_enabled_pairs_with_one_ssid_pass_nothing_and_a_disabled_one_takes_none() -> None:
    assert rows(PairSpec(1, 2, True, 12), PairSpec(1, 3, True, 12)) == ()
    assert len(rows(PairSpec(1, 2, True, 12), PairSpec(1, 3, False, 12))) == 2
    assert rows(PairSpec(1, 2, True, None)) == (), "no SSID chosen yet"
