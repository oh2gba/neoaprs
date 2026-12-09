"""Tests for the layer rules: who may import whom, checked on every file of neoaprs/ (see
docs/ARCHITECTURE.md), and the table of modules that start programs or open ports.

    foundation   clock signal kiss ax25 packet ...    pure; imports foundation only
    domain       config stationbook                   pure; imports foundation and domain
    adapters     source tasks serialport tnc          the outside world; imports foundation, domain
    persistence  store migrations db packetlog ...    the database file, on the database thread
    services     neoaprs/services/                    stateful parts; built by neoaprs/app.py only
    app          controller app wiring                the composition root
    delivery     neoaprs/web/*, neoaprs/cli/*, neoaprs/desktop/*, neoaprs/daemon,
                 neoaprs/__main__                     the page, commands, desktop app, process

Every existing violation is listed in ALLOWED with its reason. The list can only shrink: a new
violation fails, and so does an entry that is no longer a violation. A new module needs a layer in
LAYERS first. The checks take a tree (path -> source), so the second half of the file shows each
rule failing on a made-up tree.

REACHES_OUT lists the modules that start a program, run a shell line, replace the process, open a
URL or the browser, or hand a string to pyserial. It is exact, so that a person looks at each new
way out of the process.
"""

import ast
import re
import sys
from fnmatch import fnmatchcase

import pytest

from neoaprs.radiotype import KINDS
from tests.support.codemap import (
    Import,
    Tree,
    connect_sites,
    find_cycle,
    forbidden_names,
    import_graph,
    load_tree,
    module_name,
    sql_sites,
    sql_strings,
)

