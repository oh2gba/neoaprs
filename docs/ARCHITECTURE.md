# Architecture and its ratchets

This file says what the layers are, what the limits are, and how the tests that hold them work. NeoAPRS is one process with one asyncio loop and one database thread.

## The layers

Imports run down this table, never up. `tests/test_architecture.py` reads the imports of every file in `neoaprs/` (lazy imports inside functions included) and holds the map.

The tables of this document that are that test's data (this one, the rules after it, and the lists of what is still allowed under "The ratchets" and in "The database actor") are made from it by
`scripts/doc-arch --write`, and `tests/test_docs.py` fails when one differs. Change `LAYERS` and the lists in the test, run the script, commit both.

<!-- doc-arch:layers -->
| layer | modules | may import | may not import |
| --- | --- | --- | --- |
| foundation | `clock signal coded policy projectserver pause units recent txdoor callsign geo pmtilesformat symbols kiss ax25 airpack aprsposition aprsmice aprsmiceout aprsmessage aprsparse aprsweather aprsthirdparty aprsisline aprsextension aprsfreq aprsstorm aprslocator pskreport aprstelemetry aprsnmea gpsfix smartbeacon packet packetcodec message bulletin decay tncmode tncsend framedamage tncprofile pref route learnedpath digikind crossrule reach chain mapstate radiosearch serialboards versions skeds chat neo digilog updateasset releasenotes device devicedata airports airportdata hourcount dummyroutes dummyframes dummyscene dummyhfscene dummyqru igaterules cipher frequencylist mercury mercurystall mercurycards mercuryscope channelbusy busyhold reading bundled radiotype direwolf tnc2line tnc2text dummylorascene lorasignal layerthing readsb radarcape aisdecode digitraffic openwaters shiptable satellites satellitelist satelliteview bthenum openfailure rigmodels` | foundation | domain, adapters, persistence, services, app, delivery, and any I/O library |
| domain | `alertcommand config configlayers configlegacy configstatus configtypes configvalues interlock station stationnotes stationbook shown aloha ownobject ownbulletin qrutext configradios radiospec messagerule beaconrule emailrule sendonrule claims stationchoices pairsetting rigsetting rigchecks timetable`, and everything in `neoaprs/radiotypes/` | foundation, domain | adapters, persistence, services, app, delivery, and any I/O library |
| adapters | `source tasks serialport serialholders serialprobe btsdp btserial btle btpaired androidbt winbluetooth portgate tnc tncport tnchealth callbackport dummyline dummyworlds tncsearch tncwatchdog tncentry tncfollow tnclines tncreader tnctextreader childenv rigconnect rigctld rigptt rigkeyer rigfollow rigprogram riglink rigbackends rigcontrol radiodial gpsfeed aprsis pmtilesarchive pmtilesplan pmtilesrange pmtilescut worldmap updatefetch updatedownload selfreplace childprogram hamlib winchild winask mercuryhelper mercuryruns tcplisten mercurystale mercurycontrol mercurymodem mercurychoice mercuryclaims mercurychannel mercuryscoping mercuryui websocketclient mercuryspeaker mercurytune httpstrust nodevices personal radiodriver tncdriver mercurydriver winmm soundmixer winmixer cardlevels soundserver soundwatch direwolfprogram modemstate modemstart keyingport cardbusy direwolfmodem direwolftune direwolfdriver usbtie usbinterface loraboard loralist aisfeed` | foundation, domain, adapters | persistence, services, app, delivery |
| persistence | `store migrations migrationlog migrationsteps1to11 migrationsteps12to21 migrationsteps22on backupfolder durable instancelock stopfile walcare dbfile dberror dbstats dbthread db dbopen storesql paths dblog packetsql packetlog packetstatsql packetstats messagesql peoplesql messagelog bulletinsql bulletinlog weathersql weatherlog ownsql ownlog supportsql pretendsql stationsql radiosql migrationsteps31 migrationsteps32 migrationsteps34 migrationsteps35 migrationsteps36 migrationsteps37 migrationsteps38 migrationsteps39 migrationsteps40 migrationsteps41 migrationsteps42 migrationsteps43 migrationsteps44 migrationsteps45 migrationsteps46 migrationsteps47 migrationsteps48 migrationsteps49 migrationsteps50 migrationsteps51 migrationsteps52 migrationsteps53 migrationsteps54` | foundation, domain, persistence | adapters, services, app, delivery |
| services | everything in `neoaprs/services/` | foundation, domain, adapters, persistence, services | app, delivery |
| app | `controller app wiring radioregistry radioedits radioflows radiohealth pretend` | foundation, domain, adapters, persistence, services, app | delivery |
| delivery | `neoaprs/web/*`, `neoaprs/cli/*`, `neoaprs/desktop/*`, `neoaprs/daemon`, `neoaprs/__main__` | foundation, domain, adapters, persistence, services, app, delivery | - |
<!-- /doc-arch -->

Besides the direction:

