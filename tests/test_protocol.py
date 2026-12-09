"""The wire format (neoaprs/web/protocol.py and the *wire.py modules): generated files are current,
every sent message has a validating example, every command round-trips, and the handler registry is
the command list.
"""

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from pydantic import ValidationError

from neoaprs.aprsmessage import MAX_TEXT
from neoaprs.ownbulletin import DEFAULT_HOURS, MAX_POSTED, SENT_FOR
from neoaprs.web.views import CONFIG_KEYS
from neoaprs.packetcodec import KINDS
from neoaprs.web import dispatch, handlers  # noqa: F401  (importing the handlers registers them)
from neoaprs.web.hubwire import PROTOCOL
from neoaprs.web.messagewire import MessageRow
from neoaprs.web.prefwire import StationPref
from neoaprs.web.packetwire import PacketRow
from neoaprs.web.protocol import (
    COMMAND_NAMES,
    COMMAND_TYPES,
    COMMANDS,
    MESSAGE_NAMES,
    MESSAGE_TYPES,
    MESSAGES,
    TOPIC_ITEMS,
    TOPIC_NAMES,
    TOPIC_VALUES,
)
from neoaprs.web.stationwire import StationRow
from neoaprs.web.tncwire import ModemState, RadioRow

ROOT = Path(__file__).resolve().parent.parent
HINT = "run .venv/bin/python scripts/gen-protocol.py and commit the result"


def generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("gen_protocol", ROOT / "scripts" / "gen-protocol.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- the generated files -------------------------------------------------------------------------


def test_the_generated_files_are_current() -> None:
    """The generator is run in memory and its files are compared with the ones in the tree: change a
    model, run the script, commit."""
    gen = generator()
    for path, text in gen.render().items():
        assert path.read_text(encoding="utf-8") == text, f"{path.relative_to(ROOT)} is out of date: {HINT}"


def test_the_generator_with_check_says_so_and_changes_nothing(tmp_path: Path) -> None:
    import subprocess
    import sys

    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gen-protocol.py"), "--check"],
        capture_output=True,
        text=True,
        timeout=120,
        cwd=tmp_path,
    )
    assert done.returncode == 0 and done.stdout == "", done.stdout + done.stderr


def test_the_schema_and_the_types_carry_every_command_and_message() -> None:
    gen = generator()
    schema = json.loads(gen.SCHEMA.read_text(encoding="utf-8"))
    assert set(schema["properties"]["command"]["discriminator"]["mapping"]) == COMMAND_NAMES
    assert set(schema["properties"]["message"]["discriminator"]["mapping"]) == MESSAGE_NAMES
    assert set(schema["properties"]["topics"]["$ref"].rsplit("/")[-1:]) == {"TopicValues"} and set(
        schema["$defs"]["TopicValues"]["properties"]
    ) == set(TOPIC_NAMES)
    ts = gen.TYPES.read_text(encoding="utf-8")
    for name in COMMAND_NAMES:
        assert f'cmd: "{name}";' in ts, name
    for name in MESSAGE_NAMES:
        assert f'type: "{name}";' in ts, name
    assert "export type Command =" in ts and "export type Message =" in ts and "export interface TopicValues {" in ts
    assert (
        "track: [string, number, number][];" in ts
        and "decoded: DecodedPosition | DecodedMessage" in ts
        and "lat: number | null;" in ts
        and "ops: (SetOp | DelOp | ReplaceOp)[];" in ts
    )
    assert (
        re.search(r'export interface StatusMessage \{\n  type: "status";', ts)
        and "export interface AskStatusCommand" in ts
    ), "the tag comes first; a command and a message of one name have two"


def test_the_lists_of_the_page_are_the_daemons_own() -> None:
    lists = generator().LISTS.read_text(encoding="utf-8")
    assert f"export const PROTOCOL = {PROTOCOL};" in lists
    for key in CONFIG_KEYS:
        assert json.dumps(key) in lists
    assert "export const LIMITS = {" in lists and "textMax: %d" % MAX_TEXT in lists
    topics = lists.split("export const TOPIC_NAMES = ", 1)[1].split(" as const;", 1)[0]
    assert re.findall(r'"(\w+)"', topics) == list(TOPIC_NAMES)


def test_the_sent_for_choices_of_the_bulletins_form_are_the_daemons_and_an_announcements_are_whole_days() -> None:
    """The Sent for list words these ("4 hours", "3 days"): the page has the numbers from here, and
    choices it could not word stop the generator."""
    gen = generator()
    limits = gen.limits()["bulletin"]
    assert limits == {
        "groupMax": 5,
        "postedMax": MAX_POSTED,
        "hours": list(SENT_FOR["bulletin"]),
        "announcementHours": list(SENT_FOR["announcement"]),
        "defaultHours": DEFAULT_HOURS["bulletin"],
        "defaultAnnouncementHours": DEFAULT_HOURS["announcement"],
    }
    assert "hours: [1, 2, 4, 8, 12], announcementHours: [24, 72, 168]" in gen.LISTS.read_text(encoding="utf-8")
    for changed in ({**SENT_FOR, "announcement": (36,)}, {**SENT_FOR, "group": (2,)}):
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(gen, "SENT_FOR", changed)
            with pytest.raises(ValueError, match="no longer fits"):
                gen._sent_for()


def test_the_reference_documents_every_command_message_and_model() -> None:
    gen = generator()
    doc = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
    for name in COMMAND_NAMES | MESSAGE_NAMES:
        assert f"### `{name}`" in doc, name
    for section in (
        "## Connection, the host and the headers",
        "## Validation",
        "## Client to server",
        "## Server to client",
        "## Topics",
        "## Objects",
    ):
        assert section in doc
    defs = json.loads(gen.SCHEMA.read_text(encoding="utf-8"))["$defs"]
    objects = doc.partition("\n## Objects\n")[2]
    documented = set(re.findall(r"^### (\w+)$", objects, re.MULTILINE))
    reached = set(defs) - {t.__name__ for t in (*COMMAND_TYPES, *MESSAGE_TYPES)} - {"TopicValues"}
    assert reached == documented, f"PROTOCOL.md lists {sorted(documented ^ reached)} wrong: {HINT}"
    for topic in TOPIC_NAMES:
        assert f"| `{topic}` |" in doc


# ---- the examples --------------------------------------------------------------------------------