LAYERS: dict[str, list[str]] = {
    "foundation": [
        "neoaprs",
        "clock",
        "signal",
        "coded",
        "policy",
        "projectserver",
        "pause",
        "units",
        "recent",
        "txdoor",
        "callsign",
        "geo",
        "pmtilesformat",
        "symbols",
        "kiss",
        "ax25",
        "airpack",
        "aprsposition",
        "aprsmice",
        "aprsmiceout",
        "aprsmessage",
        "aprsparse",
        "aprsweather",
        "aprsthirdparty",
        "aprsisline",
        "aprsextension",
        "aprsfreq",
        "aprsstorm",
        "aprslocator",
        "pskreport",
        "aprstelemetry",
        "aprsnmea",
        "gpsfix",
        "smartbeacon",
        "packet",
        "packetcodec",
        "message",
        "bulletin",
        "decay",
        "tncmode",
        "tncsend",
        "framedamage",
        "tncprofile",
        "pref",
        "route",
        "learnedpath",
        "digikind",
        "crossrule",
        "reach",
        "chain",
        "mapstate",
        "radiosearch",
        "serialboards",
        "versions",
        "skeds",
        "chat",
        "neo",
        "digilog",
        "updateasset",
        "releasenotes",
        "device",
        "devicedata",
        "airports",
        "airportdata",
        "hourcount",
        "dummyroutes",
        "dummyframes",
        "dummyscene",
        "dummyhfscene",
        "dummyqru",
        "igaterules",
        "cipher",
        "frequencylist",
        "mercury",
        "mercurystall",
        "mercurycards",
        "mercuryscope",
        "channelbusy",
        "busyhold",
        "reading",
        "bundled",
        "radiotype",
        "direwolf",
        "tnc2line",
        "tnc2text",
        "dummylorascene",
        "lorasignal",
        "layerthing",
        "readsb",
        "radarcape",
        "aisdecode",
        "digitraffic",
        "openwaters",
        "shiptable",
        "satellites",
        "satellitelist",
        "satelliteview",
        "bthenum",
        "openfailure",
        "rigmodels",
    ],
    "domain": [
        "alertcommand",
        "config",
        "configlayers",
        "configlegacy",
        "configstatus",
        "configtypes",
        "configvalues",
        "interlock",
        "station",
        "stationnotes",
        "stationbook",
        "shown",
        "aloha",
        "ownobject",
        "ownbulletin",
        "qrutext",
        "configradios",
        "radiospec",
        "messagerule",
        "beaconrule",
        "emailrule",
        "sendonrule",
        "claims",
        "stationchoices",
        "pairsetting",
        "rigsetting",
        "rigchecks",
        "timetable",
    ],
    "adapters": [
        "source",
        "tasks",
        "serialport",
        "serialholders",
        "serialprobe",
        "btsdp",
        "btserial",
        "btle",
        "btpaired",
        "androidbt",
        "winbluetooth",
        "portgate",
        "tnc",
        "tncport",
        "tnchealth",
        "callbackport",
        "dummyline",
        "dummyworlds",
        "tncsearch",
        "tncwatchdog",
        "tncentry",
        "tncfollow",
        "tnclines",
        "tncreader",
        "tnctextreader",
        "childenv",
        "rigconnect",
        "rigctld",
        "rigptt",
        "rigkeyer",
        "rigfollow",
        "rigprogram",
        "riglink",
        "rigbackends",
        "rigcontrol",
        "radiodial",
        "gpsfeed",
        "aprsis",
        "pmtilesarchive",
        "pmtilesplan",
        "pmtilesrange",
        "pmtilescut",
        "worldmap",
        "updatefetch",
        "updatedownload",
        "selfreplace",
        "childprogram",
        "hamlib",
        "winchild",
        "winask",
        "mercuryhelper",
        "mercuryruns",
        "tcplisten",
        "mercurystale",
        "mercurycontrol",
        "mercurymodem",
        "mercurychoice",
        "mercuryclaims",
        "mercurychannel",
        "mercuryscoping",
        "mercuryui",
        "websocketclient",
        "mercuryspeaker",
        "mercurytune",
        "httpstrust",
        "nodevices",
        "personal",
        "radiodriver",
        "tncdriver",
        "mercurydriver",
        "winmm",
        "soundmixer",
        "winmixer",
        "cardlevels",
        "soundserver",
        "soundwatch",
        "direwolfprogram",
        "modemstate",
        "modemstart",
        "keyingport",
        "cardbusy",
        "direwolfmodem",
        "direwolftune",
        "direwolfdriver",
        "usbtie",
        "usbinterface",
        "loraboard",
        "loralist",
        "aisfeed",
    ],
    "persistence": [
        "store",
        "migrations",
        "migrationlog",
        "migrationsteps1to11",
        "migrationsteps12to21",
        "migrationsteps22on",
        "backupfolder",
        "durable",
        "instancelock",
        "stopfile",
        "walcare",
        "dbfile",
        "dberror",
        "dbstats",
        "dbthread",
        "db",
        "dbopen",
        "storesql",
        "paths",
        "dblog",
        "packetsql",
        "packetlog",
        "packetstatsql",
        "packetstats",
        "messagesql",
        "peoplesql",
        "messagelog",
        "bulletinsql",
        "bulletinlog",
        "weathersql",
        "weatherlog",
        "ownsql",
        "ownlog",
        "supportsql",
        "pretendsql",
        "stationsql",
        "radiosql",
        "migrationsteps31",
        "migrationsteps32",
        "migrationsteps34",
        "migrationsteps35",
        "migrationsteps36",
        "migrationsteps37",
        "migrationsteps38",
        "migrationsteps39",
        "migrationsteps40",
        "migrationsteps41",
        "migrationsteps42",
        "migrationsteps43",
        "migrationsteps44",
        "migrationsteps45",
        "migrationsteps46",
        "migrationsteps47",
        "migrationsteps48",
        "migrationsteps49",
        "migrationsteps50",
        "migrationsteps51",
        "migrationsteps52",
        "migrationsteps53",
        "migrationsteps54",
    ],
    "services": [],
    "app": ["controller", "app", "wiring", "radioregistry", "radioedits", "radioflows", "radiohealth", "pretend"],
    "delivery": ["__main__", "daemon", "androidapp"],
}
# The modules that are placed before they are written (the map's layers:
# work/par/r5/layers/contract.md, section 5: a later piece adds no layer line); a name leaves this
# set when its module exists.
PLANNED: set[str] = set()
# The packages that are one layer whole, by their folder: the services, and the descriptions of the
# types of radio (one module for each family, the registry in its __init__.py).
PACKAGE_LAYERS: dict[str, str] = {"neoaprs.services": "services", "neoaprs.radiotypes": "domain"}
MAY_IMPORT: dict[str, set[str]] = {
    "foundation": {"foundation"},
    "domain": {"foundation", "domain"},
    "adapters": {"foundation", "domain", "adapters"},
    "persistence": {"foundation", "domain", "persistence"},
    "services": {"foundation", "domain", "adapters", "persistence", "services"},
    "app": {"foundation", "domain", "adapters", "persistence", "services", "app"},
    "delivery": {"foundation", "domain", "adapters", "persistence", "services", "app", "delivery"},
}
# Inside the adapters layer a feed may use the base every feed shares, and the few siblings named
# here; any other adapter-to-adapter import is a violation. (nodevices: the switch every adapter
# that opens a device or a connection asks first; rigconnect: the connection to a rig program by any of
# its name's addresses, for the keying and the reading)
ADAPTER_BASES = {"neoaprs.source", "neoaprs.tasks", "neoaprs.nodevices", "neoaprs.rigconnect"}
# (importer, imported): the TNC reads the serial line, and its search and watchdog are parts of it
ADAPTER_SIBLINGS: set[tuple[str, str]] = {
    ("neoaprs.tnc", "neoaprs.serialport"),
    ("neoaprs.tnc", "neoaprs.serialprobe"),
    ("neoaprs.tnc", "neoaprs.serialholders"),
    ("neoaprs.tnc", "neoaprs.tncsearch"),
    ("neoaprs.tnc", "neoaprs.tncwatchdog"),
    ("neoaprs.tnchealth", "neoaprs.tncport"),
    ("neoaprs.tnchealth", "neoaprs.tncreader"),
    ("neoaprs.tnchealth", "neoaprs.tnctextreader"),
    ("neoaprs.tnc", "neoaprs.tnchealth"),
    ("neoaprs.tnc", "neoaprs.tncentry"),
    ("neoaprs.tnc", "neoaprs.tncreader"),
    ("neoaprs.tnc", "neoaprs.tnctextreader"),
    ("neoaprs.tnctextreader", "neoaprs.tncreader"),
    ("neoaprs.tnctextreader", "neoaprs.tncport"),
    ("neoaprs.tncreader", "neoaprs.tncentry"),
    ("neoaprs.tncreader", "neoaprs.tncport"),
    ("neoaprs.tncreader", "neoaprs.tncwatchdog"),
    ("neoaprs.tnc", "neoaprs.tncfollow"),
    ("neoaprs.tncfollow", "neoaprs.serialprobe"),
    ("neoaprs.tncfollow", "neoaprs.serialport"),
    ("neoaprs.tnc", "neoaprs.tnclines"),
    ("neoaprs.tnc", "neoaprs.tncport"),
    ("neoaprs.tnc", "neoaprs.dummyline"),
    ("neoaprs.tncport", "neoaprs.callbackport"),
    ("neoaprs.gpsfeed", "neoaprs.callbackport"),
    ("neoaprs.callbackport", "neoaprs.serialport"),
    ("neoaprs.dummyline", "neoaprs.tncport"),
    ("neoaprs.dummyline", "neoaprs.serialport"),
    ("neoaprs.tncsearch", "neoaprs.serialport"),
    ("neoaprs.tncsearch", "neoaprs.serialprobe"),
    ("neoaprs.serialprobe", "neoaprs.serialport"),
    ("neoaprs.serialprobe", "neoaprs.serialholders"),
    ("neoaprs.serialholders", "neoaprs.serialport"),
    ("neoaprs.gpsfeed", "neoaprs.serialport"),
    ("neoaprs.serialport", "neoaprs.btserial"),
    ("neoaprs.serialport", "neoaprs.btle"),
    ("neoaprs.btserial", "neoaprs.btsdp"),
    ("neoaprs.btserial", "neoaprs.winbluetooth"),
    ("neoaprs.btpaired", "neoaprs.winbluetooth"),
    ("neoaprs.serialport", "neoaprs.portgate"),
    ("neoaprs.serialprobe", "neoaprs.btpaired"),
    ("neoaprs.serialport", "neoaprs.androidbt"),
    ("neoaprs.serialprobe", "neoaprs.androidbt"),
    ("neoaprs.btpaired", "neoaprs.androidbt"),
    ("neoaprs.worldmap", "neoaprs.pmtilesarchive"),
    ("neoaprs.updatefetch", "neoaprs.updatedownload"),
    ("neoaprs.mercurymodem", "neoaprs.mercuryhelper"),
    ("neoaprs.mercurymodem", "neoaprs.mercuryclaims"),
    ("neoaprs.mercuryclaims", "neoaprs.mercuryhelper"),
    ("neoaprs.mercuryclaims", "neoaprs.mercurystale"),
    ("neoaprs.mercurymodem", "neoaprs.mercurystale"),
    ("neoaprs.mercurystale", "neoaprs.mercuryhelper"),
    ("neoaprs.mercurystale", "neoaprs.childprogram"),
    ("neoaprs.mercuryclaims", "neoaprs.mercuryspeaker"),
    ("neoaprs.mercurydriver", "neoaprs.mercuryclaims"),
    ("neoaprs.mercurymodem", "neoaprs.mercurycontrol"),
    ("neoaprs.mercurymodem", "neoaprs.mercuryspeaker"),
    ("neoaprs.mercuryhelper", "neoaprs.childprogram"),
    ("neoaprs.childprogram", "neoaprs.childenv"),
    # a sound server's devices: the modems look them up and watch their streams, the child's ALSA is told of them
    ("neoaprs.childprogram", "neoaprs.soundserver"),
    ("neoaprs.soundserver", "neoaprs.childenv"),
    ("neoaprs.soundwatch", "neoaprs.soundserver"),
    ("neoaprs.soundwatch", "neoaprs.mercuryhelper"),
    ("neoaprs.mercuryclaims", "neoaprs.soundserver"),
    ("neoaprs.mercurymodem", "neoaprs.soundwatch"),
    ("neoaprs.direwolfmodem", "neoaprs.soundserver"),
    ("neoaprs.direwolfmodem", "neoaprs.soundwatch"),
    ("neoaprs.childprogram", "neoaprs.winchild"),
    ("neoaprs.winask", "neoaprs.winchild"),
    ("neoaprs.mercuryhelper", "neoaprs.winchild"),
    ("neoaprs.childprogram", "neoaprs.tcplisten"),
    ("neoaprs.mercuryruns", "neoaprs.tcplisten"),
    ("neoaprs.mercuryruns", "neoaprs.childprogram"),
    ("neoaprs.mercuryruns", "neoaprs.mercuryhelper"),
    ("neoaprs.mercuryruns", "neoaprs.mercurycontrol"),
    ("neoaprs.mercurymodem", "neoaprs.mercuryruns"),
    ("neoaprs.mercurymodem", "neoaprs.serialprobe"),
    ("neoaprs.mercurymodem", "neoaprs.mercurytune"),
    ("neoaprs.mercurymodem", "neoaprs.mercurychannel"),
    ("neoaprs.mercurymodem", "neoaprs.mercuryscoping"),
    ("neoaprs.mercuryscoping", "neoaprs.mercuryui"),
    ("neoaprs.mercuryui", "neoaprs.websocketclient"),
    ("neoaprs.updatefetch", "neoaprs.httpstrust"),
    ("neoaprs.updatedownload", "neoaprs.httpstrust"),
    ("neoaprs.pmtilesarchive", "neoaprs.httpstrust"),
    ("neoaprs.pmtilesrange", "neoaprs.pmtilesarchive"),
    ("neoaprs.pmtilesrange", "neoaprs.httpstrust"),
    ("neoaprs.pmtilesplan", "neoaprs.pmtilesrange"),
    ("neoaprs.pmtilescut", "neoaprs.pmtilesarchive"),
    ("neoaprs.pmtilescut", "neoaprs.pmtilesplan"),
    ("neoaprs.pmtilescut", "neoaprs.pmtilesrange"),
    ("neoaprs.radiodriver", "neoaprs.tnc"),
    ("neoaprs.radiodriver", "neoaprs.mercurymodem"),
    ("neoaprs.tncdriver", "neoaprs.tnc"),
    ("neoaprs.mercurydriver", "neoaprs.mercurymodem"),
    ("neoaprs.mercurydriver", "neoaprs.tnc"),
    ("neoaprs.tncdriver", "neoaprs.radiodriver"),
    ("neoaprs.mercurydriver", "neoaprs.radiodriver"),
    ("neoaprs.mercurydriver", "neoaprs.mercuryhelper"),
    ("neoaprs.tncdriver", "neoaprs.serialprobe"),
    ("neoaprs.tncdriver", "neoaprs.dummyline"),
    ("neoaprs.mercurydriver", "neoaprs.dummyline"),
    ("neoaprs.direwolfprogram", "neoaprs.childprogram"),
    ("neoaprs.hamlib", "neoaprs.childprogram"),
    ("neoaprs.direwolftune", "neoaprs.childprogram"),
    ("neoaprs.direwolftune", "neoaprs.direwolfprogram"),
    ("neoaprs.direwolfmodem", "neoaprs.direwolfprogram"),
    ("neoaprs.direwolfmodem", "neoaprs.direwolftune"),
    ("neoaprs.direwolfmodem", "neoaprs.modemstate"),
    ("neoaprs.mercurymodem", "neoaprs.modemstate"),
    # what both modems do around a run, so that a start keys no radio in vain
    ("neoaprs.direwolfmodem", "neoaprs.modemstart"),
    ("neoaprs.mercurymodem", "neoaprs.modemstart"),
    ("neoaprs.modemstart", "neoaprs.cardbusy"),
    ("neoaprs.modemstart", "neoaprs.keyingport"),
    ("neoaprs.keyingport", "neoaprs.serialholders"),
    ("neoaprs.keyingport", "neoaprs.cardbusy"),
    ("neoaprs.cardbusy", "neoaprs.mercuryhelper"),
    ("neoaprs.direwolfmodem", "neoaprs.winmm"),
    ("neoaprs.direwolfmodem", "neoaprs.mercuryclaims"),
    ("neoaprs.direwolfmodem", "neoaprs.mercuryhelper"),
    ("neoaprs.direwolfmodem", "neoaprs.mercurychoice"),
    ("neoaprs.direwolfmodem", "neoaprs.serialprobe"),
    ("neoaprs.direwolfdriver", "neoaprs.direwolfmodem"),
    ("neoaprs.direwolfdriver", "neoaprs.mercurychoice"),
    ("neoaprs.mercurymodem", "neoaprs.mercurychoice"),
    ("neoaprs.mercurychoice", "neoaprs.serialprobe"),
    ("neoaprs.direwolfdriver", "neoaprs.radiodriver"),
    ("neoaprs.direwolfdriver", "neoaprs.tnc"),
    ("neoaprs.direwolfdriver", "neoaprs.mercurydriver"),
    ("neoaprs.radiodriver", "neoaprs.direwolfmodem"),
    ("neoaprs.direwolfmodem", "neoaprs.usbtie"),
    # the rig program a Sound card radio is keyed through follows either modem's PTT
    ("neoaprs.mercurymodem", "neoaprs.rigfollow"),
    ("neoaprs.direwolfmodem", "neoaprs.rigfollow"),
    ("neoaprs.rigfollow", "neoaprs.rigkeyer"),
    ("neoaprs.rigfollow", "neoaprs.rigptt"),
    ("neoaprs.rigkeyer", "neoaprs.rigptt"),
    # a radio's control: its own rigctld (the program, one connection), the operator's rigctld or flrig; the
    # drivers own it, and the keyers of its modem key through it
    ("neoaprs.rigprogram", "neoaprs.childprogram"),
    ("neoaprs.rigprogram", "neoaprs.hamlib"),
    ("neoaprs.rigprogram", "neoaprs.tcplisten"),
    ("neoaprs.rigprogram", "neoaprs.keyingport"),
    ("neoaprs.riglink", "neoaprs.rigptt"),
    ("neoaprs.rigbackends", "neoaprs.childprogram"),
    ("neoaprs.rigbackends", "neoaprs.rigctld"),
    ("neoaprs.rigbackends", "neoaprs.riglink"),
    ("neoaprs.rigbackends", "neoaprs.rigprogram"),
    ("neoaprs.rigbackends", "neoaprs.rigptt"),
    ("neoaprs.rigcontrol", "neoaprs.childprogram"),
    ("neoaprs.rigcontrol", "neoaprs.rigbackends"),
    ("neoaprs.rigcontrol", "neoaprs.rigfollow"),
    ("neoaprs.rigcontrol", "neoaprs.rigkeyer"),
    ("neoaprs.rigcontrol", "neoaprs.rigptt"),
    ("neoaprs.rigcontrol", "neoaprs.serialprobe"),
    ("neoaprs.mercurydriver", "neoaprs.rigcontrol"),
    ("neoaprs.direwolfdriver", "neoaprs.rigcontrol"),
    ("neoaprs.radiodial", "neoaprs.rigcontrol"),
    ("neoaprs.winmixer", "neoaprs.soundmixer"),
    ("neoaprs.cardlevels", "neoaprs.soundmixer"),
    ("neoaprs.cardlevels", "neoaprs.winmixer"),
    ("neoaprs.direwolfdriver", "neoaprs.cardlevels"),
    ("neoaprs.direwolfdriver", "neoaprs.soundmixer"),
    ("neoaprs.mercurydriver", "neoaprs.cardlevels"),
    ("neoaprs.mercurydriver", "neoaprs.soundmixer"),
    ("neoaprs.radiodriver", "neoaprs.cardlevels"),
    ("neoaprs.tnc", "neoaprs.dummyworlds"),
    ("neoaprs.dummyworlds", "neoaprs.dummyline"),
    ("neoaprs.dummyworlds", "neoaprs.serialport"),
    ("neoaprs.dummyworlds", "neoaprs.tncport"),
    ("neoaprs.tncreader", "neoaprs.loraboard"),
    ("neoaprs.loraboard", "neoaprs.loralist"),
    ("neoaprs.loraboard", "neoaprs.tncport"),
    ("neoaprs.loraboard", "neoaprs.tncwatchdog"),
    ("neoaprs.loraboard", "neoaprs.btle"),
}
DELIVERY_PACKAGES = ("neoaprs.web", "neoaprs.cli", "neoaprs.desktop")
WIRE_ASSEMBLERS = {"neoaprs.web.protocol"}
# (importer, imported) wire modules beside the assemblers: the topic `map` carries the layers of
# traffic of layerwire
WIRE_PAIRS = {("neoaprs.web.mapwire", "neoaprs.web.layerwire")}
PURE = {"foundation", "domain"}
# pyserial ("serial") counts as an I/O library beside the terminal modules it stands on: the
# protocol modules never see a descriptor.
IO_LIBRARIES = {
    "asyncio",
    "sqlite3",
    "socket",
    "subprocess",
    "tornado",
    "serial",
    "bleak",
    "termios",
    "pty",
    "fcntl",
    "os",
    "shutil",
    "tempfile",
    "ssl",
    "select",
    "selectors",
    "urllib.request",
    "http.client",
    "http.server",
}
# The desktop app's toolkits (the extra `app` of pyproject.toml) are imported by the shells and by
# nothing else: everything else of neoaprs/desktop/ runs without them (and is tested without them).
TOOLKITS = {"webview", "pystray", "PIL", "gi", "PyObjCTools", "Foundation", "AppKit", "WebKit", "objc"}
# Qt was the window of Linux and macOS until 0.28; the system's own web view took its place.
GONE_TOOLKITS = {"PySide6", "shiboken6"}
TOOLKIT_HOMES: set[str] = {
    "neoaprs.desktop.webshell",
    "neoaprs.desktop.webdesk",
    "neoaprs.desktop.webnav",
    "neoaprs.desktop.webzoom",
}
# bleak (the extra `ble` of pyproject.toml) only in the BLE port, which imports it when a ble://
# port is opened
BLEAK_HOMES: set[str] = {"neoaprs.btle"}
TORNADO_HOMES: set[str] = set()  # Tornado only in neoaprs/web/ (CONVENTIONS.md)
# the core knows nothing of the wire format; these check or describe what comes in and what goes out
PYDANTIC_HOMES: set[str] = {
    "neoaprs.web.wirebase",
    "neoaprs.web.hostwire",
    "neoaprs.web.hubwire",
    "neoaprs.web.stationwire",
    "neoaprs.web.packetwire",
    "neoaprs.web.tncwire",
    "neoaprs.web.configwire",
    "neoaprs.web.beaconwire",
    "neoaprs.web.igatewire",
    "neoaprs.web.pskwire",
    "neoaprs.web.doctorwire",
    "neoaprs.web.qruwire",
    "neoaprs.web.generalwire",
    "neoaprs.web.messagewire",
    "neoaprs.web.bulletinwire",
    "neoaprs.web.prefwire",
    "neoaprs.web.weatherwire",
    "neoaprs.web.historywire",
    "neoaprs.web.replaywire",
    "neoaprs.web.portwire",
    "neoaprs.web.mapwire",
    "neoaprs.web.ownwire",
    "neoaprs.web.updatewire",
    "neoaprs.web.skedwire",
    "neoaprs.web.chatwire",
    "neoaprs.web.neowire",
    "neoaprs.web.emailwire",
    "neoaprs.web.digiwire",
    "neoaprs.web.gpswire",
    "neoaprs.web.supportwire",
    "neoaprs.web.radiowire",
    "neoaprs.web.layerwire",
    "neoaprs.web.satellitewire",
    "neoaprs.web.protocol",
    "neoaprs.web.dispatch",
    "neoaprs.web.outbound",
}

