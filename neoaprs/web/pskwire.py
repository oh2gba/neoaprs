"""Wire model of the topic `psk_reporter`."""

from typing import Any, Literal

from pydantic import Field

from neoaprs.clock import iso

from .wirebase import Iso, _Model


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


class PskReporterState(_Model):
    """The reports to PSK Reporter of each Mercury radio, by the radio's id (as text). Told whole as it changes, at most once a second."""

    radios: dict[str, PskRadioState] = Field(description="each Mercury radio of the station by its id")


def psk_state(states: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Return the `psk_reporter` topic value from PskReporter.radio_states()."""
    return PskReporterState.row(
        None,
        radios={
            str(radio): PskRadioState.row(
                None, **{**state, "last_at": iso(state["last_at"]), "failed_at": iso(state["failed_at"])}
            )
            for radio, state in states.items()
        },
    )