NOW = "2026-10-21T12:00:00Z"
POSITION = {
    "lat": 60.165,
    "lon": 24.9467,
    "symbol_table": "T",
    "symbol_code": "&",
    "comment": "432.500 MHz",
    "course_deg": None,
    "speed_kmh": None,
    "altitude_m": None,
    "timestamp": None,
    "messaging": False,
    "compressed": False,
    "ambiguity": 0,
    "weather": None,
    "extensions": None,
    "timestamp_local": False,
    "locator": None,
    "frequency": None,
    "storm": None,
    "sign": None,
    "mice_message": None,
}
EXTENSIONS: dict[str, Any] = {
    "phg": {"power_w": 25, "height_m": 6.1, "gain_db": 3, "direction_deg": 90, "range_km": 12.8},
    "range_km": 80.5,
    "dfs": {"strength": 2, "height_m": 24.4, "gain_db": 6, "direction_deg": None},
    "df_bearing": {"bearing_deg": 270, "hits": 7, "range_km": 6.4, "quality": 9},
    "area": {"shape": "filled ellipse", "colour": "cyan", "lat_offset_deg": 1.0, "lon_offset_deg": 1.0},
}
FREQUENCY: dict[str, Any] = {
    "mhz": 145.775,
    "tone_hz": 118,
    "tone_both": False,
    "tone_off": False,
    "dcs": None,
    "tone_burst": False,
    "narrow": False,
    "offset_khz": -600,
    "range_km": 40.2,
    "rx_mhz": None,
}
STORM: dict[str, Any] = {
    "storm_type": "HC",
    "wind_kmh": 277.8,
    "gust_kmh": 370.4,
    "pressure_hpa": 980,
    "hurricane_radius_km": 166.7,
    "storm_radius_km": 55.6,
    "gale_radius_km": 74.1,
}
LOCATOR: dict[str, Any] = {"grid": "IO91sx", "lat": 51.97917, "lon": -0.45833, "symbol_table": "/", "symbol_code": "-"}
TELEMETRY: dict[str, Any] = {
    "sequence": 5,
    "channels": [
        {"name": "Battery", "unit": "v/100", "raw": 199.0, "value": 1034.8},
        {"name": "A2", "unit": "", "raw": 0.0, "value": 0.0},
    ],
    "project": "Balloon",
    "comment": "",
    "bits": [{"name": "Camra", "on": False}, {"name": "B2", "on": True}],
}
WEATHER_FIELDS: dict[str, Any] = {
    "wind_dir": 107,
    "wind_kmh": 1.6,
    "gust_kmh": 1.6,
    "temp_c": 10.0,
    "humidity": 85,
    "pressure_hpa": 1028.4,
    "rain_1h_mm": 0.3,
    "rain_24h_mm": 4.1,
    "rain_today_mm": 3.3,
    "luminosity": None,
    "snow_mm": None,
}
STATION: dict[str, Any] = {
    "call": "OH2RDK-7",
    "kind": "station",
    "reported_by": "",
    "symbol_table": "T",
    "symbol_code": "&",
    "lat": 60.165,
    "lon": 24.9467,
    "altitude_m": None,
    "course_deg": None,
    "speed_kmh": None,
    "first_heard": NOW,
    "last_heard": NOW,
    "last_position_at": NOW,
    "last_status": "",
    "last_comment": "432.500 MHz",
    "packets": 1,
    "heard_rf": 1,
    "heard_rf_gated": 1,
    "heard_is": 2,
    "heard_dummy": 1,
    "last_dummy_at": NOW,
    "heard": {"1": {"count": 1, "last_at": NOW}, "3": {"count": 2, "last_at": None}},
    "last_path_radio": 1,
    "last_direct_any_at": NOW,
    "snr": None,
    "rssi": None,
    "signal_at": None,
    "last_rf_at": NOW,
    "last_rf_gated_at": NOW,
    "last_is_at": NOW,
    "position_via": "is",
    "packets_hour": 1,
    "device": "Kenwood TH-D74",
    "last_path": ["OH2RCH-2*", "TRACE2-1"],
    "last_route": "via OH2RCH-2",
    "heard_direct": 2,
    "last_direct_at": NOW,
    "gated": 4,
    "igate": True,
    "digi": "wide",
    "neo": False,
    "heard_via": [["OH2RCH-2", 30], ["OH2RCH-3", 4]],
    "best_route": "via OH2RCH-2",
    "suggested_path": "OH2RCH-2",
    "heard_path": "OH2RCH-2",
    "internet_reach": {"kind": "igate", "igate": "OH2GW-10", "hops": ["OH2RCH-2"]},
    "route_marks": [{"kind": "rf", "hops": ["OH2RCH-2"], "gate": "", "at": NOW, "lat": 60.165, "lon": 24.9467}],
    "distance_km": 1.5,
    "bearing_deg": 90.0,
    "is_me": False,
    "can_message": True,
    "may_not_message": False,
    "radio_choice": None,
    "radio_now": 1,
    "paths": {"3": "OH2RCH-2"},
    "replies": {"2": "OH2GBA-12"},
    "text_max": 66,
    "text_room": 87,
    "own": False,
    "weather": WEATHER_FIELDS,
    "weather_at": NOW,
    "telemetry": TELEMETRY,
    "telemetry_at": NOW,
    "locator": LOCATOR,
    "extensions": EXTENSIONS,
    "frequency": FREQUENCY,
    "storm": STORM,
    "sign": None,
    "mice_message": "en_route",
    "track": [[NOW, 60.165, 24.9467]],
}
BULLETIN_ROW: dict[str, Any] = {
    "sender": "OH2XYZ",
    "slot": "BLN3HAMS",
    "group": "HAMS",
    "kind": "group",
    "text": "Net tonight at 20:00",
    "first_heard": NOW,
    "last_heard": "2026-10-21T13:00:00Z",
    "times_heard": 3,
}
OWN_OBJECT_ROW: dict[str, Any] = {
    "name": "LEADER",
    "kind": "object",
    "lat": 60.165,
    "lon": 24.9467,
    "symbol_table": "/",
    "symbol_code": ">",
    "comment": "Rescue 1",
    "course_deg": 88,
    "speed_kmh": 66.7,
    "qru_group": "",
    "on_request": False,
    "radios": [1],
    "state": "live",
    "created_at": NOW,
    "updated_at": NOW,
    "sent": 2,
    "last_sent_at": NOW,
    "next_at": "2026-10-21T12:03:00Z",
}
OWN_BULLETIN_ROW: dict[str, Any] = {
    "slot": "BLN3HAMS",
    "group": "HAMS",
    "kind": "group",
    "text": "Net tonight at 20:00",
    "hours": 4,
    "posted_at": NOW,
    "sent": 1,
    "last_sent_at": NOW,
    "next_at": "2026-10-21T12:02:00Z",
    "radios": [1],
}
MESSAGE_ROW: dict[str, Any] = {
    "id": 3,
    "at": NOW,
    "direction": "out",
    "from_call": "OH2GBA",
    "to_call": "OH2RDG",
    "text": "hello",
    "msg_id": "12",
    "state": "sending",
    "attempts": 1,
    "attempts_max": 6,
    "last_attempt_at": NOW,
    "acked_at": None,
    "route": "",
    "seal": "",
    "radio_id": None,
    "radio_now": 1,
    "failure": None,
    "snr": None,
    "rssi": None,
    "attempts_detail": [
        {
            "sent_at": NOW,
            "hops": [
                {"call": "OH2RCH-2", "heard": True, "heard_at": NOW, "by_internet": False},
                {"call": "OH2RDG", "heard": False, "heard_at": None, "by_internet": False},
            ],
            "internet": None,
            "acked": False,
            "radio_id": 1,
            "by_internet": False,
        }
    ],
}
PACKET: dict[str, Any] = {
    "id": 7,
    "heard_at": NOW,
    "direction": "in",
    "source": "OH2RDK-7",
    "sender": "OH2RDK-7",
    "destination": "APRX29",
    "device": "Aprx",
    "path": ["OH2RCH-2*"],
    "route": "via OH2RCH-2",
    "via": "rf",
    "radio_id": 1,
    "snr": None,
    "rssi": None,
    "gate": "",
    "path_cut": False,
    "kind": "position",
    "tnc2": "OH2RDK-7>APRX29,OH2RCH-2*:!6009.90NT02456.80E&432.500 MHz",
    "decoded": {"type": "position", **POSITION},
}
STATS: dict[str, Any] = {
    "opens": 1,
    "bytes_in": 400,
    "bytes_out": 18,
    "frames_in": 4,
    "packets": 4,
    "rejected": 0,
    "last_packet": NOW,
    "keepalive_checks": 2,
    "watchdog_probes": 0,
    "port_reopens": 1,
    "digipeated": 0,
    "digipeated_at": None,
    "digipeat_held": 0,
    "passed": [{"heard_on": 2, "sent": 1, "sent_at": NOW, "held": 0, "too_long": 0}],
}
AIRCRAFT: dict[str, Any] = {
    "id": "461f2a",
    "lat": 60.3172,
    "lon": 24.9633,
    "at": NOW,
    "heading_deg": 225,
    "speed_kmh": 420.5,
    "name": "FIN7AB",
    "emergency": False,
    "altitude_m": 2438,
    "vertical_ms": 3.2,
    "registration": "OH-LZA",
    "type": "AIRBUS A-321",
    "category": "A3",
    "designator": "A321",
    "ship_type": None,
    "course_deg": None,
    "destination": "",
    "origin": "",
    "origin_place": "",
    "destination_place": "",
}
SHIP: dict[str, Any] = {
    "id": "230123456",
    "lat": 60.1512,
    "lon": 24.9601,
    "at": NOW,
    "heading_deg": None,
    "speed_kmh": 0.0,
    "name": "MADE UP STAR",
    "emergency": False,
    "altitude_m": None,
    "vertical_ms": None,
    "registration": "",
    "type": "",
    "category": "",
    "designator": "",
    "ship_type": 60,
    "course_deg": 182,
    "destination": "HELSINKI",
    "origin": "",
    "origin_place": "",
    "destination_place": "",
}
RADIO: dict[str, Any] = {
    "id": 1,
    "kind": "fm",
    "type": "kiss",
    "name": "Mobile",
    "number": 1,
    "enabled": True,
    "position": 1,
    "removed": False,
    "dummy": False,
    "state": "connected",
    "problem": None,
    "stats": STATS,
    "damaged": 3,
    "lines": [{"at": NOW, "text": "NeoAPRS: opened /dev/brainbox_3"}],
    "limits": {"max_frame": None, "beacon_min_min": 20, "slow": False},
    "allowed": {
        "paths": True,
        "digipeat": True,
        "smart_beacon": True,
        "gateway_heard": True,
        "shared_channel": True,
        "digipeat_wide": True,
    },
    "can": {
        "find": True,
        "terminal": True,
        "tune": False,
        "key_test": False,
        "scope": False,
        "tx_gain": False,
        "frequencies": False,
        "transmit": True,
        "rx_level": False,
        "rig_control": False,
        "dial": False,
    },
    "choices": {"beacon": True, "status": True, "ask": True, "local_info": False, "path": "", "digipeat": "off"},
    "beacon": {"last_sent": NOW, "next_due": "2026-10-21T12:30:00Z", "interval_min": 30, "problem": None},
    "status": {"last_sent": NOW, "next_due": "2026-10-21T12:30:00Z", "interval_min": 30},
    "modem": None,
    "card": {"tx": None, "rx": None, "read": True},
    "holds": [{"resource": "serial", "value": "/dev/ttyUSB0"}],
    "rig": None,
}
REMOVED_RADIO: dict[str, Any] = {
    **RADIO,
    "id": 2,
    "kind": "hf",
    "type": "mercury",
    "name": "",
    "number": 1,
    "enabled": False,
    "position": 2,
    "removed": True,
    "state": "stopped",
    "lines": [],
    "holds": [],
    "choices": {"beacon": True, "status": False, "ask": False, "local_info": False, "path": None, "digipeat": None},
    "beacon": {
        "last_sent": None,
        "next_due": None,
        "interval_min": 0,
        "problem": {"code": "transmit.off", "params": {}},
    },
    "status": {"last_sent": None, "next_due": None, "interval_min": 0},
}
SOUND_CARD_RADIO: dict[str, Any] = {
    **RADIO,
    "id": 3,
    "type": "direwolf",
    "name": "Attic",
    "number": 2,
    "position": 3,
    "card": {"tx": 38, "rx": 50, "read": True},
    "holds": [
        {"resource": "sound_card", "value": "plughw:CARD=AIOC,DEV=0"},
        {"resource": "modem_ports", "value": "8002"},
    ],
    "rig": {
        "kind": "rigctld",
        "state": "answers",
        "hz": 144_800_000,
        "mode": "FM",
        "stale": False,
        "pending_hz": None,
        "mode_warns": True,
        "held": "",
        "dial": False,
    },
    "can": {
        "find": False,
        "terminal": True,
        "tune": True,
        "key_test": True,
        "scope": False,
        "tx_gain": True,
        "frequencies": False,
        "transmit": True,
        "rx_level": True,
        "rig_control": True,
        "dial": False,
    },
    "modem": {
        "state": "running",
        "reason": "",
        "mode": "AFSK1200",
        "keyed": False,
        "busy": False,
        "test": "",
        "snr": None,
        "frames_keyed": 3,
        "max_frame": None,
        "sound_card": "plughw:CARD=AIOC,DEV=0",
        "frequencies": [],
        "keying": "cm108",
        "scope": False,
        "tx_gain_db": -3,
        "tx_peak_dbfs": None,
        "rx_level": 48,
    },
}
CONFIG: dict[str, Any] = {
    "values": {"station/call": "OH2GBA"},
    "defaults": {"station/call": "OH2GBA"},
    "radio_values": {"email/radio": "", "radio/1/port": "/dev/ttyUSB0"},
    "radio_defaults": {"email/radio": "", "radio/1/port": ""},
    "urls": [],
    "https": {"on": False, "port": 0, "fingerprint": "", "reason": ""},
}