# Today's violations: (importer, imported) -> why it is there and what removes it. Only ever
# shrinks.
ALLOWED: dict[tuple[str, str], str] = {}

# Signal.connect is wiring and wiring is in one place: the composition root and the page's API. A
# file that is neither is listed with how many connects it still has. neoaprs/web/topics.py connects
# the daemon's signals to the page's hub; the capture command makes one serial port and wires it to
# a file; the web window connects WebKitGTK's own signals of its view (not neoaprs.signal)
COMPOSITION_ROOTS: set[str] = {
    "neoaprs/wiring.py",
    "neoaprs/web/topics.py",
    "neoaprs/cli/capturecmd.py",
    "neoaprs/desktop/webnav.py",
    "neoaprs/desktop/webzoom.py",
}
# the root builds the services; the map command is the command line of the base map's service (the
# page's Download button, as a command)
SERVICE_BUILDERS = {"neoaprs.app", "neoaprs.cli.mapcmd"}
CONNECTS: dict[str, tuple[int, str]] = {}


# SQL is written in one place: every statement of the daemon is a function of a connection that the
# database thread (neoaprs/db.py) runs. A file of neoaprs/ or neoaprs/web/ that imports sqlite3 or
# calls `.execute(` is listed here, and nothing else may. the permanent homes of SQL: no count, the
# code that is SQL is meant to be here
SQL_HOMES: dict[str, str] = {
    "neoaprs/db.py": "the database actor: the one connection, the one thread",
    "neoaprs/dbthread.py": "the thread of the actor: BEGIN, COMMIT, SAVEPOINT and the settings of its connection",
    "neoaprs/dberror.py": "the names of SQLite's connection and errors, taken from here by every class that uses the thread, so that none of them imports sqlite3",
    "neoaprs/dbfile.py": "how a connection is set up (WAL, synchronous=FULL, the busy time) and the whole checked copy",
    "neoaprs/storesql.py": "the statements of the settings: functions of a connection that the thread runs",
    "neoaprs/radiosql.py": "the statements of the radios and their own settings: functions of a connection that the thread runs",
    "neoaprs/packetsql.py": "the statements of the packet log and the station cache: functions of a connection that the thread runs",
    "neoaprs/packetstatsql.py": "the statements of the statistics card's counts of the packet log, by the hour: functions of a connection that the thread runs",
    "neoaprs/stationsql.py": "the statements of what each radio heard of a station and of a station's path on a radio: functions of a connection that the thread runs",
    "neoaprs/messagesql.py": "the statements of the message table: functions of a connection that the thread runs",
    "neoaprs/peoplesql.py": "the statements of the people who may mail the station: functions of a connection that the thread runs",
    "neoaprs/bulletinsql.py": "the statements of the bulletin table (the message board): functions of a connection that the thread runs",
    "neoaprs/ownsql.py": "the statements of the tables of our own objects and bulletins (what we send of our own accord): functions of a connection that the thread runs",
    "neoaprs/pretendsql.py": "the statements that forget what a Dummy radio brought (its packets, messages, stations and weather): functions of a connection that the thread runs",
    "neoaprs/weathersql.py": "the statements of the weather table (every observation of every weather station) and the read of the packets it is made from: functions of a connection that the thread runs",
    "neoaprs/supportsql.py": "the statements of the support bundle: functions of a read-only connection that the bundle's own thread runs (the file's version and sizes, the rows of each table, the latest packets)",
    "neoaprs/walcare.py": "the limits of the write-ahead log (journal_size_limit and the automatic checkpoint) and the pages the file gives back (auto_vacuum, incremental_vacuum): functions of the connection, run by the thread",
    "neoaprs/migrationsteps12to21.py": "the migrations 12 to 21, frozen beside migrations.py: migration code",
    "neoaprs/migrationsteps22on.py": "the migrations from 22 on, frozen beside migrations.py: migration code",
    "neoaprs/migrationsteps35.py": "migration 35, the map's radius at most 300 km, frozen: migration code",
    "neoaprs/migrationsteps36.py": "migration 36, how long a bulletin of ours is sent, frozen: migration code",
    "neoaprs/migrationsteps37.py": "migration 37, the iGate's own tick for a station that gated, frozen: migration code",
    "neoaprs/migrationsteps38.py": "migration 38, when each radio last heard a station direct, frozen: migration code",
    "neoaprs/migrationsteps39.py": "migration 39, a radio's digipeater as a choice, frozen: migration code",
    "neoaprs/migrationsteps40.py": "migration 40, a radio's control: the dial in hertz, the operator's rigctld or flrig and status/rigctld as a radio's control, frozen: migration code",
    "neoaprs/migrationsteps41.py": "migration 41, the version page's HF dial no longer kept, frozen: migration code",
    "neoaprs/migrationsteps42.py": "migration 42, a station's digipeater kind as heard, frozen: migration code",
    "neoaprs/migrationsteps43.py": "migration 43, an object of ours can be paused, frozen: migration code",
    "neoaprs/migrationsteps44.py": "migration 44, a slow radio's digipeater is on or off, frozen: migration code",
    "neoaprs/migrationsteps45.py": "migration 45, one gateway for the station, by its own call, frozen: migration code",
    "neoaprs/migrationsteps46.py": "migration 46, an object's own path goes, frozen: migration code",
    "neoaprs/migrationsteps47.py": "migration 47, e-mail goes out on one way, the Internet one to choose, frozen: migration code",
    "neoaprs/migrationsteps48.py": "migration 48, a packet says its path was cut to fit the Mercury radio, frozen: migration code",
    "neoaprs/migrationsteps49.py": "migration 49, Radio only of a station is kept for each radio, frozen: migration code",
    "neoaprs/migrationsteps50.py": "migration 50, notifications made again: the pop-up and the command each have a tick, frozen: migration code",
    "neoaprs/migrationsteps51.py": "migration 51, the people who may mail the station are kept with the station, frozen: migration code",
    "neoaprs/migrationsteps52.py": "migration 52, each radio has its own antenna for the PHG of its beacon, frozen: migration code",
    "neoaprs/migrationsteps53.py": "migration 53, other devices open the page over https only and its switch goes, frozen: migration code",
    "neoaprs/migrationsteps54.py": "migration 54, ships from AISStream come from Open Waters and the key goes, frozen: migration code",
    "neoaprs/migrationsteps31.py": "migration 31, the radios as rows, frozen beside migrations.py: migration code",
    "neoaprs/migrationsteps32.py": "migrations 32 and 33, frozen: the air rows' radio as an id, the stations' history and paths by radio, the objects' radios",
    "neoaprs/migrationsteps34.py": "migration 34, frozen: no main radio, the ticks it stood for written, a bulletin's radios",
    "neoaprs/migrationsteps1to11.py": "the migrations 1 to 11, frozen beside migrations.py: migration code",
    "neoaprs/migrations.py": "the opening of the file, before the thread opens it, and in the tools, and the runner of the migrations (their history, the copy taken before them)",
}
# Everything else that still imports sqlite3 or calls execute, with how many calls: (imports
# sqlite3, calls of execute, why). The numbers are exact: a file that does less than its entry says
# fails until the entry is lowered or deleted, so the list only shrinks. A new entry is not the way
# to get a change through: the statement belongs in a function of storesql.py or a module beside it.
SQL_ELSEWHERE: dict[str, tuple[bool, int, str]] = {}

