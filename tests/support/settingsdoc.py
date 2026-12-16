"""The settings table and the list of fixed values in docs/manual/settings.md, made from
`neoaprs.config.SETTINGS`, the radio types' own fields and the program's constants.
Keys, defaults and numbers come from the code; the words are the `DESCRIPTIONS` below.
"""

import re

from neoaprs import TOCALL
from neoaprs import config as cfg
from neoaprs.cli.radiosettings import SHOWN_KEYS
from neoaprs.configstatus import MAX_STATUS
from neoaprs.direwolf import TX_GAIN_MAX_DB as DIREWOLF_GAIN_MAX, TX_GAIN_MIN_DB as DIREWOLF_GAIN_MIN
from neoaprs.layerthing import AIRCRAFT_PORTS, AIS_PORT, FINTRAFFIC_BOX
from neoaprs.message import EMAIL_ATTEMPTS, STATION_ATTEMPTS
from neoaprs.ownbulletin import DEFAULT_HOURS, MAX_POSTED, SENT_FOR
from neoaprs.pairsetting import PAIR_FIELDS, default_of, pair_key
from neoaprs.policy import GPS_STALE_SEC, INTERNET_KEEP_DAYS, LOG_KEEP_DAYS, TNC_CHECK_SEC
from neoaprs.radiotype import (
    FM_BEACON_MIN_MIN,
    FM_BEACON_JITTER_SEC,
    HF_BEACON_JITTER_SEC,
    HF_BEACON_MIN_MIN,
    HF_MAX_FRAME,
    LORA_BEACON_JITTER_SEC,
    LORA_BEACON_MIN_MIN,
)
from neoaprs.radiotype import KINDS
from neoaprs.radiotypes import TYPES, kind_fields
from neoaprs.services.beacon import FIRST_DELAY_SEC
from neoaprs.services.ownobjects import MAX_OBJECTS
from neoaprs.services.pace import SPACING_SEC
from neoaprs.services.updatecheck import EVERY_SEC as UPDATE_EVERY_SEC
from neoaprs.skeds import SKED_TOKEN
from neoaprs.smartbeacon import PRESETS
from neoaprs.timetable import MAX_ROWS as TIMETABLE_MAX
from neoaprs.tncprofile import PROFILES
from neoaprs.versions import NOT_COUNTED

BLOCK = re.compile(r"(<!-- doc-settings:(\w+)[^>\n]*-->\n)(.*?)(<!-- /doc-settings -->)", re.S)
# The settings the page does not show (ui/src/lib/settings.ts, NOT_ON_THE_PAGE: tests/test_docs.py
# holds the two lists together)
DB_ONLY = "`neoaprs db set` only"
DAEMON_MEMORY = "the daemon's own memory"
EMPTY = "empty"


def _numbers() -> dict[str, object]:
    """The `{name}` fields of the descriptions."""
    fields: dict[str, object] = {key.replace("/", "_"): f"{low} to {high}" for key, (low, high) in cfg.RANGES.items()}
    fields["direwolf_tx_gain_db"] = f"{DIREWOLF_GAIN_MIN} to {DIREWOLF_GAIN_MAX}"
    fields.update(
        comment=cfg.MAX_COMMENT,
        comment_phg=cfg.MAX_COMMENT_PHG,
        status=MAX_STATUS,
        beacon_min=cfg.MIN_BEACON_INTERVAL_MIN,
        hf_min=HF_BEACON_MIN_MIN,
        status_min=cfg.MIN_STATUS_INTERVAL_MIN,
        alert_command=cfg.MAX_ALERT_COMMAND,
        map_station_hours_choices=", ".join(str(h) for h in cfg.STATION_HOURS),
        ais_port=AIS_PORT,
        aircraft_ports=" and ".join(str(p) for p in AIRCRAFT_PORTS),
        fintraffic_box="{0:g} to {1:g} N, {2:g} to {3:g} E".format(*FINTRAFFIC_BOX),
        moving_presets="; ".join(
            f"`{name}` every {p.fast_sec:g} seconds from {p.fast_kmh:g} km/h, a turn of more than {p.turn_min_deg:g} degrees (at least {p.turn_min_sec:g} seconds after the last beacon)"
            for name, p in PRESETS.items()
        ),
        profiles=", ".join(f"`{p.key}`" for p in PROFILES),
        directions=" ".join(f"`{d}`" for d in cfg.ANTENNA_DIRECTIONS if d != "omni"),
        tocall=TOCALL,
        timetable_max=TIMETABLE_MAX,
    )
    return fields


