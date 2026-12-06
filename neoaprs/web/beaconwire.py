"""Wire models of the commands that send the position beacon and the status report now."""

from typing import Literal

from pydantic import Field

from .wirebase import RadioRef, _Command


class BeaconNow(_Command):
    """Sends our position packet now, with the settings as they are (the same packet as the timer's), and the next one is an interval later. It goes out through the TNC, so it is not answered:
    it arrives as the new `packets` row with direction `out`, and `status` follows with the time of the beacon. Answered with an `error` when it could not be sent: the TNC is not connected, or
    the settings make no frame."""

    cmd: Literal["beacon_now"]
    radio: RadioRef | None = Field(
        default=None,
        description="send on this radio only, whether or not it is ticked in the beacon's Send on; left out, on every radio the beacon's Send on names. Refused with `radio.unknown`, `radio.off`, `radio.receive_only` or `radio.not_connected` for a radio that cannot take it",
    )


class StatusNow(_Command):
    """Sends our status report now, with the settings as they are (from the text or from the radio, as `status/source` says), whether it changed and inside the interval; the next one of the timer
    is an interval later. It goes out through the TNC, so it is not answered: it arrives as the new `packets` row with direction `out`, and `status` follows with the text. Answered with an `error` when
    it could not be sent: the status is off or has no text, the radio is away, the call is not set, the TNC is not connected or the settings make no frame."""

    cmd: Literal["status_now"]
    radio: RadioRef | None = Field(
        default=None,
        description="send on this radio only, whether or not it is ticked in the status's Send on; left out, on every radio the status's Send on names. Refused as `beacon_now` refuses",
    )
