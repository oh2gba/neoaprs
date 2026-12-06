"""Mercury, the Rhizomatica HF modem: constants, keying, command line, configuration, output.
Pure values and functions, no I/O; mercuryhelper.py and mercurycontrol.py run the program.
The mode is fixed at DATAC3; a frame carries 126 bytes, 3 of them header (see `overflow`).
"""

import ipaddress
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

from .coded import CodedError
from .frequencylist import SUGGESTED

# re-exported
from .mercurycards import (
    PAIR as PAIR,
    SERVER as SERVER,
    WASAPI_CAPTURE as WASAPI_CAPTURE,
    WASAPI_PLAYBACK as WASAPI_PLAYBACK,
    SoundCard as SoundCard,
    card_with as card_with,
    endpoints as endpoints,
    pair_directions as pair_directions,
    parse_sound_cards as parse_sound_cards,
    stable_alsa_id as stable_alsa_id,
)

# the pinned Mercury (scripts/build-mercury, docs/MAINTAINING.md)
VERSION = "1.9.27"
SOURCE_COMMIT = "2433fa0d2141af4671b5b0d0391566667720c1c5"  # v1.9.27
SOURCE_URL = f"https://github.com/Rhizomatica/mercury/archive/{SOURCE_COMMIT}.tar.gz"
SOURCE_SHA256 = "69e6c3996bec181bd5c4face1fac99c8d9fe53319e36bba31fdc309673e5b1a2"
# GitHub's generated archives are not byte-stable (another packing, another length of the commit's short form in
# sailfish/mercury.spec), so the SHA-256 over the files in it, without that file's bytes, is accepted too
# (scripts/buildtool.py files_sha256, scripts/build-mercury SOURCE_VARYING)
SOURCE_FILES_SHA256 = "8b28f1045b7ee8bcbc3618990c965592b579cf8aaa252042fcb844820e44fb7f"
# the Mercury pinned before, built beside it for the real-modem job's old-against-new stations
PREVIOUS_VERSION = "1.9.26"
PREVIOUS_COMMIT = "834d91bbd9380d93fdac29039cb1591a2d5d7859"  # v1.9.26
PREVIOUS_SHA256 = "6c01276d36b33d7c1f94e7695ef5007d49f44bb66a5e9a7699d2e83c206adac3"
PREVIOUS_FILES_SHA256 = "aa5abac9e3ad6ec35c5616deb0fef2c506f5797dfa7e875e5e8e7a3ffef71865"

MODE = "DATAC3"
MODE_INDEX = 1
# Numbers below are justified in docs/mercury.md.
FRAME_BYTES = 126
HEADER_BYTES = 3
MAX_PAYLOAD = FRAME_BYTES - HEADER_BYTES  # longer is cut off
FRAME_SEC = 3.8  # PTT ON to PTT OFF, measured
DELIVERY_SEC = 3.8
HOST = "127.0.0.1"
BROADCAST_PORT = 8100  # Mercury's default KISS port
CONTROL_PORT = 8300
PORT_TRIES = 50  # pairs of ports tried from the defaults up
# UI port offset from the broadcast port
UI_OFFSET = 2000
OWN_UI_PORT = 10000
CONTROL_OFFSET = CONTROL_PORT - BROADCAST_PORT
# fallback only: while the spectrum is read, channelbusy.py decides
BUSY_THRESHOLD_DB = 14
# a longer BUSY holds nothing, so traffic is not stranded: a frame and its digipeated repeat, the lag and the hang
BUSY_HOLD_MAX_SEC = 12.0
# every BUSY holds at least a frame and the detector's mean lag behind its start
BUSY_FLOOR_SEC = FRAME_SEC + 0.7
# a BUSY that begins this soon after the one before shares its hold budget
BUSY_CHAIN_GAP_SEC = 30.0
# VOX lead-in tone before the preamble
LEADIN_MS = 150
# Mercury's own level is 4 dB over the one the operator's gain is counted from (a frame peaking at -6 dBFS)
TX_GAIN_TRIM_DB = -4
MODEM_GAIN_LIMIT_DB = 20


def modem_gain(gain_db: float) -> float:
    """Return the gain Mercury is given for the operator's gain, within Mercury's limits."""
    return max(-MODEM_GAIN_LIMIT_DB, min(MODEM_GAIN_LIMIT_DB, gain_db + TX_GAIN_TRIM_DB))


