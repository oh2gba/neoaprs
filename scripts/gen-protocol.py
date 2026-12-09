#!/usr/bin/env python3
"""Generate everything that describes the wire protocol from neoaprs/web/protocol.py and the
*wire.py modules.

  ui/src/protocol/schema.json   JSON Schema of the Command and Message unions and of each topic's
                                value
  ui/src/protocol/protocol.ts   TypeScript types made from it (by this script, no node needed)
  ui/src/protocol/lists.ts      the lists the daemon owns and the page shows (settings keys, TNC
                                profiles,
                                radio types with their fields, symbol names, ...) and `LIMITS`,
                                every
                                number the page checks a value against, written from the daemon's
                                constants
  ui/src/protocol/errors.json   the daemon's refusals that carry a code: the values each passes and
                                its
                                English sentence (found by scripts/errorcodes.py); the page's
                                catalogue
                                is held to it by ui/src/i18n/errors.test.ts
  ui/src/protocol/vectors.json  rules that are code, not numbers (is this a call? the PHG text of an
                                antenna? what beacon does this make?): inputs with Python's results,
                                held
                                by tests/test_vectors.py and ui/src/protocol/vectors.test.ts
  ui/src/i18n/en/symbols.ts     the APRS symbol names as messages of the English catalogue
                                (`symbol.primary.21`, `symbol.alternate.7e`), so they can be
                                translated
  PROTOCOL.md                   the reference: the prose below, then the commands and messages from
                                the
                                models' docstrings and field descriptions

Run it with the venv's python from the repository root:  .venv/bin/python scripts/gen-protocol.py
`--check` writes nothing and exits 1 when a file is out of date (tests/test_protocol.py does the
same).
"""

import json
import re
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pydantic import BaseModel  # noqa: E402

import neoaprs.web.protocol as protocol  # noqa: E402
from errorcodes import error_codes  # noqa: E402
from neoaprs.aprsmessage import FORBIDDEN, MAX_TEXT  # noqa: E402
from neoaprs.cipher import LOCK_MARK, MAX_LOCKED, NONCE_LEN, TAG_LEN, locked_room  # noqa: E402
from neoaprs import direwolf, mercury, mercuryscope  # noqa: E402
from neoaprs.web import scopefeed  # noqa: E402
from neoaprs.ax25 import ADDRESS_LEN, MAX_PATH  # noqa: E402
from neoaprs.route import DEFAULT_PATH, DIRECT_ONLY, RF_ONLY, is_alias, is_marker  # noqa: E402
from neoaprs.callsign import (  # noqa: E402
    AMATEUR_BASE_MIN,
    BASE_MAX,
    MAX_SSID,
    PLACEHOLDER_CALLS,
    CallsignError,
    call_problem,
    normal_name,
    parse_call,
)
from neoaprs.pref import ALERT_KM_MAX, ALERT_KM_MIN  # noqa: E402
from neoaprs.config import (  # noqa: E402
    ANTENNA_DIRECTIONS,
    DEFAULT_STATION_HOURS,
    DEFAULTS,
    RADIO_STATION_KEYS,
    LATITUDE,
    LONGITUDE,
    MAX_COMMENT,
    MAX_COMMENT_PHG,
    MIN_BEACON_INTERVAL_MIN,
    MIN_STATUS_INTERVAL_MIN,
    RANGES,
    STATION_HOURS,
    SYMBOL_TABLES,
    Config,
)
from neoaprs.configstatus import LONGEST_FREQ, LONGEST_MODE, MAX_STATUS, STATUS_FIELDS, fill_template, status_template  # noqa: E402
from neoaprs.message import EMAIL_GATEWAY, INTERNET_SERVICES, check_text, normal_path  # noqa: E402
from neoaprs.qrutext import ASK_EVERY_SEC, ASK_GAP_SEC, ASK_KM_MAX  # noqa: E402
from neoaprs import layerthing  # noqa: E402
from neoaprs.radiospec import MAX_NAME  # noqa: E402
from neoaprs.configvalues import DIAL_MIN_MHZ  # noqa: E402
from neoaprs.radiotype import HF_BEACON_MIN_MIN, KINDS, RadioType  # noqa: E402
from neoaprs.radiotypes import DEFAULT_TYPE, type_of, types_of  # noqa: E402
from neoaprs.versions import MAX_FREQUENCIES  # noqa: E402
from neoaprs.timetable import MAX_ROWS as TIMETABLE_MAX  # noqa: E402
from neoaprs.services import generalask  # noqa: E402
from neoaprs.bulletin import board_slot  # noqa: E402
from neoaprs.ownbulletin import (  # noqa: E402
    DEFAULT_HOURS,
    GROUP_MAX,
    Kind,
    MAX_POSTED,
    SENT_FOR,
    PostError,
    free_slot,
    make_bulletin,
)
from neoaprs.ownobject import (  # noqa: E402
    COMMENT_MAX,
    COMMENT_MAX_MOTION,
    COURSE_MAX,
    ITEM_NAME,
    NAME_FORBIDDEN,
    OBJECT_NAME,
    QRU_GROUP_MAX,
    QRU_RESERVED,
    SPEED_MAX_KMH,
    OwnError,
    make_object,
)
from neoaprs.aprsposition import uncompressed_position  # noqa: E402
from neoaprs.services.beacon import Beacon, BeaconError, phg_text  # noqa: E402
from neoaprs.symbols import IGATE_OVERLAYS, MOBILE_CODES, SYMBOL_NAMES  # noqa: E402
from neoaprs.tncprofile import HF_PROFILES, PROFILES  # noqa: E402
from neoaprs.crossrule import slow_channel  # noqa: E402
from neoaprs.services.passlimits import SLOW_PASS_OTHER_MAX, SLOW_PASS_WINDOW_SEC  # noqa: E402
from neoaprs.chat import MAX_TEXT as CHAT_MAX_TEXT, clean_text  # noqa: E402
from neoaprs.neo import MAX_TEXT as NEO_MAX_TEXT  # noqa: E402
from neoaprs.clock import iso  # noqa: E402
from neoaprs.skeds import (  # noqa: E402
    KEEP_PAST,
    MAX_PAST_ROWS,
    MAX_PAST_TESTS,
    Sked,
    clean_note,
    our_call,
    past_tests,
    plain_note,
    when,
)
from neoaprs.versions import compare_versions, is_dial  # noqa: E402
from neoaprs.web.hubwire import PROTOCOL  # noqa: E402
from neoaprs.web.views import CONFIG_KEYS  # noqa: E402
from neoaprs.web.replaywire import GLIDE_MAX_MIN, SPAN_DAYS  # noqa: E402
from neoaprs.web.wirebase import HISTORY_MAX_HOURS  # noqa: E402

SCHEMA = ROOT / "ui" / "src" / "protocol" / "schema.json"
TYPES = ROOT / "ui" / "src" / "protocol" / "protocol.ts"
LISTS = ROOT / "ui" / "src" / "protocol" / "lists.ts"
VECTORS = ROOT / "ui" / "src" / "protocol" / "vectors.json"
ERRORS = ROOT / "ui" / "src" / "protocol" / "errors.json"
SYMBOLS = ROOT / "ui" / "src" / "i18n" / "en" / "symbols.ts"
DOC = ROOT / "PROTOCOL.md"
# The order of the first objects of the Objects section of PROTOCOL.md; every other model of the
# schema follows them, sorted by name.
OBJECT_ORDER = "StationRow PacketRow MessageRow DecodedPosition DecodedMessage DecodedObject DecodedItem DecodedStatus DecodedTelemetry DecodedOther DecodedUndecoded DecodedWeather PositionFields TncStats ConfigValues SetOp DelOp ReplaceOp".split()


class Protocol(BaseModel):
    """Both unions and the value of each topic in one document, so that one schema carries every
    definition."""

    command: protocol.Command
    message: protocol.Message
    topics: protocol.TopicValues


def build_schema() -> dict[str, Any]:
    schema = Protocol.model_json_schema(ref_template="#/$defs/{model}")
    defs = schema["$defs"]
    # a model keeps its title (the TypeScript name); a field loses its (pydantic made it up from the
    # field's name)
    for d in defs.values():
        for prop in d.get("properties", {}).values():
            _strip_titles(prop)
    for prop in schema["properties"].values():
        prop.pop("title", None)
    schema["properties"]["command"]["title"] = "Command"
    schema["properties"]["message"]["title"] = "Message"
    schema["properties"]["topics"].pop("description", None)
    schema["title"] = "Protocol"
    schema["description"] = (
        "The WebSocket protocol of NeoAPRS: `command` is what the page sends (tagged by cmd), `message` what the daemon sends (tagged by type), "
        "`topics` the value of each topic the page follows."
    )
    schema["$defs"] = {k: defs[k] for k in sorted(defs)}
    return schema


def _strip_titles(node: Any) -> None:
    if isinstance(node, dict):
        node.pop("title", None)
        for v in node.values():
            _strip_titles(v)
    elif isinstance(node, list):
        for v in node:
            _strip_titles(v)


def schema_text() -> str:
    return json.dumps(build_schema(), indent=2, sort_keys=False) + "\n"


# ---- protocol.ts: the types, from the schema

TS_HEAD = """// The types of the wire protocol between the daemon and the page, written from the models of neoaprs/web/protocol.py by scripts/gen-protocol.py: never edited by hand.
// `Command` is what the page sends (tagged by `cmd`), `Message` what the daemon sends (tagged by `type`), `TopicValues` the value of each topic the page follows.
"""


def _comment(text: str, indent: str = "") -> str:
    text = " ".join(text.split()).replace("*/", "*\\/")
    return f"{indent}/** {text} */\n" if text else ""


def _ts(node: dict[str, Any], names: dict[str, str]) -> str:
    """The TypeScript type of a (sub)schema."""
    if "$ref" in node:
        return names[node["$ref"].rsplit("/", 1)[-1]]
    if "const" in node:
        return json.dumps(node["const"])
    if "enum" in node:
        return " | ".join(json.dumps(x) for x in node["enum"])
    for key in ("anyOf", "oneOf"):
        if key in node:
            return " | ".join(dict.fromkeys(_ts(x, names) for x in node[key]))
    kind = node.get("type")
    if kind == "array":
        if "prefixItems" in node:
            return "[" + ", ".join(_ts(x, names) for x in node["prefixItems"]) + "]"
        inner = _ts(node.get("items", {}), names)
        return f"({inner})[]" if " | " in inner else f"{inner}[]"
    if kind == "object":
        extra = node.get("additionalProperties")
        return (
            "{ [key: string]: " + _ts(extra, names) + " }" if isinstance(extra, dict) else "{ [key: string]: unknown }"
        )
    return {"integer": "number", "number": "number", "string": "string", "boolean": "boolean", "null": "null"}.get(
        str(kind), "unknown"
    )


def _interface(name: str, model: dict[str, Any], names: dict[str, str]) -> str:
    required = set(model.get("required", []))
    lines = [_comment(model.get("description", "")) + f"export interface {name} {{"]
    # the tag of a union comes first
    tags = [p for p in ("cmd", "type", "op") if p in model.get("properties", {})]
    for prop, node in sorted(model.get("properties", {}).items(), key=lambda item: item[0] not in tags):
        lines.append(_comment(node.get("description", ""), "  ").rstrip("\n") if node.get("description") else "")
        key = prop if re.fullmatch(r"[A-Za-z_]\w*", prop) else json.dumps(prop)
        lines.append(f"  {key}{'' if prop in required else '?'}: {_ts(node, names)};")
    lines.append("}")
    return "\n".join(line for line in lines if line != "") + "\n"


