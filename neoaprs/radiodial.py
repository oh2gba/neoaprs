"""A radio's dial, the one answer to "on what frequency is this radio": what its control reads, else the
operator's last choice. PSK Reporter, the status text, the gateways and the radio row all ask here.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from .clock import Clock, utcnow
from .config import Config
from .configradios import radio_state_key
from .radiospec import RadioId, RadioSpec
from .radiotype import RadioTypeError
from .rigcontrol import RigControl
from .station import BandSince

__all__ = ["BANDS", "Dial", "Dials", "band_key", "band_of", "control_of", "dial_of", "mhz_text", "dial_read_key"]

TYPED_MODE = "USB"  # the mode of a typed dial in the status text
# the amateur bands in Hz, for PSK Reporter's "once per band"; another dial is a band of its own
BANDS: tuple[tuple[int, int, str], ...] = (
    (1_800_000, 2_000_000, "160m"),
    (3_500_000, 4_000_000, "80m"),
    (5_250_000, 5_450_000, "60m"),
    (7_000_000, 7_300_000, "40m"),
    (10_100_000, 10_150_000, "30m"),
    (14_000_000, 14_350_000, "20m"),
    (18_068_000, 18_168_000, "17m"),
    (21_000_000, 21_450_000, "15m"),
    (24_890_000, 24_990_000, "12m"),
    (28_000_000, 29_700_000, "10m"),
    (50_000_000, 54_000_000, "6m"),
)


@dataclass(frozen=True)
class Dial:
    hz: int
    mode: str  # as the rig reported it ("" unread); TYPED_MODE for a typed dial
    stale: bool  # not a reading of a control that answers now
    source: Literal["rig", "typed"]


def dial_of(spec: RadioSpec, control: RigControl | None, remembered: int | None = None) -> Dial | None:
    """Return the radio's dial: a reading of its control that answers; else the control's last reading (or
    `remembered`, one kept from before); else the dial the operator chose; None when nothing says one."""
    reading = control.reading if control is not None else None
    if control is not None and reading is not None and reading.hz is not None:
        return Dial(reading.hz, reading.mode, control.state != "answers", "rig")
    if control is not None and remembered is not None:
        return Dial(remembered, "", True, "rig")
    try:
        typed = spec.value("dial") if spec.rtype.field("dial") is not None else None
    except RadioTypeError:
        return None
    return None if typed is None else Dial(int(typed), TYPED_MODE, True, "typed")


def control_of(radio: object) -> RigControl | None:
    """Return the control of a running radio (its driver's), None for none."""
    control = getattr(getattr(radio, "driver", None), "control", None)
    return control if isinstance(control, RigControl) else None


class Kept(Protocol):
    """Rows kept across a restart (services/memory.py Remembered)."""

    async def get(self, key: str) -> str | None: ...
    def put(self, data: Mapping[str, str]) -> None: ...
    async def flush(self) -> None: ...


KEEP_EVERY_SEC = 60.0  # a dial turned by hand is written at most this often
CONTROL_KEYS = ("rig", "rig_port")  # a change of these is another control: what the last one read is forgotten


def _control_key(spec: RadioSpec | None) -> tuple[str, ...]:
    return () if spec is None else tuple(str(spec.settings.get(key, "")).strip() for key in CONTROL_KEYS)


def dial_read_key(radio: RadioId) -> str:
    """Return the memory row of the last dial the radio's control read."""
    return radio_state_key(radio, "dial_read")


class Dials:
    """Each radio's dial by `dial_of`, from the settings in force, the controls of the radios that run and the
    last dial each control read, kept across a restart so that a control silent at the start still shows it."""

    def __init__(
        self,
        config: Callable[[], Config],
        controls: Callable[[RadioId], RigControl | None],
        kept: Kept | None = None,
        clock: Clock = utcnow,
    ) -> None:
        self._config, self._controls, self._kept, self._clock = config, controls, kept, clock
        self._read: dict[RadioId, int] = {}
        self._written: dict[RadioId, datetime] = {}  # when each radio's dial was last written
        self._unwritten: set[RadioId] = set()
        self._controls_of: dict[RadioId, tuple[str, ...]] = {}  # the control each remembered dial is of
        self._bands = BandSince()  # in memory: after a restart what was heard before counts again

    async def start(self) -> None:
        """Read the dials the controls read last."""
        for spec in self._config().radios:
            self._controls_of[spec.id] = _control_key(spec)
            if self._kept is None:
                continue
            text = (await self._kept.get(dial_read_key(spec.id))) or ""
            if text.isascii() and text.isdigit() and int(text) > 0:
                self._read[spec.id] = int(text)

    async def stop(self) -> None:
        """Write every dial read since its last write."""
        for radio in sorted(self._unwritten):
            self._write(radio)
        if self._kept is not None:
            await self._kept.flush()

    def since(self, radio: RadioId) -> datetime | None:
        """Return since when the radio's dial is on the band it is on now; None: as far back as is known."""
        return self._bands.note(radio, self.band(radio), self._clock())

    def noted(self, radio: RadioId) -> None:
        """Note the radio's band, and keep the dial its control reads now when it is a new one: written at once
        when none was for a minute, else when the minute is over, the control goes silent or the daemon stops."""
        self._forget_another_control(radio)
        self.since(radio)
        control = self._controls(radio)
        reading = None if control is None or control.state != "answers" else control.reading
        if reading is None or reading.hz is None:
            if radio in self._unwritten and control is not None and control.state == "silent":
                self._write(radio)
            return
        if self._read.get(radio) != reading.hz:
            self._read[radio] = reading.hz
            self._unwritten.add(radio)
        last = self._written.get(radio)
        if radio in self._unwritten and (last is None or (self._clock() - last).total_seconds() >= KEEP_EVERY_SEC):
            self._write(radio)

    def _write(self, radio: RadioId) -> None:
        self._unwritten.discard(radio)
        self._written[radio] = self._clock()
        if self._kept is not None and (hz := self._read.get(radio)) is not None:
            self._kept.put({dial_read_key(radio): str(hz)})

    def _forget_another_control(self, radio: RadioId) -> None:
        """Forget the dial read by a control the radio no longer has (another model, CAT port or program)."""
        now = _control_key(self._config().radio(radio))
        was = self._controls_of.setdefault(radio, now)
        if was == now:
            return
        self._controls_of[radio] = now
        self._unwritten.discard(radio)
        if self._read.pop(radio, None) is not None and self._kept is not None:
            self._kept.put({dial_read_key(radio): ""})

    def remembered(self, radio: RadioId) -> int | None:
        return self._read.get(radio)

    def of(self, spec: RadioSpec) -> Dial | None:
        return dial_of(spec, self._controls(spec.id), self._read.get(spec.id))

    def on(self, radio: RadioId) -> Dial | None:
        """Return the dial of the radio of this id; None for an unknown or removed one."""
        spec = self._config().radio(radio)
        return None if spec is None or spec.removed else self.of(spec)

    def band(self, radio: RadioId) -> str | None:
        dial = self.on(radio)
        return None if dial is None else band_key(dial.hz)


def typed_dial(spec: RadioSpec) -> Dial | None:
    """The dial of a radio whose control is not known here: the operator's choice."""
    return dial_of(spec, None)


def band_of(hz: int) -> str:
    return next((name for low, high, name in BANDS if low <= hz <= high), f"{hz} Hz")


def band_key(hz: int, step: int = 1_000_000) -> str:
    """Return the dial's band as a plain string: a band of BANDS, else the dial rounded to `step` Hz, so a small
    turn outside them is no change of band."""
    if any(low <= hz <= high for low, high, _ in BANDS):
        return band_of(hz)
    return f"{(hz + step // 2) // step * step} Hz"


def mhz_text(hz: int, decimals: int = 3) -> str:
    """Return the dial in MHz, rounded half up to `decimals` places: "14.107"."""
    step = 10 ** (6 - decimals)
    units = (hz + step // 2) // step
    whole, part = divmod(units, 10**decimals)
    return f"{whole}.{part:0{decimals}d}" if decimals else str(whole)