# the suggested dials, in the IARU Region 1 digimode segments, are site/frequencies.json
DIAL_BAND = 40  # the band the page shows
DIAL_TEXT = dict(SUGGESTED)[f"{DIAL_BAND} m"]

# keyed by a rig program the operator runs; an address may follow: `rigctld:192.168.1.5:4532`
RIG_KINDS = ("flrig", "rigctld")
# keyed by the radio's control (rigsetting.py): its own commands, or RTS or DTR of its CAT port
CONTROL = "rig"
CONTROL_LINES = ("", "rts", "dtr")
PTT_KINDS = ("vox", "cm108", "rts", "dtr", CONTROL, *RIG_KINDS)
# these name a port after a colon: `rts:/dev/ttyUSB0`
PTT_WITH_DEVICE = ("rts", "dtr")
# where each rig program listens unless the keying names an address
RIG_ADDRESS = {"flrig": ("127.0.0.1", 12345), "rigctld": ("127.0.0.1", 4532)}
# Mercury's wait from its keying to the frame's audio for a rig program (docs/mercury.md)
RIG_TX_DELAY_MS = 300
# what Mercury waits by default
TX_DELAY_MS = 10
# a key-down through a rig program lasts at most its frame, tone or test and this
RIG_MARGIN_SEC = 1.0
RIG_FRAME_SEC = FRAME_SEC + (RIG_TX_DELAY_MS - TX_DELAY_MS) / 1000

# Tune and the keying test use Mercury's TUNE command on the control port.
TUNE_TONE_HZ = 1000
TUNE_LEVEL_DBFS = -15.0
TUNE_SEC = 10.0
KEY_TEST_LEVEL_DBFS = -60.0
KEY_TEST_SEC = 1.0
TUNE_OFF = "TUNE OFF"


def tune_level(gain_db: float) -> float:
    return max(KEY_TEST_LEVEL_DBFS, min(0.0, TUNE_LEVEL_DBFS + gain_db))


def key_test_level(kind: str) -> float:
    return TUNE_LEVEL_DBFS if kind == "vox" else KEY_TEST_LEVEL_DBFS


def tune_command(level_dbfs: float) -> str:
    return f"TUNE {level_dbfs:g}"


# The Dummy HF radio plays through the speakers on Mercury's `fifo` backend.


def speaker_audio(capture_fifo: str, playback_fifo: str) -> list[str]:
    return ["-x", "fifo", "-i", capture_fifo, "-o", playback_fifo]


@dataclass(frozen=True)
class Keying:
    """How the radio is keyed (setting `mercury/keying`)."""

    kind: str
    device: str = ""

    @property
    def text(self) -> str:
        return f"{self.kind}:{self.device}" if self.device else self.kind

    @property
    def rig(self) -> bool:
        """Whether it names a rig program (flrig, rigctld): a radio's control, never a modem's keying."""
        return self.kind in RIG_KINDS

    @property
    def by_control(self) -> bool:
        """Whether the radio's control keys the radio, so that the modem keys nothing itself."""
        return self.kind == CONTROL

    @property
    def address(self) -> tuple[str, int]:
        """Return the rig program's host and port: the keying's own or the program's default."""
        if not self.device:
            return RIG_ADDRESS[self.kind]
        host, _, port = self.device.rpartition(":")
        return host.removeprefix("[").removesuffix("]"), int(port)


_LABEL = re.compile(r"(?!-)[A-Za-z0-9-]{1,63}(?<!-)")


def _host_ok(host: str) -> bool:
    """Whether a host name, an IPv4 address or a bracketed IPv6 address can be connected to as it is written."""
    if host.startswith("[") and host.endswith("]"):
        try:
            return ipaddress.ip_address(host[1:-1]).version == 6
        except ValueError:
            return False
    return len(host) <= 253 and all(_LABEL.fullmatch(label) for label in host.split("."))


def _address_ok(text: str) -> bool:
    host, _, port = text.rpartition(":")
    return _host_ok(host) and port.isascii() and port.isdigit() and 1 <= int(port) <= 65535