def types_text(schema: dict[str, Any]) -> str:
    defs: dict[str, Any] = schema["$defs"]
    names = {key: d.get("title", key) for key, d in defs.items()}
    out = [TS_HEAD]
    for prop, title in (("command", "Command"), ("message", "Message")):
        node = schema["properties"][prop]
        out.append(
            _comment(node.get("description", "")) + f"export type {title} = {_ts({'anyOf': node['oneOf']}, names)};\n"
        )
    for key in sorted(defs, key=lambda k: names[k]):
        out.append(_interface(names[key], defs[key], names))
    return "\n".join(out)


# ---- lists.ts

LISTS_HEAD = """// The lists the daemon owns and the page shows, written from the daemon's own constants by scripts/gen-protocol.py: never edited by hand.
"""


# the printWidth of ui/.prettierrc.json: a list that fits stays on one line, a longer one has one
# item to a line
LISTS_WIDTH = 160


def _literal(value: Any, indent: int = 0, used: int = 40) -> str:
    """Return a value as TypeScript laid out as prettier does: short lists on one line, else one
    item to a line, so that two edits do not meet in one line and git can merge them."""
    pad = "  " * (indent + 1)
    if isinstance(value, list):
        flat = json.dumps(value)
        # used: what else is on the line
        if not any(isinstance(x, (dict, list)) for x in value) and indent * 2 + len(flat) + used <= LISTS_WIDTH:
            return flat
        return "[\n" + "".join(f"{pad}{_literal(x, indent + 1)},\n" for x in value) + "  " * indent + "]"
    if isinstance(value, dict) and any(isinstance(x, list) for x in value.values()):
        return (
            "{\n"
            + "".join(f"{pad}{json.dumps(k)}: {_literal(x, indent + 1)},\n" for k, x in value.items())
            + "  " * indent
            + "}"
        )
    return json.dumps(value)


def _array(name: str, words: tuple[str, ...] | list[str], daemon: str) -> str:
    return f"/** {daemon} */\nexport const {name} = {_literal(list(words), used=len(f'export const {name} = ') + len(' as const;'))} as const;\n"


def _number(name: str, value: float, daemon: str) -> str:
    return f"/** {daemon} */\nexport const {name} = {json.dumps(value)};\n"


def _profiles() -> str:
    """The TNC profiles the settings form offers, with what the form needs of each: how it is
    reached, its speed, and whether it can be asked if it is there."""
    rows = [
        {"key": p.key, "name": p.name, "transport": p.transport, "baud": p.baud, "probe": p.can_probe} for p in PROFILES
    ]
    hf = [{"key": p.key, "name": p.name, "transport": p.transport} for p in HF_PROFILES]
    return (
        "/** The Packet types of the flat list of before, in the order Find my radio tries those it can ask (PROFILES of neoaprs/tncprofile.py; the page lists the types in the order of RADIO_TYPES): how each is reached (`serial` or `tcp`), its speed and whether the daemon can ask it if it is there. */\n"
        f"export const TNC_PROFILES = {_literal(rows)} as const;\n"
        "/** A Mercury radio's types (HF_PROFILES of neoaprs/tncprofile.py, the setting hf/profile): the Mercury modem (`modem`) and the Dummy Mercury radio (`dummy`). */\n"
        f"export const HF_PROFILES = {_literal(hf)} as const;\n"
    )


def _radio_type(t: RadioType) -> dict[str, Any]:
    fields = [
        {
            "key": f.key,
            "kind": f.kind,
            "range": None if f.range is None else list(f.range),
            "choices": list(f.choices),
            "default": f.default,
            "together": f.together,
            "text": f.text,
        }
        for f in t.fields
    ]
    return {
        "key": t.key,
        "kind": t.kind,
        "transport": t.transport,
        "dummy": t.dummy,
        "text": t.text.replace("-", "_"),
        "can": vars(t.can),
        "allowed": vars(t.allowed),
        "limits": {
            "max_frame": t.limits.max_frame,
            "beacon_min_min": t.limits.beacon_min_min,
            "slow": slow_channel(t.limits),
        },
        "recommended_path": t.recommended_path,
        "band": t.band,
        "fields": fields,
    }


def _radio_types() -> str:
    """The types of radio the page adds and changes a radio to, by kind and in the order it lists
    them (neoaprs/radiotypes), each with what it can do, what it may do, its limits and its own
    settings."""
    rows = [_radio_type(t) for kind in KINDS for t in types_of(kind)]
    return (
        "/** The types of radio, by kind in the order the page lists them, the Dummy last (neoaprs/radiotypes): the `key` a radio's `type` is, how it is reached (`transport`), whether it is a Dummy, which reaches no radio and makes its traffic up (`dummy`: Add radio lists these apart, for trying the program out), its catalogue id (`text`: the key's '-' as '_'), what its box offers (`can`), what we decided it may do (`allowed`), "
        "its limits (`slow`: a frame holds the shared channel for seconds, HF and LoRa, so what the pairs pass onto it is limited), the path of our frames on a radio of it whose own path is empty (`recommended_path`: LoRa and Packet on HF WIDE1-1; empty: the default path, WIDE2-2), the band of the heading Add radio lists it under (`band`: `vhf_uhf`, `hf`, or empty: a Packet type under both when it has the field `on_hf`, else under VHF/UHF), and its own settings (`fields`, each `radio/<id>/<key>` of `config.radio_values`: its kind, its range or choices, its default as text, the fields sent together, its catalogue id). */\n"
        f"export const RADIO_TYPES = {_literal(rows)} as const;\n"
    )


def _symbol_names() -> str:
    return (
        "/** The names of the APRS symbols, the codes `!` to `~` in order, of the primary and of the alternate table (SYMBOL_NAMES of neoaprs/symbols.py): the symbol picker lists them. */\n"
        f"export const SYMBOL_NAMES = {_literal({k: list(v) for k, v in SYMBOL_NAMES.items()})} as const;\n"
    )


def _mobile_symbols() -> str:
    return (
        "/** The codes `!` to `~` of the symbols of a station that moves or is carried, in the primary and in the alternate table (MOBILE_CODES of neoaprs/symbols.py): a station with one of them is recommended WIDE1-1,WIDE2-1, any other WIDE2-1. */\n"
        f"export const MOBILE_SYMBOLS = {_literal(dict(MOBILE_CODES))} as const;\n"
    )


def _igate_overlays() -> str:
    return (
        "/** The overlays of the gateway symbol `&` that mark an iGate: generic, receive-only, one-hop and two-hop transmit, LoRa (IGATE_OVERLAYS of neoaprs/symbols.py). */\n"
        f"export const IGATE_OVERLAYS = {_literal(list(IGATE_OVERLAYS))} as const;\n"
    )


def symbols_text() -> str:
    """The names of the symbols as the English catalogue's messages: `symbol.<table>.<code in hex>`
    for each code "!" to "~" of the primary and of the alternate table, and `symbol.unknown` for
    none."""
    rows = [
        f'  "symbol.{table}.{ord("!") + index:02x}": {json.dumps(name)},\n'
        for table in ("primary", "alternate")
        for index, name in enumerate(SYMBOL_NAMES[table])
    ]
    return (
        "// The names of the APRS symbols, written from the daemon's own list (SYMBOL_NAMES of neoaprs/symbols.py) by scripts/gen-protocol.py: never edited by hand. The id is the table and the code of the symbol in hex\n"
        "// (`symbol.primary.3e` is the car of `/>`); an overlay table is the alternate one. Another language translates them in its own catalogue; the page falls back to these.\n"
        "export const symbols = {\n" + "".join(rows) + '  "symbol.unknown": "unknown",\n} as const;\n'
    )


def _path_text_max() -> int:
    """The most characters a typed path may have: the length the `set_station_path` command takes for its
    `path`."""
    return int(build_schema()["$defs"]["SetStationPath"]["properties"]["path"]["maxLength"])


def _sent_for() -> dict[str, Any]:
    """The Sent for choices of the Bulletins form. The page words an announcement's in days and has
    one list for a bulletin and a group bulletin: a plan of the daemon that breaks either stops the
    generator."""
    if SENT_FOR["group"] != SENT_FOR["bulletin"] or any(h % 24 for h in SENT_FOR["announcement"]):
        raise ValueError(
            "the Sent for of neoaprs/ownbulletin.py no longer fits the Bulletins form (ui/src/lib/bulletins.ts)"
        )
    return {
        "hours": list(SENT_FOR["bulletin"]),
        "announcementHours": list(SENT_FOR["announcement"]),
        "defaultHours": DEFAULT_HOURS["bulletin"],
        "defaultAnnouncementHours": DEFAULT_HOURS["announcement"],
    }


