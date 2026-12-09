"""What every type of radio shares: the fields of the operator's choices (Send on, antenna, path ...).

The limits and allowed controls of each kind and the shared sets (`NOTHING_ALLOWED`,
`TERMINAL_ONLY`, `LISTENS`) are here; the numbers are explained in the developer notes.
"""

from collections.abc import Mapping
from dataclasses import replace
from functools import cache

from neoaprs.configtypes import boolean, int_in, optional_int, word_among
from neoaprs.configvalues import ANTENNA_DIRECTIONS, antenna_direction, digipeater_path
from neoaprs.radiotype import (
    FM_BEACON_JITTER_SEC,
    FM_BEACON_MIN_MIN,
    HF_BEACON_JITTER_SEC,
    HF_BEACON_MIN_MIN,
    HF_MAX_FRAME,
    HF_RETRY_JITTER_SEC,
    LORA_BEACON_JITTER_SEC,
    LORA_BEACON_MIN_MIN,
    LORA_MAX_FRAME,
    LORA_MAX_KISS,
    LORA_RETRY_JITTER_SEC,
    Allowed,
    Can,
    Field,
    Limits,
    RadioType,
)
from neoaprs.rigsetting import (
    HAMLIB,
    MAX_DIAL_HZ,
    RIG_MODES,
    cat_port_setting,
    rig_mode_setting,
    rig_setting,
    speed_setting,
)
from neoaprs.timetable import timetable_setting
from neoaprs.tnc2line import MAX_TEXT

# the beacon goes out on this radio (Send on)
BEACON = Field("beacon", "bool", boolean, "true", text="radio.field.beacon")
# the status report goes out on this radio (beaconrule.send_on_radios)
STATUS = Field("status", "bool", boolean, "false", text="radio.field.status")
ASK = Field("ask", "bool", boolean, "false", text="radio.field.ask")  # Ask around's query goes out on this radio
# Local info's request goes out on this radio
LOCAL_INFO = Field("local_info", "bool", boolean, "false", text="radio.field.local_info")
# the Send on of each thing that goes to no station in particular
SEND_ON = (BEACON, STATUS, ASK, LOCAL_INFO)
# the antenna's figures, which the radio's beacon carries as the PHG extension; no power: no PHG
POWER_RANGE, HEIGHT_RANGE, GAIN_RANGE = (0, 9999), (0, 9999), (0, 9)
POWER = Field("power_w", "int", optional_int(*POWER_RANGE), "", range=POWER_RANGE, text="radio.field.power_w")
HEIGHT = Field(
    "antenna_height_m", "int", int_in(*HEIGHT_RANGE), "0", range=HEIGHT_RANGE, text="radio.field.antenna_height_m"
)
GAIN = Field("antenna_gain_db", "int", int_in(*GAIN_RANGE), "0", range=GAIN_RANGE, text="radio.field.antenna_gain_db")
DIRECTION = Field(
    "antenna_direction",
    "choice",
    antenna_direction,
    "omni",
    choices=ANTENNA_DIRECTIONS,
    text="radio.field.antenna_direction",
)
ANTENNA = (POWER, HEIGHT, GAIN, DIRECTION)
# the digipeaters of our frames: empty is the Default (radiotypes.recommended_path), DIRECT none
PATH = Field("path", "path", digipeater_path, "", text="radio.field.path")
# what the digipeater repeats of what this radio hears: nothing, WIDE1-1 and our call, or WIDEn-N too
DIGIPEAT_OFF, FILL_IN, WIDE = "off", "fillin", "wide"
DIGIPEAT_CHOICES = (DIGIPEAT_OFF, FILL_IN, WIDE)
DIGIPEAT = Field(
    "digipeat",
    "choice",
    word_among(DIGIPEAT_CHOICES),
    DIGIPEAT_OFF,
    choices=DIGIPEAT_CHOICES,
    text="radio.field.digipeat",
)
COMMON_FIELDS: tuple[Field, ...] = (*SEND_ON, *ANTENNA, PATH, DIGIPEAT)

# the radio's control (rigsetting.py): none, a model NeoAPRS runs rigctld for, or the operator's rigctld or flrig;
# its claim is the operator's program at its address
RIG = Field("rig", "text", rig_setting, "", text="radio.field.rig", claims="keying")


def _by_model(settings: Mapping[str, str]) -> bool:
    return settings.get("rig", "").startswith(f"{HAMLIB}:")


