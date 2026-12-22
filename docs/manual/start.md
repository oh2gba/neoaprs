# The first start

## Starting NeoAPRS

| Install | Start |
|---|---|
| Windows installer | **NeoAPRS** in the Start menu: the [desktop app](desktop.md) opens a window and starts the daemon |
| Linux AppImage | run the file with no arguments |
| Service (.deb, `neoaprs service install`) | already running; `neoaprs open` opens the page in the browser of the same computer; from another device: [install.md](install.md#open-the-page-from-a-laptop-or-phone) |
| By hand | `neoaprs` runs the daemon until Ctrl+C; `neoaprs open` opens the page, starting the daemon first if none runs |

*Permission denied* on a serial port (Linux): `sudo usermod -aG dialout $USER` (`uucp` on Arch), then log out and in. `neoaprs doctor` names what else keeps the radio from working ([commands.md](commands.md#neoaprs-doctor)).

## The setup guide

Opens by itself once, when the station has no call. Opens again from **no call set** in the header (shown only while the call is empty) and from **Run the setup guide again** in the Settings tab. Close or Esc closes it; what you typed stays. The steps are dots 1 to 4 in the head; **Back** and **Next** move, **Finish** is on the last step. **Next** waits until the step is filled and has no error.

| Step | What it asks |
|---|---|
| 1 **Call** | **Your call** and its **SSID** dropdown ([beacon.md](beacon.md#the-call-and-its-ssid)); `OH2GBA-9` pasted into the field splits itself. Also the switch **Connect to the NeoAPRS server** ([settings.md](settings.md)); saved at **Finish**. |
| 2 **Position** | **Choose on map** (folds the guide; click the map or drag the pin), or type **Latitude** and **Longitude** in decimal degrees (north and east positive, south and west negative: Sydney -33.87, 151.21), or a **Locator**. The same row as **Location** in the My station tab ([beacon.md](beacon.md#the-location)), with the fields always open. |
| 3 **Symbol** | Twelve usual symbols; **More symbols…** opens every symbol; the symbol in force is shown beside it. |
| 4 **Radio** | The Radio group of the Settings tab ([radio.md](radio.md#the-radio-group)) without **Tune**, the **Level** part (**Transmit level**, **Sound card input level**) and the spectrum. A change is saved at once and stays when the guide is closed. |

- A station with no radio shows one box, **New radio**: choose a type (any kind: Packet, Mercury, LoRa; **Without a radio** is the dummy radios, [radio.md](radio.md#the-dummy-radios)) and press **Add**. The radio's own box then takes its place; **Add radio** under it adds another.
- **Finish** needs one radio that is on with no field in error. Where NeoAPRS does not search the ports itself (Windows, macOS), a radio on a serial line needs its **Port** chosen, or found with **Find my radio**.
- **Finish** saves the call, the place, the symbol and the server switch. On a station with no call and no beacon interval it also sets the beacon to every 30 minutes (changeable in the My station tab). On a station that has a call, the beacon is left alone.
- Going on from Position saves the place and starts the detailed map download for the **Radius** (Settings, Map group; 10 to 300 km, 150 by default), unless the map held already covers 90 % of that radius. The guide says "Downloading the map of your area…" (or "The detailed map will download when you are online." when the download waits), and the **Map** mark at the top shows the percent. A new place saved later starts the download in the same way. **Download map** is in [page.md](page.md#the-base-map).

**Nothing is transmitted until a call is set.** While the call is empty, `N0CALL`, `NOCALL`, `MYCALL` or not an amateur call (3 to 6 letters and digits, at least one of each), NeoAPRS only listens: no beacon, status, message, ack, object, bulletin, digipeated frame or answer to a query, and no PSK Reporter report. A message is refused with "set your call first". Commands that put the TNC in KISS are not transmissions and go on. The **RX only** switch, and radios that can only receive, block sending in the same way ([beacon.md](beacon.md#rx-only)).

## After an update

Settings, messages, packets, stations and the map are kept. At its first start the new version copies the database into `backup/` as the version before left it, then brings it up to date; the version before can open that copy. A database of any earlier release is brought up to date the same way.

- Your radios become radios of their own: the radio you had, and the Mercury radio if you ever switched it on, each with its own settings, messages and heard packets.
- A large database takes minutes on a slow card. The desktop app and `neoaprs open` wait, `neoaprs doctor` says it is being brought up to date, and a second NeoAPRS started meanwhile waits too.
- A start cut short (power cut) goes on from the same copy; there is still one copy.

If it does not start, `neoaprs support` makes the file to send ([support.md](support.md)). To go back, stop NeoAPRS, install the version before and put its copy back with `neoaprs db restore` ([below](#the-data-folder)).

## The data folder

Everything NeoAPRS keeps is in one folder, and one daemon holds it: a second daemon on the same folder ends at once with exit code 2.

| System | Folder |
|---|---|
| Linux | `~/.local/share/neoaprs` (`$XDG_DATA_HOME/neoaprs`) |
| Windows | `%LOCALAPPDATA%\NeoAPRS` |
| macOS | `~/Library/Application Support/NeoAPRS` |

`--data DIR` chooses another folder; `NEOAPRS_DATA_DIR` sets the default (all variables: table "Environment variables" of [`CONVENTIONS.md`](../../CONVENTIONS.md)).

| File | What it is |
|---|---|
| `neoaprs.sqlite` | settings, every packet heard or sent, messages, the message board, your objects, items and bulletins, weather observations, stations (rebuilt from the packets). Private to your user. |
| `backup/` | the copy made before the last update's migration; the way back from the last release only. Copies you put there stay. |
| `neoaprs.log` | the log, five files of 20 MB, every packet as its TNC2 line. Warnings, errors and the lines of a migration also go to stderr (`systemctl status`, the journal). |
| `basemap.pmtiles` | the detailed map of your area. The map under the guide is the world map from the first second; it ships with NeoAPRS and is not here, unless an earlier version made `basemap-world.pmtiles`. |
| `tls/` | the certificates of the secure connection ([network.md](network.md)). |
| `message.key` | your private key for [encrypted messages](messages.md#encrypted-messages), made when first needed (only in a build with encryption, started with `--encryption`). Keep it out of any copy you share. |
| `neoaprs.lock`, `neoaprs.migrate.lock` | a daemon holds the folder; a migration, `neoaprs db set` or `neoaprs db restore` is under way. |
| `neoaprs-app.*`, `webkit/`, `webview/` | the desktop app's log, state, lock, port, secret and web view storage. |

A `bin/` folder made by an earlier version is not used any more and can be deleted.

**Going back:** an older NeoAPRS refuses a database made by a newer one and leaves it alone; its message names the newest copy in `backup/` it can open and the command. With NeoAPRS stopped, `neoaprs db restore` lists the copies (date, version, size) and `neoaprs db restore NAME` puts one in place of the database. The file that was there stays beside it as `neoaprs-set-aside-DATE-TIME.sqlite`, never deleted.

**What is removed.** At the start and every 6 hours:

- packets, weather observations and stations older than 7 days (the weather graphs reach back 7 days), and messages overheard between other stations older than 7 days;
- packets from the internet (Show Internet stations) older than 2 days, since they are most of the database;
- message board entries not heard for 30 days ([bulletins.md](bulletins.md)).

Your own messages and bulletins stay until you delete them. A clock that jumps far ahead, or a start after weeks off, deletes nothing at once: while the clock is more than 24 hours past the newest packet kept, old rows are cut only after it has stayed so for 12 hours, and the log says so. A clock set back deletes nothing early and holds back no beacon, retry or query.

## How settings apply

The Settings and My station tabs have no Save and no Revert: a setting is in force as you change it.

- A tickbox, a list, the port list, the symbol and **Choose on map** apply at once.
- A typed field (call, comment, position, path) applies on Enter or when you leave it, never while you type, so a half-typed call or position is never beaconed. Esc puts back the value in force.
- The page checks the value first and says what is wrong under the field; nothing is sent until it is right. When the daemon refuses a change, the reason is under the field, what you typed stays and the old value stays in force.
- Fields that belong together go as one change: **Latitude** with **Longitude**, and the **Address** with the **Port** of a radio on the network (the radio restarts once).
- Changes reach the daemon one at a time, in the order made.
- Nothing appears beside a field, so nothing moves; a screen reader says "Saved".
- Two changes ask first: turning off **Allow access from the network** on a page opened from another device ("This device will lose the page. Turn off?"), and turning off **Connect to the NeoAPRS server**.
- A comment too long for the power you set says "Shorten the comment to 36 first" at the power.

Forms carry no sentences under the fields: a label, a placeholder with the default, a unit. A field that needs it has an **(i)** that opens a few plain sentences; Esc, a click outside or moving on closes it. What each setting does: [settings.md](settings.md).

`neoaprs db list` shows the settings and `neoaprs db set KEY VALUE` changes one. The value is checked as the daemon checks it and taken at the next start. While a NeoAPRS runs on this folder and the database is not up to date yet, `neoaprs db set` changes nothing: try again in a minute, or stop the version before and the new one brings it up to date at its start.

## Without the radio

`neoaprs replay` plays a capture as a KISS TNC on a TCP port of this computer.

```bash
neoaprs replay                                                  # prints socket://127.0.0.1:PORT
neoaprs db --data data radios add kiss                          # once, in another terminal: a new data folder has no radio
neoaprs run --data data --port socket://127.0.0.1:PORT          # then, in that terminal
neoaprs db --data data stations                                 # and in a third
neoaprs db --data data packets
```

- With no file it plays the sample capture of the package (a TH-D7), a frame every 2 seconds (`--interval`); `--loop` starts it again at the end. `neoaprs capture` records one from your radio ([commands.md](commands.md)).
- Nothing is sent while nobody is connected; the frames go on from where they were when the daemon connects again.
- `--port` is radio 1's for this run only; its own port is not changed.
- The type **Dummy packet radio** needs no capture: the daemon makes traffic around your position and nothing goes on the air ([radio.md](radio.md#the-dummy-packet-radio)).
- `neoaprs gps-replay` plays a drive as a gpsd, for **A GPS via gpsd** in the My station tab ([beacon.md](beacon.md#mobile-operation)).

## Stopping NeoAPRS

- Ctrl+C or a termination signal (on Windows also Ctrl+Break) ends the daemon cleanly, exit code 0. A second signal ends it at once.
- `neoaprs stop` ends the daemon holding the data folder on every system and waits for it: exit code 0 when it ended or none ran, 1 after 30 seconds (`--timeout`). During a migration it waits longer. A service manager restarts the daemon; use `systemctl --user stop neoaprs` there.
- Exit code 2: the database cannot be used (made by a newer NeoAPRS, or not a database) or another NeoAPRS holds the data folder.