# key: (where it is on the page, what it is). The order is the order of the table.
DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "station/call": (
        "My station tab, Station",
        "your call, with an SSID if any, as one text such as `OH2GBA-9` (the page has the call in its field and the SSID in a dropdown beside it, [beacon.md](beacon.md#the-call-and-its-ssid)). **While it is empty, `N0CALL`, `NOCALL`, `MYCALL` or not an amateur call (3 to 6 letters and digits with at least one of each), nothing at all is transmitted** ([start.md](start.md#the-setup-guide))",
    ),
    "station/transmit": (
        "Top right of the page, on every tab",
        "`false` is RX only (the switch at the top right reads RX only): nothing at all is transmitted (beacon, status, messages, acks, answers to queries, objects, bulletins, the digipeater) and every button that sends is off; messages being sent wait, with no attempt used up. One press switches RX only on; switching it off takes a second press. It takes effect at once on every open page ([beacon.md](beacon.md#rx-only)). A beacon that is off is not this",
    ),
    "email/radio": (
        "Email tab, the list beside Check email (while several radios that can send are on)",
        "the radio email goes out on, by its id as `neoaprs db radios` lists it: any radio that can send. Empty, or a radio that is off: the topmost radio that can send, by the order of the boxes. A radio that comes on beside the one a mail went on while none was chosen stores that one, so that the mail stays there; a radio removed takes its choice with it. With one radio that can send it is that one, whatever is stored ([email.md](email.md#which-radio))",
    ),
    "station/lat": (
        "My station tab, Location (Position: Fixed)",
        "where you are, decimal degrees, north positive (−90 to 90). The map opens here and distances are measured from here. The page shows it for a fixed station only; with a GPS chosen it stays stored and is used until the first fix. Empty with the longitude: no position, no beacon, no station of your own, and the map opens on the world",
    ),
    "station/lon": ("My station tab, Location (Position: Fixed)", "decimal degrees, east positive (−180 to 180)"),
    "station/symbol_table": (
        "My station tab, Station (the symbol)",
        "`/` is the primary table, `\\` the alternate one, `0`-`9` and `A`-`Z` an overlay on the alternate table",
    ),
    "station/symbol_code": (
        "My station tab, Station (the symbol)",
        "one printable character (`-` is a house, `>` a car)",
    ),
    "station/comment": (
        "My station tab, Beacon",
        "the comment of your position: printable ASCII without `|` and `~`, at most {comment} characters, {comment_phg} when the PHG extension is sent. A save that breaks it is refused with the reason",
    ),
    "station/status": (
        "My station tab, Status",
        "the text of a status of your own when the status source is the text: printable ASCII without `|` and `~`, at most {status} characters (the report always carries a time). Empty sends none ([beacon.md](beacon.md#the-status))",
    ),
    "beacon/interval_min": (
        "My station tab, Beacon",
        "minutes between your position packets: 0 is off, else {beacon_interval_min}. 0 switches the beacon off ([beacon.md](beacon.md#beacon-off)): no beacon and no status report, while messages, answers, objects, bulletins and the digipeater go on. The page offers Off and every 30 min, 60 min and 3 hours; a moving station (a GPS is chosen) is offered Off and On (SmartBeaconing), where any value but 0 is On and the value is not used, and On stores 30. A stored value below {beacon_min} is raised to {beacon_min}, with a line in the log (a stored 20 or 45 is shown as one more choice). On a Mercury radio, and on a packet radio on HF, an interval below {hf_min} is raised to {hf_min}, with a line in the log; a packet radio on VHF or UHF keeps the interval set: a frame on a channel that distant stations share is not sent often. The default is off so that an upgrade never starts to transmit",
    ),
    "status/source": (
        "My station tab, Status",
        "where the status comes from: `off`, `text` (`station/status`) or `rig` (`status/template` filled with the frequency and mode of each radio it goes on, as the radio's control reads them, else its `dial`). Empty: `text` while `station/status` is not empty, else `off`",
    ),
    "status/interval_min": (
        "My station tab, Status",
        "a status report goes out at most this often, whatever made it ({status_interval_min}). The page offers 30 min, 60 min and 2 hours. A stored value below {status_min} is raised to {status_min}, with a line in the log",
    ),
    "status/template": (
        "My station tab, Status",
        "the text of a status made from the radio. `{{freq}}` is `14.074 MHz` (megahertz with three decimals), `{{mode}}` is the mode as the radio's control names it (`USB`, `PKTUSB`, `FM` ...), `USB` for a radio without one; both are empty, and the spaces they leave folded, for a radio without a frequency. No other field in braces, printable ASCII without `|` and `~`, and at most {status} characters with the widest values (`1296.000 MHz`, `PKTUSB`)",
    ),
    "serial/last_port": (
        DAEMON_MEMORY,
        "the port the search found last time, tried first while radio 1's own port (`radio/1/port`) is empty. Written by the daemon, in radio 1's own row `radio/1/last_port`; the page shows it as `found: PORT` beside an automatic Port",
    ),
    "serial/pattern": (
        DB_ONLY,
        "the device files the search listens to (Linux only): shell globs (`*`, `?`, `[0-3]`), each an absolute path, separated by spaces. A device that several globs match keeps the name of the earliest glob, so a stable `by-id` name comes first. A change restarts the search, and **Find my radio** tries the same ports ([radio.md](radio.md#finding-the-radio))",
    ),
    "serial/skip": (
        DB_ONLY,
        "ports the search never opens, nor does **Find my radio**, separated by commas (`/dev/brainbox_2`, a rotator's adapter, say)",
    ),
    "web/network": (
        "Settings tab, Web page",
        "`true` lets other devices on the network open the page over https, on the port after `web/port`, with a certificate NeoAPRS makes itself; a device logs in with `web/key` first. It counts at once, with no restart ([network.md](network.md))",
    ),
    "web/key": (
        "Settings tab, Web page",
        "the access key a device on the network types to log in: three groups of four lowercase letters and digits without `0 1 i l o` (`k7m2-x9pq-4hrt`). Made by the daemon when `web/network` is first on; a key of your own is accepted in the same form. A new one logs every device out",
    ),
    "web/port": (
        DB_ONLY,
        "the port of the page, read at the daemon's start. A port that is in use moves the page to the first free one of the ten after it. 0 takes a free one at once",
    ),
    "web/allowed_hosts": (
        DB_ONLY,
        "names besides an IP address, `localhost` and the machine's own name (and `name.local`) that the page answers to, separated by commas",
    ),
    "web/proxy": (
        DB_ONLY,
        "`true` when a reverse proxy on this computer passes the page on: its `X-Forwarded-For` is the visitor's address and its `X-Forwarded-Proto` the scheme; while `false` a request through such a proxy is refused ([network.md](network.md#what-is-refused))",
    ),
    "messages/alert": (
        "Settings tab, Notifications (Notify me of: Messages)",
        "whether a message to you, and a reply of Neo, tells you ([notifications.md](notifications.md))",
    ),
    "messages/chat_alert": (
        "Settings tab, Notifications (Notify me of: Chats)",
        "whether a new line of someone else in a chat tells you, Sked and the CQ chat of each radio, once for the lines that came together ([notifications.md](notifications.md))",
    ),
    "messages/alert_popup": (
        "Settings tab, Notifications (Notification, on the NeoAPRS computer)",
        "whether NeoAPRS shows its own silent pop-up on this computer for what tells you; there is no such row where the computer has no desktop, and on a Mac ([notifications.md](notifications.md))",
    ),
    "messages/alert_command_on": (
        "Settings tab, Notifications (Command, on the NeoAPRS computer)",
        "whether `messages/alert_command` is run for what tells you",
    ),
    "messages/alert_command": (
        "Settings tab, Notifications (Command, on the NeoAPRS computer)",
        "the shell line that is run (at most {alert_command} characters; empty runs nothing). It is empty by default",
    ),
    "map/radius_km": (
        "Settings tab, Map (Radius)",
        "the detailed base map covers a square this far from your position in every direction ({map_radius_km} km). Read when the map is made ([page.md](page.md#the-base-map))",
    ),
    "map/maxzoom": (
        DB_ONLY,
        "the deepest zoom the detailed map has tiles for ({map_maxzoom}): 10 shows towns, 12 streets, 14 houses. The page's Download map uses the stored value",
    ),
    "map/station_hours": (
        "Stations tab, On map for",
        "how many hours after its last position a station stays on the map: {map_station_hours_choices}. The same for every station, in every browser; your own station and objects never leave. The Stations table keeps a station that has left the map, dim",
    ),
    "map/source": (
        DB_ONLY,
        "where the map is cut from: empty is the latest daily build of build.protomaps.com; or a web address (`https://...`) or the path of a PMTiles file, such as a planet file of your own",
    ),
    "map/aircraft": (
        "Settings tab, Map, Aircraft (Source)",
        "where the map's aircraft come from: `none` (no aircraft on the map), `adsbfi` or `adsblol` (a service on the internet, asked for the map's circle round your position while a page shows the aircraft), `radarcape` (your own jetvision Radarcape, `map/aircraft_host`) or `receiver` (your own ADS-B receiver whose `aircraft.json` tar1090, dump1090 or readsb serves, `map/aircraft_host`). While it is not `none` the map's Layers box has the row Aircraft",
    ),
    "map/aircraft_host": (
        "Settings tab, Map, Aircraft (Receiver's address, with Radarcape or My own receiver)",
        "your own aircraft receiver: a name or address (`192.168.1.20`, `pi.local`, `[fe80::1]`), the same with `:port`, or a whole `http://` or `https://` address, which is used as typed. With `receiver` a name is looked for on ports {aircraft_ports} where tar1090, dump1090 and SkyAware keep their aircraft, and empty is this computer; with `radarcape` the Radarcape's own list of aircraft is asked at that name (port 80 unless one is given), and empty asks nothing",
    ),
    "map/ships": (
        "Settings tab, Map, Ships (Source)",
        "where the map's ships come from: `none` (no ships on the map), `fintraffic` (Fintraffic's AIS feed, offered where the map's circle reaches its waters, {fintraffic_box}), `openwaters` (Open Waters AIS, offered everywhere, with no key or account), or `receiver` (your own AIS receiver, `map/ships_host`). A stored `fintraffic` that the station is not offered counts as `none`",
    ),
    "map/ships_host": (
        "Settings tab, Map, Ships (Receiver's address, with My own receiver)",
        "your own AIS receiver: `host` or `host:port` of the TCP server that sends its AIS sentences (port {ais_port} when none is given); empty is this computer. The daemon connects to it, while `map/ships` is `receiver`, and listens on no port of its own",
    ),
    "update/url": (
        DB_ONLY,
        "the address of the version page that the update check asks every six hours (`http` or `https`; [install.md](install.md#the-update-check))",
    ),
    "update/server": (
        "Settings tab, Update check (Connect to the NeoAPRS server)",
        "`false`: nothing is asked of or sent to the project's server: no update check or release notes, no Sked and its test board, no Neo, no suggested HF frequencies, no new satellites file. The page then offers neither Sked nor Neo and gives neo@oh2gba.eu for help",
    ),
    "igate/enabled": (
        "Settings tab, Internet (APRS-IS), Show Internet stations",
        "`true` shows the stations that APRS-IS has within `map/radius_km` of your position, marked as heard over the internet; nothing from the internet ever goes on the air ([igate.md](igate.md#show-internet-stations))",
    ),
    "igate/gate": (
        "Settings tab, Internet (APRS-IS), Send what I hear",
        "`true` puts what every radio hears on APRS-IS, by the iGate's rules, with the passcode worked out from `station/call`; without `igate/enabled` no station of the internet is asked for or kept ([igate.md](igate.md#send-what-i-hear))",
    ),
    "igate/show_gated": (
        "Settings tab, Internet (APRS-IS), Show Internet packets heard by radio",
        "`false` leaves out what an iGate put on the air from the internet (third-party packets) everywhere the page shows packets and stations, but a message or ack to your call; nothing is deleted ([igate.md](igate.md#show-internet-packets-heard-by-radio))",
    ),
    "igate/filter": (
        "Settings tab, Internet (APRS-IS), Filter",
        "the whole APRS-IS filter, as written in the window the Filter row opens ([igate.md](igate.md#the-filter)). Empty (**Default** in the window) is ours, the circle of `map/radius_km` round your position, which follows both; anything else is sent to the server as written, in place of ours, while `igate/enabled` is on. One line of printable ASCII, at most 500 characters",
    ),
    "igate/server": (
        DB_ONLY,
        "`host:port` of the APRS-IS server the two ticks of Internet (APRS-IS) log in to. The default `rotate.aprs2.net:14580` is the round-robin name of the volunteer servers and the port of the filtered feed; empty leaves it waiting ([igate.md](igate.md#the-server))",
    ),
    "igate/password": (
        DB_ONLY,
        "an APRS-IS passcode, digits 0 to 32767, used by Send what I hear in place of the one worked out from `station/call` ([igate.md](igate.md#advanced-a-passcode-set-by-hand)). `-1` is refused; empty is the one of the call. A secret",
    ),
    "gps/source": (
        "My station tab, Station (Position)",
        "where your position comes from, and so whether you are a fixed or a moving station. `off` (**Fixed** on the page) is a fixed station at your location: the beacon goes every `beacon/interval_min` and can carry the PHG extension. `gpsd` (a gpsd daemon, at `gps/host`) or `serial` (the NMEA sentences of a receiver on `gps/device`) makes the beacon a moving station's: it follows the GPS (position, course, speed and altitude) and goes when SmartBeaconing says, not every `beacon/interval_min` (which is then only On or Off: 0 is off), with no PHG, and the {beacon_min}-minute floor of the fixed beacon does not apply. With no fresh GPS fix nothing is sent at all, and never your home position ([beacon.md](beacon.md#mobile-operation)). Without `gps/host` (for `gpsd`) or `gps/device` (for `serial`) the GPS waits and says so, and nothing is opened",
    ),
    "gps/host": (
        "My station tab, Station (Position)",
        "`host:port` of the gpsd that `gpsd` reads (gpsd's own port is 2947)",
    ),
    "gps/device": (
        "My station tab, Station (Position)",
        "the serial port of the GPS receiver for `serial`, such as `/dev/ttyUSB1` or `COM4`, or `socket://host:port` for a receiver behind a TCP serial server. Keep it apart from the radio's port (`radio/<id>/port`)",
    ),
    "gps/baud": (
        "My station tab, Station (Position)",
        "the receiver's speed on `gps/device` ({gps_baud}); NMEA 0183 is 4800, and many USB receivers speak 9600",
    ),
    "beacon/travel": (
        "My station tab, Beacon (Travelling)",
        "how you travel while the beacon follows the GPS: `car`, `bicycle`, `foot` or `boat`. It decides when SmartBeaconing beacons: {moving_presets}. Below the slow speed a station counts as standing still, so there is a beacon only every 30 minutes and no turn is beaconed. The car's numbers are Dire Wolf's; the others are NeoAPRS's own choice",
    ),
    "units/non_metric": (
        "Settings tab, at the top (Non-metric units)",
        "whether every page of the station shows distances in miles (short ones in feet), heights in feet, speeds in mph, temperatures in °F, pressure in inHg and rain and snow in inches; aircraft in feet and knots, ships in knots. What you type stays metric, and nothing sent on the air changes",
    ),
    "units/utc": (
        "Settings tab, at the top (Use UTC)",
        "whether every page of the station shows its times in UTC; `false` shows each in the time of the device the page is on. What the station sends and keeps stays in UTC",
    ),
}