MESSAGE_EXAMPLES: dict[str, list[dict[str, Any]]] = {
    "hello": [
        {
            "type": "hello",
            "protocol": PROTOCOL,
            "version": "0.1.0",
            "page": "index-DefyaO5x.js",
            "install": {"kind": "uv-tool", "appimage": "", "service": True, "arch": ""},
            "local": True,
            "topics": list(TOPIC_NAMES),
        },
        {
            "type": "hello",
            "protocol": PROTOCOL,
            "version": "0.1.0",
            "page": "index-DefyaO5x.js",
            "install": {
                "kind": "appimage",
                "appimage": "/home/u/NeoAPRS-0.1.0-x86_64.AppImage",
                "service": False,
                "arch": "",
            },
            "local": True,
            "topics": [],
        },
        {
            "type": "hello",
            "protocol": PROTOCOL,
            "version": "0.1.0",
            "page": "",
            "install": {"kind": "deb", "appimage": "", "service": True, "arch": "arm64"},
            "local": False,
            "topics": [],
        },
    ],
    "status": [
        {
            "type": "status",
            "version": "0.1.0",
            "started_at": NOW,
            "packets": 12,
            "stations": 5,
            "call": "OH2GBA",
            "lat": 60.17,
            "lon": 24.94,
            "beacon_interval_min": 30,
            "beacon_last_sent": NOW,
            "beacon_next_due": "2026-10-21T12:30:00Z",
            "unheard_radio": 1,
            "email_radio": 1,
            "unavailable_types": [],
            "hamlib": "4.7.2",
            "new_object_radios": [1],
            "new_bulletin_radios": [1],
            "new_bulletin_hours": {"bulletin": 8, "announcement": 72, "group": 4},
            "station_status": "QRV 14.074 MHz USB",
            "station_status_last_sent": NOW,
            "rig_state": "on",
            "cpu_percent": 0.3,
            "rss_mb": 42.4,
            "uptime_sec": 10800,
            "update": {
                "version": "0.2.0",
                "url": "https://oh2gba.github.io/neoaprs/",
                "message": "Fixes the map download",
            },
            "message_key": "A1B2 C3D4 E5F6 0718",
            "popup": True,
        },
        {
            "type": "status",
            "version": "0.1.0",
            "started_at": NOW,
            "packets": 0,
            "stations": 1,
            "call": "OH2GBA",
            "lat": 60.17,
            "lon": 24.94,
            "beacon_interval_min": 0,
            "beacon_last_sent": None,
            "beacon_next_due": None,
            "unheard_radio": None,
            "email_radio": None,
            "unavailable_types": ["direwolf"],
            "hamlib": "",
            "new_object_radios": [],
            "new_bulletin_radios": [],
            "new_bulletin_hours": {"bulletin": 4, "announcement": 72, "group": 4},
            "station_status": "",
            "station_status_last_sent": None,
            "rig_state": "unused",
            "cpu_percent": 0.0,
            "rss_mb": 31.0,
            "uptime_sec": 0,
            "update": None,
            "message_key": "",
            "popup": False,
        },
    ],
    "pong": [{"type": "pong", "now": NOW}],
    "saved": [{"type": "saved", "id": 3}],
    "ports": [
        {
            "type": "ports",
            "search": False,
            "find": True,
            "ports": [
                {
                    "device": "COM3",
                    "description": "USB Serial Port (COM3)",
                    "hwid": "USB VID:PID=0403:6001 SER=A1",
                    "vid": 1027,
                    "pid": 24577,
                    "held_by": 3,
                    "usb_group": "0123456789ab",
                },
                {
                    "device": "COM4",
                    "description": "Standard Serial over Bluetooth link (COM4)",
                    "hwid": "BTHENUM\\{00001101}",
                    "vid": None,
                    "pid": None,
                    "held_by": None,
                    "usb_group": None,
                },
            ],
            "sound_cards": [],
            "keying": "",
            "radio": None,
        },
        {
            "type": "ports",
            "search": True,
            "find": True,
            "ports": [],
            "sound_cards": [
                {
                    "id": "plughw:CARD=CODEC,DEV=0",
                    "name": "USB Audio CODEC",
                    "numbered": "plughw:1,0",
                    "default": False,
                    "capture": True,
                    "playback": True,
                    "pick": True,
                    "held_by": None,
                    "usb_group": "0123456789ab",
                },
                {
                    "id": "pulse:DEVICE=quad_in,CHANNEL=rear-right",
                    "name": "Rubix44",
                    "default": False,
                    "capture": True,
                    "playback": False,
                    "channel": 4,
                    "pick": False,
                    "held_by": None,
                },
            ],
            "keying": "vox",
            "radio": 2,
        },
    ],
    "weather_series": [
        {
            "type": "weather_series",
            "call": "OH2MUI",
            "hours": 24,
            "points": [
                [NOW, 10.0, 1028.4, 1.6, 1.6, 0.3, 85],
                ["2026-10-21T12:10:00Z", 10.5, None, None, None, None, None],
            ],
        },
        {"type": "weather_series", "call": "OH2NONE", "hours": 168, "points": []},
    ],
    "station_traffic": [
        {
            "type": "station_traffic",
            "call": "OH2RDK-7",
            "packets": [{**PACKET, "decoded": {**PACKET["decoded"], "telemetry": None}}],
        },
        {"type": "station_traffic", "call": "OH2NONE", "packets": []},
    ],
    "speed_series": [
        {
            "type": "speed_series",
            "call": "OH2ZMA-9",
            "hours": 24,
            "points": [[NOW, 66.7], ["2026-10-21T12:02:00Z", 0.0]],
        },
        {"type": "speed_series", "call": "OH2NONE", "hours": 24, "points": []},
    ],
    "signal_series": [
        {
            "type": "signal_series",
            "call": "Q3TKU",
            "hours": 24,
            "points": [[NOW, -2.5, None], ["2026-10-21T12:30:00Z", 6.1, None]],
        },
        {"type": "signal_series", "call": "OH2LRA-7", "hours": 24, "points": [[NOW, 7.25, -112.0]]},
        {"type": "signal_series", "call": "OH2NONE", "hours": 24, "points": []},
    ],
    "packet_history": [
        {"type": "packet_history", "hours": 3, "call": None, "start": "2026-10-21T10:00:00Z", "counts": [41, 37, 12]},
        {"type": "packet_history", "hours": 3, "call": "OH2RDG", "start": "2026-10-21T10:00:00Z", "counts": [4, 0, 1]},
    ],
    "packet_stats": [
        {
            "type": "packet_stats",
            "start": "2026-10-21T10:00:00Z",
            "hours": 3,
            "heard": [{"radio": 1, "counts": [30, 25, 9]}, {"radio": None, "counts": [11, 12, 3]}],
            "sent": [{"radio": 1, "beacons": 4, "messages": 2, "acks": 1, "objects": 3, "other": 0, "repeated": 17}],
            "packets": 60,
            "frames": 64,
            "repeated_hour": 5,
            "gated_hour": 12,
        },
        {
            "type": "packet_stats",
            "start": "2026-10-21T12:00:00Z",
            "hours": 1,
            "heard": [],
            "sent": [],
            "packets": 0,
            "frames": 0,
            "repeated_hour": 0,
            "gated_hour": None,
        },
    ],
    "position_history": [
        {
            "type": "position_history",
            "hours": 3,
            "start": "2026-10-21T09:00:00Z",
            "end": "2026-10-21T12:00:00Z",
            "stations": {
                "OH2RDG-9": [
                    ["2026-10-21T09:12:40Z", 60.17012, 24.93801],
                    ["2026-10-21T09:14:10Z", 60.17411, 24.94522],
                ],
                "LEADER": [["2026-10-21T11:02:00Z", 60.2, 24.9]],
            },
        },
        {
            "type": "position_history",
            "hours": 168,
            "start": "2026-10-20T12:00:00Z",
            "end": "2026-10-21T12:00:00Z",
            "stations": {},
        },
    ],
    "update_result": [
        {"type": "update_result", "outcome": "newer", "version": "0.4.0", "reason": ""},
        {"type": "update_result", "outcome": "current", "version": "0.3.0", "reason": ""},
        {"type": "update_result", "outcome": "no_answer", "version": "", "reason": "offline"},
    ],
    "release_notes": [
        {
            "type": "release_notes",
            "version": "0.4.0",
            "since": "",
            "sections": [
                {"version": "0.4.0", "text": "- **Fixed:** the map download."},
                {"version": "0.3.1", "text": "A small release."},
            ],
            "problem": "",
        },
        {"type": "release_notes", "version": "0.4.0", "since": "0.3.0", "sections": [], "problem": "unreachable"},
    ],
    "radio_search": [
        {
            "type": "radio_search",
            "state": "trying",
            "port": "/dev/ttyUSB0",
            "baud": 9600,
            "profile": "",
            "number": 1,
            "total": 14,
            "radio": 3,
            "radio_type": "",
        },
        {
            "type": "radio_search",
            "state": "found",
            "port": "bt://AA:BB:CC:DD:EE:FF",
            "baud": None,
            "profile": "kiss",
            "number": 0,
            "total": 0,
            "radio": None,
            "radio_type": "kiss",
        },
        {
            "type": "radio_search",
            "state": "cancelled",
            "port": "",
            "baud": None,
            "profile": "",
            "number": 0,
            "total": 0,
            "radio": 1,
            "radio_type": "",
        },
    ],
    "radio_added": [{"type": "radio_added", "id": 3}],
    "radio_level": [
        {"type": "radio_level", "radio": 3, "level": 48},
        {"type": "radio_level", "radio": 3, "level": None},
    ],
    "rig_test": [
        {"type": "rig_test", "radio": 2, "code": "radio.rig_answers", "hz": 14_107_000, "mode": "PKTUSB"},
        {"type": "rig_test", "radio": 2, "code": "radio.rig_no_answer", "hz": None, "mode": ""},
    ],
    "rig_models": [
        {
            "type": "rig_models",
            "hamlib": "4.7.2",
            "models": [
                {
                    "id": 1051,
                    "maker": "Yaesu",
                    "model": "FTX-1",
                    "untested": False,
                    "ptt": True,
                    "rts": True,
                    "speeds": [4800, 9600, 19200, 38400],
                }
            ],
        },
        {"type": "rig_models", "hamlib": "4.7.2", "models": []},
    ],
    "layer_things": [
        {
            "type": "layer_things",
            "at": "2026-10-21T12:00:00Z",
            "layer": "aircraft",
            "source": "adsbfi",
            "away": False,
            "things": [AIRCRAFT],
            "credits": [],
            "trails": [{"id": AIRCRAFT["id"], "points": [[24.71, 60.22, "2026-10-21T11:58:00Z"]]}],
        },
        {
            "type": "layer_things",
            "at": "2026-10-21T12:00:00Z",
            "layer": "ships",
            "source": "openwaters",
            "away": True,
            "things": [SHIP],
            "credits": ["aishub", "digitraffic"],
            "trails": [],
        },
        {
            "type": "layer_things",
            "at": "2026-10-21T12:00:00Z",
            "layer": "ships",
            "source": "none",
            "away": False,
            "things": [],
            "credits": [],
            "trails": [],
        },
    ],
    "satellites": [
        {
            "type": "satellites",
            "at": "2026-11-28T12:05:00Z",
            "elements_at": "2026-11-27T17:59:00Z",
            "satellites": [
                {
                    "id": 25544,
                    "name": "ISS",
                    "points": [
                        {"at": "2026-11-28T12:04:30Z", "lat": 52.1, "lon": 31.2},
                        {"at": "2026-11-28T12:05:00Z", "lat": 51.6, "lon": 33.4},
                    ],
                }
            ],
            "cards": [
                {
                    "id": 25544,
                    "name": "ISS",
                    "downlinks": [{"hz": 437825000, "rise_hz": 437833777, "max_hz": 437825004, "set_hz": 437816223}],
                    "uplinks": [{"hz": 437825000, "rise_hz": 437816223, "max_hz": 437824996, "set_hz": 437833777}],
                    "mode": "afsk1200",
                    "path": "",
                    "alt_km": 419.9,
                    "footprint_km": 2252.3,
                    "track": [{"at": "2026-11-28T12:05:00Z", "lat": 51.6, "lon": 33.4}],
                    "next_pass": {
                        "rise": "2026-11-28T12:03:44Z",
                        "set": "2026-11-28T12:13:06Z",
                        "max_at": "2026-11-28T12:08:25Z",
                        "max_el_deg": 14.7,
                        "rise_az_deg": 242.3,
                        "set_az_deg": 115.9,
                    },
                    "looks": [{"at": "2026-11-28T12:05:00Z", "el_deg": 4.5, "down_hz": [8410], "up_hz": [-8410]}],
                }
            ],
        },
        {"type": "satellites", "at": "2026-11-28T12:05:00Z", "elements_at": None, "satellites": [], "cards": []},
    ],
    "igate_sent": [
        {"type": "igate_sent", "whole": True, "lines": []},
        {
            "type": "igate_sent",
            "whole": False,
            "lines": [
                {
                    "at": "2026-11-28T12:05:00Z",
                    "radio": 1,
                    "line": "OH2RDG-7>APRS,WIDE1-1,qAO,OH2GBA:!6010.00N/02456.00E>hello",
                },
                {"at": "2026-11-28T12:05:30Z", "radio": None, "line": "OH2GBA>APZNEO,TCPIP*:!6010.00N/02456.00E>"},
            ],
        },
    ],
    "station_track": [
        {
            "type": "station_track",
            "call": "OH2XYZ-9",
            "points": [["2026-10-21T11:50:00Z", 60.17, 24.94], [NOW, 60.18, 24.95]],
        },
        {"type": "station_track", "call": "OH2RDG", "points": []},
    ],
    "doctor_result": [
        {
            "type": "doctor_result",
            "header": "NeoAPRS 0.31.0 on Linux 6.12.118+deb13-amd64 (x86_64)",
            "lines": [
                {"status": "ok", "text": "Python 3.13.5 (/usr/bin/python3)", "fix": ""},
                {"status": "warn", "text": "no base map yet: the page shows no map", "fix": "make it on the page"},
            ],
            "summary": "0 to fix, 1 to look at",
        }
    ],
    "alert_result": [
        {
            "type": "alert_result",
            "test": "command",
            "ok": True,
            "outcome": "ran",
            "status": 0,
            "seconds": 20,
            "line": "",
        },
        {
            "type": "alert_result",
            "test": "popup",
            "ok": False,
            "outcome": "exit",
            "status": 3,
            "seconds": 20,
            "line": "no display",
        },
    ],
    "chat_fresh": [
        {"type": "chat_fresh", "count": 1, "id": 42, "call": "OH2XYZ", "text": "QRV on 7.0541 USB"},
        {"type": "chat_fresh", "count": 3, "id": 45, "call": "OH3ABC-7", "text": "<b>not bold</b>"},
    ],
    "station_alert": [
        {"type": "station_alert", "call": "OH2XYZ", "kind": "on_air", "at": NOW, "km": None},
        {"type": "station_alert", "call": "OH2XYZ", "kind": "within", "at": NOW, "km": 8.2},
    ],
    "error": [
        {
            "type": "error",
            "cmd": "set_config",
            "key": "station/lat",
            "code": "setting.range",
            "params": {"value": 95.0, "min": -90.0, "max": 90.0},
            "text": "set_config: station/lat: 95 is not between -90 and 90",
        },
        {
            "type": "error",
            "cmd": "",
            "key": None,
            "code": "not_json",
            "params": {},
            "text": "That is not JSON (Expecting value)",
        },
    ],
    "state": [
        {"type": "state", "topic": "stations", "rev": 0, "value": {"OH2RDK-7": STATION}},
        {"type": "state", "topic": "packets", "rev": 3, "value": {"7": PACKET}},
        {
            "type": "state",
            "topic": "radios",
            "rev": 1,
            "value": {"1": RADIO, "2": REMOVED_RADIO, "3": SOUND_CARD_RADIO},
        },
        {"type": "state", "topic": "config", "rev": 0, "value": CONFIG},
        {
            "type": "state",
            "topic": "update",
            "rev": 4,
            "value": {
                "supported": True,
                "state": "downloading",
                "version": "0.7.0",
                "percent": 42,
                "downloaded": 63_000_000,
                "total": 150_000_000,
                "problem": "",
            },
        },
        {"type": "state", "topic": "messages", "rev": 2, "value": {"3": MESSAGE_ROW}},
        {"type": "state", "topic": "chat", "rev": 0, "value": {"state": "ok"}},
        {
            "type": "state",
            "topic": "chat_lines",
            "rev": 1,
            "value": {
                "41": {"id": 41, "at": NOW, "call": "OH2XYZ", "text": "QRV on 7.0541 USB", "ours": False},
                "42": {"id": 42, "at": NOW, "call": "OH2GBA-7", "text": "heard you 5/9", "ours": True},
            },
        },
        {
            "type": "state",
            "topic": "digi_log",
            "rev": 2,
            "value": {
                "7": {
                    "at": NOW,
                    "kind": "repeated",
                    "heard_on": 2,
                    "sent_on": 2,
                    "source": "OH2XYZ-9",
                    "path_in": "WIDE1-1",
                    "path_out": "OH2GBA*",
                    "what": "position",
                    "gateway": "",
                    "reason": None,
                    "params": {},
                },
                "8": {
                    "at": NOW,
                    "kind": "passed",
                    "heard_on": 1,
                    "sent_on": 2,
                    "source": "OH3ABC",
                    "path_in": "OH2GBA-12",
                    "path_out": "OH2GBA-12*",
                    "what": "message",
                    "gateway": "OH2GBA-12",
                    "reason": None,
                    "params": {},
                },
                "9": {
                    "at": NOW,
                    "kind": "filtered",
                    "heard_on": 1,
                    "sent_on": 1,
                    "source": "OH2XYZ-9",
                    "path_in": "WIDE1-1,WIDE2-1",
                    "path_out": "",
                    "what": "position",
                    "gateway": "",
                    "reason": "position_still",
                    "params": {"min": 7, "every": 15, "m": 100},
                },
            },
        },
        {"type": "state", "topic": "bulletins", "rev": 1, "value": {"OH2XYZ/BLN3HAMS": BULLETIN_ROW}},
        {"type": "state", "topic": "own_objects", "rev": 1, "value": {"LEADER": OWN_OBJECT_ROW}},
        {"type": "state", "topic": "own_bulletins", "rev": 1, "value": {"BLN3HAMS": OWN_BULLETIN_ROW}},
        {
            "type": "state",
            "topic": "station_prefs",
            "rev": 1,
            "value": {
                "OH2RDG": {"path": "WIDE2-1", "rf_only": [], "alert": None},
                "OH2XYZ": {"path": "", "rf_only": [1], "alert": None},
                "OH2ABC": {"path": None, "rf_only": [], "alert": {"on_air": True, "within_km": 10, "direct": False}},
                "EMAIL-2": {"path": None, "rf_only": [], "alert": None},
            },
        },
        {
            "type": "state",
            "topic": "station_keys",
            "rev": 1,
            "value": {"OH2RDG": {"fingerprint": "A1B2 C3D4 E5F6 0718", "heard_at": NOW}},
        },
        {
            "type": "state",
            "topic": "email_people",
            "rev": 1,
            "value": {"john": {"name": "John", "address": "john@example.org", "added": True}},
        },
    ],
    "patch": [
        {
            "type": "patch",
            "topic": "stations",
            "rev": 4,
            "ops": [{"op": "set", "key": "OH2RDK-7", "value": STATION}, {"op": "del", "key": "OH2RDG"}],
        },
        {
            "type": "patch",
            "topic": "packets",
            "rev": 5,
            "ops": [{"op": "set", "key": "8", "value": PACKET}, {"op": "del", "key": "1"}],
        },
        {
            "type": "patch",
            "topic": "radios",
            "rev": 2,
            "ops": [
                {
                    "op": "set",
                    "key": "1",
                    "value": {
                        **RADIO,
                        "state": "waiting",
                        "problem": {"code": "radio.resource_held", "params": {"resource": "serial", "holder": "HF 2"}},
                    },
                }
            ],
        },
        {"type": "patch", "topic": "config", "rev": 1, "ops": [{"op": "replace", "value": CONFIG}]},
        {
            "type": "patch",
            "topic": "messages",
            "rev": 3,
            "ops": [
                {"op": "set", "key": "3", "value": {**MESSAGE_ROW, "state": "acked", "acked_at": NOW}},
                {"op": "del", "key": "1"},
            ],
        },
        {
            "type": "patch",
            "topic": "bulletins",
            "rev": 2,
            "ops": [
                {"op": "set", "key": "OH2XYZ/BLN3HAMS", "value": {**BULLETIN_ROW, "times_heard": 4}},
                {"op": "del", "key": "OH2ABC/BLN1"},
            ],
        },
        {
            "type": "patch",
            "topic": "own_objects",
            "rev": 2,
            "ops": [
                {"op": "set", "key": "LEADER", "value": {**OWN_OBJECT_ROW, "state": "killing", "sent": 0}},
                {"op": "del", "key": "MARK"},
            ],
        },
        {
            "type": "patch",
            "topic": "own_bulletins",
            "rev": 2,
            "ops": [
                {"op": "set", "key": "BLN3HAMS", "value": {**OWN_BULLETIN_ROW, "sent": 2, "next_at": None}},
                {"op": "del", "key": "BLN1"},
            ],
        },
        {
            "type": "patch",
            "topic": "station_prefs",
            "rev": 2,
            "ops": [
                {"op": "set", "key": "OH2RDG", "value": {"path": "OH2RCH-2,WIDE2-1", "rf_only": [], "alert": None}},
                {
                    "op": "set",
                    "key": "OH2XYZ",
                    "value": {
                        "path": "",
                        "rf_only": [1],
                        "alert": {"on_air": False, "within_km": None, "direct": True},
                    },
                },
                {"op": "del", "key": "OH2ABC"},
            ],
        },
        {
            "type": "patch",
            "topic": "station_keys",
            "rev": 2,
            "ops": [
                {"op": "set", "key": "OH2XYZ", "value": {"fingerprint": "0A0B 0C0D 0E0F 1011", "heard_at": NOW}},
                {"op": "del", "key": "OH2RDG"},
            ],
        },
    ],
}
DECODED = [
    {"type": "position", **POSITION},
    {"type": "message", "addressee": "OH2GBA", "text": "hello", "msg_id": "12", "ack_id": None, "rej_id": None},
    {
        "type": "object",
        "name": "STORM",
        "alive": True,
        "position": POSITION,
        "timestamp": "2026-10-21T12:00:00.000000Z",
    },
    {"type": "item", "name": "MARK", "alive": False, "position": POSITION},
    {"type": "status", "text": "on the air", "timestamp": None, "locator": None, "frequency": None},
    {"type": "status", "text": "my house", "timestamp": None, "locator": LOCATOR, "frequency": None},
    {"type": "status", "text": "Rescue net", "timestamp": None, "locator": None, "frequency": FREQUENCY},
    {"type": "telemetry", "sequence": 5, "analog": [199.0, 0.0, 255.0, 73.0, 123.0], "bits": "01101001", "comment": ""},
    {
        "type": "other",
        "kind": "weather",
        "text": "_10090000c000s000g000t050",
        "weather": {**WEATHER_FIELDS, "rain_counter": None, "raw": "c000s000g000t050"},
        "items": None,
        "timestamp": "2026-10-09T00:00:00.000000Z",
    },
    {"type": "other", "kind": "telemetry", "text": "T#005", "weather": None, "items": None, "timestamp": None},
    {
        "type": "other",
        "kind": "capabilities",
        "text": "<IGATE,MSG_CNT=2",
        "weather": None,
        "items": {"IGATE": "", "MSG_CNT": "2"},
        "timestamp": None,
    },
    {"type": "position", **POSITION, "weather": {**WEATHER_FIELDS, "rain_counter": 12, "raw": "107/001g001t050"}},
    {
        "type": "position",
        **POSITION,
        "extensions": EXTENSIONS,
        "timestamp": "2026-10-21T12:00:00.000000Z",
        "timestamp_local": True,
        "locator": LOCATOR,
        "mice_message": "en_route",
    },
    {"type": "position", **POSITION, "frequency": FREQUENCY, "storm": STORM, "sign": "55"},
    {"type": "undecoded", "code": "position", "text": "!60"},
]

