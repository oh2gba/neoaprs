"""A radio's control as its settings name it: `rig`, `rig_port`, `rig_speed`, `rig_mode` and the keying by the control.

`rig` is "" (none), `hamlib:<model>` (NeoAPRS runs the carried rigctld for that model on `rig_port`),
or `rigctld[:HOST:PORT]` / `flrig[:HOST:PORT]` (a program the operator runs). No I/O."""

import ipaddress
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from .coded import CodedError
from .mercury import RIG_KINDS, keying_of
from .rigmodels import DUMMY, STANDARD_SPEEDS, RigModel, models

RigKind = Literal["", "hamlib", "rigctld", "flrig"]
HAMLIB: Final = "hamlib"
# a change of these restarts the radio; the keying restarts it as part of the modem's settings
RESTARTS = ("rig", "rig_port", "rig_speed")
MAX_DIAL_HZ = 999_999_999_999  # what the number holds, not a judgement of the frequency
# the modes a frequency choice may also set (Hamlib's names); "" leaves the radio's mode alone
RIG_MODES = ("USB", "PKTUSB", "LSB", "PKTLSB", "FM", "PKTFM")
# a serial device as the port list names one: a device of /dev, or a COM port of Windows
SERIAL_DEVICE = re.compile(r"/dev/\S+|(\\\\\.\\)?COM[1-9][0-9]*", re.IGNORECASE)


@dataclass(frozen=True)
class Rig:
    kind: RigKind
    model: int | None = None  # hamlib only
    address: str = ""  # rigctld or flrig only, `HOST:PORT`; "": this computer on the program's usual port

    @property
    def text(self) -> str:
        if self.kind == HAMLIB:
            return f"{HAMLIB}:{self.model}"
        return f"{self.kind}:{self.address}" if self.address else self.kind

    @property
    def program(self) -> bool:
        """Whether a program the operator runs is the control."""
        return self.kind in RIG_KINDS

    @property
    def host_port(self) -> tuple[str, int]:
        """Return where the operator's program listens."""
        return keying_of(self.text).address

    @property
    def rig_model(self) -> RigModel | None:
        return models().get(self.model) if self.model is not None else None

    @property
    def claim(self) -> str:
        """Return what the control holds in the resource table: `rig HOST:PORT` for a program (`rig loopback:PORT`
        on this computer), else ""."""
        if not self.program:
            return ""
        host, port = self.host_port
        return f"rig {program_host(host)}:{port}"


def _loopback(address: str) -> bool:
    try:
        return ipaddress.ip_address(address.split("%", 1)[0]).is_loopback
    except ValueError:
        return False


def program_host(host: str, addresses: Sequence[str] = ()) -> str:
    """Return how a program's claim names its host: `loopback` for this computer's loopback, by an address of it,
    `localhost` or a name whose addresses all are of it; else the host in lower case."""
    name = host.lower().rstrip(".")
    if (
        _loopback(host)
        or name == "localhost"
        or name.endswith(".localhost")
        or (addresses and all(_loopback(a) for a in addresses))
    ):
        return "loopback"
    return name


def rig_of(text: str) -> Rig:
    """Return the control a `rig` setting names; raise CodedError (`setting.rig_model`, `setting.not_hostport`)."""
    value = text.strip()
    if not value:
        return Rig("")
    kind, _, rest = value.partition(":")
    kind, rest = kind.strip().lower(), rest.strip()
    if kind == HAMLIB and rest.isascii() and rest.isdigit() and int(rest) in models():
        if int(rest) != DUMMY:  # Hamlib's Dummy keys nothing; the made-up radios have a Dummy control of their own
            return Rig(HAMLIB, model=int(rest))
    if kind in RIG_KINDS:
        try:
            keying = keying_of(f"{kind}:{rest}" if rest else kind)
        except CodedError as e:
            if e.code != "setting.not_keying":
                raise
        else:
            return Rig("rigctld" if keying.kind == "rigctld" else "flrig", address=keying.device)
    raise CodedError(f"{text!r} is not a radio model NeoAPRS knows, rigctld or flrig", "setting.rig_model", value=text)


def rig_setting(text: str) -> str:
    return rig_of(text).text


def rig_in_force(text: str) -> str:
    """Return the control a stored `rig` names, "" for one that names none NeoAPRS knows (a model the carried
    Hamlib no longer has)."""
    try:
        return rig_of(text).text
    except ValueError:
        return ""


def rig_claim(text: str) -> str:
    """Return the claim of a `rig` setting's text ("" for none, a model or a text that is no control)."""
    try:
        return rig_of(text).claim
    except ValueError:
        return ""


def cat_port_setting(text: str) -> str:
    """Return a CAT port: empty, or the name of a serial device; never an address rigctld would connect to."""
    value = text.strip()
    if value and (len(value) > 255 or not SERIAL_DEVICE.fullmatch(value)):
        raise CodedError(f"{text!r} is not a serial port", "setting.not_serial_port", value=text)
    return value


def speed_setting(text: str) -> int | None:
    """Return a CAT port's speed: None (the model's own) or one of the standard rates."""
    value = text.strip()
    if value and not (value.isascii() and value.isdigit() and int(value) in STANDARD_SPEEDS):
        raise CodedError(f"{text!r} is not a speed the radio's control takes", "setting.rig_speed", value=text)
    return int(value) if value else None


def rig_mode_setting(text: str) -> str:
    """Return the mode a frequency choice also sets: "" (none) or one of RIG_MODES."""
    value = text.strip().upper()
    if value and value not in RIG_MODES:
        listed = ", ".join(RIG_MODES)
        raise CodedError(f"{text!r} is not one of {listed}", "setting.not_among", value=text, choices=listed)
    return value


def restart_values(settings: Mapping[str, str]) -> tuple[str, ...]:
    """Return the settings of the radio's control whose change restarts the radio (its control and modem)."""
    return tuple(str(settings.get(key, "")) for key in RESTARTS)
