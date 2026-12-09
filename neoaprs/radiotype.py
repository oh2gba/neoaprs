"""What a type of radio is, as plain values: its kind, `Limits`, `Allowed`, `Can` and `Field`s.

A radio is named by its id (`RadioId`, a never reused integer). No I/O.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final, Literal

from . import airpack, ax25, kiss
from .coded import CodedError, Reason

Kind = Literal["fm", "hf", "lora"]
KINDS: tuple[Kind, ...] = ("fm", "hf", "lora")
LOCAL_KINDS: frozenset[Kind] = frozenset({"fm", "lora"})
# the English word of a kind, for the log
KIND_WORDS: Mapping[Kind, str] = {"fm": "Packet", "hf": "Mercury", "lora": "LoRa"}
# what stands between a kind's word and a type's name in type_label
_KIND_JOINS: Mapping[Kind, str] = {"fm": ", ", "hf": ", ", "lora": " "}
# the band a type is for, the heading Add radio lists it under (a TNC with the field on_hf is under both)
Band = Literal["", "vhf_uhf", "hf"]

# the numbers of the kinds (see the developer notes)
FM_BEACON_MIN_MIN = 20
FM_BEACON_JITTER_SEC = 30
HF_BEACON_MIN_MIN = 30
HF_BEACON_JITTER_SEC = 300
HF_MAX_FRAME = 123
HF_RETRY_JITTER_SEC = 20
LORA_BEACON_MIN_MIN = 30
LORA_BEACON_JITTER_SEC = 300
LORA_RETRY_JITTER_SEC = 20
# 250 leaves room for three KISS escapes in 255
LORA_MAX_FRAME = 250
LORA_MAX_KISS = 256

RadioId = int
FM_ID: Final = 1
HF_ID: Final = 2

ResourceKind = Literal["serial", "sound_card", "keying", "modem_ports", "gps"]
ONLY_RECEIVES = Reason("the radio only receives", "transmit.off")
FieldKind = Literal["text", "int", "bool", "choice", "port", "path"]
Transport = Literal["serial", "tcp", "dummy", "modem"]


@dataclass(frozen=True)
class Limits:
    """What the device cannot do."""

    max_frame: int | None
    beacon_min_min: int
    beacon_jitter_sec: int  # the most of the random pause before every send by the clock
    retry_jitter_sec: int
    max_text: int | None = None
    max_kiss: int | None = None
    # a frame too long for `max_frame` is packed, and its path cut, where that makes it fit (airpack.py)
    packs: bool = False
    # the modem does not listen before it sends: frames wait in the door for a clear channel (txdoor.py)
    waits: bool = False

    def too_long(self, raw: bytes, text: bytes) -> str | None:
        """Return why a frame is longer than the radio carries, as a clause, or None."""
        found = self.oversize(raw, text)
        if found is None:
            return None
        size, most, of = found
        return {
            "frame": f"{size} bytes, the radio carries {most}",
            "text": f"{size} bytes of text, the radio carries {most}",
            "kiss": f"{size} bytes in KISS, the radio takes {most}",
        }[of]

    def oversize(self, raw: bytes, text: bytes) -> tuple[int, int, Literal["frame", "text", "kiss"]] | None:
        """Return (bytes, the most the radio carries, of what) for a frame longer than it carries, or None."""
        if self.max_frame is not None and len(raw) > self.max_frame:
            if not self.packs:
                return len(raw), self.max_frame, "frame"
            try:
                frame = ax25.decode(raw)
            except ax25.Ax25Error:
                return len(raw), self.max_frame, "frame"
            if airpack.fit(raw, frame, self.max_frame) is None:
                return airpack.air_size(raw, frame), self.max_frame, "frame"
        if self.max_text is not None and len(text) > self.max_text:
            return len(text), self.max_text, "text"
        if self.max_kiss is not None and (size := len(kiss.encode(raw))) > self.max_kiss:
            return size, self.max_kiss, "kiss"
        return None


@dataclass(frozen=True)
class Allowed:
    """What was decided for the type: a control exists only where it is True."""

    paths: bool
    digipeat: bool
    smart_beacon: bool
    gateway_heard: bool
    shared_channel: bool
    digipeat_wide: bool = False  # Wide among the digipeater's choices; else it is on (Fill-in) or off


@dataclass(frozen=True)
class Can:
    """What the type can do; the controls of its box follow."""

    find: bool
    terminal: bool
    tune: bool
    key_test: bool
    scope: bool
    tx_gain: bool
    frequencies: bool
    transmit: bool = True
    rx_level: bool = False
    rig_control: bool = False  # the Radio control field: a model on a CAT port, or the operator's rigctld or flrig
    dial: bool = False  # the mark has the frequency and its menu


@dataclass(frozen=True)
class Field:
    """One setting of a radio, by its own key."""

    key: str
    kind: FieldKind
    parse: Callable[[str], Any]
    default: str
    range: tuple[int, int] | None = None
    choices: tuple[str, ...] = ()
    together: str = ""
    text: str = ""
    claims: ResourceKind | None = None
    # the claim holds only while the radio's settings (key to text) say so; None: always
    claims_when: Callable[[Mapping[str, str]], bool] | None = None

    def claims_in(self, settings: Mapping[str, str]) -> ResourceKind | None:
        """Return the kind this field claims with these settings of its radio, or None."""
        return self.claims if self.claims_when is None or self.claims_when(settings) else None


@dataclass(frozen=True)
class RadioType:
    key: str
    kind: Kind
    name: str  # in English as Add radio's list says it under its kind, in the case of the middle of a sentence
    text: str
    transport: Transport
    # the driver key: "tnc", "mercury" or "direwolf"
    driver: str
    profile: str
    fields: tuple[Field, ...]
    limits: Limits
    allowed: Allowed
    can: Can
    dummy: bool
    recommended_path: str = ""
    systems: frozenset[str] = frozenset()
    band: Band = ""

    def field(self, key: str) -> Field | None:
        return next((f for f in self.fields if f.key == key), None)


def type_label(rtype: RadioType) -> str:
    """Return the type's name that is clear alone ("Packet, sound card, 300"); a Dummy's is its own."""
    return rtype.name if rtype.dummy else KIND_WORDS[rtype.kind] + _KIND_JOINS[rtype.kind] + rtype.name


class RadioTypeError(CodedError):
    """An unknown radio type (code `radio.unknown_type`)."""


def radio_id_of(slot: str) -> RadioId | None:
    """Return the id a slot word names (`fm` 1, `hf` 2), else None."""
    return FM_ID if slot == "fm" else HF_ID if slot == "hf" else None


def stored_text(value: Any) -> str:
    """Return a value as the settings table keeps it."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.6f}".rstrip("0").rstrip(".")
    return str(value)