def keying_of(text: str) -> Keying:
    """Return the keying a modem is given: `vox`, `cm108`, `rts:PORT`, `dtr:PORT`, `rig`, `rig:rts`, `rig:dtr`, `flrig[:HOST:PORT]`, `rigctld[:HOST:PORT]`.

    Raise CodedError (`setting.not_keying`) for anything else, including the empty setting; `setting.not_hostport`
    for a rig program's address that is not one."""
    value = text.strip()
    kind, _, device = value.partition(":")
    kind, device = kind.strip().lower(), device.strip()
    # a port is one word, so it cannot add a line to a configuration
    if kind == CONTROL and device.lower() in CONTROL_LINES:
        return Keying(kind, device.lower())
    if kind in RIG_KINDS and 0 < len(device) <= 255 and device.isprintable() and not any(c.isspace() for c in device):
        if not _address_ok(device):
            raise CodedError(f"{device!r} is not host:port", "setting.not_hostport", value=device)
        return Keying(kind, device)
    if (
        kind not in PTT_KINDS
        or kind == CONTROL
        or (kind in PTT_WITH_DEVICE) != bool(device)
        or (kind in RIG_KINDS and bool(device))
        or len(device) > 255
        or not device.isprintable()
        or any(c.isspace() for c in device)
    ):
        raise CodedError(
            f"{text!r} is not a way of keying the radio: vox, cm108, rts:PORT, dtr:PORT, rig, rig:rts or rig:dtr",
            "setting.not_keying",
            value=text,
        )
    return Keying(kind, device)


def overflow(raw: bytes, max_payload: int = MAX_PAYLOAD) -> int:
    """Return how many bytes the modem would cut off; 0 if it fits."""
    return max(0, len(raw) - max_payload)


def too_long(raw: bytes, max_payload: int = MAX_PAYLOAD) -> str | None:
    """Return why the frame is not sent, or None if it fits."""
    return None if len(raw) <= max_payload else f"{len(raw)} bytes, the radio carries {max_payload}"


def frame_words(direction: str, size: int, station: str, snr: float | None) -> str:
    if direction == "out":
        return f"Mercury frame sent from {station}: {size} bytes"
    return f"Mercury frame heard from {station}: {size} bytes" + ("" if snr is None else f", SNR {snr:.0f} dB")


def ports_from(broadcast_port: int) -> tuple[int, int]:
    return broadcast_port, broadcast_port + CONTROL_OFFSET


def command(
    program: Sequence[str],
    config_file: str,
    sound_card: str,
    keying: Keying,
    broadcast_port: int = BROADCAST_PORT,
    control_port: int = CONTROL_PORT,
    audio: Sequence[str] = (),
) -> list[str]:
    """Return the command line that starts Mercury; `audio` replaces the sound card."""
    argv = [
        *program,
        "-C",
        config_file,
        "-m",
        str(MODE_INDEX),
        "-b",
        str(broadcast_port),
        "-p",
        str(control_port),
        *audio,
    ]
    capture, playback = endpoints(sound_card) if not audio else ("", "")
    if capture:
        argv += ["-i", capture]
    if playback:
        argv += ["-o", playback]
    if keying.kind == "vox" or keying.by_control:
        argv += ["-P", "none"]
    elif keying.kind == "cm108":
        argv += ["-P", "cm108"]
    else:
        argv += ["-P", "serial", "-A", keying.device]
    return argv


def ini_text(keying: Keying, tx_gain_db: int = 0, ui_port: int = 0) -> str:
    """Return Mercury's configuration file, written at every start."""
    line = keying.kind if keying.kind in PTT_WITH_DEVICE else "rts"
    leadin = (
        f"tx_leadin_ms = {LEADIN_MS}\n"
        if keying.kind == "vox"
        else f"tx_delay_ms = {RIG_TX_DELAY_MS}\n"
        if keying.by_control
        else ""
    )
    ui = f"[main]\nui_enabled = true\nui_port = {ui_port}\nwaterfall_enabled = false\n" if ui_port else ""
    return (
        "; written by NeoAPRS at every start; the command line carries the rest\n"
        "[ptt]\n"
        f"line = {line}\n"
        f"{ui}"
        "[audio]\n"
        f"tx_gain_db = {modem_gain(tx_gain_db):g}\n"
        f"{leadin}"
        "[channel]\n"
        "busy_detect = true\n"
        f"busy_threshold_db = {BUSY_THRESHOLD_DB}\n"
        "[store]\n"
        "enabled = false\n"
        "[tnc]\n"
        "keepalive_s = 10\n"
    )


