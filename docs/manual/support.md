# Getting help

Problems and feedback go to Neo, a conversation in the Messages tab: the line arrives with the logs, and the answer comes back in the same conversation. Alternative: save the logs file and e-mail it yourself.

Say in the message:

- what you did,
- what you expected,
- what happened instead,
- roughly when (the time finds it in the log).

## Ask Neo

**Help & feedback** in the top bar (every tab; on a phone under **More**) opens the conversation **Neo** in the Messages tab and flashes its name. Write the line and press **Send**: the logs go with it without asking.

The (i) at the head shows the route: the line goes to neo.oh2gba.eu with a summary of the logs and settings, the manual and the source are added there, and an AI writes the answer. OH2GBA reads every line; when he answers himself, his call is on the line and Neo keeps quiet. What goes with a line and what comes back: [messages.md](messages.md#neo).

With **Connect to the NeoAPRS server** off (Settings, **Update check**) there is no Neo: the top bar shows neo@oh2gba.eu instead, and **Download logs** sits in the row **Feedback** of the **Update check** group, beside the address.

## Check this computer

Settings tab, **Help** group, row **Check this computer**: press **Check** (greyed while the page has no connection to NeoAPRS). It reads "Checking…", then a window shows one line for each thing NeoAPRS needs, marked `ok`, `warn` or `FAIL` (a warning stands on a plate, a failure is orange), with the step that cures it under each line that is not ok.

- **Copy** puts the whole text on the clipboard.
- **Feedback** opens the Neo conversation; the logs that go with the line carry the same check. With the server connection off, the window shows neo@oh2gba.eu instead.
- **Close**, the cross and Esc close the window.

The check changes nothing. It is the check of `neoaprs doctor` ([commands.md](commands.md#neoaprs-doctor)), without the desktop app's window, which only the command line looks at.

## Saving the file

**Download logs** stands at the head of the Neo conversation, at its right. It reads "Collecting…" while the file is made; the browser then saves a zip in its download folder, and the head says "Ready: " and the file name (your call and the UTC time in it). E-mail it to **neo@oh2gba.eu** with a few words, or open an issue on [GitHub](https://github.com/oh2gba/neoaprs/issues).

If the file cannot be made, the line under the head says:

- **No access:** reload the page and enter the access key ([network.md](network.md)).
- **Another file is being made:** one at a time; try again in a minute.
- **NeoAPRS could not be reached:** use the command line below.
- **The file could not be made (error N):** NeoAPRS failed; its log says why.

The page also reports its own errors to NeoAPRS; the file carries them.

## Without a working page

If the page does not open or NeoAPRS does not run:

- `neoaprs support` makes the file on the Desktop (the home folder when there is none) and says where it is. `--out FOLDER` uses another folder, `--show` shows the file in the file manager ([commands.md](commands.md)).
- Windows: the Start menu entry **NeoAPRS support logs** does the same.
- Desktop app: the tray menu entry **Collect support logs** makes it on the Desktop, shows it in the file manager and says "Support file saved: NAME".

A file made this way comes from the data folder alone, so it lacks `page.json`, `page-errors.json` and `state.json`. The page's download has them.

## What is in the file

A zip of plain text files; `README.txt` inside says the same as here. Open `summary.txt` first.

| file | what it has |
|---|---|
| `README.txt` | what the file is and what to do with it |
| `summary.txt` | one screen: version, system, station, every radio (a Mercury radio's frames, stalls, restarts and what it said of its sound devices; sound cards with the chosen one first, and with more than 12 folded by device name into one line with a count), the GPS, the map layers' sources, the web page, the database, and the log's warnings and errors, each message once with how often and when last |
| `logs/` | the program's log with the rotated ones, the desktop app's log when there is one, on Linux the journal's last 3000 lines of the service; the newest lines kept within 12 MB |
| `settings.json` | every setting with its value, every radio and every stored gateway (on or off, and whether its two radios can make one now); the access key only as set |
| `state.json` | what the running daemon knows now: radios and their latest lines, GPS, beacon, iGate, base map, update, serial ports (name, description, maker's and model's numbers, which program holds it) |
| `doctor.txt` | the checks of `neoaprs doctor` ([commands.md](commands.md#neoaprs-doctor)) |
| `database.txt` | database version, rows of each table, file sizes, whether the file is sound |
| `packets.txt` | the last 1000 packets heard and sent, and the last 200 that could not be decoded |
| `page.json` | what the page told about itself: build, browser, language, window size, whether installed as an app, whether the connection to the daemon is up |
| `page-errors.json` | the page's errors (the latest 100) |

## What is not in the file

- **The access key.** Taken out of every file.
- **The alert command and a changed update address**, which may hold tokens or passwords; only "set" is shown.
- **The key and certificates of the secure connection.**
- **Your messages as the program keeps them**, and **the database file itself.** `database.txt` says what is in it.
- **The base map.**
- **Serial numbers of adapters and addresses of Bluetooth devices.** Maker and model of each serial port stay. Serial numbers (also inside a port's name) and Bluetooth addresses become tags such as `<serial 1>`, `<mac 1>`, equal in every file, so the two ports of one adapter still show as one.
- **Network addresses.** Each device that opened the page is a tag, "device 1", "device 2"; the computer NeoAPRS runs on is "this computer". The account and computer names and the home folder are taken out too.

What is in it: the log and `packets.txt` hold packets heard and sent, which on APRS are public, with the texts of messages to and from other stations and their calls, left as they were (calls and paths too). `settings.json` has the position your beacon sends. A line to Neo takes this same file along.

## Other ways

Bugs and ideas can also go to [GitHub issues](https://github.com/oh2gba/neoaprs/issues) or <neo@oh2gba.eu>. The `neoaprs doctor` checklist and the usual causes of a silent radio: [commands.md](commands.md#when-something-does-not-work).