COMMAND_EXAMPLES: dict[str, dict[str, Any]] = {
    "ping": {"cmd": "ping"},
    "status": {"cmd": "status"},
    "subscribe": {"cmd": "subscribe", "topics": ["packets", "radios"]},
    "unsubscribe": {"cmd": "unsubscribe", "topics": ["packets"]},
    "forget_station": {"cmd": "forget_station", "call": "OH2RDG"},
    "forget_all_stations": {"cmd": "forget_all_stations"},
    "list_ports": {"cmd": "list_ports", "radio": 2},
    "find_radio": {"cmd": "find_radio", "radio": 3},
    "find_radio_cancel": {"cmd": "find_radio_cancel", "radio": 3},
    "set_config": {"cmd": "set_config", "values": {"station/lat": "61.5"}},
    "beacon_now": {"cmd": "beacon_now"},
    "status_now": {"cmd": "status_now"},
    "send_message": {"cmd": "send_message", "to": "OH2RDG", "text": "hello", "radio": 2},
    "query": {"cmd": "query", "call": "OH2RDG", "kind": "status"},
    "qru_ask": {"cmd": "qru_ask", "text": "RP70 150", "rf_only": False, "radio": 2},
    "general_query": {"cmd": "general_query", "kind": "aprs", "rf_only": True},
    "message_retry": {"cmd": "message_retry", "id": 3},
    "message_cancel": {"cmd": "message_cancel", "id": 3},
    "message_send_now": {"cmd": "message_send_now", "id": 3},
    "message_delete": {"cmd": "message_delete", "id": 3},
    "conversation_delete": {"cmd": "conversation_delete", "call": "OH2RDG"},
    "overheard_delete": {"cmd": "overheard_delete", "from_call": "OH2AAA", "to_call": "OH2BBB"},
    "group_delete": {"cmd": "group_delete", "radio": 2},
    "messages_delete_all": {"cmd": "messages_delete_all"},
    "set_station_path": {"cmd": "set_station_path", "call": "OH2RDG", "path": "OH2RCH-2,WIDE2-1", "radio": 3},
    "clear_station_path": {"cmd": "clear_station_path", "call": "OH2RDG", "radio": 3},
    "set_station_rf_only": {"cmd": "set_station_rf_only", "call": "OH2RDG", "on": True, "radio": 2},
    "send_key": {"cmd": "send_key", "to": "OH2RDG"},
    "forget_station_key": {"cmd": "forget_station_key", "call": "OH2RDG"},
    "message_key_new": {"cmd": "message_key_new"},
    "set_station_alert": {
        "cmd": "set_station_alert",
        "call": "OH2RDG",
        "on_air": True,
        "within_km": 10,
        "direct": False,
    },
    "weather_series": {"cmd": "weather_series", "call": "OH2MUI", "hours": 24},
    "speed_series": {"cmd": "speed_series", "call": "OH2ZMA-9", "hours": 24},
    "signal_series": {"cmd": "signal_series", "call": "Q3TKU", "hours": 24},
    "station_traffic": {"cmd": "station_traffic", "call": "OH2RDK-7"},
    "packet_history": {"cmd": "packet_history", "hours": 24},
    "packet_stats": {"cmd": "packet_stats"},
    "position_history": {"cmd": "position_history", "hours": 3},
    "alert_test": {"cmd": "alert_test"},
    "popup_test": {"cmd": "popup_test"},
    "update_check": {"cmd": "update_check"},
    "release_notes": {"cmd": "release_notes", "version": "0.4.0", "since": "0.3.0"},
    "bulletin_delete": {"cmd": "bulletin_delete", "sender": "OH2XYZ", "slot": "BLN3HAMS"},
    "object_set": {
        "cmd": "object_set",
        "name": "LEADER",
        "kind": "object",
        "lat": 60,
        "lon": 25,
        "symbol_table": "/",
        "symbol_code": ">",
        "comment": "Rescue 1",
        "course_deg": 88,
        "speed_kmh": 67,
        "qru_group": "RP70",
        "on_request": True,
        "radios": [1, 3],
    },
    "object_kill": {"cmd": "object_kill", "name": "LEADER"},
    "object_pause": {"cmd": "object_pause", "name": "LEADER"},
    "object_resume": {"cmd": "object_resume", "name": "LEADER"},
    "bulletin_post": {
        "cmd": "bulletin_post",
        "kind": "group",
        "group": "HAMS",
        "text": "Net tonight at 20:00",
        "hours": 4,
    },
    "bulletin_unpost": {"cmd": "bulletin_unpost", "slot": "BLN3HAMS"},
    "layer_look": {"cmd": "layer_look", "layer": "ships", "on": True},
    "satellite_look": {"cmd": "satellite_look", "on": True, "cards": [25544]},
    "igate_look": {"cmd": "igate_look", "on": True},
    "doctor_run": {"cmd": "doctor_run"},
    "map_estimate": {"cmd": "map_estimate"},
    "map_fetch": {"cmd": "map_fetch"},
    "map_wanted": {"cmd": "map_wanted"},
    "map_cancel": {"cmd": "map_cancel"},
    "update_now": {"cmd": "update_now", "version": "0.7.0"},
    "update_cancel": {"cmd": "update_cancel"},
    "skeds_wanted": {"cmd": "skeds_wanted"},
    "sked_post": {
        "cmd": "sked_post",
        "from": "2026-11-14T18:00:00Z",
        "to": "2026-11-14T20:00:00Z",
        "dial": "7.0541 MHz USB",
        "note": "Mercury, 10 W",
    },
    "sked_delete": {"cmd": "sked_delete", "id": "7f3a9c21d4e0"},
    "sked_past_delete": {"cmd": "sked_past_delete", "ids": ["7f3a9c21d4e0", "0123456789ab"]},
    "chat_say": {"cmd": "chat_say", "text": "QRV on 7.0541 USB, anyone?"},
    "neo_say": {"cmd": "neo_say", "text": "How do I add a second radio?", "lang": "en", "page": {"build": "x"}},
    "neo_look": {"cmd": "neo_look"},
    "register": {"cmd": "register"},
    "registration_look": {"cmd": "registration_look"},
    "email_person_add": {"cmd": "email_person_add", "name": "john", "address": "john@example.org"},
    "email_person_remove": {"cmd": "email_person_remove", "name": "john"},
    "email_people_take": {
        "cmd": "email_people_take",
        "people": [{"name": "john", "address": "john@example.org", "added": True}],
    },
    "radio_add": {"cmd": "radio_add", "type": "kiss", "name": "Mobile"},
    "radio_remove": {"cmd": "radio_remove", "radio": 3},
    "radio_change": {
        "cmd": "radio_change",
        "radio": 3,
        "name": "Home",
        "type": "kenwood-d710",
        "enabled": False,
        "position": 2,
    },
    "radio_tune": {"cmd": "radio_tune", "radio": 2, "on": True},
    "radio_key_test": {"cmd": "radio_key_test", "radio": 2},
    "radio_scope": {"cmd": "radio_scope", "radio": 2, "on": False},
    "radio_level": {"cmd": "radio_level", "radio": 3, "on": True},
    "radio_dial": {"cmd": "radio_dial", "radio": 2, "hz": 14_107_000},
    "radio_rig_test": {"cmd": "radio_rig_test", "radio": 2},
    "rig_models": {"cmd": "rig_models"},
    "station_track": {"cmd": "station_track", "call": "OH2XYZ-9"},
    "station_radio": {"cmd": "station_radio", "call": "OH2GAX-2", "radio": 3},
    "frequencies": {"cmd": "frequencies"},
    "page_error": {
        "cmd": "page_error",
        "message": "x is undefined",
        "stack": "at render (Map.vue:10:5)",
        "source": "vue",
        "at": "2026-10-21T12:00:00Z",
        "build": "index-abc123.js",
    },
}