@dataclass(frozen=True)
class SerialPort:
    device: str
    vid: int | None = None
    pid: int | None = None


_RADIO_CARD = re.compile(r"usb|codec|pnp|digirig|radio|c-media|cm108|texas|pcm290|all-in-one", re.IGNORECASE)
# Silicon Labs, FTDI, Prolific, WCH
_RADIO_SERIAL_VID = {0x10C4, 0x0403, 0x067B, 0x1A86}
# C-Media CM108 and CM119
_USB_CHIP_VID = {0x0D8C}


_RADIO_CODEC = re.compile(r"codec|pcm290|texas|digirig|radio", re.IGNORECASE)


def choose_sound_card(cards: Sequence[SoundCard]) -> str:
    """Return the id of the likely radio sound card, or "" for the default device."""
    both = [c for c in cards if c.playback and c.capture]
    radios = [c for c in both if _RADIO_CARD.search(c.name) and not c.default]
    if len(radios) > 1:
        codecs = [c for c in radios if _RADIO_CODEC.search(c.name)]
        radios = codecs if len(codecs) == 1 else radios
    if len(radios) == 1:
        return radios[0].id
    others = [c for c in both if not c.default]
    return others[0].id if len(others) == 1 and not radios else ""


def card_reason(card: str, setting: str, cards: Sequence[SoundCard]) -> str:
    listed = ", ".join(f"{c.name!r} ({c.id})" for c in cards) or "none listed"
    if setting:
        return f"{setting!r}, from the settings"
    if card:
        name = next((c.name for c in cards if c.id == card), card)
        return f"{name!r} ({card}), chosen by NeoAPRS among the cards listed: {listed}"
    return f"the system's default device; no card stood out among those listed: {listed}"


def propose_sound_card(cards: Sequence[SoundCard]) -> str:
    """Return the sound card id the page proposes when the setting is empty; never a sound server's device."""
    cards = [c for c in cards if not c.id.startswith(SERVER)]
    return (
        choose_sound_card(cards)
        or next((c.id for c in cards if c.default), "")
        or next((c.id for c in cards if c.playback and c.capture), "")
        or (cards[0].id if cards else "")
    )


def radio_serial_ports(ports: Sequence[SerialPort]) -> list[SerialPort]:
    return [
        p
        for p in ports
        if p.vid is not None and p.vid in _RADIO_SERIAL_VID and not p.device.lower().startswith(("bt://", "ble://"))
    ]


def choose_keying(card_name: str, ports: Sequence[SerialPort]) -> Keying:
    """Return RTS of the only USB serial port if the card is a USB one, else VOX."""
    usb = radio_serial_ports(ports)
    if _RADIO_CARD.search(card_name or "") and len(usb) == 1:
        return Keying("rts", usb[0].device)
    return Keying("vox")


def propose_keying(cards: Sequence[SoundCard], card: str, ports: Sequence[SerialPort]) -> str:
    if not cards:
        return ""
    return choose_keying(next((c.name for c in cards if c.id == card), ""), ports).text


_AUDIO_OPEN_ERROR = re.compile(r"\[ERR\] \[audio-(?:play|playback|cap|capture)\] .*audio->(?:open|init)\(\)")


def audio_open_error(line: str) -> bool:
    """Return whether the line says the sound card could not be opened."""
    return _AUDIO_OPEN_ERROR.search(line) is not None


# Mercury's audioio.c writes this while the audio it records is not taken by its demodulator.
CAPTURE_FULL = "[WRN] [audio-cap] Buffer full in capture buffer!"


def capture_full(line: str) -> bool:
    return CAPTURE_FULL in line


