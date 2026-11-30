"""The status text per radio (neoaprs/services/rigstatus.py): each radio's report carries its own dial
(neoaprs/radiodial.py), a radio without one sends the template without a frequency, and ?APRSS on a radio
answers with what went out there."""

from neoaprs.radiodial import Dial
from neoaprs.radiospec import FM_ID, HF_ID, RadioId
from neoaprs.services.beaconframe import BeaconFrames
from neoaprs.services.rigstatus import NO_DIAL, RigStatus
from tests.support.env import remember_stop
from tests.support.radioconfig import with_radio
from tests.support.rig import ServiceRig
from tests.support.seamshapes import RegistryShape
from tests.support.stubtnc import StubTnc
from tests.test_beaconframe import radio_of


class Station(ServiceRig):
    """Two radios on, the status made from their dials (`dials`, by radio)."""

    def __init__(self, fm: bool = True, **changes: object) -> None:
        super().__init__(**{"beacon_interval_min": 30, "status_source": "rig", **changes})
        self.config = with_radio(
            with_radio(self.config, FM_ID, enabled=fm, status=True), HF_ID, enabled=True, status=True
        )
        self.hf = StubTnc(max_frame=123)
        self.radios = RegistryShape([radio_of(self.config, FM_ID, self.tnc), radio_of(self.config, HF_ID, self.hf)])
        self.dials: dict[RadioId, Dial] = {}
        self.status = RigStatus(
            self.radios,
            lambda: self.config,
            BeaconFrames(lambda: self.config, None, self.clock),
            self.clock,
            poll_sec=0.01,
            dial=self.dials.get,
        )
        remember_stop(self.status.stop)

    def said(self) -> tuple[list[bytes], list[bytes]]:
        return [f.info for f in self.tnc.sent], [f.info for f in self.hf.sent]


async def test_each_radio_sends_the_template_filled_with_its_own_dial() -> None:
    station = Station()
    station.dials[FM_ID] = Dial(144_800_000, "FM", False, "rig")
    station.dials[HF_ID] = Dial(14_107_030, "PKTUSB", False, "rig")
    await station.status.poll()
    assert station.said() == ([b">211200zQRV 144.800 MHz FM"], [b">211200zQRV 14.107 MHz PKTUSB"])
    assert station.status.rig_state == "on"


async def test_a_radio_without_a_dial_sends_no_frequency_while_the_other_sends_its_own() -> None:
    station = Station(status_template="QRV {freq}  {mode} 73")
    station.dials[HF_ID] = Dial(28_180_000, "USB", True, "typed")
    await station.status.poll()
    assert station.said() == ([b">211200zQRV 73"], [b">211200zQRV 28.180 MHz  USB 73"]), (
        "the operator's own spaces stay where the fields are filled"
    )
    assert station.status.rig_state == "on"
    station.dials.clear()
    assert station.status.rig_state == "off"


async def test_a_dial_that_is_stale_still_fills_the_text() -> None:
    station = Station(fm=False)
    station.dials[HF_ID] = Dial(7_054_100, "PKTUSB", True, "rig")
    await station.status.poll()
    assert station.said() == ([], [b">211200zQRV 7.054 MHz PKTUSB"])


async def test_aprss_on_a_radio_answers_with_what_went_out_there() -> None:
    station = Station()
    station.dials[FM_ID] = Dial(144_800_000, "FM", False, "rig")
    station.dials[HF_ID] = Dial(14_107_030, "PKTUSB", False, "rig")
    await station.status.poll()
    station.dials[HF_ID] = Dial(7_054_100, "PKTUSB", False, "rig")
    on_fm, on_hf = (station.status.status_frame(station.radios.get(id)) for id in (FM_ID, HF_ID))
    assert on_fm is not None and on_fm.info == b">211200zQRV 144.800 MHz FM"
    assert on_hf is not None and on_hf.info == b">211200zQRV 14.107 MHz PKTUSB", "what went out, not the dial now"


async def test_send_now_sends_each_radio_its_own_text() -> None:
    station = Station(beacon_interval_min=0)
    station.dials[HF_ID] = Dial(10_147_300, "USB", False, "rig")
    assert await station.status.send_now() == ""
    assert station.said() == ([b">211200zQRV"], [b">211200zQRV 10.147 MHz USB"])


async def test_a_status_from_the_radios_dial_that_no_radio_has_says_so_and_not_that_there_is_no_text() -> None:
    station = Station(status_template="{freq} {mode}")
    assert await station.status.send_now() == NO_DIAL
    assert station.said() == ([], [])
