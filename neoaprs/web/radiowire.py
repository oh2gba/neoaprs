"""Wire models of the radio commands: add, remove, change, tune, scope, level, station radio, the radio's control.

A radio is named by its id (`radio`, an integer from 1). Its settings travel in `set_config`
under `radio/<id>/<key>`. A refusal is an `error` with a `radio.*` or `setting.not_stored` code.
"""

from typing import Literal

from pydantic import Field

from neoaprs.mercuryscope import HISTORY_SEC
from neoaprs.radioedits import MAX_POSITION
from neoaprs.rigsetting import MAX_DIAL_HZ

from .wirebase import Call, RadioRef, _Command, _Message, _Model

# Room for a typed name; the daemon reports what is wrong with one (at most 8 printable characters).
RADIO_NAME_ROOM = 64
TYPE_ROOM = 32


class RadioAdd(_Command):
    """Adds a radio of the type (`type`, a `key` of `RADIO_TYPES`): after the others, enabled, with the defaults of its kind, the name typed (empty or left out: none), and started at once. Answered with `radio_added` (its
    id) to the page that asked, at once, and then the `set` of its row in `radios` (the topic is told at most four times a second: the row may come a few messages later, so a page that opens the new radio waits
    for it), or with an `error`: `radio.unknown_type`, `radio.name_form`, `radio.name_taken`, `radio.name_label`, `setting.not_stored`."""

    cmd: Literal["radio_add"]
    type: str = Field(min_length=1, max_length=TYPE_ROOM)
    name: str = Field(default="", max_length=RADIO_NAME_ROOM, description="the name typed; left out or empty: none")
    on_hf: bool = Field(
        default=False,
        description="a Packet type that runs on VHF/UHF or on HF (one with the field `on_hf`): true makes it a radio on HF, stored as its `on_hf`; refused with `failed` for any other type",
    )


class RadioAddedMsg(_Message):
    """The answer to `radio_add`, to the page that asked: the id the new radio was given."""

    type: Literal["radio_added"]
    id: int = Field(ge=1)


class RadioRemove(_Command):
    """Removes the radio: it is stopped for good, and in the same write its id leaves the objects' sets, the stations' choices of it and their paths on it. Its row stays in `radios`, `removed`, so that what came by it keeps
    its name. Answered by the row, or an `error`: `radio.unknown`, `radio.last_enabled` (the last radio that is on stays), `setting.not_stored`."""

    cmd: Literal["radio_remove"]
    radio: RadioRef


class RadioChange(_Command):
    """Changes what is given of the radio and nothing else: its `name` (empty: none), its `type` (one of its own kind), its Enable (`enabled`), whether it runs on HF (`on_hf`) or its place in the list (`position`, from 1; the others keep theirs, a tie goes by
    id). Stored, then in force; the radio is restarted when its type or its Enable changed what runs. Answered by the row, or an `error`: `radio.unknown`, `radio.last_enabled` (the last radio that is on is not switched off),
    `radio.name_form`, `radio.name_taken`, `radio.name_label`, `radio.type_kind`, `radio.unknown_type`, `setting.not_stored`."""

    cmd: Literal["radio_change"]
    radio: RadioRef
    name: str | None = Field(default=None, max_length=RADIO_NAME_ROOM, description="the new name; left out: unchanged")
    type: str | None = Field(
        default=None, min_length=1, max_length=TYPE_ROOM, description="the new type; left out: unchanged"
    )
    enabled: bool | None = Field(default=None, description="the new Enable; left out: unchanged")
    position: int | None = Field(default=None, ge=1, le=MAX_POSITION, description="the new place; left out: unchanged")
    on_hf: bool | None = Field(
        default=None,
        description="whether the radio runs on HF, stored as its `on_hf`, for a type (the new one if given) that has the field; refused with `failed` for any other type when true; left out: unchanged",
    )


