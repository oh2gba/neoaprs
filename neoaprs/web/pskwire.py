"""Wire model of the topic `psk_reporter`."""

from collections.abc import Iterable, Mapping
from typing import Any, Literal, Protocol

from pydantic import Field

from neoaprs.clock import iso
from neoaprs.pskreport import Reported
from neoaprs.radiotype import RadioId

from .wirebase import Iso, _Model

REPORTED_KEPT = 200  # neoaprs/services/pskreporter.py REPORTED_KEPT


class PskReportedRow(_Model):
    """A station whose report went to PSK Reporter."""

    at: Iso = Field(description="when its report went")
    call: str = Field(description="the call reported, without its SSID")
    frequency_hz: int = Field(ge=1, description="the dial it was heard on, in Hz")
    snr: int | None = Field(description="its signal-to-noise ratio in dB, rounded; null where the modem told none")


class PskRadioState(_Model):
    """What one Mercury radio's reports to PSK Reporter are doing."""

    state: Literal["off", "waiting", "reporting", "no_call", "no_position", "no_dial", "failed"] = Field(
        description="`off`: the radio or its `psk_report` tick is off; `waiting`: on, nothing sent yet; `reporting`: reports went; "
        "held back: `no_call` (the station has no call), `no_position` (the station has no position), `no_dial` (the radio's dial is not known); "
        "`failed`: the latest send failed (the name of the server could not be looked up or the network refused it) and reports of this radio wait for the next round; it ends once nothing waits"
    )
    last_at: Iso | None = Field(description="when the radio's latest reports went; null before the first")
    last_count: int = Field(ge=0, description="the stations in the radio's latest round of reports")
    sent: int = Field(ge=0, description="the radio's reports sent since the daemon started")
    failed_at: Iso | None = Field(description="when the latest send failed, while `state` is `failed`; else null")
    reported: list[PskReportedRow] = Field(
        max_length=REPORTED_KEPT,
        description="the radio's stations whose reports went, oldest first: those among the newest 200 reports of all radios since the daemon started",
    )


class PskReporterState(_Model):
    """The reports to PSK Reporter of each Mercury radio, by the radio's id (as text). Told whole as it changes, at most once a second."""

    radios: dict[str, PskRadioState] = Field(description="each Mercury radio of the station by its id")


class Reporting(Protocol):
    @property
    def reported(self) -> Iterable[Reported]: ...

    def radio_states(self) -> Mapping[RadioId, dict[str, Any]]: ...


def reported_row(one: Reported) -> dict[str, Any]:
    return {"at": iso(one.at), "call": one.call, "frequency_hz": one.frequency_hz, "snr": one.snr}


def psk_state(reporter: Reporting) -> dict[str, Any]:
    """Return the `psk_reporter` topic value of the PskReporter service."""
    reported = list(reporter.reported)
    return PskReporterState.row(
        None,
        radios={
            str(radio): PskRadioState.row(
                None,
                **{**state, "last_at": iso(state["last_at"]), "failed_at": iso(state["failed_at"])},
                reported=[reported_row(one) for one in reported if one.radio == radio],
            )
            for radio, state in reporter.radio_states().items()
        },
    )