def _default(key: str) -> str:
    text = cfg.Config().to_data()[key]
    return f"`{text}`" if text else EMPTY


def _row(*cells: object) -> str:
    return "| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |"


def _table(head: tuple[str, ...], rows: list[tuple[object, ...]]) -> str:
    return "\n".join([_row(*head), _row(*["---"] * len(head)), *[_row(*r) for r in rows]]) + "\n"


def own_keys() -> list[str]:
    """Every key of a radio's own settings that some type has, in the order of the kinds and their
    fields."""
    return list(dict.fromkeys(f.key for kind in KINDS for f in kind_fields(kind)))


def undescribed() -> list[str]:
    """The settings of the code that DESCRIPTIONS lacks, and the keys it describes that are gone;
    the same for the radios' own settings and RADIO_DESCRIPTIONS, and the pairs' and
    PAIR_DESCRIPTIONS."""
    return (
        [k for k in SHOWN_KEYS if k not in DESCRIPTIONS]
        + [f"{k} (gone)" for k in DESCRIPTIONS if k not in SHOWN_KEYS]
        + [f"radio/<id>/{k}" for k in own_keys() if k not in RADIO_DESCRIPTIONS]
        + [f"radio/<id>/{k} (gone)" for k in RADIO_DESCRIPTIONS if k not in own_keys()]
        + [f"pair/<a>/<b>/{k}" for k in PAIR_FIELDS if k not in PAIR_DESCRIPTIONS]
        + [f"pair/<a>/<b>/{k} (gone)" for k in PAIR_DESCRIPTIONS if k not in PAIR_FIELDS]
    )