def limits() -> dict[str, Any]:
    """Every number the page checks a value against, by area: the daemon's own constants, so that
    the page types none of them again."""
    ranges = {
        **{key: {"min": low, "max": high} for key, (low, high) in RANGES.items()},
        "station/lat": {"min": LATITUDE[0], "max": LATITUDE[1]},
        "station/lon": {"min": LONGITUDE[0], "max": LONGITUDE[1]},
    }
    return {
        "range": ranges,
        "comment": {"max": MAX_COMMENT, "maxWithPhg": MAX_COMMENT_PHG},
        "status": {"max": MAX_STATUS, "widest": dict(zip(STATUS_FIELDS, (LONGEST_FREQ, LONGEST_MODE), strict=True))},
        "interval": {
            "beaconMinMin": MIN_BEACON_INTERVAL_MIN,
            "statusMinMin": MIN_STATUS_INTERVAL_MIN,
            "hfBeaconMinMin": HF_BEACON_MIN_MIN,
        },
        "message": {
            "textMax": MAX_TEXT,
            "forbidden": FORBIDDEN,
            "gateway": EMAIL_GATEWAY,
            "lockedMax": MAX_LOCKED,
            "lockMark": len(LOCK_MARK),
            "lockedOverhead": NONCE_LEN + TAG_LEN,
            "services": list(INTERNET_SERVICES),
        },
        "call": {
            "baseMax": BASE_MAX,
            "amateurBaseMin": AMATEUR_BASE_MIN,
            "maxSsid": MAX_SSID,
            "placeholders": sorted(PLACEHOLDER_CALLS),
        },
        "path": {
            "maxCalls": MAX_PATH,
            "hopBytes": ADDRESS_LEN,
            "direct": DIRECT_ONLY,
            "rfOnly": RF_ONLY,
            "textMax": _path_text_max(),
            "default": DEFAULT_PATH,
        },
        "alert": {"kmMin": ALERT_KM_MIN, "kmMax": ALERT_KM_MAX},
        "history": {"maxHours": HISTORY_MAX_HOURS},
        "object": {
            "nameMax": OBJECT_NAME[1],
            "itemNameMin": ITEM_NAME[0],
            "nameForbidden": NAME_FORBIDDEN,
            "commentMax": COMMENT_MAX,
            "commentMaxMotion": COMMENT_MAX_MOTION,
            "courseMax": COURSE_MAX,
            "speedMaxKmh": round(SPEED_MAX_KMH),
            "qruGroupMax": QRU_GROUP_MAX,
            "qruReserved": list(QRU_RESERVED),
        },
        "bulletin": {
            "groupMax": GROUP_MAX,
            "postedMax": MAX_POSTED,
            **_sent_for(),
        },
        "qru": {"kmMax": ASK_KM_MAX, "askEverySec": ASK_EVERY_SEC, "askGapSec": ASK_GAP_SEC},
        "general": {
            "askEverySec": generalask.ASK_EVERY_SEC,
            "countSec": round(generalask.COUNT_FOR.total_seconds()),
            "quietMin": round(generalask.QUIET_BEFORE.total_seconds() / 60),
            "queries": dict(generalask.QUERIES),
        },
        "station": {"hours": list(STATION_HOURS), "defaultHours": DEFAULT_STATION_HOURS},
        "pass": {"slowOtherMax": SLOW_PASS_OTHER_MAX, "slowWindowMin": round(SLOW_PASS_WINDOW_SEC / 60)},
        "chat": {"textMax": CHAT_MAX_TEXT},
        "neo": {"textMax": NEO_MAX_TEXT},
        "skedPast": {"keepDays": KEEP_PAST.days, "maxTests": MAX_PAST_TESTS, "maxRows": MAX_PAST_ROWS},
        "replay": {"days": list(SPAN_DAYS), "glideMaxMin": GLIDE_MAX_MIN},
        "scope": {
            "loHz": mercuryscope.SCOPE_LO_HZ,
            "hiHz": mercuryscope.SCOPE_HI_HZ,
            "signalLoHz": mercuryscope.SIGNAL_LO_HZ,
            "signalHiHz": mercuryscope.SIGNAL_HI_HZ,
            "rowBins": mercuryscope.ROW_BINS,
            "rowFirstBin": mercuryscope.ROW_FIRST_BIN,
            "rowSpectra": mercuryscope.ROW_SPECTRA,
            "rowOffsetDb": mercuryscope.ROW_OFFSET_DB,
            "rowStepDb": mercuryscope.ROW_STEP_DB,
            "modemBins": mercuryscope.MODEM_BINS,
            "modemRate": mercuryscope.MODEM_RATE,
            "levelMinDbfs": mercuryscope.LEVEL_MIN_DBFS,
            "levelMaxDbfs": mercuryscope.LEVEL_MAX_DBFS,
            "levelGoodDbfs": list(mercuryscope.LEVEL_GOOD_DBFS),
            "peakClipDbfs": mercuryscope.PEAK_CLIP_DBFS,
            "historySec": mercuryscope.HISTORY_SEC,
        },
        "radio": {
            "nameMax": MAX_NAME,
            "frequenciesMax": MAX_FREQUENCIES,
            "dialMinMhz": DIAL_MIN_MHZ,
            "timetableMax": TIMETABLE_MAX,
        },
        "mercury": {
            "version": mercury.VERSION,
            "mode": mercury.MODE,
            "maxFrame": mercury.MAX_PAYLOAD,
            "frameSec": mercury.FRAME_SEC,
        },
        "soundCard": {
            "version": direwolf.VERSION,
            "levelMax": direwolf.LEVEL_MAX,
            "levelLow": direwolf.LEVEL_LOW,
            "levelHigh": direwolf.LEVEL_HIGH,
            "levelGood": list(direwolf.LEVEL_GOOD),
            "txGainMinDb": direwolf.TX_GAIN_MIN_DB,
            "txGainMaxDb": direwolf.TX_GAIN_MAX_DB,
        },
        "layers": {
            "aircraftReceiverAgeSec": layerthing.AIRCRAFT_RECEIVER_AGE_SEC,
            "aircraftServiceAgeSec": layerthing.AIRCRAFT_SERVICE_AGE_SEC,
            "shipsAgeSec": layerthing.SHIPS_AGE_SEC,
            "aisPort": layerthing.AIS_PORT,
        },
    }


_IDENTIFIER = re.compile(r"[A-Za-z_]\w*")


def _object(value: Any, indent: int = 0) -> str:
    """A nested object as TypeScript, one key to a line (a list of words on one line)."""
    if not isinstance(value, dict):
        return json.dumps(value)
    # a dict of plain values, such as a range, is one line
    if value and not any(isinstance(item, dict) for item in value.values()):
        return (
            "{ "
            + ", ".join(
                f"{key if _IDENTIFIER.fullmatch(key) else json.dumps(key)}: {json.dumps(item)}"
                for key, item in value.items()
            )
            + " }"
        )
    pad = "  " * (indent + 1)
    rows = (
        f"{pad}{key if _IDENTIFIER.fullmatch(key) else json.dumps(key)}: {_object(item, indent + 1)},\n"
        for key, item in value.items()
    )
    return "{\n" + "".join(rows) + "  " * indent + "}"


def _limits_block() -> str:
    return (
        "/** Every number the page checks a value against, by area, from the daemon's own constants (the ranges of the settings by key: RANGES of neoaprs/config.py; the comment, status and message "
        "lengths, the least interval, the calls, the objects and bulletins, the time a station stays on the map, the longer spans of the map's replay, how old a thing of a layer of traffic may be). */\n"
        f"export const LIMITS = {_object(limits())} as const;\n"
    )


def lists_text() -> str:
    """The daemon's lists as TypeScript constants: the page reads them instead of keeping a second
    copy."""
    blocks = [
        _number(
            "PROTOCOL",
            PROTOCOL,
            "The version of the messages (PROTOCOL of neoaprs/web/hubwire.py): a `hello` of another number means the page is out of date.",
        ),
        _array(
            "TOPIC_NAMES",
            protocol.TOPIC_NAMES,
            "The topics of the hub, in the order the daemon tells them (TopicValues of neoaprs/web/protocol.py).",
        ),
        _array(
            "MESSAGE_TYPES",
            sorted(protocol.MESSAGE_NAMES),
            "Every message the daemon sends (the `type` of the Message union).",
        ),
        _array(
            "CONFIG_KEYS",
            CONFIG_KEYS,
            "The keys of the settings, in the order of the settings form (CONFIG_KEYS of neoaprs/web/views.py): the keys of `config.values`.",
        ),
        _array(
            "RADIO_STATION_KEYS",
            RADIO_STATION_KEYS,
            "The station's settings of the radios (RADIO_STATION_KEYS of neoaprs/config.py), which `config.radio_values` carries beside the radios' own `radio/<id>/<key>`.",
        ),
        _array(
            "AIRCRAFT_SOURCES",
            layerthing.AIRCRAFT_SOURCES,
            "Where the map's aircraft may come from, the list of Settings, Map in its order (AIRCRAFT_SOURCES of neoaprs/layerthing.py): `map.layers` says which a station is offered.",
        ),
        _array(
            "SHIP_SOURCES",
            layerthing.SHIP_SOURCES,
            "Where the map's ships may come from (SHIP_SOURCES of neoaprs/layerthing.py); `fintraffic` is offered only where the map's circle reaches its waters (`map.layers`).",
        ),
        _profiles(),
        _radio_types(),
        _symbol_names(),
        _mobile_symbols(),
        _igate_overlays(),
        _limits_block(),
        f"/** The characters a symbol table can be: the primary, the alternate and the overlays (SYMBOL_TABLES of neoaprs/config.py). */\nexport const SYMBOL_TABLES = {json.dumps(SYMBOL_TABLES)};\n",
    ]
    return LISTS_HEAD + "\n" + "\n".join(blocks)


# ---- PROTOCOL.md


def binary_text() -> str:
    """The section on the binary frames, with the numbers of the daemon's module."""
    m = mercuryscope
    return f"""## Binary frames

A page that has asked for a radio's scope (`radio_scope`) is sent **binary frames**: one row of that radio's waterfall, at the modem's own resolution, for every {m.ROW_SPECTRA} spectra
the modem makes (up to ten a second; about {m.ROW_HEADER.size + m.ROW_BINS} bytes each). The socket's binary type on the page is `arraybuffer`. No other page is sent them, and a page whose socket holds a share of what it has not read is skipped.
Every frame names its radio (*Frames that name their radio*, below) and carries one of the two kinds that follow. A row is exactly {m.ROW_HEADER.size + m.ROW_BINS} bytes:

| offset | size | field | meaning |
|---:|---:|---|---|
| 0 | 1 | kind | `{m.ROW_KIND}`: a row of the waterfall (a frame of another kind is to be ignored: more may come) |
| 1 | 1 | flags | bit 0 (`{m.ROW_TX}`): the radio transmits and the row is of our own signal; the other bits are 0 |
| 2 | 1 | level | the RMS level of the audio in the passband, whole dBFS as a signed byte, {m.LEVEL_MIN_DBFS} for silence (a full-scale sine reads -3) |
| 3 | {m.ROW_BINS} | bins | one unsigned byte for each bin of the passband {m.SCOPE_LO_HZ} to {m.SCOPE_HI_HZ} Hz, the lowest first |

The bins are those of the modem's own spectrum (512 of {m.MODEM_RATE / 2 / m.MODEM_BINS:g} Hz from 0 Hz at {m.MODEM_RATE} Hz): bin `i` of a row is the modem's bin `{m.ROW_FIRST_BIN} + i`, centred on `({m.ROW_FIRST_BIN} + i) * {m.MODEM_RATE / 2 / m.MODEM_BINS:g}` Hz. A byte `b` is
`{m.ROW_OFFSET_DB:g} + b * {m.ROW_STEP_DB:g}` dB on the modem's own scale (a tone of amplitude 1650 of 32768 reads 0 dB), the mean in power of the row's spectra; a value outside {m.ROW_OFFSET_DB:g} to {m.ROW_OFFSET_DB + 255 * m.ROW_STEP_DB:g} dB is the nearest byte.
A row is wholly of reception or wholly of our own transmission. A row carries no time: it is of the moment it arrives. What a bin is over the noise (the floor) is found by the page from the rows, in one place
(`ui/src/lib/waterfallfloor.ts`); the daemon sends the modem's dB and keeps no floor for these frames.

The daemon makes the rows all the time and keeps those of the last {m.HISTORY_SEC} s (at most {m.HISTORY_ROWS}). A page that asks for the scope is sent those of the seconds it asks for (`seconds` of `radio_scope`) first, in **one frame of the rows kept**, and then every row made after the newest of them, none twice and none
left out. A page that is behind when it asks is sent no rows kept, only the rows that follow once it has read. When the rows kept would lie (the modem stopped, ended or started anew, its control line or the link to its interface made
anew, the radio's type, sound card or keying changed), they are forgotten and every page that has the scope open is sent the frame with no row, which says to forget them too (a page that is behind, as soon as it has read).
A page that asks again on the same socket for as many seconds as before or fewer is sent the rows from the one before the newest it was sent on, while they are kept, and finds by those two where they go on from what it holds. The frame is the kind and the daemon's
clock, then each row, oldest first, {m.HISTORY_ROW.size + m.ROW_BINS} bytes each (a full one is about {(m.HISTORY_HEADER.size + m.HISTORY_ROWS * (m.HISTORY_ROW.size + m.ROW_BINS)) // 1000} KB):

| offset | size | field | meaning |
|---:|---:|---|---|
| 0 | 1 | kind | `{m.HISTORY_KIND}`: the rows kept |
| 1 | 8 | clock | the daemon's clock when the frame was made, milliseconds since 1970, a little-endian float64: the page places the times the daemon writes (a packet's `heard_at`) on its own clock by it |
| {m.HISTORY_HEADER.size} + n * {m.HISTORY_ROW.size + m.ROW_BINS} | 1 | flags | of row `n`, as in a row |
| {m.HISTORY_HEADER.size + 1} + n * {m.HISTORY_ROW.size + m.ROW_BINS} | 1 | level | of row `n`, as in a row |
| {m.HISTORY_HEADER.size + 2} + n * {m.HISTORY_ROW.size + m.ROW_BINS} | 4 | age | how long ago row `n` was made when the frame was, whole milliseconds, little-endian, counted on a clock that counts the time the machine was asleep: the page places it by its own clock, whatever the daemon's says |
| {m.HISTORY_HEADER.size + 6} + n * {m.HISTORY_ROW.size + m.ROW_BINS} | {m.ROW_BINS} | bins | of row `n`, as in a row |

A page that does not know this kind lets it go, as it does any other, and has the rows from then on.

**Frames that name their radio.** Each frame of a radio's scope says whose rows it carries: a page may look at several radios at once, each with its own rows kept and its own hand-over as above. Such a frame is
the kind and the radio's id, then a frame of one of the two kinds above, whole (a row, or the rows kept, with its own kind byte):

| offset | size | field | meaning |
|---:|---:|---|---|
| 0 | 1 | kind | `{scopefeed.RADIO_KIND}`: a frame of a radio's scope |
| 1 | 4 | radio | the radio's id, the `id` of its row in the topic `radios`, a little-endian unsigned 32-bit number |
| {scopefeed.RADIO_HEADER.size} | the rest | frame | a row (kind `{m.ROW_KIND}`) or the rows kept (kind `{m.HISTORY_KIND}`), byte for byte as above |

"""