class RadioTune(_Command):
    """Tune on the radio's modem: with `on`, keys the radio through its keying and sends its modem's tuning tone through its sound card for ten seconds (Mercury a steady 1000 Hz, its own TUNE; Direwolf its two tones by turns), then stops by itself; with `on` false, stops it early. The radio's row says `modem.test: "tune"`
    meanwhile. Answered with an `error` for a radio that is none (`radio.unknown`), whose type has no modem or whose modem is not running (`radio.no_modem`, with its `name`), while the station is RX only (`transmit.off`) and
    while a frame is on the air or the channel is busy (`hf.held`)."""

    cmd: Literal["radio_tune"]
    radio: RadioRef
    on: bool = Field(description="true starts the tone, false stops it")


class RadioKeyTest(_Command):
    """The keying test on the radio's modem: keys it for one second, so that the operator sees it go to transmit and come back: with next to no audio (Mercury's TUNE at its quietest level) where the keying is a
    line (RTS, DTR, CM108), with the tune tone where the radio keys on audio (VOX); the radio's row says `modem.test: "key"` meanwhile. The same refusals as `radio_tune`."""

    cmd: Literal["radio_key_test"]
    radio: RadioRef


class RadioScope(_Command):
    """The scope of the radio's modem: with `on`, this page is sent the rows of its waterfall as binary frames that name the radio (*Binary frames*), first the rows kept and then the rows as they come, with `on`
    false, or when the page closes, no more. Several radios can be looked at at once. Nothing comes while the radio's modem is not running or has no interface (its row's `modem.scope`). Refused, with `on`, for a radio that is none
    (`radio.unknown`) and for one whose type has no scope (`radio.no_scope`, with its `name`: `can.scope` of its row is false); `on` false is never refused."""

    cmd: Literal["radio_scope"]
    radio: RadioRef
    on: bool = Field(description="true starts the rows for this page, false stops them")
    seconds: int = Field(
        default=HISTORY_SEC,
        ge=1,
        description=f"with `on`, the rows kept of the last this many seconds come first (at most the {HISTORY_SEC} kept); a page that asks again for more is sent all of them, for as many or fewer only what it lacks",
    )


class RadioLevel(_Command):
    """The receive level of a Sound card radio as its Direwolf says it ten times a second: with `on`, this page is sent `radio_level` for that radio, the level now at once and then each change, while it shows the
    level (the radio's box is in view); with `on` false, or when the page closes, no more. A page that is behind is skipped. Every page has the slower `modem.rx_level` of the radio's row. Refused, with `on`, for a
    radio that is none (`radio.unknown`) and for one whose type has no receive level (`radio.no_modem`, with its `name`: `can.rx_level` of its row is false); `on` false is never refused."""

    cmd: Literal["radio_level"]
    radio: RadioRef
    on: bool = Field(description="true starts the levels for this page, false stops them")


class RadioLevelMsg(_Message):
    """A Sound card radio's receive level as it is now, to a page that asked for it (`radio_level`): on Direwolf's own scale, as the row's `modem.rx_level`; null while its Direwolf does not run."""

    type: Literal["radio_level"]
    radio: int = Field(ge=1)
    level: int | None = Field(ge=0)


class StationRadio(_Command):
    """Chooses the radio messages to a station go out on (`radio`, or null to leave it to the daemon again: plan rule 3.2, the radio that heard it lately, a local one before HF). It holds from the next attempt on, also of a
    message on its way, and across a restart; the station's row says it (`radio_choice`, and `radio_now` the radio a message takes now). A radio that is off is no choice: the station's row says null while it is. For a
    station of the book it is answered by the station's row (and the `radio_now` of each message to it on its way); a call the book does not hold is chosen for too (plan rule 3.2: the choice is kept by call), with no
    answer, and its station's row says it once the station is heard. The call is kept in its normal form, as a message names it (upper case, no SSID 0). Refused with an `error`: `radio.unknown` (no radio of that
    id that is not removed), `radio.receive_only` (a radio of a type that only receives, with its `name`), or a `call.*` code for a text that is no call."""

    cmd: Literal["station_radio"]
    call: Call
    radio: RadioRef | None