<!-- doc-arch:rules -->
* The I/O libraries that foundation and domain may not import (pyserial, `serial`, is one of them): `asyncio bleak fcntl http.client http.server os pty select selectors serial shutil socket sqlite3 ssl subprocess tempfile termios tornado urllib.request`.
* pyserial (`serial`) only in the adapters layer.
* Among the adapters only the bases every feed shares may be imported: `neoaprs.nodevices`, `neoaprs.rigconnect`, `neoaprs.source`, `neoaprs.tasks`; and the sibling pairs: `neoaprs.btpaired` and `neoaprs.androidbt`, `neoaprs.btpaired` and `neoaprs.winbluetooth`, `neoaprs.btserial` and `neoaprs.btsdp`, `neoaprs.btserial` and `neoaprs.winbluetooth`, `neoaprs.callbackport` and `neoaprs.serialport`, `neoaprs.cardbusy` and `neoaprs.mercuryhelper`, `neoaprs.cardlevels` and `neoaprs.soundmixer`, `neoaprs.cardlevels` and `neoaprs.winmixer`, `neoaprs.childprogram` and `neoaprs.childenv`, `neoaprs.childprogram` and `neoaprs.soundserver`, `neoaprs.childprogram` and `neoaprs.tcplisten`, `neoaprs.childprogram` and `neoaprs.winchild`, `neoaprs.direwolfdriver` and `neoaprs.cardlevels`, `neoaprs.direwolfdriver` and `neoaprs.direwolfmodem`, `neoaprs.direwolfdriver` and `neoaprs.mercurychoice`, `neoaprs.direwolfdriver` and `neoaprs.mercurydriver`, `neoaprs.direwolfdriver` and `neoaprs.radiodriver`, `neoaprs.direwolfdriver` and `neoaprs.rigcontrol`, `neoaprs.direwolfdriver` and `neoaprs.soundmixer`, `neoaprs.direwolfdriver` and `neoaprs.tnc`, `neoaprs.direwolfmodem` and `neoaprs.direwolfprogram`, `neoaprs.direwolfmodem` and `neoaprs.direwolftune`, `neoaprs.direwolfmodem` and `neoaprs.mercurychoice`, `neoaprs.direwolfmodem` and `neoaprs.mercuryclaims`, `neoaprs.direwolfmodem` and `neoaprs.mercuryhelper`, `neoaprs.direwolfmodem` and `neoaprs.modemstart`, `neoaprs.direwolfmodem` and `neoaprs.modemstate`, `neoaprs.direwolfmodem` and `neoaprs.rigfollow`, `neoaprs.direwolfmodem` and `neoaprs.serialprobe`, `neoaprs.direwolfmodem` and `neoaprs.soundserver`, `neoaprs.direwolfmodem` and `neoaprs.soundwatch`, `neoaprs.direwolfmodem` and `neoaprs.usbtie`, `neoaprs.direwolfmodem` and `neoaprs.winmm`, `neoaprs.direwolfprogram` and `neoaprs.childprogram`, `neoaprs.direwolftune` and `neoaprs.childprogram`, `neoaprs.direwolftune` and `neoaprs.direwolfprogram`, `neoaprs.dummyline` and `neoaprs.serialport`, `neoaprs.dummyline` and `neoaprs.tncport`, `neoaprs.dummyworlds` and `neoaprs.dummyline`, `neoaprs.dummyworlds` and `neoaprs.serialport`, `neoaprs.dummyworlds` and `neoaprs.tncport`, `neoaprs.gpsfeed` and `neoaprs.callbackport`, `neoaprs.gpsfeed` and `neoaprs.serialport`, `neoaprs.hamlib` and `neoaprs.childprogram`, `neoaprs.keyingport` and `neoaprs.cardbusy`, `neoaprs.keyingport` and `neoaprs.serialholders`, `neoaprs.loraboard` and `neoaprs.btle`, `neoaprs.loraboard` and `neoaprs.loralist`, `neoaprs.loraboard` and `neoaprs.tncport`, `neoaprs.loraboard` and `neoaprs.tncwatchdog`, `neoaprs.mercurychoice` and `neoaprs.serialprobe`, `neoaprs.mercuryclaims` and `neoaprs.mercuryhelper`, `neoaprs.mercuryclaims` and `neoaprs.mercuryspeaker`, `neoaprs.mercuryclaims` and `neoaprs.mercurystale`, `neoaprs.mercuryclaims` and `neoaprs.soundserver`, `neoaprs.mercurydriver` and `neoaprs.cardlevels`, `neoaprs.mercurydriver` and `neoaprs.dummyline`, `neoaprs.mercurydriver` and `neoaprs.mercuryclaims`, `neoaprs.mercurydriver` and `neoaprs.mercuryhelper`, `neoaprs.mercurydriver` and `neoaprs.mercurymodem`, `neoaprs.mercurydriver` and `neoaprs.radiodriver`, `neoaprs.mercurydriver` and `neoaprs.rigcontrol`, `neoaprs.mercurydriver` and `neoaprs.soundmixer`, `neoaprs.mercurydriver` and `neoaprs.tnc`, `neoaprs.mercuryhelper` and `neoaprs.childprogram`, `neoaprs.mercuryhelper` and `neoaprs.winchild`, `neoaprs.mercurymodem` and `neoaprs.mercurychannel`, `neoaprs.mercurymodem` and `neoaprs.mercurychoice`, `neoaprs.mercurymodem` and `neoaprs.mercuryclaims`, `neoaprs.mercurymodem` and `neoaprs.mercurycontrol`, `neoaprs.mercurymodem` and `neoaprs.mercuryhelper`, `neoaprs.mercurymodem` and `neoaprs.mercuryruns`, `neoaprs.mercurymodem` and `neoaprs.mercuryscoping`, `neoaprs.mercurymodem` and `neoaprs.mercuryspeaker`, `neoaprs.mercurymodem` and `neoaprs.mercurystale`, `neoaprs.mercurymodem` and `neoaprs.mercurytune`, `neoaprs.mercurymodem` and `neoaprs.modemstart`, `neoaprs.mercurymodem` and `neoaprs.modemstate`, `neoaprs.mercurymodem` and `neoaprs.rigfollow`, `neoaprs.mercurymodem` and `neoaprs.serialprobe`, `neoaprs.mercurymodem` and `neoaprs.soundwatch`, `neoaprs.mercuryruns` and `neoaprs.childprogram`, `neoaprs.mercuryruns` and `neoaprs.mercurycontrol`, `neoaprs.mercuryruns` and `neoaprs.mercuryhelper`, `neoaprs.mercuryruns` and `neoaprs.tcplisten`, `neoaprs.mercuryscoping` and `neoaprs.mercuryui`, `neoaprs.mercurystale` and `neoaprs.childprogram`, `neoaprs.mercurystale` and `neoaprs.mercuryhelper`, `neoaprs.mercuryui` and `neoaprs.websocketclient`, `neoaprs.modemstart` and `neoaprs.cardbusy`, `neoaprs.modemstart` and `neoaprs.keyingport`, `neoaprs.pmtilesarchive` and `neoaprs.httpstrust`, `neoaprs.pmtilescut` and `neoaprs.pmtilesarchive`, `neoaprs.pmtilescut` and `neoaprs.pmtilesplan`, `neoaprs.pmtilescut` and `neoaprs.pmtilesrange`, `neoaprs.pmtilesplan` and `neoaprs.pmtilesrange`, `neoaprs.pmtilesrange` and `neoaprs.httpstrust`, `neoaprs.pmtilesrange` and `neoaprs.pmtilesarchive`, `neoaprs.radiodial` and `neoaprs.rigcontrol`, `neoaprs.radiodriver` and `neoaprs.cardlevels`, `neoaprs.radiodriver` and `neoaprs.direwolfmodem`, `neoaprs.radiodriver` and `neoaprs.mercurymodem`, `neoaprs.radiodriver` and `neoaprs.tnc`, `neoaprs.rigbackends` and `neoaprs.childprogram`, `neoaprs.rigbackends` and `neoaprs.rigctld`, `neoaprs.rigbackends` and `neoaprs.riglink`, `neoaprs.rigbackends` and `neoaprs.rigprogram`, `neoaprs.rigbackends` and `neoaprs.rigptt`, `neoaprs.rigcontrol` and `neoaprs.childprogram`, `neoaprs.rigcontrol` and `neoaprs.rigbackends`, `neoaprs.rigcontrol` and `neoaprs.rigfollow`, `neoaprs.rigcontrol` and `neoaprs.rigkeyer`, `neoaprs.rigcontrol` and `neoaprs.rigptt`, `neoaprs.rigcontrol` and `neoaprs.serialprobe`, `neoaprs.rigfollow` and `neoaprs.rigkeyer`, `neoaprs.rigfollow` and `neoaprs.rigptt`, `neoaprs.rigkeyer` and `neoaprs.rigptt`, `neoaprs.riglink` and `neoaprs.rigptt`, `neoaprs.rigprogram` and `neoaprs.childprogram`, `neoaprs.rigprogram` and `neoaprs.hamlib`, `neoaprs.rigprogram` and `neoaprs.keyingport`, `neoaprs.rigprogram` and `neoaprs.tcplisten`, `neoaprs.serialholders` and `neoaprs.serialport`, `neoaprs.serialport` and `neoaprs.androidbt`, `neoaprs.serialport` and `neoaprs.btle`, `neoaprs.serialport` and `neoaprs.btserial`, `neoaprs.serialport` and `neoaprs.portgate`, `neoaprs.serialprobe` and `neoaprs.androidbt`, `neoaprs.serialprobe` and `neoaprs.btpaired`, `neoaprs.serialprobe` and `neoaprs.serialholders`, `neoaprs.serialprobe` and `neoaprs.serialport`, `neoaprs.soundserver` and `neoaprs.childenv`, `neoaprs.soundwatch` and `neoaprs.mercuryhelper`, `neoaprs.soundwatch` and `neoaprs.soundserver`, `neoaprs.tnc` and `neoaprs.dummyline`, `neoaprs.tnc` and `neoaprs.dummyworlds`, `neoaprs.tnc` and `neoaprs.serialholders`, `neoaprs.tnc` and `neoaprs.serialport`, `neoaprs.tnc` and `neoaprs.serialprobe`, `neoaprs.tnc` and `neoaprs.tncentry`, `neoaprs.tnc` and `neoaprs.tncfollow`, `neoaprs.tnc` and `neoaprs.tnchealth`, `neoaprs.tnc` and `neoaprs.tnclines`, `neoaprs.tnc` and `neoaprs.tncport`, `neoaprs.tnc` and `neoaprs.tncreader`, `neoaprs.tnc` and `neoaprs.tncsearch`, `neoaprs.tnc` and `neoaprs.tnctextreader`, `neoaprs.tnc` and `neoaprs.tncwatchdog`, `neoaprs.tncdriver` and `neoaprs.dummyline`, `neoaprs.tncdriver` and `neoaprs.radiodriver`, `neoaprs.tncdriver` and `neoaprs.serialprobe`, `neoaprs.tncdriver` and `neoaprs.tnc`, `neoaprs.tncfollow` and `neoaprs.serialport`, `neoaprs.tncfollow` and `neoaprs.serialprobe`, `neoaprs.tnchealth` and `neoaprs.tncport`, `neoaprs.tnchealth` and `neoaprs.tncreader`, `neoaprs.tnchealth` and `neoaprs.tnctextreader`, `neoaprs.tncport` and `neoaprs.callbackport`, `neoaprs.tncreader` and `neoaprs.loraboard`, `neoaprs.tncreader` and `neoaprs.tncentry`, `neoaprs.tncreader` and `neoaprs.tncport`, `neoaprs.tncreader` and `neoaprs.tncwatchdog`, `neoaprs.tncsearch` and `neoaprs.serialport`, `neoaprs.tncsearch` and `neoaprs.serialprobe`, `neoaprs.tnctextreader` and `neoaprs.tncport`, `neoaprs.tnctextreader` and `neoaprs.tncreader`, `neoaprs.updatedownload` and `neoaprs.httpstrust`, `neoaprs.updatefetch` and `neoaprs.httpstrust`, `neoaprs.updatefetch` and `neoaprs.updatedownload`, `neoaprs.winask` and `neoaprs.winchild`, `neoaprs.winmixer` and `neoaprs.soundmixer`, `neoaprs.worldmap` and `neoaprs.pmtilesarchive`.
* bleak (the extra `ble`) only in `neoaprs/btle.py`.
* Tornado only in `neoaprs/web/`.
* pydantic only in the wire modules of `neoaprs/web/`: `neoaprs/web/beaconwire.py`, `neoaprs/web/bulletinwire.py`, `neoaprs/web/chatwire.py`, `neoaprs/web/configwire.py`, `neoaprs/web/digiwire.py`, `neoaprs/web/dispatch.py`, `neoaprs/web/doctorwire.py`, `neoaprs/web/emailwire.py`, `neoaprs/web/generalwire.py`, `neoaprs/web/gpswire.py`, `neoaprs/web/historywire.py`, `neoaprs/web/hostwire.py`, `neoaprs/web/hubwire.py`, `neoaprs/web/igatewire.py`, `neoaprs/web/layerwire.py`, `neoaprs/web/mapwire.py`, `neoaprs/web/messagewire.py`, `neoaprs/web/neowire.py`, `neoaprs/web/outbound.py`, `neoaprs/web/ownwire.py`, `neoaprs/web/packetwire.py`, `neoaprs/web/portwire.py`, `neoaprs/web/prefwire.py`, `neoaprs/web/protocol.py`, `neoaprs/web/pskwire.py`, `neoaprs/web/qruwire.py`, `neoaprs/web/radiowire.py`, `neoaprs/web/replaywire.py`, `neoaprs/web/satellitewire.py`, `neoaprs/web/skedwire.py`, `neoaprs/web/stationwire.py`, `neoaprs/web/supportwire.py`, `neoaprs/web/tncwire.py`, `neoaprs/web/updatewire.py`, `neoaprs/web/weatherwire.py`, `neoaprs/web/wirebase.py`.
* The desktop app's toolkits (`AppKit Foundation PIL PyObjCTools WebKit gi objc pystray webview`, the extra `app`) only in the shells: `neoaprs/desktop/webdesk.py`, `neoaprs/desktop/webnav.py`, `neoaprs/desktop/webshell.py`, `neoaprs/desktop/webzoom.py`.
<!-- /doc-arch -->