WARNING = (
    "**Warning: this API can change in any version of NeoAPRS, and there is no guarantee at all that it is the "
    "same from one version to the next. A program written against it may stop working at any update.**"
)

# The program under the warning: tests/test_protocol_example.py runs this very text against the test suite's daemon.
EXAMPLE = """import asyncio
import json
import sys
from pathlib import Path

from tornado.httpclient import HTTPRequest
from tornado.websocket import websocket_connect  # pip install tornado

PORT = sys.argv[1] if len(sys.argv) > 1 else "7303"
DATA = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / ".local" / "share" / "neoaprs"
SECRET = (DATA / "neoaprs-web.secret").read_text().strip()


def show(packet):
    print(packet["direction"], packet["sender"], ">", packet["destination"], packet["tnc2"], flush=True)


async def main():
    url = f"ws://127.0.0.1:{PORT}/ws"
    ws = await websocket_connect(HTTPRequest(url, headers={"Authorization": f"Bearer {SECRET}"}))
    while (frame := await ws.read_message()) is not None:
        if isinstance(frame, bytes):
            continue  # the waterfall's rows are no messages
        message = json.loads(frame)
        if message["type"] == "hello":
            await ws.write_message(json.dumps({"cmd": "send_message", "to": "OH2XYZ", "text": "Hello from my program"}))
        elif message["type"] == "state" and message["topic"] == "packets":
            for packet in message["value"].values():
                show(packet)
        elif message["type"] == "patch" and message["topic"] == "packets":
            for op in message["ops"]:
                if op["op"] == "set":
                    show(op["value"])


asyncio.run(main())
"""

EXAMPLE_TEXT = f"""## A program of your own

A program on the same computer connects as the page does, with the secret in the file `neoaprs-web.secret` of the data folder, which only the operator can read. It is sent every packet, station and message, and it can send a message, the beacon or a chat line (the commands below). This one prints
each packet, the 200 the daemon holds first and then each that comes, and sends one message. Run it with the port of the page and the data folder (`python client.py 7303 ~/.local/share/neoaprs`), after `pip install tornado`.

```python
{EXAMPLE}```

"""

PROSE = """# The protocol between the daemon and the page

@@EXAMPLE@@*This file is generated from the models in `neoaprs/web/protocol.py` and the `neoaprs/web/*wire.py` modules by `scripts/gen-protocol.py`: change the models (their docstrings and field descriptions are the
text below) or the prose in the script, not this file. `tests/test_protocol.py` fails when it is out of date.*

One WebSocket per browser tab at `ws://host:7303/ws`. JSON text frames both ways, and binary frames to the page for the waterfall (*Binary frames*). Every time is UTC ISO 8601 with a `Z`. A station is referred to by its call and a packet by its id, never by
a position in a list.

The conversation: the page opens the socket and is sent `hello` (the version of this protocol, the version of the daemon, how it was installed, the topics), then the **state** of every topic (`state`: its revision
and its whole value), and `status`. From then on it is sent what changes (`patch`). Everything else is a **command** from the page (`ping`, `set_config`, `forget_station`, ...), answered by
the change it makes in a topic, or by `pong`, `status` or `error`. All the state of the daemon that the page shows is small, so a page follows every topic from the start; it may stop following one
(`unsubscribe`) and ask for it again (`subscribe`, which is answered with `state`).

```
page                                     daemon
  |  <-------------------------------------  hello {protocol, version, install, topics}
  |  <-------------------------------------  state {topic, rev, value}          (one for each topic, all of them listed under Topics below)
  |  <-------------------------------------  status {version, started_at, packets, stations, call, lat, lon, ..., cpu_percent, rss_mb, uptime_sec}   (every 10 s too)
  |  <-------------------------------------  patch {topic, rev, ops}            (as it changes, on a tick of 100 ms)
  |  -- set_config {values} ------------->
  |  <-------------------------------------  patch {topic: "config", ops: [replace]}   or  error {text}
```

## Connection, the host and the headers

The daemon listens on `web/port` of the settings on the loopback only (default `127.0.0.1:7303`; port 0 is a free one, which the log tells: `web page at http://127.0.0.1:PORT/`). While the setting `web/network` is on
it also serves the page over https on every interface, on the first free port after it, with a certificate of NeoAPRS's own authority (`GET /neoaprs-ca.crt` downloads the authority's); plain http is never
served to the network (in a container the plain port is the one, on every interface). A request from another device must carry the session cookie that the access key (`web/key`) bought. A request from this computer must
carry the secret of the file `neoaprs-web.secret` in the data folder (64 hexadecimal digits, readable by the operator alone): a program reads the file and sends `Authorization: Bearer <secret>` with every request, the
socket's upgrade too; a browser is given a one-time address instead: `POST /open` answers `{"path": "/open/<ticket>"}`, and that address, opened once within a minute, sets a cookie (HttpOnly,
SameSite=Strict, 30 days) that holds a token of its own under the secret, never the secret, and sends the browser to `/`. NeoAPRS's own commands ask `POST /open` with
`Authorization: NeoAPRS-Proof <port>.<unix time>.<32 hex random>.<HMAC-SHA256 under the secret of "neoaprs-ticket " and the three before it>` rather than the Bearer: the daemon takes it for its own port only, within a
minute of its clock and once, so whatever answers at a stale address learns nothing it can use. The page's files are free (they hold the key screen); the socket and the base map answer `401` without the secret or the cookie. `GET /access` answers `204` to a device that is let in and `401` to one that is
not, with `{"key": false}` while no key is taken (network access off); `POST /access` with `{"key": "k7m2-x9pq-4hrt"}` logs a device in (`204` and the cookie `neoaprs_session`, HttpOnly and SameSite=Strict, valid for a year; `403` for a wrong key; `429` for five wrong ones
in a minute from an address, which is then refused for five minutes); `POST /access/new` makes a new key, which ends every session but the asking device's. A session is an HMAC under the key, so it
needs no storage and ends with the key. A port that is in use leaves the daemon running without the page.

Every request, the socket's too, must carry a `Host` header that is an IP address, `localhost`, the name of this computer or a name in the setting `web/allowed_hosts` (several, separated by commas);
any other is answered `403` with a line that says what to do (a page of another site whose name was moved to this address cannot talk to the daemon). A socket from a page of another site (an
`Origin` that is not the `Host`) is refused too.

The files: `/` and what is under it come from `page/` (`scripts/build-page` makes it; while there is none, a line says so), as it was when the daemon started (the daemon reads it into memory once, so a page rebuilt on disk is served after the next start, and the `page` of `hello` is the build it serves), `/basemap.pmtiles` and `/basemap-world.pmtiles` are the files of those names in the data folder
(the detailed map and the world under it), served with byte ranges (a `404` with a line of text while one is not there: the `map_fetch` command makes them), `/ws` is the socket. Nothing whose name begins with a dot is served, and no source map. Every answer
carries the security headers: a Content-Security-Policy that allows the page's own scripts, workers, styles and its own socket and nothing else, `X-Frame-Options: DENY`, `Referrer-Policy:
no-referrer`, `X-Content-Type-Options: nosniff` and `Cross-Origin-Resource-Policy: same-origin`. An error is a line of text. The shell `index.html` is sent `Cache-Control: no-cache`, the hashed
files of `assets/` `public, max-age=31536000, immutable`.

`POST /support/bundle` with `{"page": {...}}` (at most 256 KB; what the page tells of itself) answers with the support bundle, one zip (`application/zip`, as a download named `neoaprs-support-CALL-YYYYmmdd-HHMMSSZ.zip`): the logs, the
settings with the access key left out, the state of the running parts, the doctor's checks, the database's, the latest packets and what the page reported (`page_error`). It is behind the same login as the socket (`401` without the
session, `403` for a Host name that is not ours or an `Origin` that is not the `Host`), one at a time (`429` while another is being made, with `Retry-After`) and `400` for a body that is not a JSON object with a `page` object.

At most 256 connections are open at once (32 from one address that is not the loopback). A message from the page is at most 64 KiB (a bigger one closes the socket with 1009). A page whose socket
holds more than 4 MiB it has not read is sent no patches and is sent the topic whole when it has read down; one that holds 32 MiB is cut off. The socket is compressed when the browser offers
`permessage-deflate`.

## Following the state of the daemon

The state of the daemon that a page shows and that changes is held in named *topics* (`neoaprs/web/hub.py`; what changes each is in the table of `neoaprs/web/topics.py`). The value of each topic is in *Topics*
below; its type is the one in `TopicValues` of `neoaprs/web/protocol.py`. There are two kinds: a topic of **one whole value** (`config`, `map`, `update`, `gps`, `igate`, `qru`, `frequencies`, `skeds`, `general`), which changes by `replace`, and a **table of items** by
key (`stations`, `station_prefs` and `station_keys` by call, `packets` and `messages` by id as text, `radios` by id as text, `bulletins` by `sender/slot`, `own_objects` by name, `own_bulletins` by slot), which changes by `set` and `del` of one item.

### `subscribe` and `unsubscribe`

All topics are followed from the start. `unsubscribe` stops following some (a topic that was not followed is ignored), `subscribe` follows them again and is answered with `state` for each (a
topic that is followed already is sent whole again: a page may ask at any time). A name that is no topic is refused with an `error` that names it; the others in the command are not affected.

### `state`

`state` is a topic as it is: its `rev` (the revision) and its whole `value`, which replaces what the page had. It is the first message of every topic, the answer to `subscribe`, and what a page is
sent when it was too slow to be sent patches and has read down its socket.

### `patch`

`patch` is what changed: `rev`, the revision the copy is at when the ops are applied in order, and the ops: `replace` (the whole value), `set` (the item at `key` is `value`) and `del` (the item
is gone). An op says what the item *is*, not what to add, so an op that is applied twice ends where it should. A change of the daemon is told on the hub's **tick** of 100 ms: what changed between
two ticks is one patch for a topic, with at most one op for each key, so a burst of 200 packets is one message. A radio's row in `radios` changes with every line its TNC sees and is told at most four times
a second. A page that sees a revision other than the one before plus one has missed something and asks again with `subscribe`.

Revisions count up in each topic and start again at 0 when the daemon starts. The packets of a topic `packets` are numbered by the daemon in the order they come in this run (`id`); the 200 the
daemon starts with are the latest the database holds. The messages of a topic `messages` are numbered by the database (`id`) and kept across runs; the daemon holds all of them
(a database with more than 10000 gives the latest 10000 at a start); none leaves on its own.

@@BINARY@@## Validation

Every frame the page sends is checked against the `Command` union before anything is done. The models are strict: a number is a number (not `"5"`), a flag is `true` or `false` (not `1`), a
field the model does not know is an error, text has a maximum length, `NaN` and `Infinity` are not JSON. A frame that does not fit is answered with an `error` whose `cmd` is the command, whose `code` is `invalid` and whose `text` is
"<command>: <field>: <what is wrong>", for example `forget_station: call: is missing`, and nothing at all is executed. A frame that is not JSON, or not an object, or names no known command is answered the same
way (`cmd` is empty; `code` is `not_json`, `not_object`, `no_command` or `unknown_command`). The values of `set_config` are checked by the settings (`neoaprs/config.py`), all before any is stored: the first that
is wrong is the answer, with `cmd` `set_config`, `key` the setting (`station/lat`), `code` what is wrong (`setting.range`), `params` its figures (`value`, `min`, `max`) and `text` `set_config: station/lat: 95 is
not between -90 and 90`.

A page goes by `cmd`, `key` and `code` and never reads `text`; `text` is the English sentence for the log, and a code the page has no sentence for is said with its plain words of a failure. The codes are stable words: `setting.*` for the values
of the settings (and `call.*`, `path.*` inside them), `message.*`, `object.*` and `bulletin.*` for what is posted or sent, `radio.*` for a radio and why it takes no frame now, `station.*`, `beacon.*`, `status.*`, `map.*` and `topic.*` for the rest of the commands,
and `failed` for a refusal the operator can do nothing about (a race, the database, a frame no page of this daemon sends). A refusal that passes another's on (`status.not_sent`, `beacon.not_sent`, `transmit.call`: nothing was
sent, and why) carries the code of that reason as `params.why`, with its values. No other message carries a sentence of the daemon's for the page to show: a reason or a state's why is a code of its model.

With `NEOAPRS_VALIDATE_OUT=1` in the daemon's environment every message it sends is checked against the `Message` union too (`state` and `patch` also against the type of the topic's value, and
each `set` against the type of the item), and a message that does not fit is logged once for each type (the test suite runs with this on, and fails on any mismatch).

TypeScript types for both unions are in `ui/src/protocol/protocol.ts`, the JSON Schema in `ui/src/protocol/schema.json`, the lists the daemon owns in `ui/src/protocol/lists.ts`.

## Adding a topic

1. **The value.** Add a field to `TopicValues` in `neoaprs/web/protocol.py`, typed with models (add them to a `neoaprs/web/*wire.py` module if the value is new), and describe it in `Field(description=...)`: the
   description is the row of the table under *Topics*. Run `scripts/gen-protocol.py`: it writes this file, `ui/src/protocol/schema.json`, `protocol.ts` and `lists.ts`.
2. **The row.** Add a `Topic` in `Topics.__init__` of `neoaprs/web/topics.py` (`build` makes the whole value from the daemon's state, `item` one item of a table, `interval` the least time between two
   patches) and connect the signals that make it stale: they call `hub.changed(name, key)`. A view in `neoaprs/web/views.py` makes the plain dicts.
3. **The page.** Follow the topic in the page's store and add its value to the fixtures of the page's tests.
4. **The tests.** `tests/test_web.py` drives the topic over a socket with `Env(web=True)`; every message is checked against the models while it runs.
"""


