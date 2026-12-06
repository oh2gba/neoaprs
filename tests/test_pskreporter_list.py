"""The stations reported to PSK Reporter that the page lists under a radio's PSK Reporter: only reports
that went, each with its time, call, dial and SNR, the newest 200 kept."""

from typing import Any

import pytest

from neoaprs.pskreport import Report
from neoaprs.radiospec import HF_ID
from neoaprs.services import pskreporter
from neoaprs.services.pskreporter import Waiting
from neoaprs.web.protocol import TOPIC_VALUES
from neoaprs.web.pskwire import psk_state
from tests.support.env import until
from tests.support.pskstandin import PskStandIn
from tests.test_pskreporter import DIAL, Rig, running


@pytest.fixture
async def standin():  # type: ignore[no-untyped-def]
    made = await PskStandIn().start()
    yield made
    made.close()


def listed(rig: Rig) -> list[dict[str, Any]]:
    value = psk_state(rig.service)
    TOPIC_VALUES["psk_reporter"].validate_python(value)
    rows: list[dict[str, Any]] = value["radios"][str(HF_ID)]["reported"]
    return rows


async def test_a_report_that_went_is_listed_and_one_that_only_waits_or_failed_is_not(standin: PskStandIn) -> None:
    async with running(Rig(standin)) as rig:
        rig.hear("OH2ABC-7>APRS:>heard", snr=4.4)
        assert listed(rig) == [], "it waits for the round"
        rig.advance(331)
        await until(lambda: standin.datagrams)
        sent_at = rig.clock().strftime("%Y-%m-%dT%H:%M:%SZ")
        assert listed(rig) == [{"at": sent_at, "call": "OH2ABC", "frequency_hz": int(DIAL), "snr": 4}]
        transport = rig.service._transport
        assert transport is not None

        def refused(data: bytes, address: Any = None) -> None:
            raise OSError("Network is unreachable")

        transport.sendto = refused  # type: ignore[method-assign]
        rig.hear("OH2DEF>APRS:>heard", snr=None)
        rig.advance(331)
        await until(lambda: rig.service.radio_state(HF_ID)["state"] == "failed")
        assert [row["call"] for row in listed(rig)] == ["OH2ABC"]


def test_the_newest_200_reports_are_kept_oldest_first() -> None:
    rig = Rig()
    now = rig.clock()
    batch = [Waiting(HF_ID, Report(f"OH{i}ABC", 28180000, int(now.timestamp()), None, -i)) for i in range(205)]
    rig.service._sent(now, batch, False)
    rows = listed(rig)
    assert len(rows) == pskreporter.REPORTED_KEPT == 200
    assert rows[0]["call"] == "OH5ABC" and rows[-1] == {
        "at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "call": "OH204ABC",
        "frequency_hz": 28180000,
        "snr": -204,
    }


def test_a_radio_lists_only_the_stations_it_heard() -> None:
    rig = Rig()
    now = rig.clock()
    rig.service._sent(now, [Waiting(HF_ID + 100, Report("OH2XYZ", 7040000, int(now.timestamp())))], False)
    assert listed(rig) == []