# The ways out of the process, by kind: what a file names (through whatever name it imported it by)
# to start a program, to give a line to a shell, to put another program in the place of this one, to
# open a URL, to hand an address to the system's browser, or to hand a string to pyserial, which
# opens whatever kind of port the string names. A name that is only a type (`process:
# subprocess.Popen[str]`) starts nothing and is not counted. A plain connection to a host and a port
# (asyncio.open_connection: APRS-IS, gpsd, rigctld, the Mercury modem) is not a kind here: this list
# does not hold the modules that make one.
REACH: dict[str, tuple[str, ...]] = {
    "program": (
        "subprocess.run",
        "subprocess.Popen",
        "subprocess.call",
        "subprocess.check_call",
        "subprocess.check_output",
        "asyncio.create_subprocess_exec",
        "asyncio.subprocess.create_subprocess_exec",
        "os.spawn*",
        "os.posix_spawn*",
        "os.startfile",
        "pty.spawn",
        "tornado.process.*",
    ),
    "shell": (
        "asyncio.create_subprocess_shell",
        "asyncio.subprocess.create_subprocess_shell",
        "os.system",
        "os.popen",
        "subprocess.getoutput",
        "subprocess.getstatusoutput",
    ),
    "exec": ("os.exec*",),
    "url": (
        "urllib.request.urlopen",
        "urllib.request.urlretrieve",
        "urllib.request.build_opener",
        "urllib.request.OpenerDirector",
        "http.client.HTTPConnection",
        "http.client.HTTPSConnection",
        "tornado.httpclient.*",
    ),
    "browser": ("webbrowser.*",),
    "serial": ("serial.serial_for_url", "serial.Serial"),
}
# the event loop's own two, which are methods of an object and have no module to be known by
REACH_METHODS = {"subprocess_exec": "program", "subprocess_shell": "shell"}
# Every file of neoaprs/ that names one of them: (the kinds, in the order of REACH; why it may).
# Exact both ways: a file that reaches out and is not here fails the test, and so does an entry that
# says more or other than its file does. A new entry is the moment to ask what the place starts or
# opens, and whether a text from the air, from the page or from a setting can get into it.
REACHES_OUT: dict[str, tuple[str, str]] = {
    "neoaprs/btpaired.py": (
        "program",
        "asks BlueZ which devices are paired, with busctl or bluetoothctl: two commands written in the module, whose answer is only read",
    ),
    "neoaprs/cli/localsecret.py": (
        "url",
        "a program of this computer asks the daemon's page for a one-time address, at the loopback address the daemon wrote into its data folder, past any proxy",
    ),
    "neoaprs/cli/daemonstate.py": (
        "url",
        "a command asks whether the daemon's page answers, at the loopback address the daemon wrote into its data folder, past any proxy",
    ),
    "neoaprs/cli/hostcheck.py": (
        "program",
        "`neoaprs doctor` asks flatpak about a Firefox installed that way; the arguments are written in the module and the answer is only read",
    ),
    "neoaprs/cli/opencmd.py": (
        "program browser",
        "`neoaprs open`: starts the daemon as a process of its own, from this program's own path and the data folder, and hands the page's loopback address to the system's browser",
    ),
    "neoaprs/cli/servicelaunchd.py": (
        "program",
        "`neoaprs service` on macOS: launchctl, with the label and the file this program wrote",
    ),
    "neoaprs/cli/servicesystemd.py": (
        "program",
        "`neoaprs service` on Linux: systemctl --user and loginctl, with the unit this program wrote and the user's own name",
    ),
    "neoaprs/cli/servicewindows.py": (
        "program",
        "`neoaprs service` on Windows: starts the daemon now, detached, with the command it also writes for the start at login",
    ),
    "neoaprs/cli/supportgather.py": (
        "program",
        "the support bundle reads the service's lines of the user's journal with journalctl, a command written in the module",
    ),
    "neoaprs/cli/supportmake.py": (
        "program",
        "shows the finished support bundle in the system's file manager (explorer, open, xdg-open), at a path this program made",
    ),
    "neoaprs/desktop/cmd.py": (
        "browser",
        "the app where no window can be made: the daemon's page, a loopback address, in the system's browser",
    ),
    "neoaprs/desktop/endafter.py": (
        "program",
        "at Quit the app starts its own program (or this module) hidden, with its own process id and a bound written in the module, as the watchdog that ends it if it has not ended by itself",
    ),
    "neoaprs/desktop/gtkenv.py": (
        "program",
        "the web window on Linux tries bubblewrap once, a fixed command of the module, to see whether WebKit's sandbox can start here",
    ),
    "neoaprs/desktop/links.py": (
        "browser",
        "a link of the page to somebody else's site goes to the system's browser, after `route` has let only http, https and mailto through",
    ),
    "neoaprs/desktop/menu.py": ("browser", "the tray's Open in browser: the daemon's page, a loopback address"),
    "neoaprs/desktop/traywords.py": (
        "program",
        "on macOS the tray's language: `/usr/bin/defaults read -g AppleLanguages`, a fixed command of the module",
    ),
    "neoaprs/desktop/webshell.py": (
        "browser",
        "the web shell without a window: the daemon's page, a loopback address, in the system's browser",
    ),
    "neoaprs/childprogram.py": (
        "program",
        "starts a program that ships with NeoAPRS (the Mercury modem, Direwolf) from a list of arguments the daemon made, and on Windows ends its process tree with taskkill",
    ),
    "neoaprs/mercuryhelper.py": (
        "program",
        "asks the Mercury modem that ships with the program for the sound cards, with an argument written in the module",
    ),
    "neoaprs/mercurystale.py": (
        "program",
        "on a system without /proc (macOS) asks /bin/ps for the command line of the process a pid file names, from a list of arguments written in the module and the id as a number",
    ),
    "neoaprs/soundserver.py": (
        "program",
        "asks pactl, the sound server's own tool, for its sinks, sources and streams, with arguments written in the module",
    ),
    "neoaprs/mercuryspeaker.py": (
        "program",
        "the Dummy HF radio's sound: the system's player (pw-play, paplay or aplay) with arguments written in the module, fed through its standard input",
    ),
    "neoaprs/httpstrust.py": (
        "url",
        "the connection every https request of the program is made with: the host's addresses tried by turns",
    ),
    "neoaprs/pmtilesarchive.py": (
        "url",
        "asks build.protomaps.com which daily build is there (a HEAD request for each of the last days)",
    ),
    "neoaprs/pmtilesrange.py": (
        "url",
        "reads the bytes of the map out of the archive of the whole world with range requests, from the address the settings or the daily build give",
    ),
    "neoaprs/selfreplace.py": (
        "exec",
        "Update now for an AppImage: the new file, whose checksum was checked, is started in the place of this process with the arguments the daemon had, and the desktop app that owned that daemon after it, with its own (neoaprs/desktop/renew.py)",
    ),
    "neoaprs/winchild.py": (
        "program serial",
        "Windows: the disposable asker, this very program with the asker flag and a process id as a number, to send Ctrl-Break to a modem's group; and after Mercury had to be killed the radio's own keying port from its setting (only COM and a number), opened with RTS and DTR low and closed, to lower a line the driver may have left up",
    ),
    "neoaprs/serialport.py": (
        "serial",
        "the one place a port is made: the address of the radio's or the GPS's port goes to pyserial here and nowhere else",
    ),
    "neoaprs/services/alerts.py": (
        "program shell",
        "the alert command: the operator's own line, given to the shell (on Windows to PowerShell, a program that reads the line from its standard input), with what came from the air in environment variables only; taskkill ends its tree on Windows",
    ),
    "neoaprs/services/selfinstall.py": (
        "program",
        "Update now on Windows: runs the downloaded installer, whose checksum was checked, silently and detached from the daemon",
    ),
    "neoaprs/updatedownload.py": (
        "url",
        "the downloads of Update now: https and GitHub's hosts only, every redirect checked against the same rule",
    ),
    "neoaprs/updatefetch.py": (
        "url",
        "the update check, the changelog, the suggested frequencies, the sked board, the satellites file, Send logs and the map's layers of traffic (the aircraft and ships services, an own aircraft receiver): http or https only, to the project's server, to the address of update/url, to the services' addresses written in neoaprs/layerthing.py or to the receiver's address of map/aircraft_host",
    ),
}
# the places a shell is given a line to run, with how many: the alert command and nothing else, ever
SHELL_LINES = {"neoaprs/services/alerts.py": 1}

# The wall round the map's layers of traffic (aircraft and ships): nothing of a layer reaches the
# station book, database, packets, statistics, replay, iGate or a radio. The layer modules import
# none of WALLED, and outside them only LAYER_IMPORTERS import a layer module.
LAYER_MODULES = frozenset(
    {
        "neoaprs.layerthing",
        "neoaprs.web.layerwire",
        "neoaprs.readsb",
        "neoaprs.radarcape",
        "neoaprs.services.layers",
        "neoaprs.services.layerasked",
        "neoaprs.web.layerfeed",
        "neoaprs.web.layerhandlers",
        "neoaprs.aisdecode",
        "neoaprs.digitraffic",
        "neoaprs.shiptable",
        "neoaprs.aisfeed",
        "neoaprs.services.layerships",
        "neoaprs.openwaters",
        "neoaprs.services.layeropenwaters",
        "neoaprs.satellites",
        "neoaprs.satellitelist",
        "neoaprs.satelliteview",
        "neoaprs.services.satellites",
        "neoaprs.web.satellitewire",
        "neoaprs.web.satellitefeed",
        "neoaprs.web.satellitehandlers",
        "neoaprs.services.imagery",
    }
)
WALLED = (
    "neoaprs.station",
    "neoaprs.packet",
    "neoaprs.store",
    "neoaprs.db",
    "neoaprs.aprsis",
    "neoaprs.tnc",
    "neoaprs.radioregistry",
    "neoaprs.radiodriver",
    "neoaprs.services.igate",
    "neoaprs.services.sender",
    "neoaprs.services.common",
    "neoaprs.services.heard",
    "neoaprs.web.packetwindow",
    "neoaprs.web.replaywire",
    "neoaprs.web.stationwire",
    "neoaprs.web.packetwire",
    "neoaprs.dbstats",
)
LAYER_IMPORTERS = frozenset(
    {
        "neoaprs.configlayers",
        "neoaprs.app",
        "neoaprs.wiring",
        "neoaprs.controller",
        "neoaprs.web.topics",
        "neoaprs.web.api",
        "neoaprs.web.dispatch",
        "neoaprs.web.mapwire",
        "neoaprs.web.mapview",
        "neoaprs.web.protocol",
    }
)

# A radio is named by its id and asks its type what it may do: `fm` and `hf` are kinds, named only
# in the type descriptions (TYPE_MODULES). Anywhere else, the word as a string ("hf", "lora"),
# FM_ID, HF_ID, a name with fm or hf as a part (`hf_port`, `HF_PROFILES`), or radio 1 or 2 named by
# number is a radio or kind named where the radio should have been asked. RADIO_WORDS lists every
# file where that is so, with an exact count so that it only shrinks, an owner and a reason: "W3" is
# code kept for the page and old code that the cleanup removes, "open" is the same kind of thing in
# other files, and "kept" stays for good (the frozen migration steps read the words stored before).
TYPE_MODULES = ("neoaprs/radiotype.py", "neoaprs/radiotypes/")
# The Dummy HF profile name is not a radio.
NOT_A_RADIO = {"DUMMY_HF"}
RADIO_WORDS: dict[str, tuple[int, str, str]] = {
    "neoaprs/app.py": (
        4,
        "W3",
        "radio 1 and 2's lines and Mercury made by the process before the settings are read (`hf`, `hf_port`, FM_ID, HF_ID)",
    ),
    "neoaprs/config.py": (
        7,
        "W3",
        "the flat key hf/profile, the state row hf/beacon_last_sent_at, radio 1's serial/last_port and beacon_path_calls (radio 1's own path, which the frozen tests read) by FM_ID",
    ),
    "neoaprs/configradios.py": (
        40,
        "W3",
        "the flat keys' view of radios 1 and 2 (FLAT_HOMES, FLAT_KINDS, FLAT_ON, the default radios)",
    ),
    "neoaprs/configvalues.py": (3, "W3", "the parser of the flat key hf/profile"),
    "neoaprs/controller.py": (10, "W3", "the names of radio 1 and 2's task and beacon, _hf_settings, hf_port"),
    "neoaprs/daemon.py": (1, "open", "--hf-port, the Mercury of radio 2 that something else runs"),
    "neoaprs/dummyhfscene.py": (
        2,
        "kept",
        "the Dummy HF type's own world, with the random pause of its kind's beacons",
    ),
    "neoaprs/mercurydriver.py": (4, "open", "the run override hf_port and the profiles by kind (HF_BY_KEY)"),
    "neoaprs/mercurychoice.py": (2, "open", "radio 2 as the default holder of the page's proposal"),
    "neoaprs/mercurymodem.py": (
        3,
        "open",
        "radio 2 as the default holder of the modem's claims and of the folder of the one HF radio of before",
    ),
    "neoaprs/messagelog.py": (3, "open", "radio 1 as the default radio of a station's path (FM_ID)"),
    "neoaprs/messagesql.py": (
        2,
        "open",
        "radio 1 as the default radio of a station's entry read and kept (radio_id=1)",
    ),
    "neoaprs/migrationsteps31.py": (
        35,
        "kept",
        "the frozen step 31 reads the flat keys and the words of before (fm, hf) and makes radios 1 and 2 of them",
    ),
    "neoaprs/migrationsteps32.py": (3, "kept", "the frozen step 32 maps the stored words of before to the radios' ids"),
    "neoaprs/migrationsteps34.py": (
        2,
        "kept",
        "the frozen step 34 names the types that sent in 0.20.0 (dummy-hf) and the kinds a mail went on (fm, lora)",
    ),
    "neoaprs/migrationsteps44.py": (
        4,
        "kept",
        "the frozen step 44 names the slow kinds (hf, lora) whose stored Wide becomes Fill-in",
    ),
    "neoaprs/ownbulletin.py": (3, "W3", "radio 1 as a bulletin's default set (FM_ID), as an object's"),
    "neoaprs/ownobject.py": (3, "W3", "radio 1 as an object's default set (FM_ID)"),
    "neoaprs/radiodriver.py": (
        3,
        "open",
        "RunOverrides.hf_port, and radio 2 as the radio it is given to in a RunOverrides made by hand (HF_ID)",
    ),
    "neoaprs/radioedits.py": (
        3,
        "open",
        "the run's ports (--port radio 1's, --hf-port), which the start's log tells of",
    ),
    "neoaprs/radiospec.py": (
        2,
        "open",
        "the re-exports of FM_ID and HF_ID",
    ),
    "neoaprs/services/beaconframe.py": (
        4,
        "W3",
        "the line of before (OldLine: a Tnc's kind as its radio's), radio 1's path for a radio of a kind with none",
    ),
    "neoaprs/services/common.py": (
        11,
        "W3",
        "Radio and RadioSet of before (of('fm'), FM_ALLOWED or HF_ALLOWED by kind, radio 1's path)",
    ),
    "neoaprs/services/digipeater.py": (2, "open", "a packet with no radio counted as radio 1's"),
    "neoaprs/sendonrule.py": (
        2,
        "open",
        "radio 1 as what a new object or bulletin starts with while the station has no radio that sends (FM_ID)",
    ),
    "neoaprs/services/ownobjects.py": (
        2,
        "open",
        "radio 1's path for an object of no path whose radios are none (FM_ID)",
    ),
    "neoaprs/services/prefbook.py": (
        14,
        "open",
        "radio 1's path kept in the station's entry of before (FM_ID as the default radio, and radio 1's own path for a radio with none);"
        " a Mercury radio's way back by a gateway (hf)",
    ),
    "neoaprs/services/radiofinder.py": (2, "open", "radio 1 when the page names no radio"),
    "neoaprs/stationbook.py": (
        3,
        "open",
        "radio 1 as the radio of a packet with none; a Mercury radio's routes left out of the station's whole (hf)",
    ),
    "neoaprs/stationnotes.py": (2, "open", "a packet with no radio as radio 1's"),
    "neoaprs/tnc.py": (
        8,
        "W3",
        "a Tnc's kind decides Mercury's station messages, the log's words and its label, and its radio before its driver names one (rules.kind == 'hf', FM_ID, HF_ID)",
    ),
    "neoaprs/tncdriver.py": (3, "open", "radio 1's port of the run and serial/last_port (FM_ID)"),
    "neoaprs/tncmode.py": (3, "open", "radio 1 as the default radio of a frame read"),
    "neoaprs/tncprofile.py": (8, "W3", "the profiles by kind (HF_PROFILES, HF_BY_KEY, hf_profile_of, HF_DEFAULT)"),
    "neoaprs/tncsend.py": (1, "W3", "the log's words of a frame sent on an HF radio (kind == 'hf')"),
    "neoaprs/tncsearch.py": (2, "open", "radio 1 as the default holder of a search"),
    "neoaprs/web/handlers.py": (
        3,
        "W3",
        "radio 1 where the page names none: Find my radio's and a station's path and Radio only (FM_ID, imported and used twice)",
    ),
    "neoaprs/web/radiohandlers.py": (
        1,
        "open",
        "the band of a radio added, the wire's on_hf (the name of the field of the TNC types that run on either band)",
    ),
    "neoaprs/web/radiowire.py": (
        2,
        "open",
        "on_hf of radio_add and radio_change: the page sends the band by the name of the TNC types' own field",
    ),
    "neoaprs/web/tncwire.py": (
        3,
        "W3",
        "RadioRow.kind spells the three kinds out (fm, hf, lora) where radiotype.Kind would do",
    ),
    "neoaprs/wiring.py": (2, "open", "only radio 1 remembers the port its search found (FM_ID)"),
}