def test_every_message_type_has_examples_that_validate_and_every_example_is_of_a_type() -> None:
    assert set(MESSAGE_EXAMPLES) == MESSAGE_NAMES, "a new message needs an example here"
    for kind, examples in MESSAGE_EXAMPLES.items():
        for example in examples:
            message = MESSAGES.validate_json(json.dumps(example))
            assert message.type == kind
            assert json.loads(message.model_dump_json(exclude_unset=True)) == example, (
                "what is read is what was written"
            )


def test_the_values_of_the_examples_are_of_the_type_of_their_topic() -> None:
    for message in MESSAGE_EXAMPLES["state"]:
        TOPIC_VALUES[message["topic"]].validate_json(json.dumps(message["value"]))
    for message in MESSAGE_EXAMPLES["patch"]:
        for op in message["ops"]:
            if op["op"] == "replace":
                TOPIC_VALUES[message["topic"]].validate_json(json.dumps(op["value"]))
            elif op["op"] == "set":
                TOPIC_ITEMS[message["topic"]].validate_json(json.dumps(op["value"]))
    assert set(TOPIC_VALUES) == set(TOPIC_NAMES) and set(TOPIC_ITEMS) == {
        "radios",
        "stations",
        "packets",
        "messages",
        "bulletins",
        "station_prefs",
        "station_keys",
        "email_people",
        "own_objects",
        "own_bulletins",
        "chat_lines",
        "digi_log",
        "call_routes",
    }