def settings() -> str:
    fields = _numbers()
    rows: list[tuple[object, ...]] = []
    for key, (where, text) in DESCRIPTIONS.items():
        if key in cfg.BY_KEY:
            rows.append((f"`{key}`", _default(key), where, text.format(**fields)))
    return _table(("key", "default", "where", "what it is"), rows)


def _choices(hours: tuple[int, ...], unit: int = 1) -> str:
    *most, last = (h // unit for h in hours)
    return f"{', '.join(map(str, most))} or {last}"


def fixed() -> str:
    """Numbers the program decides, with no setting."""
    updates = int(UPDATE_EVERY_SEC // 3600)
    items = [
        f"Packets, weather observations and stations are kept {LOG_KEEP_DAYS} days (packets from the internet {INTERNET_KEEP_DAYS} days) and cleaned up at start and every 6 hours. Messages and bulletins are kept until you delete them.",
        f"The keep-alive asks a TNC that can be asked after {TNC_CHECK_SEC // 60} minutes of silence on the line (and a random minute or two more).",
        f"A message to a station is sent {STATION_ATTEMPTS} times, and one to the email gateway {EMAIL_ATTEMPTS} times, before it has failed or is unconfirmed.",
        f"Your own frames go out at least {int(SPACING_SEC)} seconds apart, except acks, answers to queries and digipeated packets.",
        f"The first beacon goes out {int(FIRST_DELAY_SEC)} seconds after the daemon starts.",
        f"Every frame you send has the tocall `{TOCALL}`. The beacon of a station that stays is the plain uncompressed position; a moving station's (`gps/source` is not `off`) is a compressed one, with the altitude in its comment.",
        f"A GPS fix older than {GPS_STALE_SEC} seconds is not used: a moving station sends no beacon on it, and never the home position instead.",
        f"At most {MAX_OBJECTS} objects and items, and {MAX_POSTED} bulletins, of your own at once. A bulletin is sent for {_choices(SENT_FOR['bulletin'])} hours and an announcement for {_choices(SENT_FOR['announcement'], 24)} days, as chosen under Sent for ({DEFAULT_HOURS['bulletin']} hours and {DEFAULT_HOURS['announcement'] // 24} days until you choose).",
        f"The update check asks the version page every {updates} hours.",
        f"A beacon interval below a radio's floor is raised to it: {HF_BEACON_MIN_MIN} minutes on a Mercury radio and on a packet radio on HF, {LORA_BEACON_MIN_MIN} on a LoRa radio, {FM_BEACON_MIN_MIN} on a packet radio on VHF or UHF. Everything a radio sends by the clock waits a random extra time first (up to {HF_BEACON_JITTER_SEC} seconds on a Mercury radio and on a packet radio on HF, {LORA_BEACON_JITTER_SEC} on LoRa, {FM_BEACON_JITTER_SEC} on VHF or UHF), so that stations started together do not key up together.",
        f"A frame on a Mercury radio is at most {HF_MAX_FRAME} bytes, addresses included. A beacon's comment is cut to fit, and the longest message always fits.",
    ]
    return "\n".join(f"- {item}" for item in items) + "\n"


# A radio's own state rows, `radio/<id>/<name>` (config.RADIO_STATE)
RADIO_STATE_WORDS = {
    "beacon_last_sent_at": "when the radio's beacon last went out, so that a restart waits out the rest of the interval",
    "status_last_sent_at": "when the status report last went out on the radio, so that a restart waits out the rest of its interval there",
    "last_port": "the port radio 1's search found (only radio 1 remembers one), which `serial/last_port` reads",
    "dial_read": "the last frequency the radio's control read, in Hz, which the radio shows (muted) after a restart until its control answers",
}
STATE_WORDS = {
    cfg.STATUS_SENT: "when the status report last went out",
    cfg.STATUS_TEXT: "the text of that status report, which ?APRSS answers with and the page shows",
    cfg.MAP_AUTO: "whether the detailed map that was begun by itself is still owed (`wanted`) or settled (`done`)",
    cfg.MESSAGE_RADIOS: "the radio the operator chose for messages to a station, by call and the radio's number, while several radios that can send are on",
    cfg.NEW_OBJECTS: "the radios of the object saved last with radios of its own (`1,3`), which a new object starts with",
    cfg.NEW_BULLETINS: "the radios of the bulletin posted last with radios of its own, which a new bulletin starts with",
    cfg.LAST_MESSAGE_ID: "the id of the message sent last, so that the next one continues from it after a restart",
    cfg.NEW_BULLETIN_HOURS: "how long the post of each kind posted last is sent for, in hours, which a new post of that kind starts with",
    cfg.INSTALL_ID: "the random number of this installation that the update check sends",
    NOT_COUNTED: "`true` when the update check is to send the number 0 in place of this installation's own, so that the project does not count this run (a test machine; a run from the source tree does it by itself); set with `neoaprs db set update/not_counted true`, never shown on the page",
    SKED_TOKEN: "the secret of this installation that goes with each line it says in Sked, by which the server tells its lines from those of others; never shown in the log or the support bundle",
}


def state() -> str:
    """The rows the daemon keeps that are not settings: each radio's (`neoaprs.config.RADIO_STATE`),
    then the station's (`STATE_KEYS`, the update check's number and its switch, and the sked token).
    """
    radio = [f"- `radio/<id>/{name}`: {RADIO_STATE_WORDS[name]}." for name in cfg.RADIO_STATE]
    return (
        "\n".join(
            [
                *radio,
                *(
                    f"- `{key}`: {STATE_WORDS[key]}."
                    for key in (*cfg.STATE_KEYS, cfg.INSTALL_ID, NOT_COUNTED, SKED_TOKEN)
                ),
            ]
        )
        + "\n"
    )


# a radio's own setting, `radio/<id>/<key>`: (where it is on the page, what it is). The order is the
# order of the table.
RADIO_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "port": (
        "Settings tab, Radio (Port)",
        "the radio's port: a serial port such as `/dev/ttyUSB0` or `COM3`, `socket://host:port` (KISS over TCP, with every type), `bt://AA:BB:CC:DD:EE:FF` (Linux, a paired Bluetooth device) or `ble://AA:BB:CC:DD:EE:FF` (a Bluetooth LE KISS TNC, with the extra `ble` installed). Empty: the port the search found last for radio 1 (`serial/last_port`), else on Linux the ports of `serial/pattern` are listened to for the radio ([radio.md](radio.md#the-port))",
    ),
    "baud": (
        "Settings tab, Radio (Speed)",
        "the speed of its serial line, 8N1 ({serial_baud}); empty: the type's own, 9600 for every serial type. A TCP or Bluetooth port has none",
    ),
    "tcp_host": (
        "Settings tab, Radio (Address)",
        "where a `kiss-tcp` radio connects while its port is empty; a `mercury-own` radio's Mercury, this computer by default; a `lora-tcp` radio's is empty until the board's address is typed, and nothing is opened meanwhile",
    ),
    "tcp_port": (
        "Settings tab, Radio (Port)",
        "the KISS port there ({tcp_port}): Direwolf 8001, UZ7HO SoundModem and QtSoundModem 8100; a `mercury-own` radio's Mercury 8100 by default, its control port the one 200 above",
    ),
    "on_hf": (
        "Settings tab, Radio (Add radio and Radio type, under Packet, HF)",
        "`true`: the TNC is on an HF radio, chosen with its type under Packet, HF, and the radio is held as a Mercury radio is: the beacon every {hf_min} minutes at the most often, a random pause of up to 5 minutes before what goes by the clock, a pause before each retry of a message; its digipeater is on or off (fill-in), and it has no SmartBeaconing ([radio.md](radio.md#a-tnc-on-a-serial-port)). `false` by default",
    ),
    "beacon": (
        "My station tab, Beacon (Send on)",
        "`true`: the station's beacon goes out on this radio. With one radio that can send, on that one whatever this says; with several, on those ticked, and on none while none that is on is",
    ),
    "status": (
        "My station tab, Status (Send on)",
        "`true`: the status report goes out on this radio. With one radio that can send, on that one whatever this says; with several, on those ticked, and on none while none that is on is",
    ),
    "ask": (
        DB_ONLY,
        "`true`: Ask around sends its query on this radio when the command names none; the page names the radio chosen in the Nearby tab, Ask around. Read as `radio/<id>/status` is",
    ),
    "local_info": (
        "Objects tab, Local info (Send on)",
        "`true`: Local info's Ask sends its request on this radio. Read as `radio/<id>/status` is",
    ),
    "power_w": (
        "My station tab, Beacon, Antenna",
        "the power of this radio's transmitter in watts ({beacon_power_w}) for the PHG extension of its beacon. Empty sends no PHG ([beacon.md](beacon.md#power-height-and-gain-phg)). Any radio with a power, on or off, holds the comment to 36 characters. Where one power was the station's (`beacon/power_w`), an update gives it to every radio",
    ),
    "antenna_height_m": (
        "My station tab, Beacon, Antenna",
        "the height of this radio's antenna above average terrain in metres ({beacon_antenna_height_m}), for PHG",
    ),
    "antenna_gain_db": (
        "My station tab, Beacon, Antenna",
        "its gain in dBi ({beacon_antenna_gain_db}), for PHG",
    ),
    "antenna_direction": (
        "My station tab, Beacon, Antenna",
        "`omni` or the point of the compass it favours ({directions}), for PHG",
    ),
    "path": (
        "Settings tab, Radio (Path)",
        "the digipeaters of what this radio sends to no station in particular (the beacon, the status, our objects, Ask around, Local info), and of a message to a station with no path of its own: up to 8 calls separated by commas, each a call with an optional SSID. Empty is the Default: `WIDE2-2` on a Packet radio, whatever the symbol; `WIDE1-1` on a Mercury radio, on a LoRa radio (the path of the LoRa networks) and on Packet on HF. `DIRECT` is no digipeaters at all. What no longer fits a Mercury or LoRa frame with the path is cut from the end of its comment or text",
    ),
    "digipeat": (
        "Repeating tab, Digipeater",
        "what this radio's digipeater repeats: `off` nothing (Disabled), `fillin` a packet that asks for `WIDE1-1` or for our call (Fill-in), `wide` a `WIDEn-N` too (Wide). Wide is only for Packet at 1200 baud; on Mercury, LoRa and Packet on HF the digipeater is on (`fillin`) or off, and a `wide` stored there repeats as `fillin` ([repeating.md](repeating.md#the-digipeater))",
    ),
    "sound_card": (
        "Settings tab, Radio (Sound card)",
        "the sound card of the radio's modem (the Mercury modem, Direwolf), as the list offers it (an id such as `plughw:1,0` on Linux, the device's name on Windows); one card is one radio's. The page stores the daemon's proposal here when it is empty (the one USB sound card that is both playback and capture, else the system's default device) and never offers the empty choice; a radio that has it empty runs on the daemon's own choice ([radio.md](radio.md#the-mercury-modem))",
    ),
    "rig": (
        "Settings tab, Radio (Radio control)",
        "the radio's control, which reads the radio's frequency and mode and may key it: empty for none; `hamlib:<model>` (a radio model of the list, by its number: NeoAPRS runs the rigctld it carries for it on `rig_port`); or `rigctld` or `flrig`, a program you run yourself, this computer on its usual port (4532, 12345) or `rigctld:HOST:PORT`. A change restarts the radio. Two radios never have one rigctld or flrig",
    ),
    "rig_port": (
        "Settings tab, Radio (CAT port)",
        "the serial port of the radio's CAT, as the list offers it (`/dev/ttyUSB0`, `COM4`); set only with a radio model as the control, and kept when the control changes (it holds its device only while a model is the control). It is one radio's, and no keying line of that radio may be on it. A change restarts the radio",
    ),
    "rig_speed": (
        "Settings tab, Radio (Speed)",
        "the speed of the CAT port in baud, one of the standard rates within the model's own; empty: the model's default. A change of the control clears a speed the new model does not take. A change restarts the radio",
    ),
    "keying": (
        "Settings tab, Radio (Keying)",
        "how the radio is keyed: `vox` (the radio keys itself: VOX, or its own data mode), `cm108` (the GPIO pin of a CM108 sound chip), `rts:PORT` or `dtr:PORT` (that line of the serial port named, `rts:/dev/ttyUSB0`, `dtr:COM3`: a DigiRig and most interfaces; never the radio's own CAT port), or by the radio's control: `rig` (its own commands; not for a model that cannot be keyed so), `rig:rts` or `rig:dtr` (that line of the CAT port, with a radio model only; `rig:rts` not for a model whose CAT port has a hardware handshake). The modem keys nothing itself when the control keys; a control set to none clears a keying by it. The page stores the daemon's proposal here when it is empty (RTS of the one USB serial port of a radio or an interface when the sound card is a USB one, else VOX) and never offers the empty choice; a radio that has it empty runs on the daemon's own choice",
    ),
    "tx_gain_db": (
        "Settings tab, Radio (Transmit level)",
        "the transmit gain of the radio's modem in dB (Mercury {mercury_tx_gain_db}, Direwolf {direwolf_tx_gain_db}; `0`: the modem's own level, a Mercury frame peaks at -6 dBFS). Set with the - and + beside Tune; it is sent to the running modem at once (Direwolf starts its program again with it) and written to the modem's configuration at every start, and the tune tone follows it, so that the radio's ALC on the tone moves as it will on a frame. Where the sound card has a playback level of its own and this is `0`, the row's slider sets that one instead (`tx_card`); a gain off `0` keeps the - and + and the card's playback level is left as it is",
    ),
    "tx_card": (
        "Settings tab, Radio (Transmit level)",
        "the sound card's own playback level in percent, 0 to 100 (on Linux its ALSA Master, Speaker or PCM control, on Windows the playing device's volume; not on macOS). Empty: never set, the card stays as the system has it. Set with the slider of the Transmit level row, which is there only where the card has such a control and the transmit gain is `0`; it is set on the card at once, without a restart, and put back on it at every start of the radio's modem while the gain is `0`",
    ),
    "rx_card": (
        "Settings tab, Radio (Receive level)",
        "the sound card's own capture level in percent, 0 to 100 (its ALSA Capture or Mic control, the recording device's volume on Windows). Empty: never set. Set with the slider of the Receive level row, beside the bar, which is there only where the card has such a control; set and put back as `tx_card`. A switch of the card (its Auto Gain Control, a mute) is never touched",
    ),
    "psk_report": (
        "Settings tab, Radio (PSK Reporter: Enable)",
        "`true`: every station this radio hears directly (no digipeater between, not passed on from the internet) is reported to pskreporter.info, where it shows on the map under the mode NEOAPRS, once every five minutes at most, on the frequency the radio was on when it heard the station, and only while the radio has a frequency (its control's reading, else `dial`) and the station has a position ([radio.md](radio.md#psk-reporter))",
    ),
    "dial": (
        "the radio's mark in the top bar; Settings tab, Radio (PSK Reporter: Frequency)",
        "the frequency last chosen for the radio, in Hz (`14107000`), a whole number from 1 up; empty: none chosen. With a radio's control the frequency the radio reports is the one in force, and a choice is sent to the radio; without one it is the radio's frequency for PSK Reporter and the status. A change restarts nothing",
    ),
    "rig_mode": (
        "Settings tab, Radio (Mode)",
        "the mode the radio's control sets after each frequency chosen, the frequency the radio is on too: `USB`, `PKTUSB`, `LSB`, `PKTLSB`, `FM` or `PKTFM` (Hamlib's names; flrig is given the radio's own, such as `DATA-U` or `USB-D`); empty: the radio's mode is left alone. A mode the radio refuses leaves the frequency chosen. A control set to none clears it. A change restarts nothing ([radio-control.md](radio-control.md#the-mode))",
    ),
    "timetable": (
        "Settings tab, Radio (Timetable)",
        "the frequencies the radio's control sets by the time of day: up to {timetable_max} rows `HH:MM=HZ` in UTC, parted by commas, each time once (`06:00=7041000,18:00=3585000`); a row holds from its time until the next row's, around midnight. Empty: none. While `timetable_on` is `true` the radio is set to a row's frequency when the row begins, at the start, when the timetable is ticked again or changed and after a test of ours on the board of Sked, never while the radio sends or such a test runs; a dial turned meanwhile is left alone. The page shows and takes the times by `units/utc`. A change restarts nothing ([radio-control.md](radio-control.md#the-timetable))",
    ),
    "timetable_on": (
        "the radio's mark in the top bar (Timetable)",
        "`true`: the radio follows its timetable. A frequency chosen in the radio's menu makes it `false`, but while a test of ours on the board of Sked runs; Timetable in the menu makes it `true` again. A change restarts nothing",
    ),
}


# a pair of radios' setting, `pair/<a>/<b>/<field>` (neoaprs/pairsetting.py): (where it is on the
# page, what it is). The order is the order of the table.
PAIR_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "enabled": (
        "Repeating tab, Gateway (Radios: the two lists)",
        "`true`: radio a and radio b are the station's gateway: a packet heard on either with the station's call, SSID and all, among the hops of its path not yet used is sent once on the other radio, with the call and the hops before it marked used; a message, an ack or a query to the station is its own and never passed ([repeating.md](repeating.md#gateways)). A station has one gateway: choosing another switches this one off. `false` by default. Set in the Repeating tab only",
    ),
}


