"""The gateway plan's case T17: a station on the rules before 0.40 on a seat, against the new ones. The old
station chooses its paths as 0.36.0 did: its radio's Path on a Packet radio, the reply path by the gateway
on Mercury, and the path its operator typed (which 0.36.0 needed to reach across the gateway)."""

from pathlib import Path

import pytest

from neoaprs.radiospec import FM_ID, HF_ID
from tests.support.env import Env
from tests.support.planair import GW, HF, RCH, RDG, TWO, TYPED, gateway_air, received, state

SLOW = pytest.mark.slow("runs whole stations and made-up Mercury modems on the test air")


def old_rules(e: Env) -> None:
    """The station learns no route: a Packet radio's Path, or on Mercury the reply path by the gateway."""
    book = e.ctl.prefbook
    gateway = book._gateway  # type: ignore[attr-defined]

    def learned(call: str, radio_id: object, heard_first: bool = False) -> tuple[str, ...] | None:
        return (gateway(call, radio_id) or None) if radio_id == HF_ID else None

    book.learned = learned  # type: ignore[method-assign]


@SLOW
async def test_t17_an_old_station_on_2m_and_a_new_hf_station_reach_each_other_through_the_new_gateway(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    old_rules(s.two)
    await s.two.ctl.prefbook.set_path(HF, f"{RDG},{RCH},{GW}", FM_ID)
    await s.hf.ctl.prefbook.set_path(TWO, TYPED, HF_ID)
    first = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(300, stop=lambda: state(s.hf, first) == "acked")
    reply = await s.two.ctl.messaging.send(HF, "Hei")
    assert await s.w.run(300, stop=lambda: state(s.two, reply) == "acked")
    assert received(s.two, HF) == ["Moi"] and received(s.hf, TWO) == ["Hei"]


@SLOW
async def test_t17_an_old_hf_station_and_a_new_2m_station_reach_each_other_through_the_new_gateway(
    tmp_path: Path,
) -> None:
    s = await gateway_air(tmp_path)
    old_rules(s.hf)
    await s.hf.ctl.prefbook.set_path(TWO, TYPED, HF_ID)
    first = await s.hf.ctl.messaging.send(TWO, "Moi")
    assert await s.w.run(300, stop=lambda: state(s.hf, first) == "acked")
    await s.hf.ctl.prefbook.clear_path(TWO, HF_ID)
    reply = await s.two.ctl.messaging.send(HF, "Hei")
    assert await s.w.run(300, stop=lambda: state(s.two, reply) == "acked")
    second = await s.hf.ctl.messaging.send(TWO, "Toinen")
    assert await s.w.run(300, stop=lambda: state(s.hf, second) == "acked"), "by the reply path of the old station"
    assert received(s.two, HF) == ["Moi", "Toinen"] and received(s.hf, TWO) == ["Hei"]