def test_every_kind_of_decoded_packet_has_a_model_and_the_kinds_are_the_parsers() -> None:
    # A telemetry report is a packet of kind "other" with a type of its own
    assert sorted({d["type"] for d in DECODED} - {"telemetry"}, key=list(KINDS).index) == list(KINDS)
    for decoded in DECODED:
        row = PacketRow.model_validate_json(
            json.dumps(
                {**PACKET, "kind": "other" if decoded["type"] == "telemetry" else decoded["type"], "decoded": decoded}
            )
        )
        assert row.decoded.type == decoded["type"]
    with pytest.raises(ValidationError):
        PacketRow.model_validate_json(json.dumps({**PACKET, "decoded": {"type": "weather"}}))


@pytest.mark.parametrize("kind", sorted(MESSAGE_EXAMPLES))
def test_a_message_with_an_extra_field_or_a_missing_one_or_a_wrong_type_is_refused(kind: str) -> None:
    example = MESSAGE_EXAMPLES[kind][0]
    broken = [
        {**example, "surprise": 1},
        {k: v for k, v in example.items() if k != "type"},
        {**example, "type": "nonsense"},
    ]
    for field in example:
        if field != "type":
            # The value of a state is any: the topic's type checks it
            broken += [{k: v for k, v in example.items() if k != field}] + (
                [] if field == "value" else [{**example, field: {"a": [object]}}]
            )
    for message in broken:
        with pytest.raises((ValidationError, TypeError)):
            MESSAGES.validate_json(json.dumps(message, default=str))