def _imported_names(module: ast.Module) -> dict[str, str]:
    """What each name the file imported stands for: `import urllib.request` gives urllib, `import
    subprocess as sp` gives sp for subprocess, `from os import execv as go` gives go for os.execv.
    An import inside a function counts."""
    names: dict[str, str] = {}
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names[alias.asname or alias.name.split(".")[0]] = (
                    alias.name if alias.asname else alias.name.split(".")[0]
                )
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            for alias in node.names:
                names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return names


def _full_name(node: ast.AST, names: dict[str, str]) -> str:
    """`sp.Popen` as subprocess.Popen: the dotted name with the import it begins with written out;
    "" for anything that does not begin with an imported name."""
    if isinstance(node, ast.Name):
        return names.get(node.id, "")
    if isinstance(node, ast.Attribute):
        base = _full_name(node.value, names)
        return f"{base}.{node.attr}" if base else ""
    return ""


def _type_notes(module: ast.Module) -> set[int]:
    """The nodes that are part of an annotation."""
    notes = [
        node.annotation
        for node in ast.walk(module)
        if isinstance(node, (ast.arg, ast.AnnAssign)) and node.annotation is not None
    ]
    notes += [
        node.returns
        for node in ast.walk(module)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None
    ]
    return {id(part) for note in notes for part in ast.walk(note)}


def _reach_of(node: ast.AST, names: dict[str, str]) -> str | None:
    """The kind of way out the node names, if any. A name counts wherever it stands, called or not:
    `start: Callable[..., object] = subprocess.Popen` starts a program two lines later."""
    if isinstance(node, ast.keyword):
        return (
            "shell"
            if node.arg == "shell" and not (isinstance(node.value, ast.Constant) and node.value.value is False)
            else None
        )
    if not isinstance(node, (ast.Name, ast.Attribute)):
        return None
    full = _full_name(node, names)
    known = next(
        (kind for kind, patterns in REACH.items() if any(fnmatchcase(full, pattern) for pattern in patterns)), None
    )
    return known or (REACH_METHODS.get(node.attr) if isinstance(node, ast.Attribute) else None)


def reaches_out(tree: Tree) -> dict[str, dict[str, int]]:
    """Per file that has any: how many times it names a way out of the process, by kind (REACH).
    `shell=True` (anything but `shell=False`) on any call is a shell line too."""
    found: dict[str, dict[str, int]] = {}
    for rel, source in tree.items():
        module = ast.parse(source)
        names, notes = _imported_names(module), _type_notes(module)
        counts: dict[str, int] = {}
        for node in ast.walk(module):
            kind = None if id(node) in notes else _reach_of(node, names)
            if kind is not None:
                counts[kind] = counts.get(kind, 0) + 1
        if counts:
            found[rel] = counts
    return found


def reach_not_as_listed(found: dict[str, dict[str, int]]) -> dict[str, str]:
    """Every file whose ways out differ from what REACHES_OUT says, and a listed file that no longer
    reaches out.
    """
    does = {rel: " ".join(kind for kind in REACH if kind in counts) for rel, counts in found.items()}
    listed = {rel: kinds for rel, (kinds, _why) in REACHES_OUT.items()}
    return {
        rel: f"does: {does.get(rel) or 'nothing'}; REACHES_OUT says: {listed.get(rel) or 'nothing (it is not listed)'}"
        for rel in sorted({*does, *listed})
        if does.get(rel) != listed.get(rel)
    }


def shell_lines(found: dict[str, dict[str, int]]) -> dict[str, int]:
    return {rel: counts["shell"] for rel, counts in found.items() if "shell" in counts}


_KIND_PART = re.compile(r"(?:^|_)(fm|hf)(?:_|$)", re.IGNORECASE)
# a name that holds a radio or its id: `id`, `radio`, `radio_id`, `holder_radio_id` (a message's
# `msg_id` is no radio's)
_RADIO_ID = re.compile(r"^(?:id|radio|radio_id)$|_radio(?:_id)?$")
# the ids of the two radios of before, written as numbers where FM_ID and HF_ID would be found
_OLD_IDS = (1, 2)


def _radio_name(node: ast.AST) -> bool:
    name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
    return name is not None and _RADIO_ID.search(name) is not None


