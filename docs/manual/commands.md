# The command line and troubleshooting

One command, `neoaprs` (`python -m neoaprs` is the same). `neoaprsw` is the same command without a console window (how Windows starts the daemon), `neoaprs-app` the [desktop app](desktop.md). `neoaprs --help` lists the commands, `neoaprs COMMAND --help` the flags of one; an unknown command exits 2.

`neoaprs` with no command, or `neoaprs run`, is the daemon. `--data DIR` names the data folder in the daemon and in every command except `replay`, `gps-replay` and `capture` (default in [start.md](start.md#the-data-folder); `NEOAPRS_DATA_DIR` sets it). `NEOAPRS_*` variables: [`CONVENTIONS.md`](../../CONVENTIONS.md).

## The daemon

| flag | what it does |
|---|---|
| `--port PATH` | the port of radio 1 (its number in `neoaprs db radios`) for this run only; its setting is unchanged. Kinds of port: [radio.md](radio.md#the-port) |
| `--hf-port URL` | for this run only, the modem of the first Mercury radio: a Mercury that something else runs, as `socket://127.0.0.1:8100` (its KISS port; the control port is 200 above). The daemon then starts no modem and the sound card and keying settings have no effect. For benches; a Mercury you run for good is the radio type **Your own program** ([radio.md](radio.md#your-own-mercury)) |
| `--web-port N` | the page's port for this run only; 0 takes a free one |
| `--debug` | logs more |
| `--encryption` | allows [encrypted messages](messages.md#encrypted-messages) between two stations that have each other's key, for exceptional circumstances only. Only a build made with `NEOAPRS_ENCRYPTION=1` has it; downloads ignore it |
| `--version` | prints the version |

Ctrl+C or SIGTERM ends the daemon. Exit code 1: the data folder cannot be made or used. Exit code 2: another NeoAPRS runs on it, or the database is of a newer NeoAPRS or not a database.

## The tools

| command | what it does |
|---|---|
| `neoaprs service install\|remove\|status\|logs` | start NeoAPRS at login ([install.md](install.md#start-at-login)); `--linger` (Linux), `-n N` lines for `logs` (50) |
| `neoaprs map [--radius KM] [--maxzoom Z] [--source SRC] [--lat DEG --lon DEG] [--dry-run]` | makes the base map `basemap.pmtiles` like **Download map** (Settings tab, Map) ([page.md](page.md#the-base-map)). Flags override `map/radius_km`, `map/maxzoom` (6 to 15; 10 towns, 12 streets, 14 houses), `map/source`, `station/lat`, `station/lon`. `--dry-run` only says the size |
| `neoaprs db list\|get KEY\|set KEY VALUE\|radios [add TYPE [NAME] [--off]]\|stations\|packets [-n N]\|restore [NAME]` | looks at and changes the database; see below |
| `neoaprs open [--no-browser] [--timeout SEC]` | opens the page in the default browser and prints its address. With no daemon on the data folder it starts one first, detached (output in `launch.log`, not on Windows). It waits up to 60 s for the page, on whichever of the ten ports it took. `--no-browser` only starts and prints. On failure it says why and exits 1. The Start menu's **NeoAPRS** (Windows) runs it |
| `neoaprs stop [--timeout SEC]` | ends the daemon on the data folder cleanly and waits until it has ended: exit 0 when it ended or none ran, 1 after `--timeout` (30 s). While the daemon brings its database up to date it waits for that, up to an hour. A systemd service restarts it (use `systemctl --user stop neoaprs`); under the macOS launchd service it stays stopped until the next login. The Start menu's **Stop NeoAPRS** and the uninstaller (Windows) run it |
| `neoaprs replay [FILE] [--interval S] [--loop] [--port P] [--pty]` | plays a capture as a KISS TNC on `127.0.0.1` and prints `socket://127.0.0.1:PORT` ([start.md](start.md#without-the-radio)); no FILE: the sample capture. `--interval` seconds between frames (2.0), `--port` the TCP port (default free), `--pty` a pseudo-terminal (Linux, macOS) |
| `neoaprs gps-replay [--at LAT,LON] [--kmh N] [--port P] [--interval S]` | plays a made-up drive as a gpsd and prints `127.0.0.1:2948` first, to try a moving station: choose **A GPS via gpsd** on the My station tab and give that address ([beacon.md](beacon.md#mobile-operation)). The car circles a rectangle of streets from `--at` (60.43,24.145) at `--kmh` (50), slowing for corners and stopping for a while, while a client is connected. `--port` 2948 (0: free), `--interval` seconds between reports (1.0) |
| `neoaprs capture OUT [--port PORT] [--baud N] [--seconds N] [--force]` | records a serial port into OUT byte for byte and prints its KISS frames, to make test files or find the radio's port. 9600 baud and 60 s by default; `--force` overwrites OUT. The daemon must not run (the port opens exclusively). Without `--port` it listens 20 s on each USB serial port (Linux; on Windows and macOS name the port) |
| `neoaprs app [--tray] [--quit] [--timeout SEC]` | the [desktop app](desktop.md); needs `neoaprs[app]`. `--tray` starts hidden, `--quit` ends the running app (and the daemon it started), `--timeout` waits for the page (60 s) |
| `neoaprs support [--out FOLDER] [--show] [--pause]` | makes the file to send when something is wrong ([support.md](support.md)), a zip on your Desktop (your home folder when there is none; `--out` names another folder). It needs no daemon (works when the daemon will not start), changes nothing, and prints the path and whom to send it to. `--show` opens the file manager at it, `--pause` waits for Enter before the window closes. The Start menu's **NeoAPRS support logs** (Windows) runs it |
| `neoaprs doctor` | the checklist below |

### neoaprs db

- The daemon may be running; `db` waits a few seconds for the database.
- `list` prints every setting with its value and `default` or `stored`, then the rows the daemon keeps. `get KEY` prints one value, also a radio's `radio/<id>/<key>` ([settings.md](settings.md#the-radios-own-settings)).
- A secret, and an alert command, update address or map source that is not the default, show as `(set, N characters)`. `get web/key` prints the access key in full.
- `set` checks the value as the daemon does and takes effect at the next start. It refuses the rows the daemon keeps, and changes nothing while a daemon on the folder is bringing an older database up to date ([start.md](start.md#how-settings-apply)).
- `radios` lists each radio with its kind, type, on or off, position and its own settings. `radios add TYPE [NAME]` adds one, checked as **Add radio** checks; `--off` adds it switched off.
- `stations` lists the known stations; `packets -n N` the latest N packets (20).
- `restore` lists the copies in `backup/`; `restore NAME`, with NeoAPRS stopped, puts one back ([start.md](start.md#the-data-folder)).

## neoaprs doctor

Prints the version and system, then a line for each thing NeoAPRS needs, marked `ok`, `warn` or `FAIL`, and under each line not ok the command or step that cures it; last `all is well` or `N to fix, M to look at`. It changes nothing (the database is only read, the ports are not opened). Exit code 1 when something failed, else 0.

It checks:

- **Python** 3.13 or newer; a writable **data folder**.
- **The database**: readable; version against this NeoAPRS (newer fails, older warns: migrated at the next start).
- **The call**: warns "no call is set: NeoAPRS only listens and transmits nothing" while `station/call` is empty, and when the call cannot transmit.
- **The radios**: each by name with its type and its port, server or sound card and keying, or that it is off. Warns if none exists or is on; fails when they cannot be read.
- **Radio control**: whether your rigctld or flrig answers at its address, or, for a radio model, whether this installation has its rigctld and the CAT port is there ([radio-control.md](radio-control.md)).
- **Keying** (Linux, Windows): warns of a radio keyed by RTS or DTR on a CP2105's Enhanced COM Port and names its Standard COM Port, where the keying usually is.
- **The serial ports** listed, with description and USB `VID:PID`; a virtual COM port on Windows that only the registry knows shows with `n/a` and `VID:PID -`.
- **On Linux**: whether you are in the group that owns the serial devices, and whether **brltty** would take a USB serial adapter, and whether ModemManager is installed (below).
- **On Linux with KDE**: whether Firefox is a Flatpak with missing notifications; it prints the two `flatpak override` commands, runs none ([notifications.md](notifications.md#notifications-do-not-appear)).
- **The daemon**: whether one holds the data folder, where its page is, whether it answers.
- **A reverse proxy**: warns when the page refused one while `web/proxy` is off ([network.md](network.md)).
- **The certificate**: with network access on, the names and addresses its certificate leaves out, and how to have them ([network.md](network.md#the-secure-connection-https)).
- **The base map**: files and sizes; warns when there is none or only the world map.
- **The service**: whether it is set up, enabled and running (`service set up, not enabled: it does not start at login` is ok); a warning when it starts another NeoAPRS than this one. With no service but the app's **Start at sign-in** ticked (Windows, Linux) it is ok; with neither it warns that NeoAPRS runs only while you run it.
- **In the AppImage**: whether the app's window and tray icon can be shown. Only the command line makes this check; **Check this computer** on the page makes the others ([support.md](support.md#check-this-computer)).

## Your own program

A program on the same computer can follow every packet, station and message and send a message, the beacon or a chat line, connecting like the page, with no key. [`PROTOCOL.md`](../../PROTOCOL.md) describes every message. A program written against it may stop working at an update: it can change in any version.

## When something does not work

Start with `neoaprs doctor`, the status line of each radio's box (Settings tab, Radio) and the log.

- **The log** is `neoaprs.log` in the data folder (`neoaprs service logs` prints the end; `--debug` logs more). It names the port, what went to the TNC and what came back.
- **"Permission denied" on the port** (Linux): join the group that owns serial devices (`dialout`, `uucp` on Arch): `sudo usermod -aG dialout $USER`, then log out and in.
- **The port vanishes a moment after plugging in:** brltty takes it for a braille display. **The port is held:** ModemManager probes it as a modem. `doctor` gives the way to remove or stop them ([`docs/RADIOS.md`](../RADIOS.md#permissions-on-linux)).
- **The radio is silent:** the line is open, the radio does not answer: check cable, speed, power; a radio switched on again is found within a minute ([radio.md](radio.md#is-the-radio-there)).
- **Nothing is transmitted:** the call must be set, and not `N0CALL`, `NOCALL` or `MYCALL` ([start.md](start.md#the-setup-guide)); the radio must be usable and able to send (a receive-only radio sends nothing). `station/transmit` must not be `false` (the **RX only** switch, [beacon.md](beacon.md#rx-only)), and for an automatic beacon the Beacon choice must not be Off ([beacon.md](beacon.md#beacon-off)).
- **A modem radio waits with *Sound card in use by another program*:** a sound program, a second Direwolf or a Mercury of your own has the card. Close it; the radio starts by itself ([radio.md](radio.md#sound-card)).
- **Garbage or nothing on a serial port:** wrong speed or port; the speed of each radio is in the radio guide ([`docs/RADIOS.md`](../RADIOS.md#not-working)).
- **The search finds the wrong device, or skips yours:** [radio.md](radio.md#finding-the-radio).
- **A moving station sends nothing:** it has no fresh fix, or the Beacon choice is Off. The beacon status on the My station tab says which ([beacon.md](beacon.md#mobile-operation)).
- **No detailed map:** the world map is there from the start; the map of your area is made when you first set a place, and again in the Settings tab, Map ([page.md](page.md#the-base-map)), and needs the internet once. "No base map" or "The map file cannot be read": the shipped file is damaged, install again.
- **The page does not open from another device:** **Allow access from the network** is off, the name used is not one of the computer's (`web/allowed_hosts`), or the firewall blocks the port ([network.md](network.md)).
- **The daemon ends at once with exit code 2:** [The daemon](#the-daemon). For a database of a newer NeoAPRS the log names the newest copy in `backup/` this one can open; `neoaprs db restore NAME` puts it back.
- **An AppImage that does not start:** no FUSE. Use `--appimage-extract-and-run` ([install.md](install.md#linux-appimage)).
- **A message shows a cross:** it failed after its attempts, or the station rejected it ([messages.md](messages.md#attempts)). The Packets tab shows what went out and what was heard back.

When you report a bug, give the version (`neoaprs --version`), the system and `doctor` output, with the end of the log. Issues go to <https://github.com/oh2gba/neoaprs/issues>.
