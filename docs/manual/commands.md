# The command line and troubleshooting

NeoAPRS is a Python package with one command, `neoaprs`. `neoaprsw` is the same without a console window, which is how Windows starts the daemon, and `neoaprs-app` is the [desktop app](desktop.md). `python -m neoaprs` is the same command.

`neoaprs` with no command, or `neoaprs run`, is the daemon. The rest is the tools around it, each with `--help`. `--data DIR` is the data folder everywhere (the default is in [start.md](start.md#the-data-folder), and `NEOAPRS_DATA_DIR` sets it).

## The daemon

| flag | what it does |
|---|---|
| `--data DIR` | the data folder |
| `--port PATH` | the port of radio 1 (its number in `neoaprs db radios`) for this run only. Its setting is not changed or stored; a replay's address, for instance. The kinds of port are in [radio.md](radio.md#the-port) |
| `--hf-port URL` | the modem of the station's first Mercury radio for this run only: a Mercury that something else runs, such as `socket://127.0.0.1:8100` (its KISS port; its control port is the one 200 above). The daemon then starts no modem of its own and the settings for the sound card and the keying have no effect. It is for trying things on a bench; a Mercury you run for good is the radio type *Your own program* ([radio.md](radio.md#your-own-mercury)); see [radio.md](radio.md#the-mercury-modem) for the Mercury radio |
| `--web-port N` | the page's port for this run only; 0 takes a free one |
| `--debug` | logs more |
| `--encryption` | for exceptional circumstances only: allows [encrypted messages](messages.md#encrypted-messages) between two stations that have each other's key. It has an effect only in a build made with `NEOAPRS_ENCRYPTION=1`; the downloads do not include the feature and ignore the flag |
| `--version` | says the version |

## The tools

| command | what it does |
|---|---|
| `neoaprs [run] [--data DIR] [--port PATH] [--hf-port URL] [--web-port N] [--debug] [--encryption] [--version]` | the daemon, until it is told to stop (Ctrl+C, SIGTERM) |
| `neoaprs service install\|remove\|status\|logs` | start NeoAPRS at login, the way the system does it ([install.md](install.md#start-at-login)); `--linger` on Linux, `-n N` for `logs` |
| `neoaprs map [--radius KM] [--maxzoom Z] [--source SRC] [--lat DEG --lon DEG] [--dry-run]` | makes the base map as the page's Download button does ([page.md](page.md#the-base-map)): the map of `map/radius_km` round the station down to `map/maxzoom` into `basemap.pmtiles` (the world map ships with NeoAPRS). The flags go over the settings, and `--dry-run` says the size and changes nothing |
| `neoaprs db list\|get KEY\|set KEY VALUE\|radios [add TYPE [NAME] [--off]]\|restore [NAME]\|stations\|packets -n N` | looks at and changes the database: the settings (`set` is checked like the daemon checks it), the radios with their own settings (`radio/<id>/<key>`, [settings.md](settings.md#the-radios-own-settings)) and `radios add`, which adds one, the stations the daemon knows, the latest packets. `list` and `get` show the keys of services, a passcode, and the alert command, the update address and the map's source when they are not the default, only by their length; `get` prints the access key `web/key` in full. The daemon may be running. `restore` lists the copies in `backup/`, and `restore NAME`, with NeoAPRS stopped, puts one back ([start.md](start.md#the-data-folder)) |
| `neoaprs open [--data DIR] [--no-browser] [--timeout SEC]` | opens the page in the default browser. When no daemon holds the data folder it starts one first, detached (on Windows `neoaprsw.exe run` with no console window, elsewhere a child whose output goes to `neoaprs.log`). It waits for the page to answer, so the port can be any of the ten from `web/port`, and prints the address. `--no-browser` only starts and prints. On failure it says why and exits 1. The Start menu's NeoAPRS on Windows runs it |
| `neoaprs stop [--data DIR] [--timeout SEC]` | ends the daemon that holds the data folder, cleanly, on every system, and waits until it has ended. Exit 0 when it ended or none was running, 1 after `--timeout` (30 s). A daemon that is bringing its database up to date after an update ends once that is done: `stop` says so and waits for it, up to an hour. It needs no port and no key: whoever can write to the data folder (private to you) could end the process as well. The Start menu's Stop NeoAPRS and the uninstaller run it |
| `neoaprs replay [FILE] [--interval S] [--loop] [--port P]` | plays a capture as a KISS TNC on a TCP port of this computer and prints `socket://127.0.0.1:PORT` ([start.md](start.md#without-the-radio)). With no FILE it plays the sample capture inside the package. `--pty` plays on a pseudo-terminal instead (Linux, macOS) |
| `neoaprs gps-replay [--at LAT,LON] [--kmh N] [--port P] [--interval S]` | plays a made-up drive as a gpsd on `127.0.0.1:2948` (the first line it prints), so that NeoAPRS can be tried as a moving station with no car and no GPS: choose **A GPS via gpsd** on the My station tab and give `127.0.0.1:2948` as the gpsd address ([beacon.md](beacon.md#mobile-operation)). The car sets off, goes round a rectangle of streets at `--kmh` (50 by default), slows for the corners and stops for a while, lap after lap, from `--at` (60.43,24.145 by default) |
| `neoaprs capture OUT [--port PORT] [--seconds N] [--baud N] [--force]` | records the radio's serial port into a file byte for byte and shows its KISS frames, to make test files or to find the radio's port. Without `--port` it probes the usual USB serial names on Linux |
| `neoaprs app [--data DIR] [--tray] [--quit] [--timeout SEC]` | the [desktop app](desktop.md); needs `neoaprs[app]`. `--tray` starts with the window hidden, `--quit` ends the app that is running |
| `neoaprs support [--data DIR] [--out FOLDER] [--show] [--pause]` | makes the file to send when something does not work ([support.md](support.md)): the logs, the settings without the access key, the checks of `neoaprs doctor` and the latest packets, in one zip on your Desktop (your home folder when there is none; `--out` names another folder). It needs no daemon, works when the daemon will not start, and changes nothing. It prints the path of the file and who to send it to. `--show` shows the file in the file manager, and `--pause` waits for Enter before the window closes (when it runs in a console). The Start menu's NeoAPRS support logs on Windows runs it |
| `neoaprs doctor` | the checklist below |

The table "Environment variables" of [`CONVENTIONS.md`](../../CONVENTIONS.md) lists every `NEOAPRS_*` variable the program reads.

## neoaprs doctor

`neoaprs doctor` prints one line for each thing NeoAPRS needs, marked `ok`, `warn` or `FAIL`, and under each line that is not ok the command or step that cures it. It changes nothing: the database is opened for reading and the ports are listed and not opened. The exit code is 1 when something failed and 0 otherwise; a warning is not a failure.

It checks:

- **Python**: 3.13 or newer.
- **The data folder**: made yet, writable.
- **The database**: readable, and its version against the one this NeoAPRS uses. A file of a newer NeoAPRS fails; an older one is migrated at the next start.
- **The call**: `station/call`. It says "set your call on the page" while it is empty or cannot transmit.
- **The radios**: each by its name (`Packet`, `Mercury`, `LoRa`, `Packet 2`, or the one you gave it), with its type and its port, server or sound card and keying, or that it is off. It warns when no radio is on, and fails when the radios cannot be read from the database.
- **Keying on a CP2105** (Linux and Windows): a radio keyed by RTS or DTR on the Enhanced COM Port of a CP2105, the CAT port of Yaesu radios and others, is warned of, with the radio's Standard COM Port named, where the keying usually is.
- **The serial ports** the system lists, with the description and the USB `VID:PID` of each. That is also what to paste into a bug report. A virtual COM port on Windows that only the registry knows shows by its name, with `n/a` and `VID:PID -`.
- **On Linux**, whether you are in the group that owns the serial devices (`dialout`, `uucp` on Arch), whether **brltty** takes a USB serial adapter plugged in now for a braille display (its port vanishes as it is plugged in), and whether **ModemManager** is installed (it probes new ports as modems). It gives the way to remove or stop them.
- **On Linux with KDE**, whether Firefox is a Flatpak whose notifications can go missing. It prints the two `flatpak override` commands and never runs them ([notifications.md](notifications.md#notifications-do-not-appear)).
- Whether a daemon holds the data folder, where its page is, and whether it answers.
- With the secure connection on, the names and addresses the page answers to that its certificate leaves out, and how to have them ([network.md](network.md#the-secure-connection-https)).
- The base map files and their sizes.
- Whether the service is set up, and then whether it starts NeoAPRS at login (`service set up, not enabled: it does not start at login`) and runs. A service that starts another NeoAPRS than this one is a warning. With no service but the desktop app's own **Start at sign-in** ticked (Windows and Linux), the line is ok and says that the app starts at sign-in.
- **Radio control**: for each radio that is on with a control, whether your rigctld or flrig answers at its address, or, for a radio model, whether this installation has its rigctld and the CAT port is there ([radio-control.md](radio-control.md)). It starts no rigctld: a running NeoAPRS holds the radio.
- In the AppImage, whether the app's window and tray icon can be shown. This one is only made on the command line; the page's **Check this computer** makes the others ([support.md](support.md#check-this-computer)).

## Your own program

A program of your own on the same computer can follow every packet, station and message, and send a message, the beacon or a chat line, as the page does. It connects the way the page does, with no key. [`PROTOCOL.md`](../../PROTOCOL.md) describes every message, with a short working example at the top. It can change in any version, with no notice, so a program written against it may stop working at an update.

## When something does not work

Start with `neoaprs doctor`, then look at the status line of each radio's box in the Radio group of the Settings tab, and at the log.

- **The log** is `neoaprs.log` in the data folder (`neoaprs service logs` prints its end; `--debug` logs more). It names the port, what was sent to the TNC and what came back. The radio mark of the header says what is wrong whenever a radio is not ok, by its name ([page.md](page.md#the-header)).
- **"Permission denied" on the port** (Linux): join the group that owns serial devices, `sudo usermod -aG dialout $USER`, then log out and in.
- **The port vanishes a moment after plugging in:** brltty. **The port is held:** ModemManager. `doctor` says how to remove or stop them; so does [`docs/RADIOS.md`](../RADIOS.md#permissions-on-linux).
- **The radio is silent:** the line is open and the radio does not answer. Check the cable, the speed and that the radio is on. A radio switched on again is found within a minute ([radio.md](radio.md#is-the-radio-there)).
- **Nothing is transmitted:** the call must be set, and not `N0CALL`, `NOCALL` or `MYCALL` ([start.md](start.md#the-setup-guide)). The radio must be usable, and must be one that can send (a radio that only receives sends nothing). A beacon that is due waits for it. The Beacon choice must not be Off for an automatic beacon ([beacon.md](beacon.md#beacon-off)), and `station/transmit` must not be `false` ([beacon.md](beacon.md#rx-only)).
- **A modem radio waits with *Sound card in use by another program*:** a sound program, a second Direwolf or a Mercury of your own has the card. Close it; the radio starts by itself ([radio.md](radio.md#sound-card)).
- **Garbage or nothing on a serial port:** the wrong speed or port. The radio guide lists the speed of each radio ([`docs/RADIOS.md`](../RADIOS.md#not-working)).
- **The search finds the wrong device, or skips yours:** [radio.md](radio.md#finding-the-radio).
- **A moving station sends nothing:** it has no fresh fix, or the Beacon choice is Off. The beacon status at the top of the My station tab says which, and why there is no fix ([beacon.md](beacon.md#mobile-operation)).
- **No detailed map:** the world is there from the start; the detailed map of your area is made when you first set a place, and again in the Settings tab, Map ([page.md](page.md#the-base-map)). It needs the internet once. "No base map" or "The map file cannot be read" means the file that ships with NeoAPRS is damaged: install again.
- **The page does not open from another device:** the setting **Allow access from the network** is off, the name you used is not one of the computer's (`web/allowed_hosts`), or the firewall blocks the port ([network.md](network.md)).
- **The daemon ends at once with exit code 2:** another NeoAPRS is running on the same data folder, or the database was made by a newer NeoAPRS or is not a database. For a database of a newer NeoAPRS, the log names the newest copy in `backup/` that this NeoAPRS can open, and `neoaprs db restore NAME` puts it back.
- **An AppImage that does not start:** no FUSE. Use `--appimage-extract-and-run` ([install.md](install.md#linux-appimage)).
- **A message you sent shows a cross:** it failed after its attempts, or the station rejected it ([messages.md](messages.md#attempts)). The Packets tab shows what was sent and heard.

When you report a bug, say the version (`neoaprs --version`), the system and the `doctor` output, and attach the end of `neoaprs.log`. Issues go to <https://github.com/oh2gba/neoaprs/issues>.