# the radio's CAT port, held while a model is the control
RIG_PORT = Field(
    "rig_port", "port", cat_port_setting, "", text="radio.field.rig_port", claims="serial", claims_when=_by_model
)
# the CAT port's speed; empty: the model's own
RIG_SPEED = Field("rig_speed", "int", speed_setting, "", text="radio.field.rig_speed")
RIG_FIELDS = (RIG, RIG_PORT, RIG_SPEED)
# the frequency the operator last chose for the radio, in Hz; empty: none chosen
DIAL = Field("dial", "int", optional_int(1, MAX_DIAL_HZ), "", range=(1, MAX_DIAL_HZ), text="radio.field.dial")
# the mode the control sets with each frequency chosen; empty: the radio's mode is left alone
RIG_MODE = Field("rig_mode", "choice", rig_mode_setting, "", choices=("", *RIG_MODES), text="radio.field.rig_mode")
# the frequencies the control sets by the time of day (timetable.py); empty: none
TIMETABLE = Field("timetable", "text", timetable_setting, "", text="radio.field.timetable")
# the timetable is followed; a frequency chosen by hand makes it false
TIMETABLE_ON = Field("timetable_on", "bool", boolean, "true", text="radio.field.timetable_on")
DIAL_FIELDS = (DIAL, RIG_MODE, TIMETABLE, TIMETABLE_ON)

# no path, digipeater, SmartBeaconing, gateway or shared channel of ours
NOTHING_ALLOWED = Allowed(paths=False, digipeat=False, smart_beacon=False, gateway_heard=False, shared_channel=False)
# a Terminal and nothing else to do on the radio
TERMINAL_ONLY = Can(
    find=False, terminal=True, tune=False, key_test=False, scope=False, tx_gain=False, frequencies=False
)
# a radio that only receives: no rule picks it to send on, its line is never written to
LISTENS = replace(TERMINAL_ONLY, transmit=False)

FM_LIMITS = Limits(None, FM_BEACON_MIN_MIN, FM_BEACON_JITTER_SEC, 0)
HF_LIMITS = Limits(HF_MAX_FRAME, HF_BEACON_MIN_MIN, HF_BEACON_JITTER_SEC, HF_RETRY_JITTER_SEC, packs=True)
MERCURY_LIMITS = replace(HF_LIMITS, waits=True)
FM_ALLOWED = Allowed(
    paths=True, digipeat=True, smart_beacon=True, gateway_heard=True, shared_channel=True, digipeat_wide=True
)
# The slow radios (Mercury, LoRa, Packet on HF) repeat as a fill-in or not at all, on the slow-channel
# limits (services/passrows.py); Wide is Packet's alone.
HF_ALLOWED = Allowed(paths=True, digipeat=True, smart_beacon=False, gateway_heard=False, shared_channel=False)
# every LoRa type shares these (radiotypes/dummylora.py)
LORA_LIMITS = Limits(
    LORA_MAX_FRAME, LORA_BEACON_MIN_MIN, LORA_BEACON_JITTER_SEC, LORA_RETRY_JITTER_SEC, MAX_TEXT, max_kiss=LORA_MAX_KISS
)
LORA_ALLOWED = Allowed(paths=True, digipeat=True, smart_beacon=True, gateway_heard=True, shared_channel=False)
# classic APRS on HF at 300 baud: paced as Mercury, frames as AX.25 has them (see the developer notes)
SLOW_PACKET_LIMITS = Limits(None, HF_BEACON_MIN_MIN, HF_BEACON_JITTER_SEC, HF_RETRY_JITTER_SEC)
SLOW_PACKET_ALLOWED = Allowed(paths=True, digipeat=True, smart_beacon=False, gateway_heard=True, shared_channel=False)
# a KISS TNC on an HF radio, chosen with its type under Packet, HF: paced as SLOW_PACKET_LIMITS (radiotypes.in_force)
ON_HF = Field("on_hf", "bool", boolean, "false", text="radio.field.on_hf")
# its key, by which the radios' edits name a TNC's band
BAND = ON_HF.key
# the fill-in hop: the path of the LoRa networks, which their iGates repeat, of Packet on HF and of Mercury
LORA_PATH = SLOW_PACKET_PATH = MERCURY_PATH = "WIDE1-1"


@cache
def slowed(rtype: RadioType) -> RadioType:
    """Return the type with the limits, allowed controls and path of classic APRS on HF."""
    return replace(rtype, limits=SLOW_PACKET_LIMITS, allowed=SLOW_PACKET_ALLOWED, recommended_path=SLOW_PACKET_PATH)


def digipeat_choices(allowed: Allowed) -> tuple[str, ...]:
    """Return the digipeater's choices a radio offers: none, on or off, or the three of Packet."""
    if not allowed.digipeat:
        return ()
    return DIGIPEAT_CHOICES if allowed.digipeat_wide else (DIGIPEAT_OFF, FILL_IN)


def digipeat_in_force(allowed: Allowed, word: str) -> str:
    """Return what a radio's stored digipeater choice does on it: a Wide it does not offer is Fill-in."""
    if word not in digipeat_choices(allowed):
        return FILL_IN if word == WIDE and allowed.digipeat else DIGIPEAT_OFF
    return word


def fields_of(own: tuple[Field, ...], allowed: Allowed, *, transmit: bool = True) -> tuple[Field, ...]:
    """Return a type's fields: its own, Send on if it can send, the antenna (a receive-only iGate's position has
    its PHG too), path and digipeater if allowed."""
    return (
        *own,
        *(SEND_ON if transmit else ()),
        *ANTENNA,
        *((PATH,) if allowed.paths else ()),
        *((DIGIPEAT,) if allowed.digipeat else ()),
    )