No import cycle at all. Every module of `neoaprs/` has a layer (a new file fails the test until you place it).

Nothing outside the delivery layer imports `neoaprs.web` (the page's server, a package of `neoaprs/` since it is part of what a wheel carries): only the process
(`neoaprs/daemon.py`) and the commands (`neoaprs/cli/`) name it.

The ways out of the process are a list too. A module that starts a program, gives a line to a shell, puts another program in the place of this one, opens a URL or the system's browser, or hands a
string to pyserial is in `REACHES_OUT` of the test, with the kinds it does and why it may; the alert command (`neoaprs/services/alerts.py`) is the one place a shell is given a line (`SHELL_LINES`).
The list is exact, so a new place fails the test until somebody has looked at it. A plain connection to a host and a port (APRS-IS, gpsd, rigctld, the Mercury modem) is not on it.

What each layer is for:

* **foundation**: pure code, no I/O library.
  * Time and signals: `clock`, `signal`.
  * Rules and coding: the call and SSID rules (`callsign`), geometry (`geo`), the units of the air against the metric ones (`units`), the keys seen lately for a duplicate check (`recent`), the symbol tables (`symbols`), KISS framing (`kiss`), AX.25 frame coding (`ax25`).
  * The APRS decoders (`aprs*`) and the `Packet` they produce, which carries how it reached us (`via`: `rf`, `rf-gated` or `is`). `aprsweather` reads the weather fields of a weather station's position or a positionless report
    into metric values, `aprsthirdparty` the packet inside a third-party frame an iGate sent, and `aprsisline` a line of APRS-IS (TNC2 text with its q-construct) into a packet that came `via="is"`.
  * `igaterules`: which of the frames heard on the radio a receive-only iGate puts on APRS-IS, and the line each becomes (the specification's rules, the path as heard, `qAO` and the iGate's call, a third-party packet opened and judged again).
  * `packetcodec`: a packet as a row of the packet table, a time as text, the JSON of what the parser made.
  * `message`: a message as a value, who a message is for, what text may be sent, when the next attempt is due. `bulletin`: which addressees are the message
    board's, and a bulletin as the board keeps it.
  * `route`: how a packet reached us (the route out of the starred addresses of a path, its text, the path to send by, the count of a station's routes).
    `chain`: the delivery chain of a message we sent (its attempts, the hops of a path that a copy heard back shows used).
  * `reach`: how a packet from the internet got there in plain words (the iGate that heard it on the radio and the digipeaters before it, or an app that sent it, read from the q-construct of its path) and the two latest routes of a station that the map draws.
  * `device`: what a station runs, from the destination call of its packets or the type code of a Mic-E packet, by the APRS device identification list
    (`devicedata`, a snapshot made by `scripts/gen-devices.py`: CC BY-SA 2.0, from aprsorg/aprs-deviceid, which the daemon never fetches).
  * `airports`: the place of an airport by its ICAO code, which a card names an aircraft's departure and destination from (`airportdata`, a snapshot made by `scripts/gen-airports.py`: public domain, from OurAirports, which the daemon never fetches).
  * `pref`: what the operator set for a station, as a value. `mapstate`: the base map's files, estimate and job as plain values.
  * `tncmode`: a KISS stream or command-mode text, the mode detector of the TNC. `decay`: when what we send of our own accord goes out again (the
    specification's decay algorithm, the net cycle time of a path, the schedules of a bulletin and of a kill).
  * `policy`: the fixed numbers that are not settings (how long things are kept, the keep-alive time).
  * `rigmodels`: the radio models of the carried rigctld (`rigmodels.json`, written by `scripts/gen-rigmodels`), which `hamlib` starts the program for.
* **domain**:
  * `stationbook`: the stations as the packets tell them (who, where, when last, the track, the latest weather; objects and items, ours marked `own`; us). The
    tracks and the weather the database kept are seeded at the start. `station` is the station as a value (with what each radio heard of it by the radio's id, `heard_by`), `stationnotes` what a packet says of its sender that the
    book notes (does it do messages; its packets of the last hour, which `hourcount` keeps as a count for each minute, so that a busy station costs no more than a quiet one).
  * `aloha`: the ALOHA circle of WB4APR, the distance round our position within which the stations heard on RF fill the channel (`policy.py` has the numbers). The service
    `services/aloha.py` works it out again every minute and when our position moves.
  * `config`: the settings as one immutable value, each key checked.
  * `stationchoices`: the operator's radio by station, kept by the radio's id in the state row `messages/radio_by_station` (the registry is one of these).
  * `ownobject` and `ownbulletin`: an object, an item or a bulletin of ours as a value, what it must keep to be sent, and the information field it makes.
  * `rigsetting`: a radio's control as its settings name it (none, a radio model, the operator's rigctld or flrig) and what it claims; `rigchecks`: the rules between the control, its CAT port and speed and the keying, applied to a change before it is stored.
* **adapters**: the world outside, the serial line and the TNC.
  * `serialport` is the line on every system: a device path, or a `socket://`, `tcp://`, `bt://` or `ble://` address (no other pyserial scheme) (KISS over TCP), opened in a thread with DTR and RTS set low as soon as the open allows,
    read by a thread and written by a thread of its own that hand the bytes to the loop with `call_soon_threadsafe`. No descriptor is given to the loop, which
    Windows could not wait for.
  * `btserial` is the classic Bluetooth serial port (`bt://`, an RFCOMM socket as a pyserial port, the channel looked up by `btsdp`); `btpaired` lists the paired devices; `winbluetooth` is what Windows' own libraries answer for both (the paired devices by name, a device's serial channels). `btle` is a Bluetooth LE KISS TNC as a port
    (`ble://`): the small pyserial interface that `serialport` uses, over bleak running on a thread and event loop of its own, which notifies into a queue that `read` drains and takes `write` in pieces of the link's MTU.
    bleak is an optional extra (`ble`) and `btle` is the only module that imports it, when such a port is opened.
  * `serialholders` says which program has a device open (Linux, through /proc). `serialprobe` lists the ports of the machine and, on Linux only, searches the globs of `serial/pattern` for the radio.
  * `aprsis` is the connection to an APRS-IS server for the receive-only iGate: the greeting, the login line, `# logresp` (verified or not), the keep-alive both ways, a bounded write queue that drops the oldest line when the server is slow, the back-off. It only writes: what the server sends is read to keep the connection honest and thrown away, and nothing hands it to anything.
  * `source` is the base every feed shares (state, problem, counts, the latest lines, the back-off). `tasks` is the set of tasks one owner starts.
  * The TNC has three parts of its own: `tncsearch` (the search for the radio among the ports), `tncwatchdog` (the keep-alive: when an open line goes quiet,
    check that the radio is there; probe it while it is silent; reopen the port now and then) and `tncreader` (what the bytes of the open line say: the mode, the entry into KISS and its
    repeats, the settle time, the KISS frames handed on; the `Tnc` holds the line and the states).
    A third, `tncfollow`, is for where the radio is not searched for (Windows, macOS): the USB adapter of the named port is remembered, and a COM port that comes back with another number is opened.
  * `worldmap` finds the world map that ships with the program (`neoaprs/maps/basemap-world.pmtiles`, package data: in a clone, a wheel, an AppImage's or a .deb's site-packages, the Windows app's `_internal`) and picks the one to serve: the data folder's own if it is a good PMTiles file, else the shipped one.
  * The Mercury HF modem's UI interface: `websocketclient` is a small RFC 6455 client over asyncio streams (Tornado may be imported by `neoaprs/web/` only), `mercuryui` the link to the program's UI websocket on the loopback (opened again after the back-off, told once in the log when it cannot be reached, the spectrum feed asked for only while wanted), `mercuryscoping` the half of the modem part that owns it (the rows of the waterfall, two spectra to a row, made all the time and the last ten minutes kept, the transmit gain set live, the peak the status says) and `mercurychannel` the other half (`keyed`, `busy`, `snr` and the `hold` the Tnc asks about); the pure values, the spectrum frame, the commands, the row meter, the rows kept and their frame and the bands of the busy detector, are `mercuryscope` in the foundation, and `channelbusy` holds the detectors that read those bands (Mercury's own, worked again, and the automatic control that is the channel's state while the spectrum is read: docs/mercury.md). The pages that have the scope open are `neoaprs/web/scopefeed.py`, which sends a page that begins to look the rows kept of the seconds it asks for and then each row as a binary frame, the hand-over decided there (PROTOCOL.md, Binary frames; the page parses them in `ui/src/lib/scoperow.ts` and keeps them for its life in `ui/src/lib/scopememory.ts`, as long as its tallest picture shows).
  * The Mercury HF modem: `mercuryhelper` is the Mercury program as a child of the daemon (the one NeoAPRS ships, found where `bundled.py` says; given free ports; started and read by a thread; stopped; a stale one of ours ended; `mercury -z` for the sound cards),
    `mercurycontrol` its control port (`PTT ON/OFF`, `BUSY ON/OFF`, `SN`) as a second connection, and `mercurymodem` the part that owns both: the configuration written from the settings, the restart after the back-off, and the hold the Tnc asks about while a frame is on the air or the channel is busy. The pure values (the mode, the frame cap, the keying, the command line, the parsers) are `mercury` in the foundation.
  * The drivers of the types of radio (`radiodriver` is what a driver is): `tncdriver.py` and `mercurydriver.py` say how a radio's settings become its line's (`line_settings`, `modem_settings`: the modem's port is the one the modem part chose).
  * The base map is cut out of a big PMTiles archive (the Protomaps daily build of the whole world, or a file) by the program itself, on a thread so that it works on every event loop: `pmtilesformat` (foundation) is
    the format, version 3 (the header, the directories, the tile ids, the tiles a box touches), `pmtilesrange` reads the bytes from a file or from a web server with range requests (tried again, stopped at once),
    `pmtilesplan` works out from the directories what the cut fetches and writes (its size is known before a tile is fetched: the dry run), `pmtilescut` fetches the tiles in few requests and writes the archive
    (a `.part` file moved into place when whole), and `pmtilesarchive` holds the rest: the header of a file, moving a file into place, the latest daily build.
* **persistence**: the database file on the database thread.
  * The actor, the migrations and the settings: `store`, `storesql`, and the radios with their own settings: `radiosql`. The steps of the migrations are frozen in `migrationsteps1to11`, `migrationsteps12to21`, `migrationsteps22on`, `migrationsteps31` (the radios as rows), `migrationsteps32` (the air rows, what each radio heard of a station, the stations' paths and the objects by radio) and `migrationsteps34` (no main radio: the ticks it stood for, a bulletin's radios); from 35 on, one file for each step, `migrationsteps35` and up (the table of SQL homes below says what each does).
  * `supportsql` is the read-only statements of the support bundle. `dblog` is what the logs below share: the database they run on and the ways they ask it, each of which says no instead of raising.
  * `packetlog` (every packet and the station cache, appended without waiting) with `packetsql`, and with `stationsql` for what each radio heard of a station (`station_radio`), kept and deleted with the station's row.
  * `messagelog` (every message we sent and every one sent to us: an insert that is awaited, state updates appended, the attempts and the hops heard back of
    each message of ours appended; and the table `station_pref`) with `messagesql`, and with `stationsql` for the path of a station on a radio (`station_path`).
  * `bulletinlog` (the message board: one row for each sender and slot, appended) with `bulletinsql`; `ownlog` (our own objects, items and bulletins with where
    each schedule stands) with `ownsql`; `weatherlog` (every observation of a weather station, appended, for the trend graphs; made once from the packets
    already kept when it is empty) with `weathersql`.
* **services**: stateful parts above the layers below, in `neoaprs/services/`.
  * The beacon of each radio (`services/beacon.py`: our position packet on that radio, on an interval and on request, made by the station's one maker of frames, `services/beaconframe.py`, which also makes the status report, the queries' position and the iGate's position field) and, with it, the status report
    (`services/rigstatus.py`). They keep when they last sent in rows of the settings table (`services/memory.py`), so that a restart keeps the schedule.
  * Messaging (`services/messaging.py`): messages to and from other stations through the Tnc, acks, the retry schedule, the messages kept in the database. Its
    parts are `services/inbox.py` (what the Tnc hears: a message to us kept and acked, an ack or a rej settling a message, a message to another station
    overheard), `services/heard.py` (the repeats of a message already heard and when each was last acked), `services/delivery.py` (the attempts of each
    message and the hops heard back), `services/messageradio.py` (the radio each message keeps from its first attempt), `services/retries.py` (when each message being sent needs attention, and the ticker that makes the attempt that is due)
    and `services/acks.py` (the message ids we give and the acks we send).
  * The message board (`services/bulletins.py`): the bulletins, announcements, group bulletins and group messages the inbox hands over, one for each sender and
    slot, kept until the operator deletes it.
  * Our own objects and bulletins (`services/ownobjects.py` and `services/ownbulletins.py`): made, changed and killed or posted and deleted by the operator,
    kept in the database and sent on the specification's schedules. Both are `services/repeater.py`'s ticker and send through `services/sender.py`, which holds
    back everything while the call is not set or the radio is not usable and puts a pause between two frames of ours.
  * The GPS (`services/gps.py`) and the moving station's part of the beacon (`services/mobilebeacon.py`): the fix of the GPS feed (`neoaprs/gpsfeed.py`, with `neoaprs/gpsfix.py` and `neoaprs/smartbeacon.py` as the pure code under it), its age, and the compressed position and the memory of the last beacon that SmartBeaconing needs.
  * The queries (`services/queries.py`): the answers to `?APRSP`, `?APRSS`, `?APRSD`, `?APRST`, `?PING?`, `?APRSO`, `?APRSM`, `?APRSH`, `?APRS?` and, while the iGate gates (`connected`), `?IGATE?` (`<IGATE,MSG_CNT=0,LOC_CNT=n,UPL_CNT=n`), through the beacon's frames, our objects, our messages, the packet log and the iGate's count, by the asker's path; `?WX?` is recognised and not answered.
  * The QRU server (`services/qru.py`): our objects of a QRU group, sent to a station that sends the addressee `QRU` the group's name (or `INFO` for the list of groups). The inbox hands it the messages to `QRU`. It and the queries send their answers through `services/answers.py`: the asker's path (with RFONLY for the QRU server's), the pace between frames, the answer given once and one budget for every answer of the station (ten frames a minute, `AnswerBudget`).
  * Asking QRU (`services/qruask.py`): one request to the addressee `QRU` with no id, by the path of messages with RFONLY (or the path and Radio only the operator gives it), and the servers that answered it (the topic `qru`), noted from the messages to us.
  * Asking around (`services/generalask.py`): a general query (`?APRS?`, `?IGATE?` or `?WX?`) sent at the operator's request once on each radio of its Send on (`radio/<id>/ask`, `beaconrule.send_on_radios`), by the path given or each radio's own, Radio only unless told otherwise, and the stations heard on those radios in the two minutes after it that the radio had not heard in the ten before, each once (the topic `general`).
  * The digipeater (`services/digipeater.py`): each radio's choice `radio/<id>/digipeat` (`off`, `fillin`, `wide`); a packet whose first unused hop is `WIDE1-1` or our call (and for Wide a `WIDEn-N`, `services/repeatpath.py`) is sent again with our call as a used hop. It and the gateway between two radios, which passes a packet whose first unused hop is our call (`services/passrows.py`), go through one list of filters (`services/repeatfilter.py`: duplicates, a station's positions, weather, status and objects by time, a token bucket per station) and tell every packet they dealt with in the repeating log (`services/repeatlog.py`, `digilog`, the topic `digi_log`).
  * The receive-only iGate (`services/igate.py`): every packet heard on the radio goes through the rules of `igaterules` to APRS-IS (`qAO`), duplicates within 30 seconds once, the counts for the page and the log, and our own position to APRS-IS. It is given the connection (`aprsis`), the settings and a function for the position, and has no Tnc, no `Radio` and no sender: nothing from APRS-IS can reach the radio.
  * The preferences of the stations (`services/prefbook.py`): the path of each station on each radio, Radio only and the alert of each station; messaging is given the paths.
  * The keys of encrypted messages (`services/keyring.py`, reached only through `services/keys.py`): our own key pair and the key each station announced; messaging seals and opens with them. A released build leaves out the key ring and the cipher (the build switch `NEOAPRS_ENCRYPTION`) and runs with `NoKeys`.
  * The alerts set on stations (`services/stationalerts.py`): watched as the station book changes (on the air after half an hour of silence, within N km of us, heard direct), each fired once for each crossing, to the alert command and, by the page's topics, to every page.
  * What the services that send share (`services/common.py`): `ConfigSource`, the interlock's refusal and our call, the old `Radio` of the Tnc, which only the tests still give, and `as_pick`, which reads an old shape as the `RadioPick` of `services/radioset.py`, whose `fit` makes every frame of the sender, our objects and the digipeater.
  * The alert (`services/alerts.py`), the base map (`services/mapfetch.py`, `services/mapcli.py`, and `services/mapauto.py`, which begins it without a click when a place is set or the guide asks, unless the map there covers the place), the update check (`services/updatecheck.py`) Update now (`services/selfupdate.py`, `services/selfinstall.py`) and Find my radio (`services/radiofinder.py`, `services/radioprobe.py`).
* **app**: the composition root. `app.py` makes the parts, `controller.py` is the object of the parts and brings them up and down (each radio on its own tickbox; a Mercury radio's modem with its Tnc: started before it, stopped with it), `radioregistry.py` is the radios at run time and the one place that chooses between them, which every service that sends or answers is given (the tests hold its choices to what the two radios of before chose, written out in `tests/support/tworadios.py`), `radioedits.py` checks what the operator adds, changes and removes of the radios and says what the start's log tells of them, and `wiring.py` connects the
  signals (both radios' packets go the same way, each stamped with its radio), connects each radio's line, modem and beacon when the registry makes it (`wire_radio`), and fills the station book from the database at the start.
* **delivery**: one package each.
  * `neoaprs/web/`: Tornado, the pydantic wire models (`*wire.py`), the state hub and its topics, the commands. `server.py` is the coordinator (routes, Host
    names, the switch and the key), with `pagesocket.py` (the socket of a tab) and `listen.py` (the choice of the port). `processmeter.py` is what the daemon
    costs the machine, for the status. `topics.py` is the one place that connects the daemon's signals to the page, so it is a composition root too (`packetwindow.py` is the latest packets it holds for the page, and the internet's packets are shown or left out there and in the station rows by `igate/enabled`). `supporthandler.py` is `POST /support/bundle` and `pageerrors.py` what the pages report of their own errors. The wire
    format is `PROTOCOL.md`.
  * `neoaprs/cli/`: the `neoaprs` command. `service` sets the daemon up to start at login with the system's own means, `doctor` checks the computer, `support` makes the support bundle (`supportmake` is what the daemon, the command and the tray all call; `supportgather` reads, `supportbundle` writes the zip; `uncaught` logs what escapes), and `db`,
    `map`, `replay` and `capture` are tools of the command. `neoaprs/cli/neoaprs.service` is the unit's template, package data. The one command that builds a
    service is `neoaprs/cli/mapcmd.py` (the base map's command line); `neoaprs/cli/capturecmd.py` is a composition root of its own, for the one serial port it
    wires to a file.
  * `neoaprs/desktop/`: the desktop app, `neoaprs app` and `neoaprs-app`, the page of the daemon in a window and a tray icon. `cmd.py` runs it; `session.py`
    attaches to the daemon of the data folder or starts one with the code of `neoaprs open`; `menu.py` is the tray menu as data and what it does; `links.py`
    decides which addresses stay in the window and gives the window's address the fragment `#app`, by which the page knows it is the app (and shows no Server mark: page and daemon are one); `autostart.py`, `single.py` and `appstate.py` are start at sign-in, the one-app lock and what the app remembers; `loading.py` is the page the window shows from the moment it is made until the daemon's page answers, `pageload.py` loads the daemon's page in it, again when the daemon shut it out. `renew.py` starts the app of an AppImage again as the new version after Update now, the owner of the daemon it started.
    `entry.py` writes the AppImage's menu entry and icon at each start. The toolkits are imported by `webshell.py`, `webdesk.py`, `webnav.py` and `webzoom.py` (pywebview and
    pystray on every system, `gi` on Linux, whose GTK ground `gtkenv.py` lays, pyobjc on macOS) and by nothing else (`TOOLKIT_HOMES` in the test). `webnav.py`
    applies the rule of `links.py` in the web view's own navigation on Linux and macOS and connects WebKitGTK's signals, so it is a place for `connect` too;
    `webzoom.py` zooms the web view with Ctrl + and Ctrl - (Cmd on the Mac) and keeps the level, and connects a signal of WebKitGTK's view as well.
  * `neoaprs/daemon.py`, the process, which names `neoaprs.web.server.WebServer` as the controller's page, and `neoaprs/__main__.py`, which is `python -m neoaprs`.

  Each package of the delivery layer is that layer whole (`DELIVERY_PACKAGES` in the test): a new module of `neoaprs/web/`, `neoaprs/cli/` or `neoaprs/desktop/`
  needs no entry in `LAYERS`. The commands may import every layer.

## The composition root

`neoaprs/app.py` (`Services`) makes the parts and holds them under the names the page and the tests know. Nothing else makes a service (`SERVICE_BUILDERS` in the test).

| name | what it is |
|---|---|
| `config` | the settings, one immutable value that the controller reads at its start |
| `port_override`, `hf_port_override`, `pattern_override` | the Packet radio's serial port (`--port`), the first Mercury radio's modem (`--hf-port`, one that something else runs: the benches) and the globs of the search for this run only; never stored |
| `store` | the `Store`, the settings in the database |
| `radios` | the radio registry (`neoaprs/radioregistry.py`): a radio at run time for every radio of the settings (`Config.radios`), any number, each with the driver of its type (`neoaprs/tncdriver.py`, `neoaprs/mercurydriver.py`), its line and its own beacon; the one lifecycle of every type (stop, take the settings, start while its tickbox is on), which the controller runs for the radio a save changed and no other; the station's table of resources (`neoaprs/claims.py`) and its one search at a time (`search_lock`), which the serial radios' lines and the modems are given; and the choice of a radio: the radio of a station (`for_station`, with the operator's own choice) and of a packet (`for_packet`: the radio it came on), which the sender, the digipeater, messaging, the queries, the QRU server, asking and the status report take. It is made from the defaults here and synced by the controller once the settings are read |
| `radio_packet`, `radio_changed` | the station's two signals of its radios: every packet of every radio (the wiring connects each radio's line to it, and the parts to it once), and the id of a radio whose state, lines, counters or modem changed |
| `radio_forgotten` | the id of a Dummy radio whose packets, stations and messages were forgotten (removed or switched off), for the page to drop them |
| `frequencies_shown` | the suggested HF frequencies (`suggested_frequencies`) were set again, for the topic `frequencies` |
| `dials` | the frequency each radio is on (`neoaprs/radiodial.py`): what its control reads (the driver's `RigControl`), else the frequency chosen for it (`radio/<id>/dial`); the one answer `pskreporter`, `rigstatus`, `digipeater` (the band of a gateway's way back) and the radio rows take |
| `lines` | a line a test hands in for the radio of that id (a `Tnc` with the test's timers); every other radio's driver makes its own line and, for a Mercury radio, its own modem |
| `stationbook` | the stations as the packets tell them |
| `gps_feed`, `gps` | the GPS: `gps_feed` reads a gpsd or a serial receiver (`neoaprs/gpsfeed.py`, an adapter), `gps` is the service that keeps the latest fix and how fresh it is (`services/gps.py`) and tells the station book and the ALOHA circle when we have moved. The maker of our frames (`beacon_frames`) is given `gps`, and each beacon follows the maker's |
| `beacon_frames` | the one maker of our frames (`services/beaconframe.py`): the position, the status report and the position field for any radio, from the settings and the GPS fix; each radio's beacon, `rigstatus`, `queries` and `igate` take theirs from it |
| `moving_beacon`, `position_frame` | each radio's beacon (the registry's `_make_beacon`), the position packet, a service, one per radio: on an interval for a station that stays, on SmartBeaconing from the GPS fix for a moving one (`services/mobilebeacon.py`, `neoaprs/smartbeacon.py`) on a radio whose type has it (`moving_beacon` is the first of them, which the page's GPS topic reads); on an HF radio by the HF rules (the one beacon interval, raised on that radio to its floor of 30 minutes, the random pause, no SmartBeaconing; each radio's beacon only where its Send on is ticked, neoaprs/beaconrule.py), its last send in a row of its own |
| `rigstatus` | the status report, a service. Its text is filled with the frequency of each radio it goes on (`dials`), it goes on the radios of its Send on (`radio/<id>/status`), its frames are `beacon_frames`'s, and `queries` is given its `status_frame` |
| `alerts` | the alert command, a service. Messaging is given its `alert`, and the wiring connects the alerts of the stations to its `station` |
| `packetlog`, `messagelog`, `weatherlog`, `bulletinlog`, `ownlog` | the logs of the database: the packets and the station cache, the messages, the weather observations, the message board, our own objects and bulletins |
| `prefbook` | the preferences of the stations, a service. Messaging is given its `path_for`, the prune its `never_hidden` |
| `keyring` | the keys of encrypted messages, a service (`services/keyring.py`, the cipher in `neoaprs/cipher.py`): our own key pair in the data folder, the key each station announced in the message log's database. Messaging is given it; the flag `--encryption` of the daemon (`encryption`) allows the feature |
| `emailpeople` | the people who may mail the station, a service (`services/emailpeople.py`): kept in the message log's database, told to the e-mail gateway by messaging's `send`; the wiring connects messaging's `changed` to its `heard`, which marks a person added on the gateway's answer |
| `stationalerts` | the alerts set on stations, a service: given the station book, `prefbook` and the settings; the wiring connects what the book changes, what `prefbook` sets and the saves of the settings to it, and its `fired` to `alerts`; the page's topics tell every page what fired. The controller has it read the alerts after `prefbook` |
| `bulletins` | the message board, a service. Messaging is given its `heard` |
| `sender` | the pause between our frames, which `ownobjects` and `ownbulletins` share |
| `ownobjects`, `ownbulletins` | our own objects and bulletins, services. `ownobjects` is given `_is_station`, which says whether a name is a station's |
| `messaging` | messages, a service |
| `queries` | the answers to queries, a service |
| `qru` | the QRU server, a service: given `ownobjects`, the station book and the paths; messaging is given its `heard` |
| `qruask` | asking QRU and the servers that answered, a service: given the paths; it takes the packets of the radio (`ON_AIR_ONLY`) |
| `generalask` | asking around (the general queries sent from here) and who spoke after it, a service: given the station book; it takes the packets of the radio (`ON_AIR_ONLY`) |
| `digipeater` | the digipeater and the gateway, a service: it repeats a packet that asks for WIDE1-1, our call or (Wide) WIDEn-N on a radio whose `digipeat` is not `off` (our call not on a radio of the gateway), passes one whose next unused hop is our call to the gateway's other radio, and keeps the repeating log |
| `pskreporter` | the reports to PSK Reporter, a service (`neoaprs/services/pskreporter.py`, the datagrams in `neoaprs/pskreport.py`, docs/pskreporter.md): it takes the packets of the radio (`ON_AIR_ONLY`), keeps a report of each station a Mercury radio with `psk_report` and a frequency (`dials`) heard directly, on the frequency it was heard on, and sends them on one UDP socket at PSK Reporter's pace; given the station book's position and stations; the support file has its counts |
| `aprsis`, `igate` | the receive-only iGate: `aprsis` is the connection to an APRS-IS server (an adapter, `neoaprs/aprsis.py`), `igate` the service that gates what the radio hears and sends our position (`services/igate.py`); started by the controller after the beacon, given `beacon_frames.position_info` for the position; the page's topic `igate` follows it |
| `aloha` | the ALOHA circles, a service: the radius round our position of each radio that shares a 1200 baud channel (`radii`), told to the page in the topic `map`; started by the controller |
| `mapfetch` | the base map, a service: the detailed map round our position, cut on request from the page out of the Protomaps daily build (the world map under it ships with the program; it is made only where there is none) |
| `mapauto` | the detailed map without a click, a service of `mapfetch`: when a place is set, or the setup guide says the map is wanted (`map_wanted`), it begins the same job for the setting's radius unless the detailed map there covers the place, remembers what it owes (the row `map/auto`), and tries again at the next start when it could not be fetched; switched on by the daemon only (`Controller(auto_map=True)`), started by the controller |
| `radiofinder` | Find my radio, a service: on the page's request it tries the ports of the search for the radio (Linux) or of the system's list (Windows, macOS) one after the other, each at the usual speeds, and stops at the first TNC that talks KISS or can be put into KISS by a TNC profile; the radio's own line is let go meanwhile |
| `selfupdate` | Update now, a service: on the page's request it downloads the file of the announced release that updates this copy (`neoaprs/updateasset.py`, `neoaprs/updatedownload.py`), checks its SHA-256 against the release's SHA256SUMS, believed only with the project's signature, and has the installer of the kind put it in place (`services/selfinstall.py`: the Windows installer run silently, an AppImage renamed over the old one) |
| `reexec` | the command line that runs in the place of the process once the daemon has ended, set by Update now of an AppImage (`neoaprs/selfreplace.py`) |
| `updatecheck` | the update check, a service: every six hours it asks the version page, through `neoaprs/updatefetch.py`, which version is the latest, and keeps it only if it is newer than ours. `neoaprs/versions.py` has the comparison. The same module's `post_form` posts a line of Neo (`neoaprs/services/neo.py`). `check_now` is the same question on request; `release_notes` is what is new up to the newer version, or what the update we have had brought, the changelog at the tag of the one or of ours, fetched once (`neoaprs/releasenotes.py`) |
| `frequencies` | the frequencies the project suggests for the HF radio, a service (`neoaprs/services/frequencies.py`): a small file on the project's server (`site/frequencies.json`, `FREQUENCIES_URL` of `neoaprs/versions.py`) asked a minute after the start and when a page sends `frequencies` (an HF radio's box is shown), at most every 15 minutes and never with `NEOAPRS_UPDATE_CHECK=0`; every entry is checked, the last good list is kept in the row `update/frequencies` and told at the start. The wiring puts the project's list, else the dial the version page names, else the built-in five (`mercury.SUGGESTED`) in `suggested_frequencies`, the station's, and on every modem, whose `frequencies` the radio's row carries; the topic `frequencies` carries the station's list |
| `chat` | Sked, the Internet chat of the Messages tab, a service (`neoaprs/services/chat.py`, the rules of a line in `neoaprs/chat.py`): the static file `chat.json` of the project's server read every 15 seconds while the daemon runs (jittered, the wait doubled up to ten minutes while it does not answer, never with `NEOAPRS_UPDATE_CHECK=0`), sending back its ETag and Last-Modified so that an unchanged chat is a 304; every line checked again and a bad one dropped alone. It posts a line only on `chat_say`, with the installation id and our call. The id of the newest line seen is kept in the row `update/chat_seen`; newer lines of others go to the alert command and, as `chat_fresh`, to the pages, once for one reading. The topics `chat` and `chat_lines` carry its state and lines |
| `skeds` | the test board of Sked, a service (`neoaprs/services/skeds.py`, the rules of a row in `neoaprs/skeds.py`): the static file `skeds.json` of the project's server read a minute after the start, every six hours and when a page that shows the conversation Sked sends `skeds_wanted` (at most every 15 minutes, never with `NEOAPRS_UPDATE_CHECK=0`), every row checked again and a bad one dropped alone, the last board kept in the row `update/skeds` and told at the start, what has ended dropped by the daemon's own clock. It posts and deletes a sked only on `sked_post` and `sked_delete`, with the installation's secret token (the row `update/sked_token`); an add carries the installation's number too, which the server only checks, as the chat's. On `sked_past_delete` it leaves past tests out of the topic for this installation only (their ids in the row `update/sked_hidden`). The topic `skeds` carries the board and the past tests |
| `timetables` | each radio's timetable of frequencies, a service (`neoaprs/services/timetable.py`, the rows in `neoaprs/timetable.py`): every five seconds it sets a radio that follows its timetable (`radio/<id>/timetable`, `timetable_on`) to the row in force through the radio's control, once when the row begins, at the start, when the timetable changes or is ticked again and after a test of ours ends; never while the radio sends or a choice waits, nor while a test of ours on the board of `skeds` runs. `radio_dial` asks it whether a frequency chosen by hand ends the following |
| `neo` | Neo, the help and feedback conversation of the Messages tab, a service (`neoaprs/services/neo.py`, the rules of a line in `neoaprs/neo.py`): this installation's chat on the project's server, read through `read.php` with the installation id and the chat's key in headers and with its ETag, every 5 seconds for 5 minutes after a line was said, else hourly, at the start and on `neo_look`; only an installation that has a chat reads, the key (the row `update/neo_key`) made with its first line or when the update check says the project wrote first. A chat the server keeps for another key is the state `key` until the next start. `neo_say` posts a line with the id, the key, the version, the page's language, the logs as text and the support bundle (made by the web server's `Bundler.report`); a line the server cannot take yet stays as sent and is posted again every minute. Nothing without an installation id or with `NEOAPRS_UPDATE_CHECK=0`. The topic `neo` carries its state and lines |
| `registration` | whether the project's server takes the lines of Sked and Neo from this installation, a service (`neoaprs/services/registration.py`): only while the server takes them from approved installations alone. A write refused with `register` sets where it stands, which the topics `chat`, `skeds` and `neo` carry; `register` asks the owner through `register.php`, and `registration_look` asks again at most once a minute while it waits. Nothing with `NEOAPRS_UPDATE_CHECK=0` |
| `layers` | the map's layers of traffic, a service (`neoaprs/services/layers.py`, one asked feed in `neoaprs/services/layerasked.py`, the rules and numbers in `neoaprs/layerthing.py`, readsb's JSON in `neoaprs/readsb.py`): the source in force of the aircraft and of the ships (`map/aircraft`, `map/ships`) asked only while a page sends `layer_look` for its layer, at most as often as its feed allows, through `updatefetch.fetch_feed`; a service's answer cut to the map's circle and the 300 nearest, an own receiver's cut by nothing; the things kept in memory by id and handed whole to the pages that look (`layer_things`, `neoaprs/web/layerfeed.py`), and each layer's source, offer and receiver state in the topic `map`. Nothing of it reaches the station book, the database, the packets or a radio (the wall of `tests/test_architecture.py`) |
| `satellites` | the map's satellites layer, a service (`neoaprs/services/satellites.py`; the orbit maths with the `sgp4` package in `neoaprs/satellites.py`, the project's file in `neoaprs/satellitelist.py`, what a page is told in `neoaprs/satelliteview.py`): while a page sends `satellite_look` with its tick on, a round every 30 s (and at once when the open cards change) tells each page that looks the marks of every satellite with elements no older than 14 days and the cards it has open (`satellites`, `neoaprs/web/satellitefeed.py`), computed on a thread; the file `satellites.json` of the project's server (`api/v1/satellites.php`) is kept in the data folder and fetched while a page looks and it is a day old, at most once a day (never with `NEOAPRS_UPDATE_CHECK=0`). Behind the same wall as the layers of traffic |
| `imagery` | the satellite pictures of the map's Satellite look (`neoaprs/services/imagery.py`, served at `/imagery/{z}/{x}/{y}.jpg` by `ImageryTile` of `neoaprs/web/pagefiles.py`, behind the page's login): a tile the page asks for is read from `imagery/` in the data folder, else fetched from EOX's Sentinel-2 cloudless of 2016 (`s2cloudless_3857`) when it is at most zoom 13 and meets the map's box, at most 4 at a time, and kept; the folder keeps at most 300 MB, the tile looked at longest ago going first. A tile there is none of is a 204. Never fetched with `NEOAPRS_UPDATE_CHECK=0` |
| `install` | how this copy was installed, worked out by the process in `neoaprs/cli/installkind.py` and given to the controller. The page's `hello` carries it, so that the page can say how to update |
| `internet_packet` | the signal of the packets received from APRS-IS (`Packet.via` is `is`), entered through `hear_internet`; only the packet log, the station book and the weather log are connected to it (and the page's topics) |
| `config_changed` | the signal that every save of the settings emits |
| `config_lock` | the lock held while the settings are stored and put in force (`save_config`, `change_config`, the port the search found, in radio 1's row `radio/1/last_port`): a change is made of the settings as they are then, so two that overlap keep each other's keys |
| `web` | the page's server, which the controller makes, once the settings are read, from the factory the process gave it (`Controller(web=WebServer)`: this layer does not import `neoaprs/web/`, it knows a `Frontend` that starts and stops) |
| `db` | the `Db`, once it is open |
| `tasks` | the `TaskSet` of what the parts start on the loop |

A part gets what it needs as constructor arguments (objects of a lower layer, Protocols or plain callables), never a back-reference.

`neoaprs/wiring.py` connects them:

- What the Tnc hears goes to the packet log, the station book, the weather log, messaging (which answers a message to us with an ack and hands bulletins to the
  board and hands a message to `QRU` to the QRU server), the queries, our objects (which stop when another station reports one) and, last, the digipeater.
  A packet received from APRS-IS enters through `Services.hear_internet` and goes to `internet_packet`, a signal of its own: the packet log, the station book and the weather log (`SEEN_BY_ALL`)
  are connected to both, and what answers, acknowledges, repeats or sends (`ON_AIR_ONLY`: messaging, the queries, asking QRU, our objects, the iGate, the digipeater) only to the Tnc's, each behind `AirOnly`, which drops an `is` packet
  handed to it by mistake; every entry of those services refuses one as well (`Packet.on_air`). `tests/test_internet_gate.py` walks the signals and holds them to the two lists.
  The Dummy radio's packets (`via` is `dummy`) go through the radio's signal like any other, and `packet.GATEABLE` (`rf`, `rf-gated`) is the set a consumer that sends to the internet may take.
  The iGate takes only what the radio heard: it checks `packet.via in GATEABLE` itself as well. The connection's changes go to `igate.link_changed` and the beacons that went out to `igate.beacon_sent`. Nothing connects the connection to the Tnc, and the iGate has no reference to it.
- Our objects go to the station book as stations of their own (`own`).
- The GPS feed's fixes go to the GPS service; when our position moved far enough the service's `moved` puts our own row at the fix and works the ALOHA circle out again.
- What the book changes or removes goes to the station cache in the database.
- The port a search found is stored in radio 1's own row `radio/1/last_port` and tried first next time.
- `wire_radio` connects one radio (its line to `radio_packet`, its changes to `radio_changed`), and `seed_station_book` fills the book at the start.

`neoaprs/controller.py` (`Controller`, which extends `Services`) is the start and the stop.

- **`start()`** makes the data folder, opens the database (the thread opens and migrates the file and gives it to the `Store` and the logs), and reads the
  settings. It seeds the station book from the station cache, puts our own station in it, rebuilds the tracks from the latest position packets, makes the
  weather log from the packets kept if it is empty and gives the stations their latest weather. Then it gives the Tnc its settings and starts the message board, the GPS (its feed in a task), the beacon (its timer waits 30 s before the first one), our objects and bulletins, the status, the
  preferences of the stations, messaging (it takes the latest messages from the database and starts its retry ticker), and only then the Tnc **in a task** (finding
  the port can take 20 s a port, and nothing waits for it; every part that handles its packets is up before the first one can come), the page's server (a port in use is
  logged and the daemon goes on without the page), the update check and the daily prune task.
- **The prune** removes packets, weather observations and stations older than `LOG_KEEP_DAYS` (`neoaprs/policy.py`). Messages are never pruned; the message board lets go of an entry not heard for `BOARD_KEEP_DAYS` and is bounded per sender and in all.
- **`stop()`** ends the page's server, Find my radio and the Tnc first, then the update check, a map job, the queries, the QRU server, asking QRU, messaging, the alert, the status, our bulletins and objects, the beacon, the GPS
  and the tasks, each in a try of its own so that one that fails does not keep the others from stopping, then closes the database, doing what was asked of its thread first.
- **`save_config(Config)`** stores the settings that changed (a value written to the database by `neoaprs db set` meanwhile is left alone), puts them in force, puts our own row where they say, tells the GPS (a changed source starts its feed afresh) and the beacon (a changed interval counts at once) and restarts the Tnc when its port, speed or KISS entry changed. **`change_config(change)`** does the same for the settings that `change` makes of the ones in force, read under the one lock of the settings (`Services.config_lock`), so that two changes that overlap (the page's save and the access key the server makes) never lose each other's keys; the port the search found is stored under the same lock.

## The database actor

`neoaprs/db.py` is the only way to the file: ONE connection owned by ONE thread, and every statement of the program an operation on that thread's queue
(`neoaprs/dbthread.py`). Read its docstring; the guarantees, in one line each:

* **Order**: the queue is FIFO and there is one thread, so a read sees every write asked before it and nobody flushes or locks anything.
* **Transactions**: a write is `BEGIN IMMEDIATE` ... `COMMIT`, `ROLLBACK` when the function raises, and the error reaches the caller as it was raised; a
  function may not begin a transaction or ask the `Db` for anything (`NestedUse`).
* **Durable**: what `await db.write(...)` returned has been committed with `synchronous=FULL` (`neoaprs/dbfile.py`): the answer comes after the disk has it.
* **Appends** (`write_nowait`): the hot path of the packet log (`neoaprs/packetlog.py`): nobody waits, they are collected for a tick and committed as one
  transaction, bounded, the newest dropped and counted beyond the bound.
* **Shutdown**: `close()` does what was queued, closes the connection and ends the thread; a write is never withdrawn once it is on the queue.
* **Measured**: `stats()` gives the queue wait, the run time and the stall of the event loop as numbers.

The file is versioned and migrated by `neoaprs/migrations.py` before the thread uses it (`open_connection` in `neoaprs/dbopen.py`); a file of a newer version,
or one that is not a database, is refused with a reason, the daemon ends with exit code 2, and the unit does not restart on that code.

The homes of SQL (`SQL_HOMES` in the test): every file that imports `sqlite3` or calls `execute`, with what it is.

<!-- doc-arch:sql_homes -->
| file (`SQL_HOMES`) | what it is |
| --- | --- |
| `neoaprs/bulletinsql.py` | the statements of the bulletin table (the message board): functions of a connection that the thread runs |
| `neoaprs/db.py` | the database actor: the one connection, the one thread |
| `neoaprs/dberror.py` | the names of SQLite's connection and errors, taken from here by every class that uses the thread, so that none of them imports sqlite3 |
| `neoaprs/dbfile.py` | how a connection is set up (WAL, synchronous=FULL, the busy time) and the whole checked copy |
| `neoaprs/dbthread.py` | the thread of the actor: BEGIN, COMMIT, SAVEPOINT and the settings of its connection |
| `neoaprs/messagesql.py` | the statements of the message table: functions of a connection that the thread runs |
| `neoaprs/migrations.py` | the opening of the file, before the thread opens it, and in the tools, and the runner of the migrations (their history, the copy taken before them) |
| `neoaprs/migrationsteps12to21.py` | the migrations 12 to 21, frozen beside migrations.py: migration code |
| `neoaprs/migrationsteps1to11.py` | the migrations 1 to 11, frozen beside migrations.py: migration code |
| `neoaprs/migrationsteps22on.py` | the migrations from 22 on, frozen beside migrations.py: migration code |
| `neoaprs/migrationsteps31.py` | migration 31, the radios as rows, frozen beside migrations.py: migration code |
| `neoaprs/migrationsteps32.py` | migrations 32 and 33, frozen: the air rows' radio as an id, the stations' history and paths by radio, the objects' radios |
| `neoaprs/migrationsteps34.py` | migration 34, frozen: no main radio, the ticks it stood for written, a bulletin's radios |
| `neoaprs/migrationsteps35.py` | migration 35, the map's radius at most 300 km, frozen: migration code |
| `neoaprs/migrationsteps36.py` | migration 36, how long a bulletin of ours is sent, frozen: migration code |
| `neoaprs/migrationsteps37.py` | migration 37, the iGate's own tick for a station that gated, frozen: migration code |
| `neoaprs/migrationsteps38.py` | migration 38, when each radio last heard a station direct, frozen: migration code |
| `neoaprs/migrationsteps39.py` | migration 39, a radio's digipeater as a choice, frozen: migration code |
| `neoaprs/migrationsteps40.py` | migration 40, a radio's control: the dial in hertz, the operator's rigctld or flrig and status/rigctld as a radio's control, frozen: migration code |
| `neoaprs/migrationsteps41.py` | migration 41, the version page's HF dial no longer kept, frozen: migration code |
| `neoaprs/migrationsteps42.py` | migration 42, a station's digipeater kind as heard, frozen: migration code |
| `neoaprs/migrationsteps43.py` | migration 43, an object of ours can be paused, frozen: migration code |
| `neoaprs/migrationsteps44.py` | migration 44, a slow radio's digipeater is on or off, frozen: migration code |
| `neoaprs/migrationsteps45.py` | migration 45, one gateway for the station, by its own call, frozen: migration code |
| `neoaprs/migrationsteps46.py` | migration 46, an object's own path goes, frozen: migration code |
| `neoaprs/migrationsteps47.py` | migration 47, e-mail goes out on one way, the Internet one to choose, frozen: migration code |
| `neoaprs/migrationsteps48.py` | migration 48, a packet says its path was cut to fit the Mercury radio, frozen: migration code |
| `neoaprs/migrationsteps49.py` | migration 49, Radio only of a station is kept for each radio, frozen: migration code |
| `neoaprs/migrationsteps50.py` | migration 50, notifications made again: the pop-up and the command each have a tick, frozen: migration code |
| `neoaprs/migrationsteps51.py` | migration 51, the people who may mail the station are kept with the station, frozen: migration code |
| `neoaprs/migrationsteps52.py` | migration 52, each radio has its own antenna for the PHG of its beacon, frozen: migration code |
| `neoaprs/migrationsteps53.py` | migration 53, other devices open the page over https only and its switch goes, frozen: migration code |
| `neoaprs/migrationsteps54.py` | migration 54, ships from AISStream come from Open Waters and the key goes, frozen: migration code |
| `neoaprs/ownsql.py` | the statements of the tables of our own objects and bulletins (what we send of our own accord): functions of a connection that the thread runs |
| `neoaprs/packetsql.py` | the statements of the packet log and the station cache: functions of a connection that the thread runs |
| `neoaprs/packetstatsql.py` | the statements of the statistics card's counts of the packet log, by the hour: functions of a connection that the thread runs |
| `neoaprs/peoplesql.py` | the statements of the people who may mail the station: functions of a connection that the thread runs |
| `neoaprs/pretendsql.py` | the statements that forget what a Dummy radio brought (its packets, messages, stations and weather): functions of a connection that the thread runs |
| `neoaprs/radiosql.py` | the statements of the radios and their own settings: functions of a connection that the thread runs |
| `neoaprs/stationsql.py` | the statements of what each radio heard of a station and of a station's path on a radio: functions of a connection that the thread runs |
| `neoaprs/storesql.py` | the statements of the settings: functions of a connection that the thread runs |
| `neoaprs/supportsql.py` | the statements of the support bundle: functions of a read-only connection that the bundle's own thread runs (the file's version and sizes, the rows of each table, the latest packets) |
| `neoaprs/walcare.py` | the limits of the write-ahead log (journal_size_limit and the automatic checkpoint) and the pages the file gives back (auto_vacuum, incremental_vacuum): functions of the connection, run by the thread |
| `neoaprs/weathersql.py` | the statements of the weather table (every observation of every weather station) and the read of the packets it is made from: functions of a connection that the thread runs |
<!-- /doc-arch -->

And what else touches SQL (`SQL_ELSEWHERE`; the numbers are exact and the list only shrinks):

<!-- doc-arch:sql_elsewhere -->
| file (`SQL_ELSEWHERE`) | imports `sqlite3` | calls of `execute` | why |
| --- | --- | --- | --- |
| - | - | - | no file outside the homes touches SQL |
<!-- /doc-arch -->

## The ratchets

The size limits are in `CONVENTIONS.md`. `tests/test_size_ratchet.py` measures them (`tests/support/codemap.py`). What is over a limit is listed in
`tests/size_baseline.json` with its current size as its ceiling, and the list only turns one way:

- new code is under the limits from its first commit;
- a listed unit never grows;
- one that shrank lowers its ceiling (`python -m tests.support.codemap --tighten`);
- one that is within the limit again leaves the list.

The baseline is empty.

Duplicated code is a ratchet too, in two halves.

- The Python half is `scripts/dup-check` (the stage `dup-py`): jscpd over `neoaprs/` and `tests/support/`, clones of at least 10 lines and 100 tokens, compared
  with `scripts/dup-baseline.json` by the pair of files a clone joins. A new pair, a larger one or more duplicated lines in all fail, and
  `scripts/dup-check --update` only tightens the baseline. It is empty: the Python tree has no clone at those limits.
- The page's half is the stage `dup` (`ui/.jscpd.json`: 5 lines, 50 tokens, at most 3 % over `ui/src`, the tests and the generated protocol left out).

What the layers still allow against the rule:

<!-- doc-arch:allowed -->
| import against the layers (`ALLOWED`) | why it is there |
| --- | --- |
| - | nothing is allowed against the layers |
<!-- /doc-arch -->

Wiring (`Signal.connect`) is in one place:

<!-- doc-arch:wiring -->
Places for `Signal.connect` (`COMPOSITION_ROOTS`): `neoaprs/cli/capturecmd.py`, `neoaprs/desktop/webnav.py`, `neoaprs/desktop/webzoom.py`, `neoaprs/web/topics.py`, `neoaprs/wiring.py`.

| connects outside them (`CONNECTS`) | how many | why |
| --- | --- | --- |
| - | - | nothing connects a signal outside the places above |
<!-- /doc-arch -->

The checks are functions of a tree (path to source), so the second half of `tests/test_architecture.py` shows each rule failing on a made-up tree: a rule that has never been seen failing is a guess.