# What Mercury writes when it cannot open its keying port (radio_io/serial_ptt.c, on Windows and
# elsewhere) and then for any keying it cannot set up (common/mercury_engine.c). An unpatched
# Mercury then waits for ever on its audio threads (packaging/mercury/initfail.patch).
KEYING_OPEN_WINDOWS = "[ERR] [serial-ptt] Cannot open {port} (Windows error {error})"
KEYING_OPEN_POSIX = "[ERR] [serial-ptt] Cannot open {port}: {error}"
RADIO_INIT_FAILED = "[ERR] [engine] Radio init failed: the engine is exiting"
# ERROR_ACCESS_DENIED and ERROR_SHARING_VIOLATION; ERROR_FILE_NOT_FOUND and ERROR_PATH_NOT_FOUND
WINDOWS_IN_USE, WINDOWS_MISSING = frozenset({5, 32}), frozenset({2, 3})
# strerror of EBUSY; of ENOENT, ENODEV and ENXIO
POSIX_IN_USE = frozenset({"Device or resource busy"})
POSIX_MISSING = frozenset({"No such file or directory", "No such device", "No such device or address"})
_KEYING_OPEN_WINDOWS = re.compile(
    re.escape(KEYING_OPEN_WINDOWS).replace(r"\{port\}", r"(\S+)").replace(r"\{error\}", r"(\d{1,10})")
)
_KEYING_OPEN_POSIX = re.compile(
    re.escape(KEYING_OPEN_POSIX).replace(r"\{port\}", r"(\S+?)").replace(r"\{error\}", r"(.+?)") + "$"
)


def keying_failure(line: str) -> str:
    """Return the modem's reason when the line says the keying could not be set up, else "".

    `keying_in_use` for a port another program has, `keying_missing` for one that is not there,
    `keying` for any other failure.
    """
    if windows := _KEYING_OPEN_WINDOWS.search(line):
        code = int(windows.group(2))
        return "keying_in_use" if code in WINDOWS_IN_USE else "keying_missing" if code in WINDOWS_MISSING else "keying"
    if posix := _KEYING_OPEN_POSIX.search(line.rstrip()):
        error = posix.group(2)
        return "keying_in_use" if error in POSIX_IN_USE else "keying_missing" if error in POSIX_MISSING else "keying"
    return "keying" if RADIO_INIT_FAILED in line else ""


_STAMP = re.compile(r"^(?:\d{4}-\d{2}-\d{2} )?\d{2}:\d{2}:\d{2}\.\d{3}Z? \[\+\d+\.\d{3}s\] ")


def unstamped(line: str) -> str:
    return _STAMP.sub("", line, count=1)


# a station message (Mercury 1.9.23+) comes under KISS command 0x03; it is no packet
STATION_MESSAGE_COMMAND = 0x03
STATION_MESSAGE_TYPE = 0x07


def station_message(command: int, payload: bytes) -> bool:
    return command == STATION_MESSAGE_COMMAND and bool(payload) and payload[0] >> 5 == STATION_MESSAGE_TYPE


@dataclass(frozen=True)
class ControlEvent:
    kind: str  # "ptt", "busy", "snr", "alive", "buffer", "other"
    on: bool = False
    value: float | None = None  # dB, or bytes
    text: str = ""


def parse_control_line(line: str) -> ControlEvent:
    """Parse a control-port line, such as `PTT ON` or `SN -2.5`; else `other`."""
    text = line.strip()
    words = text.split()
    if len(words) == 2 and words[0] in ("PTT", "BUSY") and words[1] in ("ON", "OFF"):
        return ControlEvent(words[0].lower(), on=words[1] == "ON", text=text)
    if len(words) == 2 and words[0] in ("SN", "BUFFER"):
        try:
            value = float(words[1])
        except ValueError:
            return ControlEvent("other", text=text)
        if math.isfinite(value):
            return ControlEvent("snr" if words[0] == "SN" else "buffer", value=value, text=text)
        return ControlEvent("other", text=text)
    if text == "IAMALIVE":
        return ControlEvent("alive", text=text)
    return ControlEvent("other", text=text)


def split_control_lines(buffer: bytearray) -> list[str]:
    """Remove and return the complete lines in `buffer`; a partial line stays."""
    lines: list[str] = []
    while True:
        cut = -1
        for i, byte in enumerate(buffer):
            if byte in (0x0D, 0x0A):
                cut = i
                break
        if cut < 0:
            return lines
        line = bytes(buffer[:cut]).decode("ascii", "replace").strip()
        del buffer[: cut + 1]
        if line:
            lines.append(line)