def radios() -> str:
    """The types of radio with their own settings, then the own settings (`radio/<id>/<key>`) with
    their defaults and the types that have each, then the settings of a pair of radios
    (`pair/<a>/<b>/<field>`, a below b by id)."""
    fields = _numbers()
    types: list[tuple[object, ...]] = [
        (f"`{t.key}`", t.kind, t.name, ", ".join(f"`{f.key}`" for f in t.fields) or "none") for t in TYPES
    ]
    own: list[tuple[object, ...]] = []
    for key in RADIO_DESCRIPTIONS:
        having = [t for t in TYPES if any(f.key == key for f in t.fields)]
        default = next(f.default for t in having for f in t.fields if f.key == key) if having else ""
        where, text = RADIO_DESCRIPTIONS[key]
        own.append(
            (
                f"`radio/<id>/{key}`",
                f"`{default}`" if default else EMPTY,
                ", ".join(f"`{t.key}`" for t in having) or "none",
                where,
                text.format(**fields),
            )
        )
    pairs: list[tuple[object, ...]] = [
        (
            f"`pair/<a>/<b>/{key}`",
            f"`{default}`" if (default := default_of(pair_key(1, 2, key))) else EMPTY,
            *PAIR_DESCRIPTIONS[key],
        )
        for key in PAIR_DESCRIPTIONS
    ]
    return (
        _table(("type", "kind", "what it is", "its own settings"), types)
        + "\n"
        + _table(("key", "default", "types", "where", "what it is"), own)
        + "\n"
        + _table(("key", "default", "where", "what it is"), pairs)
    )


MAKERS = {"settings": settings, "fixed": fixed, "state": state, "radios": radios}
# Blocks the document need not have yet (a new block that lands before the document has it)
PENDING: frozenset[str] = frozenset()


def blocks_of(text: str) -> dict[str, str]:
    return {m.group(2): m.group(3) for m in BLOCK.finditer(text)}


def stale_blocks(text: str) -> list[str]:
    """The blocks the text lacks or whose content is not what the code says now."""
    found = blocks_of(text)
    return [
        name for name, make in MAKERS.items() if found.get(name) != make() and (name in found or name not in PENDING)
    ]


def refreshed(text: str) -> str:
    """The text with every block made again."""

    def one(m: re.Match[str]) -> str:
        return m.group(1) + MAKERS[m.group(2)]() + m.group(4)

    return BLOCK.sub(one, text)