def test_the_models_are_strict() -> None:
    for text in (
        '{"type": "pong", "now": 5}',
        '{"type": "status", "version": "1", "started_at": "2026-10-21T12:00:00Z", "packets": "5", "stations": 1, "call": "A", "lat": 0, "lon": 0}',
        '{"type": "status", "version": "1", "started_at": "2026-10-21T12:00:00Z", "packets": 5, "stations": 1, "call": "A", "lat": NaN, "lon": 0}',
    ):
        with pytest.raises(ValidationError):
            MESSAGES.validate_json(text)
    bad_station = {**STATION, "lat": "60.1"}
    with pytest.raises(ValidationError):
        StationRow.model_validate_json(json.dumps(bad_station))
    with pytest.raises(ValidationError):
        StationRow.model_validate_json(json.dumps({**STATION, "track": [[NOW, 60.1]]}))
    with pytest.raises(ValidationError):
        RadioRow.model_validate_json(json.dumps({**RADIO, "state": "asleep"}))
    with pytest.raises(ValidationError):
        RadioRow.model_validate_json(json.dumps({**RADIO, "lines": [{"at": NOW, "text": "x"}] * 101}))
    assert StationRow.model_validate_json(json.dumps({**STATION, "lat": None, "lon": None})).lat is None
    for digi in ("Wide", "fill-in", ""):
        with pytest.raises(ValidationError):
            StationRow.model_validate_json(json.dumps({**STATION, "digi": digi}))
    assert StationRow.model_validate_json(json.dumps({**STATION, "digi": None})).digi is None
    with pytest.raises(ValidationError):
        RadioRow.model_validate_json(json.dumps({**RADIO, "damaged": -1}))


def test_a_message_row_may_be_unconfirmed_and_a_station_pref_has_no_attempts_and_no_timeout() -> None:
    assert (
        MessageRow.model_validate_json(
            json.dumps({**MESSAGE_ROW, "state": "unconfirmed", "attempts": 2, "attempts_max": 2})
        ).state
        == "unconfirmed"
    )
    with pytest.raises(ValidationError):
        MessageRow.model_validate_json(json.dumps({**MESSAGE_ROW, "state": "unknown"}))
    assert (
        MessageRow.model_validate_json(
            json.dumps({**MESSAGE_ROW, "state": "failed", "attempts": 0, "failure": "too_long_for_radio"})
        ).failure
        == "too_long_for_radio"
    )
    with pytest.raises(ValidationError):
        MessageRow.model_validate_json(
            json.dumps({**MESSAGE_ROW, "state": "failed", "failure": "the message is too long"})
        )
    pref = {"path": None, "rf_only": [], "alert": None}
    assert not hasattr(StationPref.model_validate_json(json.dumps(pref)), "attempts")
    for extra in ({"attempts": 2}, {"hide_after_min": 90}):
        with pytest.raises(ValidationError):
            StationPref.model_validate_json(json.dumps({**pref, **extra}))
    with pytest.raises(ValidationError):
        StationPref.model_validate_json(json.dumps({"path": None}))
    for km in (0, 1001, 2.5):
        with pytest.raises(ValidationError):
            StationPref.model_validate_json(
                json.dumps({**pref, "alert": {"on_air": False, "within_km": km, "direct": False}})
            )


# ---- the commands --------------------------------------------------------------------------------