def _type(s: dict[str, Any], names: dict[str, str]) -> str:
    """A short description of a (sub)schema for the tables of PROTOCOL.md."""
    if "$ref" in s:
        return names.get(s["$ref"].rsplit("/", 1)[-1], s["$ref"].rsplit("/", 1)[-1])
    if "const" in s:
        return json.dumps(s["const"])
    if "enum" in s:
        return " | ".join(json.dumps(x) for x in s["enum"])
    for key in ("anyOf", "oneOf"):
        if key in s:
            return " | ".join(_type(x, names) for x in s[key])
    t = s.get("type")
    if t == "array":
        if "prefixItems" in s:
            return "[" + ", ".join(_type(x, names) for x in s["prefixItems"]) + "]"
        inner = _type(s.get("items", {}), names)
        return f"({inner})[]" if " | " in inner else f"{inner}[]"
    if t == "object":
        extra = s.get("additionalProperties")
        return "{ [key: string]: " + _type(extra, names) + " }" if isinstance(extra, dict) else "object"
    if t == "string":
        pattern = s.get("pattern", "")
        return "time" if pattern.startswith("^\\d{4}-\\d{2}-\\d{2}T") else "string"
    return {"integer": "integer", "number": "number", "boolean": "boolean", "null": "null"}.get(str(t), "any")


def _limits(s: dict[str, Any]) -> str:
    out = []
    for b in s.get("anyOf", [s]):
        for key, label in (("minimum", ">="), ("maximum", "<="), ("exclusiveMinimum", ">"), ("exclusiveMaximum", "<")):
            if key in b:
                out.append(f"{label} {'2^53' if b[key] == 2**53 else b[key]}")
        if "maxLength" in b:
            out.append(f"max {b['maxLength']} chars")
        if "minLength" in b:
            out.append(f"min {b['minLength']} chars")
        if "maxItems" in b and "prefixItems" not in b:
            out.append(f"max {b['maxItems']} items")
    return ", ".join(out)


def _fields(model: dict[str, Any], names: dict[str, str], tag: str) -> list[str]:
    required = set(model.get("required", []))
    rows = ["| field | type | | description |", "|---|---|---|---|"]
    for name, s in model.get("properties", {}).items():
        if name == tag:
            continue
        note = []
        if "default" in s:
            note.append(f"default `{json.dumps(s['default'])}`")
        lim = _limits(s)
        if lim:
            note.append(lim)
        desc = (s.get("description") or "").replace("|", "\\|").replace("\n", " ")
        if note:
            desc = (desc + " " if desc else "") + "(" + "; ".join(note) + ")"
        rows.append(
            f"| `{name}` | {_type(s, names).replace('|', '\\|')} | {'' if name in required else 'optional'} | {desc} |"
        )
    return rows


def doc_text() -> str:
    schema = build_schema()
    defs: dict[str, Any] = schema["$defs"]
    names = {k: k for k in defs}
    cmd_defs = [t.__name__ for t in protocol.COMMAND_TYPES]
    msg_defs = [t.__name__ for t in protocol.MESSAGE_TYPES]
    # every model the schema reaches that is not a command, a message or the topic values: the
    # curated order first, a model it does not name after it, by name
    reached = [name for name in defs if name not in cmd_defs and name not in msg_defs and name != "TopicValues"]
    objects = [name for name in OBJECT_ORDER if name in reached] + sorted(
        name for name in reached if name not in OBJECT_ORDER
    )
    out = [
        WARNING,
        "",
        PROSE.replace("@@EXAMPLE@@", EXAMPLE_TEXT).replace("@@BINARY@@", binary_text()).rstrip("\n"),
        "",
    ]

    out += [
        "## Client to server",
        "",
        f'{len(cmd_defs)} commands, each a JSON object with `"cmd"` as the first field. Types: `integer` and `number` are JSON numbers, `time` is UTC ISO 8601 with a `Z`.',
        "",
    ]
    for name in cmd_defs:
        d = defs[name]
        tag = d["properties"]["cmd"]["const"]
        out += [f"### `{tag}`", "", d.get("description", "").strip(), ""]
        if len(d["properties"]) > 1:
            out += _fields(d, names, "cmd") + [""]
    out += [
        "## Server to client",
        "",
        f'{len(msg_defs)} messages, each a JSON object with `"type"`. The first is `hello`. Where a field is `X | null` it is always present, with null.',
        "",
    ]
    for name in msg_defs:
        d = defs[name]
        tag = d["properties"]["type"]["const"]
        out += [f"### `{tag}`", "", d.get("description", "").strip(), ""]
        if len(d["properties"]) > 1:
            out += _fields(d, names, "type") + [""]
    out += [
        "## Topics",
        "",
        "The value of each topic (`state` carries it, a `replace` op brings a new one).",
        "",
        "| topic | value | |",
        "|---|---|---|",
    ]
    for name, field in defs["TopicValues"]["properties"].items():
        out.append(
            f"| `{name}` | {_type(field, names).replace('|', '\\|')} | {(field.get('description') or '').replace('|', '\\|')} |"
        )
    out += ["", "## Objects", "", "The objects the commands and the messages are made of.", ""]
    for name in objects:
        d = defs[name]
        out += [f"### {name}", "", d.get("description", "").strip(), ""]
        out += _fields(d, names, "") + [""]
    return "\n".join(out).rstrip("\n") + "\n"


# ---- vectors.json: the rules that are code, with the results Python gives