class RadioDial(_Command):
    """Chooses the frequency of a radio with a dial (`rig.dial` of its row): the radio's control sets it once the radio is idle (no frame on the air, handed to the modem or waiting, no Tune, no keying test), new frames for the radio
    wait meanwhile (`rig.held`), at most 30 s, after which the choice is dropped. The choice is the operator's last (`radio/<id>/dial`, which restarts nothing); the radio's next reading confirms it, and a dial turned on the
    radio wins. A choice ends following the radio's timetable (`radio/<id>/timetable_on` becomes `false`), but while a test of ours on the board of Sked runs. With `radio/<id>/rig_mode` set, that mode is set after the frequency each time, the radio's present frequency chosen again too, and a dial the mode moved is set once more; a mode the radio refuses is logged and the frequency stays chosen. Nothing is answered: the radio's row says it (`rig.pending_hz`, then `rig.hz`). Refused with an `error`: `radio.unknown`, `radio.off` (with its `name`),
    `dial.not_controlled` (no control runs for it, or its frequency is not chosen per session), `dial.busy` (a choice already waits)."""

    cmd: Literal["radio_dial"]
    radio: RadioRef
    hz: int = Field(ge=1, le=MAX_DIAL_HZ, description="the frequency in Hz, a whole number")


class RadioRigTest(_Command):
    """Asks the radio's control for the dial and mode now (Test beside Radio control), without changing anything on the radio. Answered to the page that asked with `rig_test`; tests of one radio asked while one is on
    its way share its answer. Refused with an `error`: `radio.unknown`, `radio.off` (with its `name`), `dial.not_controlled` (no control runs for it)."""

    cmd: Literal["radio_rig_test"]
    radio: RadioRef


class RigTestMsg(_Message):
    """The answer to `radio_rig_test`, to the page that asked."""

    type: Literal["rig_test"]
    radio: int = Field(ge=1)
    code: Literal["radio.rig_answers", "radio.rig_no_answer", "radio.transmitting"] = Field(
        description="`radio.rig_answers` with `hz` and `mode`, `radio.rig_no_answer` when the radio did not answer,"
        " `radio.transmitting` when it was not asked because it is on the air"
    )
    hz: int | None = Field(ge=1, description="the dial in Hz; null when unanswered or not read")
    mode: str = Field(description="the mode as the radio reports it; empty when unanswered or not read")


class RigModels(_Command):
    """Asks for the radio models NeoAPRS can control with the rigctld it carries (the Radio control list). Answered to the page that asked with `rig_models`."""

    cmd: Literal["rig_models"]


class RigModelRow(_Model):
    """A radio model as the carried rigctld knows it."""

    id: int = Field(ge=1, description="the model's number: `radio/<id>/rig` is `hamlib:<id>`")
    maker: str = Field(description="its maker, as the list names it (`Yaesu`)")
    model: str = Field(description="its model, as the list names it (`FTX-1`)")
    untested: bool = Field(description="not yet tried: the program's own list marks its support as early or untested")
    ptt: bool = Field(description="it can be keyed by its control (Keying `rig`)")
    rts: bool = Field(
        description="its CAT port's RTS may key it (Keying `rig:rts`); false where RTS is the port's handshake line"
    )
    speeds: list[int] = Field(description="the CAT port speeds the Speed choice offers for it, lowest first")


class RigModelsMsg(_Message):
    """The answer to `rig_models`: the models by maker, then by model, each in alphabetical order. Empty where this installation carries no rigctld; `rigctld` and `flrig` are offered all the same."""

    type: Literal["rig_models"]
    hamlib: str = Field(description="the version of the program the list is of")
    models: list[RigModelRow]