def _old_id(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value in _OLD_IDS


def _a_radio_by_number(node: ast.AST) -> int:
    """How often the node names radio 1 or 2 by its number: a radio's name compared (==, !=, is, in)
    with 1 or 2, a choice between one and 1 or 2, or a parameter or a keyword of a radio's name that
    is 1 or 2 when none is given (an order, `radio < 1`, is a check of an id, not a radio named)."""
    if isinstance(node, ast.Compare):
        sides = [node.left, *node.comparators]
        numbers = [
            e for side in sides for e in (side.elts if isinstance(side, (ast.Tuple, ast.List, ast.Set)) else [side])
        ]
        return int(
            all(isinstance(op, (ast.Eq, ast.NotEq, ast.Is, ast.IsNot, ast.In, ast.NotIn)) for op in node.ops)
            and any(map(_old_id, numbers))
            and any(map(_radio_name, sides))
        )
    if isinstance(node, ast.IfExp):
        return int((_old_id(node.body) or _old_id(node.orelse)) and any(_radio_name(n) for n in ast.walk(node.test)))
    if isinstance(node, ast.arguments):
        given = [*node.posonlyargs, *node.args]
        pairs = [*zip(given[len(given) - len(node.defaults) :], node.defaults), *zip(node.kwonlyargs, node.kw_defaults)]
        return sum(_RADIO_ID.search(arg.arg) is not None and _old_id(default) for arg, default in pairs)
    if isinstance(node, ast.keyword):
        return int(node.arg is not None and _RADIO_ID.search(node.arg) is not None and _old_id(node.value))
    return 0


def _named(node: ast.AST) -> str | None:
    """The name a node gives or uses: a variable, an attribute, a function, a class, a parameter, a
    keyword of a call, an imported name as it is bound."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return node.name
    if isinstance(node, ast.arg):
        return node.arg
    if isinstance(node, ast.keyword):
        return node.arg
    if isinstance(node, ast.alias):
        return node.asname or node.name.split(".")[-1]
    return None


def radio_words(tree: Tree) -> dict[str, int]:
    """How often each file outside the type modules names a radio or a kind instead of asking it: a
    word of a kind as a string ("fm", "hf", "lora": KINDS, not in a docstring), a name with fm or hf
    as one of its parts (NOT_A_RADIO aside), or radio 1 or 2 by its number (`_a_radio_by_number`).
    """
    out: dict[str, int] = {}
    for rel, source in tree.items():
        if rel.startswith(TYPE_MODULES):
            continue
        module = ast.parse(source)
        prose = {
            id(node.value)
            for node in ast.walk(module)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        }
        count = 0
        for node in ast.walk(module):
            name = _named(node)
            count += (isinstance(node, ast.Constant) and node.value in KINDS and id(node) not in prose) or (
                name is not None and name not in NOT_A_RADIO and _KIND_PART.search(name) is not None
            )
            count += _a_radio_by_number(node)
        if count:
            out[rel] = count
    return out


def radio_words_not_as_listed(found: dict[str, int]) -> dict[str, str]:
    """Each file whose count differs from RADIO_WORDS, with both counts."""
    listed = {rel: n for rel, (n, _owner, _why) in RADIO_WORDS.items()}
    return {
        rel: f"names a radio by fm or hf {found.get(rel, 0)} times; RADIO_WORDS says {listed.get(rel, 0)}"
        for rel in sorted(set(found) | set(listed))
        if found.get(rel, 0) != listed.get(rel, 0)
    }


def sql_outside_the_homes(sites: dict[str, tuple[bool, int]]) -> dict[str, str]:
    """Why each file that touches SQL outside SQL_HOMES is not allowed to, or is allowed to less
    than it does."""
    found: dict[str, str] = {}
    for rel, (imports, calls) in sorted(sites.items()):
        if rel in SQL_HOMES:
            continue
        allowed = SQL_ELSEWHERE.get(rel)
        if allowed is None:
            found[rel] = f"imports sqlite3: {imports}, calls execute: {calls}; it is not in SQL_HOMES or SQL_ELSEWHERE"
        elif (imports, calls) != (allowed[0], allowed[1]):
            found[rel] = (
                f"does (imports sqlite3: {imports}, execute calls: {calls}) but its entry says ({allowed[0]}, {allowed[1]}): lower the entry (never raise it)"
            )
    return found


def sql_text_outside_the_homes(strings: dict[str, list[int]]) -> dict[str, list[int]]:
    """The files that hold a string that begins like a statement and are neither a home of SQL nor
    one of the listed files that touch it: a statement built in one place and run in another passes
    the check on `execute(` and is found here."""
    return {rel: lines for rel, lines in sorted(strings.items()) if rel not in SQL_HOMES and rel not in SQL_ELSEWHERE}


def stale_sql_entries(sites: dict[str, tuple[bool, int]]) -> list[str]:
    """Entries of the two tables that name a file that does not touch SQL (or does not exist)."""
    return sorted(rel for rel in [*SQL_HOMES, *SQL_ELSEWHERE] if rel not in sites)


def is_delivery_package(module: str) -> bool:
    """The packages that are the delivery layer whole: the page's server and the commands
    (everything under them is delivery, whatever its name)."""
    return any(module == package or module.startswith(package + ".") for package in DELIVERY_PACKAGES)


def is_web(module: str) -> bool:
    return module == "neoaprs.web" or module.startswith("neoaprs.web.")


def layer_of(module: str) -> str | None:
    if is_delivery_package(module):
        return "delivery"
    for package, layer in PACKAGE_LAYERS.items():
        if module == package or module.startswith(package + "."):
            return layer
    for layer, names in LAYERS.items():
        if module in {"neoaprs" if n == "neoaprs" else f"neoaprs.{n}" for n in names}:
            return layer
    return None


def violations(graph: dict[str, list[Import]]) -> dict[tuple[str, str], str]:
    """(importer, imported) -> the rule it breaks, for every import of the tree."""
    found: dict[tuple[str, str], str] = {}
    for importer, imports in graph.items():
        mine = layer_of(importer)
        for imp in imports:
            key = (importer, imp.top if imp.top in {"tornado", "pydantic"} else imp.target)
            if imp.internal and imp.target != importer:
                theirs = layer_of(imp.target)
                if mine is None or theirs is None:
                    # an unclassified module is reported by test_every_module_has_a_layer
                    continue
                if theirs not in MAY_IMPORT[mine]:
                    found[key] = f"{mine} imports {theirs}"
                elif (
                    mine == theirs == "adapters"
                    and imp.target not in ADAPTER_BASES
                    and (importer, imp.target) not in ADAPTER_SIBLINGS
                ):
                    found[key] = "an adapter imports a sibling adapter"
            elif not imp.internal:
                if mine in PURE and (imp.target in IO_LIBRARIES or imp.top in IO_LIBRARIES):
                    found[key] = f"{mine} (pure code) imports the I/O library {imp.target}"
                elif imp.top == "serial" and mine != "adapters":
                    found[key] = "pyserial outside the adapters layer"
                elif imp.top == "bleak" and importer not in BLEAK_HOMES:
                    found[key] = "bleak outside neoaprs/btle.py"
                elif imp.top == "tornado" and importer not in TORNADO_HOMES and not is_web(importer):
                    found[key] = "Tornado outside neoaprs/web/"
                elif imp.top == "pydantic" and importer not in PYDANTIC_HOMES:
                    found[key] = "pydantic outside the wire modules of neoaprs/web/"
                elif imp.top in GONE_TOOLKITS:
                    found[key] = "Qt, which has left the code"
                elif imp.top in TOOLKITS and importer not in TOOLKIT_HOMES:
                    found[key] = "a GUI toolkit outside the shells of neoaprs/desktop/"
    return found


def unplaced(tree: Tree) -> list[str]:
    return sorted(m for m in map(module_name, tree) if layer_of(m) is None)


def stale_layers(tree: Tree) -> list[str]:
    modules = {module_name(rel) for rel in tree}
    return sorted(
        f"neoaprs.{n}"
        for names in LAYERS.values()
        for n in names
        if n != "neoaprs" and f"neoaprs.{n}" not in modules and f"neoaprs.{n}" not in PLANNED
    )


def neoaprs_imports_of_web(graph: dict[str, list[Import]]) -> list[tuple[str, str]]:
    return sorted(
        (m, i.target)
        for m, imps in graph.items()
        if layer_of(m) != "delivery"
        for i in imps
        if i.internal and is_web(i.target)
    )


def service_imports_above(graph: dict[str, list[Import]]) -> list[tuple[str, str]]:
    """What neoaprs/services/ must never import: the controller, the admin tools, the process, the
    web layer."""
    return sorted(
        (m, i.target)
        for m, imps in graph.items()
        if layer_of(m) == "services"
        for i in imps
        if i.internal and (layer_of(i.target) in {"app", "delivery"})
    )


def services_imported_outside_the_root(graph: dict[str, list[Import]]) -> list[tuple[str, str]]:
    """Only the composition root builds the services of neoaprs/services/ (rule 7); another module
    that imports one is making its own."""
    return sorted(
        (m, i.target)
        for m, imps in graph.items()
        if m not in SERVICE_BUILDERS and not m.startswith("neoaprs.services")
        for i in imps
        if i.internal and (i.target == "neoaprs.services" or i.target.startswith("neoaprs.services."))
    )


def wire_imports_of_a_sibling(graph: dict[str, list[Import]]) -> list[tuple[str, str]]:
    """A wire module (`neoaprs/web/*wire.py`) imports `neoaprs.web.wirebase` and no sibling: what
    two areas share is in the base. `neoaprs.web.configwire` puts the groups of the areas into the
    one settings model, and `neoaprs.web.protocol` lists every model; both import the wire modules
    by their task. Beside them only the pairs of WIRE_PAIRS: `neoaprs.web.mapwire` imports
    `neoaprs.web.layerwire` and no other sibling."""
    return sorted(
        (m, i.target)
        for m, imps in graph.items()
        if is_web(m) and m.endswith("wire") and m not in WIRE_ASSEMBLERS
        for i in imps
        if i.internal and is_web(i.target) and i.target != "neoaprs.web.wirebase" and (m, i.target) not in WIRE_PAIRS
    )


def through_the_wall(graph: dict[str, list[Import]]) -> list[tuple[str, str]]:
    """Every import that breaks the wall round the layers of traffic: a module of the layers that
    imports one of WALLED, and a module outside them and outside LAYER_IMPORTERS that imports one of
    them."""
    return sorted(
        (m, i.target)
        for m, imps in graph.items()
        for i in imps
        if i.internal
        and i.target != m
        and (
            (m in LAYER_MODULES and i.target.startswith(WALLED))
            or (m not in LAYER_MODULES and m not in LAYER_IMPORTERS and i.target in LAYER_MODULES)
        )
    )


def wiring_outside_the_root(counts: dict[str, int]) -> dict[str, int]:
    return {rel: n for rel, n in counts.items() if rel not in COMPOSITION_ROOTS}


# ---- the real tree -------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real_tree() -> Tree:
    return load_tree()


@pytest.fixture(scope="module")
def graph(real_tree: Tree) -> dict[str, list[Import]]:
    return import_graph(real_tree)


def test_every_module_has_a_layer_and_every_listed_module_exists(real_tree: Tree) -> None:
    assert unplaced(real_tree) == [], (
        "a new module of neoaprs/ must be given its layer in LAYERS (tests/test_architecture.py) before it can be imported by anything"
    )
    assert stale_layers(real_tree) == [], "LAYERS names a module that is gone: delete it from LAYERS"


def test_the_layers_run_one_way_and_the_only_violations_are_the_listed_ones(graph: dict[str, list[Import]]) -> None:
    found = violations(graph)
    new = {k: v for k, v in found.items() if k not in ALLOWED}
    assert not new, (
        "new violations of the layering (fix the import; ALLOWED is only for what already existed):\n"
        + "\n".join(f"  {a} -> {b}: {why}" for (a, b), why in sorted(new.items()))
    )
    stale = sorted(k for k in ALLOWED if k not in found)
    assert not stale, "ALLOWED lists imports that are no longer violations: delete these lines:\n" + "\n".join(
        f"  {a} -> {b}" for a, b in stale
    )


def test_every_allowed_violation_says_why() -> None:
    assert all(len(reason) > 30 for reason in ALLOWED.values())
    assert all(len(reason) > 30 for _, reason in CONNECTS.values())


def test_there_is_no_import_cycle(graph: dict[str, list[Import]]) -> None:
    assert find_cycle(graph) == [], "import cycle: " + " -> ".join(find_cycle(graph))


def test_neoaprs_never_imports_web(graph: dict[str, list[Import]]) -> None:
    assert neoaprs_imports_of_web(graph) == []


def test_services_never_import_the_controller_or_the_page(graph: dict[str, list[Import]]) -> None:
    assert service_imports_above(graph) == []


def test_a_wire_module_imports_the_wire_base_and_no_sibling(graph: dict[str, list[Import]]) -> None:
    assert wire_imports_of_a_sibling(graph) == []


def test_a_wire_module_that_imports_a_sibling_is_found_and_the_assemblers_are_not() -> None:
    g = import_graph(
        {
            "neoaprs/web/stationwire.py": "from .packetwire import PacketRow\nfrom .wirebase import _Model\n",
            "neoaprs/web/packetwire.py": "",
            "neoaprs/web/wirebase.py": "",
            "neoaprs/web/protocol.py": "from .tncwire import TncState\n",
            "neoaprs/web/tncwire.py": "",
            "neoaprs/web/mapwire.py": "from .layerwire import MapLayer\nfrom .packetwire import PacketRow\n",
            "neoaprs/web/layerwire.py": "",
        }
    )
    assert wire_imports_of_a_sibling(g) == [
        ("neoaprs.web.mapwire", "neoaprs.web.packetwire"),
        ("neoaprs.web.stationwire", "neoaprs.web.packetwire"),
    ]


def test_nothing_of_a_layer_of_traffic_reaches_the_stations_the_database_the_packets_or_a_radio(
    graph: dict[str, list[Import]],
) -> None:
    assert through_the_wall(graph) == [], (
        "the wall round the map's layers of traffic: a module of the layers imports one of WALLED, or a module that is not one of LAYER_IMPORTERS imports a module of the layers"
    )


def test_a_layer_module_that_imports_the_station_book_or_a_service_of_the_radios_and_a_module_that_takes_a_layer_into_the_stations_are_found() -> (
    None
):
    g = import_graph(
        {
            "neoaprs/layerthing.py": "from .geo import distance_km\nfrom .stationbook import me_position\n",
            "neoaprs/services/layers.py": "from neoaprs.services.common import Radio\nfrom neoaprs.layerthing import Thing\n",
            "neoaprs/web/layerfeed.py": "from neoaprs.web.packetwindow import PacketWindow\nfrom neoaprs.web.layerwire import LayerThing\n",
            "neoaprs/web/views.py": "from neoaprs.web.layerwire import LayerThing\n",
            "neoaprs/wiring.py": "from neoaprs.services.layers import Layers\nfrom neoaprs.stationbook import StationBook\n",
            "neoaprs/configlayers.py": "from .layerthing import SHIP_SOURCES\n",
            "neoaprs/stationbook.py": "from neoaprs import shiptable\n",
            "neoaprs/geo.py": "",
            "neoaprs/services/common.py": "",
            "neoaprs/web/packetwindow.py": "",
            "neoaprs/web/layerwire.py": "",
            "neoaprs/shiptable.py": "",
        }
    )
    assert through_the_wall(g) == [
        ("neoaprs.layerthing", "neoaprs.stationbook"),
        ("neoaprs.services.layers", "neoaprs.services.common"),
        ("neoaprs.stationbook", "neoaprs.shiptable"),
        # (the composition root, the settings' rows and one layer module
        # of another are not)
        ("neoaprs.web.layerfeed", "neoaprs.web.packetwindow"),
        ("neoaprs.web.views", "neoaprs.web.layerwire"),
    ]


def test_only_the_composition_root_imports_the_services(graph: dict[str, list[Import]]) -> None:
    assert services_imported_outside_the_root(graph) == []


def test_signals_are_connected_in_the_composition_root_only(real_tree: Tree) -> None:
    counts = connect_sites(real_tree)
    for root in COMPOSITION_ROOTS:
        assert counts.get(root), (
            f"{root} is listed as a place for wiring but connects nothing: delete it from COMPOSITION_ROOTS (and name the new root)"
        )
    elsewhere = wiring_outside_the_root(counts)
    expected = {rel: n for rel, (n, _why) in CONNECTS.items()}
    assert elsewhere == expected, (
        "Signal.connect outside the composition root (move the wiring there; the allowlist CONNECTS only shrinks and its counts are exact):\n"
        + repr(elsewhere)
    )


@pytest.mark.slow("reads every module of the program")
def test_the_ways_out_of_the_process_are_the_listed_ones_and_only_the_alert_command_is_a_shell_line(
    real_tree: Tree,
) -> None:
    found = reaches_out(real_tree)
    changed = reach_not_as_listed(found)
    assert changed == {}, (
        "a module starts a program, runs a shell line, replaces the process, opens a URL or the system's browser, or hands a string to pyserial, and REACHES_OUT does not say so (or says what the module no longer does). "
        + "Look at what the place starts or opens, and whether a text from the air, from the page or from a setting can get into it; then make the entry say it:\n"
        + "\n".join(f"  {rel}: {what}" for rel, what in changed.items())
    )
    assert shell_lines(found) == SHELL_LINES, (
        "a shell is given a line somewhere else than in the alert command (neoaprs/services/alerts.py), or a second time there: start the program from a list of arguments"
    )
    assert all(len(why) > 30 for _kinds, why in REACHES_OUT.values())


@pytest.mark.slow("parses every module of the program")
def test_a_radio_is_named_by_fm_or_hf_only_in_the_descriptions_of_the_types_and_the_rest_is_listed_until_its_owner_takes_it_out(
    real_tree: Tree,
) -> None:
    changed = radio_words_not_as_listed(radio_words(real_tree))
    assert changed == {}, (
        "a radio or a kind named by fm or hf outside the descriptions of the types (neoaprs/radiotypes/): ask the radio (its kind, its type's limits, allowed and can, its id) instead, "
        + "so that a third kind needs no line here; a file that names fewer than RADIO_WORDS says lowers its count (an entry at 0 goes):\n"
        + "\n".join(f"  {rel}: {what}" for rel, what in changed.items())
    )
    assert all(owner in ("W3", "open", "kept") and len(why) > 20 for _n, owner, why in RADIO_WORDS.values())


# ---- every rule fails on a violation -------------------------------------------------------------


def tree_of(**files: str) -> Tree:
    return {f"neoaprs/{name}.py": source for name, source in files.items()}


def graph_of(**files: str) -> dict[str, list[Import]]:
    return import_graph(tree_of(**files))


@pytest.mark.slow("parses every module of the program")
def test_the_sound_card_type_and_the_dummy_lora_type_are_described_in_the_type_modules_and_the_code_of_direwolf_names_no_radio_by_its_kind_or_number(
    real_tree: Tree,
) -> None:
    assert (
        all(
            rel.startswith(TYPE_MODULES)
            for rel in ("neoaprs/radiotypes/soundcard.py", "neoaprs/radiotypes/dummylora.py")
        )
        and unplaced({"neoaprs/radiotypes/soundcard.py": ""}) == []
    )
    direwolf = [
        rel
        for rel in real_tree
        if rel.startswith(("neoaprs/direwolf", "neoaprs/childprogram", "neoaprs/usbtie", "neoaprs/winmm"))
    ]
    assert len(direwolf) == 8, direwolf
    found = radio_words(real_tree)
    assert {rel: found[rel] for rel in direwolf if rel in found} == {} and not set(direwolf) & set(RADIO_WORDS), (
        "Direwolf's code asks its radio, as a third kind would need"
    )


def test_a_pure_module_that_imports_an_io_library_is_found() -> None:
    g = graph_of(
        clock="import sqlite3\nfrom urllib.request import urlopen\nimport json\nimport serial\n",
        signal="import os.path\nimport serial.tools.list_ports\n",
    )
    assert violations(g) == {
        ("neoaprs.clock", "sqlite3"): "foundation (pure code) imports the I/O library sqlite3",
        ("neoaprs.clock", "urllib.request"): "foundation (pure code) imports the I/O library urllib.request",
        ("neoaprs.clock", "serial"): "foundation (pure code) imports the I/O library serial",
        ("neoaprs.signal", "os.path"): "foundation (pure code) imports the I/O library os.path",
        (
            "neoaprs.signal",
            "serial.tools.list_ports",
        ): "foundation (pure code) imports the I/O library serial.tools.list_ports",
    }


def test_pyserial_is_for_the_adapters_and_nobody_else() -> None:
    g = graph_of(source="import serial\n", store="import serial\n", controller="from serial import Serial\n")
    assert violations(g) == {
        ("neoaprs.store", "serial"): "pyserial outside the adapters layer",
        ("neoaprs.controller", "serial"): "pyserial outside the adapters layer",
    }


def test_a_lower_layer_that_imports_a_higher_one_is_found() -> None:
    g = graph_of(
        clock="from neoaprs import controller\nfrom neoaprs.source import Source\n",
        controller="",
        source="",
        signal="from .clock import utcnow\nfrom .store import Store\n",
        store="from neoaprs.db import Db\n",
        db="",
    )
    found = violations(g)
    assert found[("neoaprs.clock", "neoaprs.controller")] == "foundation imports app"
    assert found[("neoaprs.clock", "neoaprs.source")] == "foundation imports adapters"
    # a relative import is resolved
    assert found[("neoaprs.signal", "neoaprs.store")] == "foundation imports persistence"
    assert ("neoaprs.signal", "neoaprs.clock") not in found
    # inside persistence anything goes
    assert ("neoaprs.store", "neoaprs.db") not in found


def test_adapters_and_persistence_do_not_import_each_other_and_siblings_only_by_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # (two adapters made up here; tnc -> serialport is the real, allowed pair)
    monkeypatch.setitem(LAYERS, "adapters", [*LAYERS["adapters"], "gps", "nmealine"])
    g = graph_of(
        gps="from neoaprs.store import Store\nfrom neoaprs.nmealine import NmeaLine\nfrom neoaprs.source import Source\nfrom neoaprs.tasks import TaskSet\n",
        store="",
        nmealine="",
        source="",
        tasks="",
        tnc="from neoaprs.serialport import SerialPort\n",
        serialport="",
    )
    assert violations(g) == {
        ("neoaprs.gps", "neoaprs.store"): "adapters imports persistence",
        # the bases every feed shares (source, tasks) and the named siblings may be imported
        ("neoaprs.gps", "neoaprs.nmealine"): "an adapter imports a sibling adapter",
    }


def test_bleak_is_kept_to_the_ble_port() -> None:
    g = graph_of(
        btle="def import_bleak():\n    import bleak\n",
        btserial="import bleak\n",
        clock="from bleak import BleakClient\n",
    )
    assert violations(g) == {
        ("neoaprs.btserial", "bleak"): "bleak outside neoaprs/btle.py",
        ("neoaprs.clock", "bleak"): "foundation (pure code) imports the I/O library bleak",
    }


def test_tornado_and_pydantic_are_kept_to_their_homes() -> None:
    g = graph_of(source="from tornado.httpclient import HTTPRequest\n", store="import pydantic\n")
    g.update(
        import_graph(
            {
                "neoaprs/web/server.py": "import tornado.web\n",
                "neoaprs/web/hub.py": "import pydantic\n",
                "neoaprs/web/stationwire.py": "import pydantic\n",
            }
        )
    )
    assert violations(g) == {
        ("neoaprs.source", "tornado"): "Tornado outside neoaprs/web/",
        ("neoaprs.store", "pydantic"): "pydantic outside the wire modules of neoaprs/web/",
        # (neoaprs.web.stationwire is one of the homes)
        ("neoaprs.web.hub", "pydantic"): "pydantic outside the wire modules of neoaprs/web/",
    }


def test_the_desktop_toolkits_are_kept_to_the_shells() -> None:
    g = import_graph(
        {
            "neoaprs/desktop/webshell.py": "from PySide6.QtCore import QObject\nimport pystray\n",
            "neoaprs/desktop/webdesk.py": "import pystray\nfrom PIL import Image\nimport gi\nfrom PyObjCTools import AppHelper\n",
            "neoaprs/desktop/menu.py": "import webview\nfrom PySide6 import QtWidgets\n",
            "neoaprs/store.py": "import pystray\n",
            "neoaprs/desktop/__init__.py": "",
            "neoaprs/desktop/sizekeep.py": "from gi.repository import Gtk\n",
        }
    )
    assert violations(g) == {
        ("neoaprs.desktop.sizekeep", "gi.repository"): "a GUI toolkit outside the shells of neoaprs/desktop/",
        ("neoaprs.desktop.menu", "webview"): "a GUI toolkit outside the shells of neoaprs/desktop/",
        ("neoaprs.desktop.menu", "PySide6"): "Qt, which has left the code",
        ("neoaprs.desktop.webshell", "PySide6.QtCore"): "Qt, which has left the code",
        ("neoaprs.store", "pystray"): "a GUI toolkit outside the shells of neoaprs/desktop/",
    }


def test_no_module_names_qt_even_for_an_import_by_name() -> None:
    assert [rel for rel, text in load_tree().items() if any(name in text for name in GONE_TOOLKITS)] == []


def test_a_module_nobody_placed_and_a_layer_entry_without_a_file_are_found() -> None:
    assert unplaced(tree_of(clock="", brand_new="")) == ["neoaprs.brand_new"]
    # neoaprs/web/ is delivery, neoaprs/services/ is services
    assert unplaced({"neoaprs/web/anything.py": "", "neoaprs/services/x.py": ""}) == []
    assert "neoaprs.signal" in stale_layers(tree_of(clock=""))


def test_the_planned_modules_are_placed_and_not_stale_and_the_types_of_radio_are_the_domain_whole() -> None:
    assert PLANNED <= {f"neoaprs.{n}" for names in LAYERS.values() for n in names}, (
        "a planned module has its layer in LAYERS"
    )
    assert not set(stale_layers(tree_of(clock=""))) & PLANNED, (
        "a planned module that is not written yet is not a stale entry"
    )
    assert layer_of("neoaprs.radiotypes") == layer_of("neoaprs.radiotypes.mercury") == "domain"
    # a new family of types needs no layer line
    assert unplaced({"neoaprs/radiotypes/dummylora.py": ""}) == []


def test_the_page_the_commands_and_the_process_are_the_delivery_layer_whole() -> None:
    for module in (
        "neoaprs.web",
        "neoaprs.web.server",
        "neoaprs.web.anything",
        "neoaprs.cli",
        "neoaprs.cli.doctor",
        "neoaprs.cli.anything",
        "neoaprs.desktop",
        "neoaprs.desktop.cmd",
        "neoaprs.daemon",
        "neoaprs.__main__",
    ):
        assert layer_of(module) == "delivery", module
    assert layer_of("neoaprs.webs") is None and layer_of("neoaprs.client") is None, (
        "a name that only begins like a delivery package is not one"
    )
    g = import_graph(
        {
            "neoaprs/clock.py": "from neoaprs.cli import doctor\n",
            "neoaprs/cli/doctor.py": "from neoaprs.web import server\nfrom neoaprs.db import Db\n",
            "neoaprs/cli/__init__.py": "",
            "neoaprs/web/server.py": "",
            "neoaprs/db.py": "",
        }
    )
    assert violations(g) == {("neoaprs.clock", "neoaprs.cli.doctor"): "foundation imports delivery"}, (
        "a command may import every layer and the page's server; the foundation may not import a command"
    )
    assert neoaprs_imports_of_web(g) == [], "the commands are delivery, which may name the page's server"
    assert neoaprs_imports_of_web(
        import_graph({"neoaprs/store.py": "import neoaprs.web.api\n", "neoaprs/web/api.py": ""})
    ) == [("neoaprs.store", "neoaprs.web.api")]


def test_a_cycle_is_found_and_a_chain_is_not() -> None:
    assert find_cycle(graph_of(a="import neoaprs.b\n", b="from neoaprs import c\n", c="from neoaprs.a import x\n")) == [
        "neoaprs.a",
        "neoaprs.b",
        "neoaprs.c",
        "neoaprs.a",
    ]
    assert find_cycle(graph_of(a="import neoaprs.b\n", b="import neoaprs.c\n", c="")) == []
    # a lazy import counts
    assert find_cycle(
        import_graph({"neoaprs/a.py": "def f():\n    import neoaprs.b\n", "neoaprs/b.py": "import neoaprs.a\n"})
    ) == ["neoaprs.a", "neoaprs.b", "neoaprs.a"]


def test_neoaprs_importing_web_and_a_service_importing_the_controller_are_found() -> None:
    g = import_graph(
        {
            "neoaprs/clock.py": "import neoaprs.web.api\n",
            "neoaprs/daemon.py": "from neoaprs.web.server import WebServer\n",
            "neoaprs/cli/doctor.py": "import neoaprs.web.server\n",
            "neoaprs/web/api.py": "",
            "neoaprs/web/server.py": "",
            "neoaprs/services/beacon.py": "from neoaprs.controller import Controller\nfrom neoaprs.clock import utcnow\n",
            "neoaprs/controller.py": "",
        }
    )
    # the process (daemon.py) and the commands (cli/) are delivery: they may start the web server
    assert neoaprs_imports_of_web(g) == [("neoaprs.clock", "neoaprs.web.api")]
    assert service_imports_above(g) == [("neoaprs.services.beacon", "neoaprs.controller")]
    assert violations(g)[("neoaprs.services.beacon", "neoaprs.controller")] == "services imports app"


def test_a_module_that_builds_a_service_of_its_own_is_found_and_the_root_and_the_services_themselves_are_not() -> None:
    g = import_graph(
        {
            "neoaprs/app.py": "from .services.beacon import Beacon\n",
            "neoaprs/services/messaging.py": "from .beacon import Beacon\n",
            "neoaprs/services/beacon.py": "",
            "neoaprs/services/__init__.py": "",
            "neoaprs/store.py": "from neoaprs.services.messaging import Messaging\n",
            "neoaprs/web/api.py": "from neoaprs import services\n",
        }
    )
    assert services_imported_outside_the_root(g) == [
        ("neoaprs.store", "neoaprs.services.messaging"),
        ("neoaprs.web.api", "neoaprs.services"),
    ]


def test_connect_is_counted_per_file_and_sqlite_a_socket_and_an_awaited_connect_are_not_a_signal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys.modules[__name__], "COMPOSITION_ROOTS", {"neoaprs/wiring.py"})
    tree = {
        "neoaprs/a.py": "import sqlite3\ndb = sqlite3.connect('x')\nsock.connect(('h', 1))\nsig.connect(f)\nself.client.message.connect(g)\nasync def f():\n    await client.connect()\n",
        "neoaprs/wiring.py": "s.connect(h)\n",
        "neoaprs/web/api.py": "pass\n",
    }
    assert connect_sites(tree) == {"neoaprs/a.py": 2, "neoaprs/wiring.py": 1}
    assert wiring_outside_the_root(connect_sites(tree)) == {"neoaprs/a.py": 2}


def test_sql_is_in_the_homes_of_sql_and_the_list_of_the_rest_only_shrinks(real_tree: Tree) -> None:
    sites = sql_sites(real_tree)
    assert sql_outside_the_homes(sites) == {}, (
        "sqlite3 or execute( outside the homes of SQL (docs/ARCHITECTURE.md, 'The database actor'): write the statement as a function of a connection in storesql.py (or a module beside it):\n"
        + "\n".join(f"  {rel}: {why}" for rel, why in sql_outside_the_homes(sites).items())
    )
    assert stale_sql_entries(sites) == [], "these files no longer touch SQL: delete them from SQL_HOMES / SQL_ELSEWHERE"
    assert not set(SQL_HOMES) & set(SQL_ELSEWHERE), "a file is in SQL_HOMES or in SQL_ELSEWHERE, not both"
    assert all(len(why) > 30 for why in SQL_HOMES.values()) and all(len(why) > 30 for *_, why in SQL_ELSEWHERE.values())


def test_no_statement_is_written_outside_the_homes_of_sql(real_tree: Tree) -> None:
    found = sql_text_outside_the_homes(sql_strings(real_tree))
    assert found == {}, (
        "a string that begins like a SQL statement outside the homes of SQL: write it as a function of a connection in storesql.py (or a module beside it):\n"
        + "\n".join(f"  {rel}: lines {lines}" for rel, lines in found.items())
    )


def test_nothing_reaches_the_file_but_through_the_database_thread(real_tree: Tree) -> None:
    assert forbidden_names(real_tree) == {}, (
        "_flush and before_write are gone with the single writer (neoaprs/db.py): every read and write is an operation of the database thread"
    )


def test_the_homes_of_sql_are_in_the_persistence_layer() -> None:
    assert all(layer_of(rel.removesuffix(".py").replace("/", ".")) == "persistence" for rel in SQL_HOMES)


def test_sql_in_a_file_that_is_not_a_home_is_found_and_the_list_of_the_rest_only_shrinks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        SQL_HOMES, "neoaprs/stationsql.py", "a made-up home of SQL, to show that a home is not looked at"
    )
    monkeypatch.setitem(
        SQL_ELSEWHERE,
        "neoaprs/tool.py",
        (True, 6, "a made-up tool with a connection of its own, to show that the count is exact"),
    )
    tree = {
        "neoaprs/clock.py": "import sqlite3\n",
        "neoaprs/tool.py": "import sqlite3\ndef f(c):\n    c.execute('x')\n    c.executemany('y', [])\n",
        "neoaprs/stationsql.py": "import sqlite3\n",
        "neoaprs/new.py": "def f(c):\n    c.executescript('z')\n",
        "neoaprs/signal.py": "x = 1\n",
        "neoaprs/web/h.py": "from sqlite3 import Row\n",
        "neoaprs/rel.py": "from . import sqlite3\n",
    }
    sites = sql_sites(tree)
    assert sites == {
        "neoaprs/clock.py": (True, 0),
        "neoaprs/tool.py": (True, 2),
        "neoaprs/stationsql.py": (True, 0),
        "neoaprs/new.py": (False, 1),
        "neoaprs/web/h.py": (True, 0),
    }
    found = sql_outside_the_homes(sites)
    # stationsql.py is a home; the tool does 2 and its entry says 6
    assert set(found) == {"neoaprs/clock.py", "neoaprs/tool.py", "neoaprs/new.py", "neoaprs/web/h.py"}
    assert "its entry says (True, 6)" in found["neoaprs/tool.py"]
    assert "neoaprs/stationsql.py" not in found
    # an entry for a file that does not touch SQL (here: any) is stale
    assert "neoaprs/migrations.py" in stale_sql_entries(sites)


def test_a_statement_written_outside_the_homes_is_found_and_prose_is_not(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(
        SQL_HOMES, "neoaprs/stationsql.py", "a made-up home of SQL, to show that a home is not looked at"
    )
    monkeypatch.setitem(
        SQL_ELSEWHERE,
        "neoaprs/tool.py",
        (True, 0, "a made-up tool with a connection of its own, to show that it is not looked at either"),
    )
    tree = {
        "neoaprs/stationbook.py": 'def f(c, cols):\n    s = f"UPDATE station SET {cols} WHERE call = ?"\n    t = "SELECT " + "call"\n    c.go(s, t)\n',
        "neoaprs/stationsql.py": 'def g():\n    return "DELETE FROM station"\n',
        "neoaprs/tool.py": 'x = "INSERT INTO settings VALUES (?)"\n',
        "neoaprs/prose.py": '"""SELECT the stations: a docstring."""\ndef h():\n    """UPDATE the book: a docstring"""\n    # INSERT INTO station is a comment\n    "DELETE FROM station: a bare string"\n    return "an update of the SELECT list, and select * from a lower case word"\n',
    }
    strings = sql_strings(tree)
    assert strings == {"neoaprs/stationbook.py": [2, 3], "neoaprs/stationsql.py": [2], "neoaprs/tool.py": [1]}
    # stationsql.py is a home, tool.py is a listed file that touches SQL
    assert sql_text_outside_the_homes(strings) == {"neoaprs/stationbook.py": [2, 3]}


def test_a_way_out_of_the_process_is_found_under_any_name_and_a_type_or_a_file_that_left_the_list_is_told_apart(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tree = {
        "neoaprs/a.py": "import subprocess as sp\nfrom os import execv as go\nimport asyncio\n\ndef f(start=sp.Popen):\n    go('/bin/x', ['x'])\n\nasync def g(line):\n    await asyncio.create_subprocess_shell(line)\n",
        "neoaprs/b.py": "import subprocess\n\ndef f(process: subprocess.Popen[str], wait: float = subprocess.PIPE) -> subprocess.Popen[str]:\n    raise subprocess.TimeoutExpired('x', 1)\n",
        "neoaprs/c.py": "import urllib.request\nimport serial\n\ndef f(url):\n    import webbrowser\n    webbrowser.open(url)\n    serial.serial_for_url(url)\n    return urllib.request.build_opener().open(url)\n",
        "neoaprs/d.py": "from subprocess import run\n\ndef f(line, loop):\n    run(line, shell=True)\n    run(['ls'], shell=False)\n    loop.subprocess_exec(None, 'ls')\n",
        "neoaprs/e.py": "def f(os, subprocess):\n    return os.path.join(subprocess.run, 'b')\n",
    }
    found = reaches_out(tree)
    # b.py names a type, a constant and an error; e.py imported nothing
    assert found == {
        "neoaprs/a.py": {"program": 1, "exec": 1, "shell": 1},
        "neoaprs/c.py": {"browser": 1, "serial": 1, "url": 1},
        "neoaprs/d.py": {"program": 3, "shell": 1},
    }
    assert shell_lines(found) == {"neoaprs/a.py": 1, "neoaprs/d.py": 1}
    monkeypatch.setattr(
        sys.modules[__name__],
        "REACHES_OUT",
        {
            "neoaprs/a.py": ("program shell exec", "a made-up file that is listed with all it does"),
            "neoaprs/c.py": ("url serial", "a made-up file that began to open the browser after it was listed"),
            "neoaprs/gone.py": ("program", "a made-up file that starts nothing any more"),
        },
    )
    assert reach_not_as_listed(found) == {
        "neoaprs/c.py": "does: url browser serial; REACHES_OUT says: url serial",
        "neoaprs/d.py": "does: program shell; REACHES_OUT says: nothing (it is not listed)",
        "neoaprs/gone.py": "does: nothing; REACHES_OUT says: program",
    }


def test_a_flush_and_a_before_write_are_found_wherever_they_hide() -> None:
    tree = {
        "neoaprs/a.py": "def _flush(self):\n    pass\n",
        "neoaprs/b.py": "def f(store):\n    store._flush()\n",
        "neoaprs/c.py": "def g(s):\n    s.before_write = 1\n",
        "neoaprs/d.py": "flush = 1\n_flush = 2\n",
        "neoaprs/e.py": "def flush_now(): pass\n",
    }
    assert forbidden_names(tree) == {"neoaprs/a.py": [1], "neoaprs/b.py": [2], "neoaprs/c.py": [2], "neoaprs/d.py": [2]}


def test_a_radio_named_by_fm_or_hf_is_found_in_a_string_an_id_and_a_name_and_not_in_prose_a_type_module_another_word_or_the_band(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tree = {
        "neoaprs/a.py": '"""Sent on the hf radio: prose."""\nfrom .radiotype import FM_ID\nif radio.kind == "hf" and radio.id == FM_ID:\n    ctl.hf_port.close()\n',
        "neoaprs/b.py": "def start_hf(fm, *, fm_count=0):\n    return HfScene, offhand, half, f'{kind} hf', 'HF', HF\n",
        "neoaprs/c.py": "x = DUMMY_HF\n",
        "neoaprs/radiotypes/dummy.py": "TYPE = ('hf', HF_LIMITS)\n",
        "neoaprs/radiotype.py": "Kind = Literal['fm', 'hf']\n",
    }
    # a: the alias and the use of FM_ID, "hf", hf_port; b: start_hf, fm, fm_count, HF (HfScene, half
    # and the texts are no word of a kind)
    assert radio_words(tree) == {"neoaprs/a.py": 4, "neoaprs/b.py": 4}
    monkeypatch.setattr(
        sys.modules[__name__],
        "RADIO_WORDS",
        {
            "neoaprs/a.py": (4, "W3", "a made-up file that is listed as it is"),
            "neoaprs/b.py": (5, "W3", "a made-up file that named one more before"),
            "neoaprs/gone.py": (2, "W3", "a made-up file that names none any more"),
        },
    )
    assert radio_words_not_as_listed(radio_words(tree)) == {
        "neoaprs/b.py": "names a radio by fm or hf 4 times; RADIO_WORDS says 5",
        "neoaprs/gone.py": "names a radio by fm or hf 0 times; RADIO_WORDS says 2",
    }
    tree["neoaprs/d.py"] = "LORA = rules.kind == 'fm'\n"
    assert (
        radio_words_not_as_listed(radio_words(tree))["neoaprs/d.py"]
        == "names a radio by fm or hf 1 times; RADIO_WORDS says 0"
    )


def test_the_word_lora_and_radio_1_or_2_by_its_number_are_found_and_an_order_of_ids_or_another_id_is_not() -> None:
    tree = {
        "neoaprs/a.py": "if k == 'lora' or radio.id == 2 or radio_id != 1 or spec.radio in (1, 2):\n    pass\n",
        "neoaprs/b.py": "def f(db, radio, *, radio_id=1, holder_radio_id=2):\n    return 1 if radio is None else radio\n",
        "neoaprs/c.py": "g(radio_id=2)\nok = radio < 1 or record.msg_id == 1 or n == 2 or radio_id == 3\nx = None if record.msg_id is None else 1\n'''lora'''\n",
        "neoaprs/radiotypes/x.py": "KIND = 'lora'\nif radio.id == 1:\n    pass\n",
    }
    # a: 'lora' and three comparisons; b: two defaults and the choice; c: the keyword (an order, a
    # message's id, a number of nothing, radio 3 and the prose are none)
    assert radio_words(tree) == {"neoaprs/a.py": 4, "neoaprs/b.py": 3, "neoaprs/c.py": 1}