CALLS = [
    "OH2GBA",
    "oh2gba",
    " oh2gba ",
    "OH2GBA-7",
    "OH2GBA-15",
    "OH2GBA-16",
    "OH2GBA-0",
    "OH2GBA-00",
    "OH2GBA-07",
    "OH2GBA-007",
    "OH2GBA-",
    "-7",
    "",
    "  ",
    "N0CALL",
    "n0call-5",
    "NOCALL",
    "MYCALL",
    "AB",
    "A1",
    "A1B",
    "ABC",
    "123",
    "1234",
    "OH2GBAA",
    "OH2G BA",
    "OH2GBA/P",
    "OH2GB\u00c4",
    "\u00df1A",
    "W1AW",
    "K1",
    "KB1ABC-9",
    "EMAIL-2",
    "WIDE1-1",
    "APZNEO",
    "TCPIP",
    "a-b",
    "OH 2GBA",
]
PATHS = [
    "",
    " ",
    "WIDE1-1,WIDE2-1",
    "wide1-1, wide2-1",
    "WIDE2-2",
    ",",
    "WIDE1-1,",
    ",WIDE1-1",
    "WIDE1-1,,WIDE2-1",
    "OH2RCH-0",
    "A,B,C,D,E,F,G,H",
    "A,B,C,D,E,F,G,H,I",
    "TOOLONGCALL",
    "OH2RCH-16",
    "WIDE1-1,N0CALL",
]
MESSAGE_TEXTS = ["Hello", " Hello ", "", "   ", "x" * 67, "x" * 68, " " + "x" * 66 + " "]
BULLETIN_TEXTS = [
    "Snow expected",
    "",
    "   ",
    " padded ",
    "x" * 67,
    "x" * 68,
    "with | bar",
    "with ~ tilde",
    "with { brace",
    "tab\there",
    "\u00e5\u00e4\u00f6",
    "emoji \U0001f600",
    "a:b",
]
_DIGITS = [f"BLN{c}" for c in "0123456789"]
_LETTERS = [f"BLN{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
BULLETIN_FREE_SLOTS = [
    ("bulletin", "", []),
    ("announcement", "", []),
    ("group", "HAMS", []),
    ("bulletin", "", ["BLN0", "BLN2"]),
    ("bulletin", "", _DIGITS),
    ("bulletin", "", ["BLN0HAMS", "BLNA"]),
    ("announcement", "", _DIGITS),
    ("announcement", "", ["BLNA", "BLNB", "BLND"]),
    ("announcement", "", _LETTERS),
    ("group", "HAMS", ["BLN0", "BLN0WX", "BLN1WX"]),
    ("group", "HAMS", [f"{s}HAMS" for s in _DIGITS]),
    ("group", "WX", [f"{s}HAMS" for s in _DIGITS]),
    ("group", "hams", ["BLN0HAMS"]),
    ("group", " WX ", []),
    ("group", "HAMS1", []),
    ("group", "A", []),
    ("group", "", []),
    ("group", "HAMS12", []),
    ("group", "HA-MS", []),
    ("group", "ha ms", []),
    ("bulletin", "HAMS", ["BLN0"]),
]
OBJECT_NAMES = [
    ("object", n)
    for n in (
        "A",
        "OH2GBA",
        "NINECHARS",
        "TENCHARS12",
        "",
        " X",
        "X ",
        "A B",
        "has!bang",
        "has_under",
        "has|bar",
        "has~tilde",
        "caf\u00e9",
        "lower",
        "UPPER 1",
    )
] + [("item", n) for n in ("AB", "ABC", "NINECHARS", "TENCHARS12", "", "A_B", "A!")]
QRU_GROUPS = [
    "",
    "  ",
    "RP70",
    "rp70",
    " rp70 ",
    "LIFEBOAT",
    "LIFEBOATS",
    "R P",
    "RP-70",
    "INFO",
    "info",
    "NEXT",
    "T2SRV",
    "A",
    "0",
    "\u00c5\u00c4",
    "RP70!",
]
OBJECT_COMMENTS = [
    ("", False),
    ("x" * 43, False),
    ("x" * 44, False),
    ("x" * 36, True),
    ("x" * 37, True),
    ("x" * 43, True),
    ("with | bar", False),
    ("with ~ tilde", False),
    ("caf\u00e9", False),
    ("tab\there", False),
    (" padded ", False),
]
SETTING_VALUES = [
    (key, text)
    for key in ("station/lat", "station/lon")
    for text in ("0", "60.17", "-90", "90", "-180", "180", "90.0001", "-90.1", "180.5", "", " 45 ", "abc")
] + [
    (key, text)
    for key in (
        "serial/baud",
        "tcp/port",
        "beacon/power_w",
        "beacon/antenna_height_m",
        "beacon/antenna_gain_db",
        "map/radius_km",
    )
    for text in (
        "",
        "0",
        "1",
        "9",
        "10",
        "299",
        "300",
        "1000",
        "1001",
        "9999",
        "10000",
        "65535",
        "65536",
        "921600",
        "921601",
        "-1",
        "1.5",
        "abc",
        " 5 ",
    )
]
PHG_CASES = [
    (p, h, 3, "NE") for p in (0, 1, 2, 5, 25, 81, 100, 9999) for h in (0, 1, 3, 3.048, 4, 10, 20, 100, 9999)
] + [(5, 10, g, d) for g in (0, 3, 9, 10, -1) for d in ANTENNA_DIRECTIONS]
POSITIONS = [
    (60.17, 24.94),
    (0.0, 0.0),
    (-33.8688, 151.2093),
    (90.0, 180.0),
    (-90.0, -180.0),
    (59.999999, 24.999999),
    (0.03125, 0.09375),
    (60.169999, -24.940001),
    (-0.00001, -0.00001),
    (0.0083333, 100.0),
]
SKED_CALLS = [
    "OH2GBA",
    "oh2gba",
    " oh2gba ",
    "\tOH2GBA\r\n",
    "\u00a0OH2GBA",
    "OH2GBA\u00a0",
    "OH2GBA-0",
    "OH2GBA-7",
    "OH2GBA-15",
    "OH2GBA-16",
    "OH2GBA-07",
    "OH2GBA-00",
    "OH2GBA-",
    "OH2GBA/P",
    "OH2G BA",
    "OH2GBA\n-7",
    "N0CALL",
    "nocall-3",
    "MYCALL-1",
    "W1AW",
    "A1B",
    "AB1",
    "ABC",
    "ABCDEF",
    "ABCDE1",
    "OH2GBAA",
    "\u00df1A",
    "\u00d6H2GBA",
    "",
    "123456",
]
SKED_DIALS = [
    "7.0541 MHz USB",
    "7.0541 MHz LSB",
    "3.585 MHz USB",
    "14.1070 MHz USB",
    "28.1400 MHz USB",  # the dial for a typed 28,14 (ui/src/lib/dials.ts dialOfNumber)
    "0.1000 MHz USB",  # the lowest dial a radio reports on (configvalues.DIAL_MIN_MHZ)
    "28.18 MHz USB",
    "7.0541 MHz",
    "7.0541 MHZ USB",
    "7.0541 MHz CW",
    "7,0541 MHz USB",
    "100.0541 MHz USB",
    "7.05412 MHz USB",
    "7.0541 MHz USB\n",
    " 7.0541 MHz USB",
    "7.0541 MHz USB ",
    "\uff17.0541 MHz USB",
    "7.0541\u00a0MHz USB",
    "",
]
SKED_TIMES = [
    "2026-11-14T18:00:00Z",
    "1970-01-01T00:00:00Z",
    "2028-02-29T12:00:00Z",
    "2026-02-29T12:00:00Z",
    "2026-02-30T10:00:00Z",
    "2026-11-14T24:00:00Z",
    "2026-11-14T23:59:60Z",
    "2026-13-01T00:00:00Z",
    "2026-11-14T18:00:00",
    "2026-11-14 18:00:00Z",
    "2026-11-14T18:00:00z",
    "2026-11-14T18:00:00+00:00",
    "2026-1-14T18:00:00Z",
    "2026-11-14T18:00:00ZZ",
    "2026-11-14T18:00:00Z\n",
    "\u0662\u0660\u0662\u0666-11-14T18:00:00Z",
    "",
]
# Skeds as [id, call, start, end, dial] with the start and end in hours from now: which are past tests, in
# which order (neoaprs/skeds.py past_tests, server/neo/api/v1/skeds.php skeds_past_rows).
SKED_40 = "7.0541 MHz USB"
SKED_20 = "14.1070 MHz USB"
SKED_PAST = [
    [["aaaaaaaaaaa1", "OH2GBA", -3, -1, SKED_40], ["aaaaaaaaaaa2", "OH2XYZ", 1, 2, SKED_40]],
    [
        ["bbbbbbbbbbb3", "OH2XYZ", -5, -3, SKED_40],
        ["bbbbbbbbbbb1", "OH2GBA", -5, -3, SKED_40],
        ["bbbbbbbbbbb2", "OH3ABC", -5, -3, SKED_20],
        ["bbbbbbbbbbb4", "OH5DEF", -9, -2, SKED_40],
    ],
    [
        ["ccccccccccc1", "OH2GBA", -6, -2, SKED_40],
        ["ccccccccccc2", "OH2XYZ", -4, -2, SKED_40],
        ["ccccccccccc3", "OH3ABC", -4, -2, SKED_20],
    ],
    [["ddddddddddd1", "OH2GBA", -722, -721, SKED_40], ["ddddddddddd2", "OH2XYZ", -720, -719, SKED_40]],
    [[f"eeeeeeeee{n:03d}", "OH2GBA", -2 * n - 2, -2 * n - 1, SKED_40] for n in range(21)],
    # ids that read as numbers to PHP are ordered as text, as everywhere
    [["12345e678902", "OH2XYZ", -3, -1, SKED_40], ["12345e678901", "OH2GBA", -3, -1, SKED_40]],
]
SKED_NOTES = [
    "",
    "Mercury, 10 W",
    "5\u00b0 up \u20ac \U0001f642 x",
    "caf\u00e9 7 MHz \u2713",
    "caf\u00e9 7 MHz $+^`|~<=>",
    "a\tb\n c",
    "  lead and trail  ",
    "a\u200bb",
    "a\u00a0b",
    "a\u2028b",
    "a\x85b",
    "a\x00b",
    "a\x7fb",
    "\ufeffq",
    "\u202eevil\u202c",
    "a  b   c",
    "x" * 80,
    "x" * 81,
    "\u00e9" * 100,
    "x" * 79 + "\u20acy",
    "x" * 79 + " y",
    "<b>&</b>",
    "Subject: x\r\nBcc: y",
    "\u3042\u3044",
    "\u2460\u2461",
    "\u20ac",
    "\U0001f4fb",
]
# A line of the chat keeps symbols (the note does not) and loses the control, format, private and
# unassigned characters; an empty one is refused.
CHAT_TEXTS = [
    "QRV on 7.0541 USB",
    "  lead and trail  ",
    "a\tb\n c\r\nd",
    "a  b   c",
    "5\u00b0 up \u20ac \U0001f642 \U0001f4fb x",
    "caf\u00e9 \u3042\u3044 \u2460 \u2713",
    "a\u200bb\u2060c\ufeffd",
    "\u202eevil\u202c",
    "a\u00a0b\u2028c\u3000d\x85e",
    "a\x00b\x07c\x1bd\x7fe",
    "a\ue000b",
    "<b>&amp;</b> <script>alert(1)</script>",
    '"quoted" and \\back\\slash',
    "",
    "   ",
    "\u200b\u2060",
    "\x00\x01",
    "x" * CHAT_MAX_TEXT,
    "x" * (CHAT_MAX_TEXT + 1),
    "x" * (CHAT_MAX_TEXT - 1) + " y",
    "\u00e9" * (CHAT_MAX_TEXT + 20),
    "\U0001f642" * (CHAT_MAX_TEXT + 1),
    "e\u0301\u0301\u0301",
    "e" + "\u0301" * 10,
    "\u0301" * (CHAT_MAX_TEXT + 1),
    "a\u0301\u0302\u0303\u0304b\u0308\u0308",
    # a joiner and the tag characters only inside an emoji sequence
    "family \U0001f468\u200d\U0001f469\u200d\U0001f467",
    "\U0001f469\U0001f3fd\u200d\U0001f52c at work",
    "press 1\ufe0f\u20e3",
    "go \U0001f3f4\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f!",
    "\U0001f3f3\ufe0f\u200d\U0001f308",
    "a \u200d b",
    "\u200d",
    "a\u200db",
    "\U0001f642\u200db",
    "a\u200d\U0001f642",
    "a\U000e0067b",
    "A\U000e0041",
    "\U0001f3f4\U000e0067\U000e0062",
    "\U0001f3f4\U000e007f",
    "x" * (CHAT_MAX_TEXT - 1) + "\U0001f468\u200d\U0001f469\u200d\U0001f467",
    "x" * (CHAT_MAX_TEXT - 5) + "\U0001f3f4\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f",
    # a flag keeps at most eight tags: a longer run would carry hidden text
    "\U0001f3f4" + "".join(chr(0xE0000 + ord(c)) for c in "usca") + "\U000e007f",
    "\U0001f3f4" + "".join(chr(0xE0000 + ord(c)) for c in "abcdefgh") + "\U000e007f 8",
    "\U0001f3f4" + "".join(chr(0xE0000 + ord(c)) for c in "abcdefghi") + "\U000e007f 9",
    "\U0001f3f4" + "".join(chr(0xE0000 + ord(c)) for c in "visit evil.example for free radios " * 5) + "\U000e007f!",
    # the invisible fillers that are letters, marks or a symbol go too
    "\u3164" * CHAT_MAX_TEXT,
    "\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0",
    "a\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0b",
    "a \u3164 b",
    "\u2800\u200d\U0001f642",
    "e\u034f\u0301",
    "a\u180eb\u2060c\u2061d\u2062e\u2063f\u2064g\ufeffh",
    # an emoji of Unicode 16, which Python 3.13's tables do not know, alone and after a joiner
    "tired \U0001fae9",
    "\U0001f469\u200d\U0001fae9",
]
STATUS_TEMPLATES = [
    "QRV {freq} {mode}",
    "",
    "{freq}",
    "{mode}",
    "{freq}{freq}{freq}{freq}",
    "{freq}{freq}{freq}{freq}x",
    "{fre",
    "{freq",
    "{{freq}}",
    "{FREQ} {mode}",
    "QRV {freq} " + "x" * 38,
    "QRV {freq} " + "x" * 39,
    "x" * 55,
    "x" * 56,
]
BEACON_BASE = {
    "station/call": "OH2GBA",
    "station/lat": "60.17",
    "station/lon": "24.94",
    "station/symbol_table": "/",
    "station/symbol_code": "-",
    "station/comment": "NeoAPRS",
    "beacon/power_w": "",
    "beacon/antenna_height_m": "0",
    "beacon/antenna_gain_db": "0",
    "beacon/antenna_direction": "omni",
    "beacon/path": "WIDE1-1,WIDE2-1",
}
STATION_NAMES = [
    "WINLINK",
    "OH2XYZ-L",
    "OH2XYZ-20",
    "oh2xyz-l",
    " winlink ",
    "OH2GBA",
    "OH2GBA-0",
    "OH2GBA-15",
    "OH2GBA-00",
    "OH2GBA-007",
    "ABCDEFGHI",
    "ABCDEFGHIJ",
    "A",
    "A-",
    "-A",
    "A-B-C",
    "1",
    "9-9",
    "",
    "  ",
    "OH2 XYZ",
    "OH2XYZ/P",
    "OH2XYZ_L",
    "OH2XY*",
    "EMAIL-2",
    "\u00c5\u00c4",
    "\u00df1A",
    "OH2GB\u00c4",
    "TCPIP",
]
ROUTE_ELEMENTS = [
    "WIDE1-1",
    "WIDE2-2",
    "WIDE",
    "WIDE1",
    "WIDE3-3",
    "WIDE12-1",
    "WIDE-1",
    "WIDE1-100",
    "wide1-1",
    "TRACE3-3",
    "TRACE",
    "RELAY",
    "ECHO",
    "GATE",
    "TEMP2-2",
    "TRACK",
    "SAR",
    "SAR1-1",
    "WIDER",
    "ARISS",
    "ARISS-1",
    "APRSAT",
    "SS3-3",
    "FI2-2",
    "HOP7-7",
    "HOP7",
    "AB1",
    "ABCD3-3",
    "S3-3",
    "OH2",
    "OH2-1",
    "RELAY*",
    "OH2RCH",
    "OH2RCH-2",
    "WIDE1-1*",
    "TCPIP",
    "TCPIP*",
    "TCPXX",
    "NOGATE",
    "RFONLY",
    "NOTCP",
    "qAR",
    "qAO",
    "qAC",
    "qA",
    "q",
    "qB",
    "Qar",
    "NOGATE*",
    "XTCPIP",
    "RFONLYX",
    "",
]
BOARD_NAMES = [
    "BLN1",
    "bln1",
    " BLN9 ",
    "BLNA",
    "BLNZ",
    "BLN3HAMS",
    "BLNAWX",
    "BLN1HAMS-",
    "BLN1HAMSXX",
    "BLN",
    "ALL",
    "CQ",
    "QST",
    "QSTX",
    "ALLEN",
    "NWS-WARN",
    "NWS-ABCDE",
    "NWS-ABCDEF",
    "NWS",
    "SKY",
    "SKYABC",
    "SKYABCD",
    "CWA",
    "CWA1",
    "OH2GBA",
    "OH2GBA-9",
    "WINLINK",
    "EMAIL-2",
]
VERSION_PAIRS = [
    ("0.10.0", "0.9.0"),
    ("0.9.0", "0.10.0"),
    ("1.0", "1.0.0"),
    ("1.0.0", "1.0"),
    ("1.0.0-rc1", "1.0.0"),
    ("1.0.0", "1.0.0-rc1"),
    ("1.0.0-rc1", "1.0.0-rc2"),
    ("1.0.0-RC1", "1.0.0-rc1"),
    ("1.0.0-rc.2", "1.0.0-rc.10"),
    ("1.0.0-alpha", "1.0.0-beta"),
    ("1.0.0-beta", "1.0.0-alpha"),
    ("0.14.0", "0.14.0"),
    ("0.14.1", "0.14.0"),
    ("0.14.0", "0.14.0.1"),
    ("1.2.3.4", "1.2.3.5"),
    ("2", "1.9.9"),
    ("0.10.0-dev4", "0.10.0"),
    (" 1.0.0 ", "1.0.0"),
    ("1.0.0+build5", "1.0.0"),
    ("1.0.0", "1.0.0+build5"),
    ("1.0.0-rc1", "1.0.0-c1"),
    ("01.0.0", "1.0.0"),
    ("1.0.0-9", "1.0.0-10"),
    ("1.0.0-a", "1.0.0-9"),
    ("0.20.0-rc2", "0.20.0-rc10"),
    ("0.20.0-rc10", "0.20.0-rc2"),
]
BEACONS = [
    {},
    {
        "beacon/power_w": "5",
        "beacon/antenna_height_m": "10",
        "beacon/antenna_gain_db": "3",
        "beacon/antenna_direction": "NE",
        "station/comment": "Home",
    },
    {"station/comment": ""},
    {"station/call": "oh2gba-7"},
    {"station/call": ""},
    {"station/lat": ""},
    {"station/lat": "91"},
    {"station/lon": "181"},
    {"station/symbol_table": "Z", "station/symbol_code": "~"},
    {"station/symbol_table": "a"},
    {"station/symbol_code": " "},
    {"beacon/path": ""},
    {"beacon/path": "", "station/symbol_code": ">"},
    {"beacon/path": "", "station/symbol_table": "\\", "station/symbol_code": "s"},
    {"beacon/path": "", "station/symbol_table": "E", "station/symbol_code": ">"},
    {"beacon/path": "", "station/symbol_table": "\\", "station/symbol_code": "#"},
    {"beacon/path": "", "station/symbol_code": "b"},
    {"beacon/path": "", "station/symbol_code": "_"},
    {"beacon/path": "", "station/symbol_table": "2", "station/symbol_code": "k"},
    {"beacon/path": "DIRECT"},
    {"beacon/path": "WIDE2-2"},
    {"beacon/path": "BAD CALL"},
    {"station/lat": "0.03125", "station/lon": "0.09375"},
    {"station/lat": "-0.00001", "station/lon": "-0.00001"},
    {
        "beacon/power_w": "100",
        "beacon/antenna_height_m": "9999",
        "beacon/antenna_gain_db": "9",
        "beacon/antenna_direction": "N",
        "station/comment": "x" * 36,
    },
]


def _call_vector(text: str) -> dict[str, Any]:
    """Whether the text typed in station/call may be transmitted under (the settings' call, then the
    interlock's), and the call as it is kept."""
    try:
        call = Config.check("station/call", text)
    except ValueError:
        return {"input": text, "ok": False, "call": ""}
    ok = call != "" and call_problem(call) == ""
    return {"input": text, "ok": ok, "call": call if ok else ""}


def _parse_vector(text: str) -> dict[str, Any]:
    try:
        parse_call(text.strip())
    except ValueError:
        return {"input": text, "ok": False}
    return {"input": text, "ok": True}


def _name_vector(text: str) -> dict[str, Any]:
    """Whether the text names a station a message may be addressed to (an AX.25 call or a name
    APRS-IS allows), and the name as it is kept."""
    try:
        return {"input": text, "ok": True, "name": normal_name(text)}
    except CallsignError:
        return {"input": text, "ok": False, "name": ""}


def _path_vector(text: str) -> dict[str, Any]:
    try:
        normal_path(text)
    except ValueError:
        return {"input": text, "ok": False}
    return {"input": text, "ok": True}


def _message_vector(text: str) -> dict[str, Any]:
    """Whether the text, as far as its length and its being there go, fits in a message."""
    try:
        check_text(text)
    except ValueError:
        return {"input": text, "ok": False}
    return {"input": text, "ok": True}


def _bulletin_text_vector(text: str) -> dict[str, Any]:
    try:
        make_bulletin(datetime(2026, 10, 21, tzinfo=UTC), "BLN1", text, DEFAULT_HOURS["bulletin"])
    except PostError:
        return {"input": text, "ok": False}
    return {"input": text, "ok": True}


def _bulletin_free_slot_vector(kind: Kind, group: str, taken: list[str]) -> dict[str, Any]:
    """The slot a new post of this kind and group takes beside the slots of ours; null when none is free or the group is not one."""
    return {"kind": kind, "group": group, "taken": taken, "slot": free_slot(kind, group, taken)}


def _object_vector(kind: str, name: str) -> dict[str, Any]:
    try:
        make_object(datetime(2026, 10, 21, tzinfo=UTC), name, kind, 60.0, 24.0, "/", ">")
    except OwnError as e:
        return {"name": name, "kind": kind, "ok": False, "code": e.code}
    return {"name": name, "kind": kind, "ok": True, "code": ""}


def _qru_group_vector(group: str) -> dict[str, Any]:
    try:
        made = make_object(datetime(2026, 10, 21, tzinfo=UTC), "OBJ", "object", 60.0, 24.0, "/", ">", qru_group=group)
    except OwnError as e:
        return {"group": group, "ok": False, "code": e.code, "kept": ""}
    return {"group": group, "ok": True, "code": "", "kept": made.qru_group}


def _comment_vector(comment: str, moving: bool) -> dict[str, Any]:
    try:
        make_object(
            datetime(2026, 10, 21, tzinfo=UTC),
            "OBJ",
            "object",
            60.0,
            24.0,
            "/",
            ">",
            comment,
            90 if moving else None,
            None,
        )
    except OwnError as e:
        return {"comment": comment, "moving": moving, "ok": False, "code": e.code}
    return {"comment": comment, "moving": moving, "ok": True, "code": ""}


# The page's names of a radio's antenna (radio/<id>/power_w ...), which it checks by the names of before.
ANTENNA_NAMES = {
    "beacon/power_w": "power_w",
    "beacon/antenna_height_m": "antenna_height_m",
    "beacon/antenna_gain_db": "antenna_gain_db",
    "beacon/antenna_direction": "antenna_direction",
}


def _setting_vector(key: str, text: str) -> dict[str, Any]:
    try:
        if key in ANTENNA_NAMES:
            Config.check_radio(DEFAULTS.radios[0], ANTENNA_NAMES[key], text)
        else:
            Config.check(key, text)
    except ValueError:
        return {"key": key, "input": text, "ok": False}
    return {"key": key, "input": text, "ok": True}


def _beacon_vector(changes: dict[str, str]) -> dict[str, Any]:
    """The TNC2 text of the beacon these settings make, null when they make none (a setting refused,
    a call that may not transmit, a position missing)."""
    values = {**BEACON_BASE, **changes}
    own = {ANTENNA_NAMES[key]: text for key, text in values.items() if key in ANTENNA_NAMES}
    try:
        radio = replace(DEFAULTS.radios[0], settings={**DEFAULTS.radios[0].settings, **own})
        base = replace(DEFAULTS, radios=(radio, *DEFAULTS.radios[1:]))
        config = Config.checked(base, {key: text for key, text in values.items() if key not in ANTENNA_NAMES})
        text: str | None = (
            Beacon(SimpleNamespace(max_frame=None, rtype=type_of(DEFAULT_TYPE["fm"])), lambda: config).frame().tnc2()
        )  # type: ignore[arg-type]  (the frame needs only the radio's type)
    except (ValueError, BeaconError):
        text = None
    return {"values": values, "text": text}


def _template_vector(template: str) -> dict[str, Any]:
    """How long a status template counts (each field it names filled with the widest value) and
    whether the daemon takes it."""
    try:
        status_template(template)
        ok = True
    except ValueError:
        ok = False
    return {"template": template, "length": len(fill_template(template, LONGEST_FREQ, LONGEST_MODE)), "ok": ok}


# The commands that carry a time of the page's clock, as the page builds them (ui/src/lib/pageerrors.ts,
# ui/src/lib/skeds.ts postCommand) from these instants, and whether the daemon's model takes them.
PAGE_ERROR_INSTANTS_MS = [1795866126123, 1795866126999, 1795866126000, 0]
SKED_POST_DRAFTS: list[tuple[int, str, str, str, str]] = [
    (1795866126123, "2026-11-28", "18:00", "20:00", "  Mercury, 10 W "),
    (1795866126123, "2026-11-28", "23:30", "00:30", ""),
]
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _command_fits(command: dict[str, Any]) -> bool:
    try:
        protocol.COMMANDS.validate_json(json.dumps(command))
    except ValueError:
        return False
    return True


def _page_error_vector(now_ms: int) -> dict[str, Any]:
    """The page_error the page sends for the thrown text "boom" at this instant."""
    at = iso(EPOCH + timedelta(milliseconds=now_ms))
    command = {
        "cmd": "page_error",
        "message": "boom",
        "stack": "",
        "source": "window",
        "at": at,
        "build": "index-abc.js",
    }
    return {"now_ms": now_ms, "command": command, "ok": _command_fits(command)}


def _sked_post_vector(now_ms: int, day: str, start: str, end: str, note: str) -> dict[str, Any]:
    """The sked_post the page sends for this form on the UTC clock, its end on the next day when it is not after the start."""
    begins = datetime.strptime(f"{day}T{start}", "%Y-%m-%dT%H:%M").replace(tzinfo=UTC)
    ends = datetime.strptime(f"{day}T{end}", "%Y-%m-%dT%H:%M").replace(tzinfo=UTC)
    ends += timedelta(days=1) if ends <= begins else timedelta(0)
    draft = {"day": day, "from": start, "to": end, "dial": "7.0541 MHz USB", "typed": False, "note": note}
    command = {"cmd": "sked_post", "from": iso(begins), "to": iso(ends), "dial": draft["dial"], "note": note.strip()}
    return {"now_ms": now_ms, "draft": draft, "command": command, "ok": _command_fits(command)}


def _sked_past_vector(rows: list[list[Any]]) -> dict[str, Any]:
    """The ids of the past tests a board of these skeds lists, in their order."""
    now = datetime(2026, 11, 14, 12, 0, tzinfo=UTC)
    skeds = [Sked(i, c, now + timedelta(hours=a), now + timedelta(hours=b), d, "") for i, c, a, b, d in rows]
    return {"skeds": rows, "listed": [s.id for s in past_tests(skeds, (), now)]}


def _board_kind(addressee: str) -> str | None:
    slot = board_slot(addressee)
    return None if slot is None else slot.kind


def vectors() -> dict[str, list[dict[str, Any]]]:
    return {
        "calls": [_call_vector(t) for t in CALLS],
        "parse_calls": [_parse_vector(t) for t in CALLS],
        "station_names": [_name_vector(t) for t in STATION_NAMES],
        "paths": [_path_vector(t) for t in PATHS],
        "route_elements": [
            {"input": text, "alias": is_alias(text), "marker": is_marker(text)} for text in ROUTE_ELEMENTS
        ],
        "board_names": [{"input": text, "kind": _board_kind(text)} for text in BOARD_NAMES],
        "compare_versions": [{"a": a, "b": b, "order": compare_versions(a, b)} for a, b in VERSION_PAIRS],
        "message_texts": [_message_vector(t) for t in MESSAGE_TEXTS],
        "locked_rooms": [{"text_max": n, "room": locked_room(n)} for n in (0, 2, 18, 40, 52, 59, 66, 67)],
        "bulletin_texts": [_bulletin_text_vector(t) for t in BULLETIN_TEXTS],
        "bulletin_free_slots": [_bulletin_free_slot_vector(*row) for row in BULLETIN_FREE_SLOTS],
        "object_names": [_object_vector(*row) for row in OBJECT_NAMES],
        "object_comments": [_comment_vector(*row) for row in OBJECT_COMMENTS],
        "qru_groups": [_qru_group_vector(group) for group in QRU_GROUPS],
        "settings": [_setting_vector(*row) for row in SETTING_VALUES],
        "phg": [
            {"power": p, "height": h, "gain": g, "direction": d, "text": phg_text(p, h, g, d)}
            for p, h, g, d in PHG_CASES
        ],
        "positions": [
            {
                "lat": lat,
                "lon": lon,
                "table": "/",
                "code": "-",
                "text": uncompressed_position(lat, lon, "/", "-").decode("ascii"),
            }
            for lat, lon in POSITIONS
        ],
        "beacons": [_beacon_vector(changes) for changes in BEACONS],
        "status_templates": [_template_vector(t) for t in STATUS_TEMPLATES],
        "sked_calls": [{"input": t, "call": our_call(t)} for t in SKED_CALLS],
        "sked_dials": [{"input": t, "ok": is_dial(t)} for t in SKED_DIALS],
        "sked_times": [{"input": t, "ok": when(t) is not None} for t in SKED_TIMES],
        "sked_notes": [{"input": t, "note": clean_note(t), "plain": plain_note(t)} for t in SKED_NOTES],
        "sked_past": [_sked_past_vector(rows) for rows in SKED_PAST],
        "chat_texts": [{"input": t, "text": clean_text(t)} for t in CHAT_TEXTS],
        "page_error_commands": [_page_error_vector(ms) for ms in PAGE_ERROR_INSTANTS_MS],
        "sked_post_commands": [_sked_post_vector(*case) for case in SKED_POST_DRAFTS],
    }


def vectors_text() -> str:
    """One case to a line, so that two additions meet in two lines and not in one."""
    blocks = [
        f' "{name}": [\n' + ",\n".join(f"  {json.dumps(case, ensure_ascii=True)}" for case in cases) + "\n ]"
        for name, cases in vectors().items()
    ]
    return "{\n" + ",\n".join(blocks) + "\n}\n"


def errors_text() -> str:
    """One code to a line, so that two additions meet in two lines and not in one."""
    codes = error_codes(ROOT / "neoaprs")
    return (
        "{\n"
        + ",\n".join(f" {json.dumps(code)}: {json.dumps(entry, ensure_ascii=False)}" for code, entry in codes.items())
        + "\n}\n"
    )


FREQUENCIES = ROOT / "site" / "frequencies.json"
FREQUENCY_LIST = ROOT / "neoaprs" / "frequencylist.py"
INDEX = ROOT / "site" / "index.html"
TABLE = re.compile(r'<table class="freqs" id="frequencies">.*?</table>', re.DOTALL)


def suggested_frequencies() -> list[tuple[str, str]]:
    """Return (band, dial) of site/frequencies.json, the one source of the suggested dials, by frequency."""
    found = [
        (item["band"], item["dial"]) for item in json.loads(FREQUENCIES.read_text(encoding="utf-8"))["frequencies"]
    ]
    return sorted(found, key=lambda pair: float(pair[1].split()[0]))


def frequency_list_text() -> str:
    rows = "".join(f'    ("{band}", "{dial}"),\n' for band, dial in suggested_frequencies())
    return (
        '"""The suggested HF dials, written by scripts/gen-protocol.py from site/frequencies.json: do not edit."""\n\n'
        f"SUGGESTED: tuple[tuple[str, str], ...] = (\n{rows})\n"
    )


def frequency_table_text() -> str:
    """Return the table of the project's page; band and MHz are padded with no-break spaces to line up."""
    found = suggested_frequencies()
    band_width = max(len(band) for band, _ in found)
    mhz_width = max(len(dial.split(".")[0]) for _, dial in found)
    nbsp = "&nbsp;"
    rows = "".join(
        f'<tr><th scope="row">{nbsp * (band_width - len(band))}{band}</th>'
        f"<td>{nbsp * (mhz_width - len(dial.split('.')[0]))}{dial}</td></tr>"
        for band, dial in found
    )
    return (
        f'<table class="freqs" id="frequencies"><caption>Suggested frequencies</caption><tbody>{rows}</tbody></table>'
    )


def index_text() -> str:
    return TABLE.sub(lambda _: frequency_table_text(), INDEX.read_text(encoding="utf-8"), count=1)


def render() -> dict[Path, str]:
    schema = build_schema()
    return {
        FREQUENCY_LIST: frequency_list_text(),
        INDEX: index_text(),
        SCHEMA: json.dumps(schema, indent=2) + "\n",
        TYPES: types_text(schema),
        LISTS: lists_text(),
        VECTORS: vectors_text(),
        ERRORS: errors_text(),
        SYMBOLS: symbols_text(),
        DOC: doc_text(),
    }


def main(argv: list[str]) -> int:
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    files = render()
    if "--check" in argv:
        stale = [
            str(p.relative_to(ROOT))
            for p, text in files.items()
            if not p.exists() or p.read_text(encoding="utf-8") != text
        ]
        if stale:
            print("out of date:", ", ".join(stale), "(run scripts/gen-protocol.py)")
            return 1
        return 0
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