def test_every_command_has_an_example_that_round_trips() -> None:
    assert set(COMMAND_EXAMPLES) == COMMAND_NAMES, "a new command needs an example here"
    for name, example in COMMAND_EXAMPLES.items():
        command = COMMANDS.validate_python(example)
        # A field that may be left out, packet_history's call, is not added
        assert command.cmd == name and command.model_dump(mode="json", exclude_unset=True) == example
        again = COMMANDS.validate_json(command.model_dump_json())
        assert again == command


def test_the_firewall_of_windows_is_no_part_of_the_protocol_any_more() -> None:
    """The Mercury NeoAPRS ships binds the loopback on every system: no command asks for a firewall
    rule, no reason says the firewall stops the modem, and the modem's state has no word of it."""
    with pytest.raises(ValidationError):
        COMMANDS.validate_python({"cmd": "hf_allow_firewall"})
    assert "hf_allow_firewall" not in COMMAND_NAMES
    reasons = ModemState.model_json_schema()["properties"]
    assert set(reasons["reason"]["enum"]) == {
        "",
        "not_installed",
        "stopped",
        "network",
        "no_port",
        "not_started",
        "sound_card",
        "keying",
        "keying_in_use",
        "keying_missing",
        "ports_taken",
        "receive_stalled",
        "sound_card_in_use",
        "no_answer",
    }
    assert "lets_in" not in reasons and "allowing" not in reasons


@pytest.mark.parametrize("name", sorted(COMMAND_EXAMPLES))
def test_a_command_with_an_extra_field_or_a_missing_one_or_a_wrong_type_is_refused(name: str) -> None:
    example = COMMAND_EXAMPLES[name]
    model = next(t for t in COMMAND_TYPES if t.model_fields["cmd"].annotation.__args__[0] == name)  # type: ignore[union-attr]
    broken = [
        {**example, "surprise": 1},
        {k: v for k, v in example.items() if k != "cmd"},
        {**example, "cmd": "nonsense"},
    ]
    for field in example:
        if field == "cmd":
            continue
        # A wrong type: text for a number, a number for the rest
        broken += [{**example, field: "7" if isinstance(example[field], int) else 7}]
        without = {k: v for k, v in example.items() if k != field}
        # A field is told by its alias when it has one: `from` of a sked
        info = next(f for name, f in model.model_fields.items() if (f.alias or name) == field)
        if info.is_required():
            broken += [without]
        # A field the command may leave out, added after the command was out: packet_history's call,
        # qru_ask's rf_only, release_notes' since; a page of before means its default
        else:
            assert getattr(COMMANDS.validate_python(without), field) == info.get_default(call_default_factory=True)
    for command in broken:
        with pytest.raises(ValidationError):
            COMMANDS.validate_python(command)


def test_the_limits_of_the_commands() -> None:
    with pytest.raises(ValidationError):
        COMMANDS.validate_python({"cmd": "subscribe", "topics": ["x"] * 17})
    with pytest.raises(ValidationError):
        COMMANDS.validate_python({"cmd": "forget_station", "call": ""})
    with pytest.raises(ValidationError):
        COMMANDS.validate_python({"cmd": "set_config", "values": {"a": 1}})
    with pytest.raises(ValidationError):
        COMMANDS.validate_python({"cmd": "set_config", "values": {f"k{n}": "v" for n in range(65)}})
    for bad_id in (-1, "1", 1.5, True):
        with pytest.raises(ValidationError):
            COMMANDS.validate_python({"cmd": "set_config", "values": {}, "id": bad_id})
    assert COMMANDS.validate_python({"cmd": "set_config", "values": {}, "id": 4}).id == 4  # type: ignore[attr-defined]
    for bad in (
        {"cmd": "send_message", "to": "", "text": "x"},
        {"cmd": "send_message", "to": "X" * 65, "text": "x"},
        {"cmd": "send_message", "to": "OH2RDG", "text": "x" * 513},
        {"cmd": "query", "call": "", "kind": "status"},
        {"cmd": "query", "call": "OH2RDG", "kind": "all"},
        {"cmd": "query", "call": "OH2RDG"},
        {"cmd": "message_retry", "id": 0},
        {"cmd": "message_cancel", "id": -1},
        {"cmd": "message_delete", "id": 0},
        {"cmd": "conversation_delete", "call": ""},
        {"cmd": "set_station_path", "call": "", "path": ""},
        {"cmd": "set_station_path", "call": "X", "path": "W" * 257},
        {"cmd": "set_station_path", "call": "OH2RDG", "path": None},
        {"cmd": "clear_station_path", "call": ""},
        {"cmd": "set_station_timeout", "call": "OH2RDG", "minutes": 5},
        {"cmd": "clear_station_timeout", "call": "OH2RDG"},
        {"cmd": "set_station_attempts", "call": "EMAIL-2", "attempts": 2},
        {"cmd": "clear_station_attempts", "call": "EMAIL-2"},
        {"cmd": "set_station_rf_only", "call": "", "on": True},
        {"cmd": "set_station_rf_only", "call": "OH2RDG"},
        {"cmd": "set_station_rf_only", "call": "OH2RDG", "on": "yes"},
        {"cmd": "set_station_alert", "call": "OH2RDG", "on_air": True, "within_km": 0, "direct": False},
        {"cmd": "set_station_alert", "call": "OH2RDG", "on_air": True, "within_km": 1001, "direct": False},
        {"cmd": "set_station_alert", "call": "", "on_air": True, "within_km": None, "direct": False},
        {"cmd": "overheard_delete", "from_call": "", "to_call": "OH2BBB"},
        {"cmd": "overheard_delete", "from_call": "OH2AAA", "to_call": ""},
        {"cmd": "overheard_delete", "from_call": "OH2AAA"},
        {"cmd": "packet_history", "hours": 24, "call": ""},
        {"cmd": "packet_history", "hours": 24, "call": "X" * 65},
        {"cmd": "packet_history", "hours": 24, "call": 7},
        {"cmd": "station_traffic", "call": ""},
        {"cmd": "query", "call": "OH2RDG", "kind": "custom"},
        {"cmd": "query", "call": "OH2RDG", "kind": "status", "text": "?APRSS"},
    ):
        with pytest.raises(ValidationError):
            COMMANDS.validate_python(bad)
    assert COMMANDS.validate_python({"cmd": "send_message", "to": "OH2RDG", "text": ""}).text == "", (
        "an empty text is the daemon's to refuse, with a reason"
    )
    assert [
        COMMANDS.validate_python({"cmd": "packet_history", "hours": 24, **more}).call
        for more in ({}, {"call": None}, {"call": "OH2RDG"})
    ] == [None, None, "OH2RDG"], "the call of packet_history may be left out: every packet"


@pytest.mark.parametrize(
    "text", ["APRSH OH2GBA-15", "?", "  ?  ", "?" + "A" * 67, "?APRS{1", "?APRS|", "?APRS~", "?APRSÄ", "?APRS\tX"]
)
def test_a_custom_query_that_breaks_the_rule_is_refused(text: str) -> None:
    with pytest.raises(ValidationError):
        COMMANDS.validate_python({"cmd": "query", "call": "OH2RDG", "kind": "custom", "text": text})


@pytest.mark.parametrize(
    ("text", "sent"),
    [
        ("?APRSH OH2GBA-15", "?APRSH OH2GBA-15"),
        (" ?aprsh oh2gba-15 ", "?APRSH OH2GBA-15"),
        ("?ping?", "?PING?"),
        ("?" + "A" * 66, "?" + "A" * 66),
    ],
)
def test_a_custom_query_is_trimmed_and_upper_cased(text: str, sent: str) -> None:
    command = COMMANDS.validate_python({"cmd": "query", "call": "OH2RDG", "kind": "custom", "text": text})
    assert command.text == sent  # type: ignore[union-attr]


def test_every_command_has_exactly_one_handler_and_every_handler_a_command() -> None:
    assert set(dispatch.REGISTRY) == COMMAND_NAMES
    assert {h.model for h in dispatch.REGISTRY.values()} == set(COMMAND_TYPES)


def test_a_command_with_two_handlers_is_refused() -> None:
    registry: dict[str, dispatch.Handler] = {}

    async def one(ctx: dispatch.Ctx, cmd: Any) -> None: ...

    dispatch.command(COMMAND_TYPES[0], into=registry)(one)
    with pytest.raises(ValueError, match="two handlers"):
        dispatch.command(COMMAND_TYPES[0], into=registry)(one)
