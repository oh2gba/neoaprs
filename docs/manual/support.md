# Getting help

When something does not work, or you have an idea or any other feedback, write it to Neo, a conversation in the Messages tab. Your words reach the project with the logs, so that the developer sees what happened, and the answer comes back in the same conversation. Or you can save the file of logs and e-mail it yourself.

It helps most to say:

- what you did,
- what you expected,
- what happened instead,
- and roughly when (the time lets the developer find it in the log).

## Ask Neo

Press **Help & feedback** in the top bar of the page, on every tab; on a phone it is under **More**. It opens the conversation **Neo** in the Messages tab and flashes its name. Write your question or your feedback there and press **Send**: the logs go with it without asking, and the answer comes back in the same conversation.

The (i) at the head shows how a line travels: it goes to neo.oh2gba.eu with a summary of your logs and settings, the manual and the source are added there, and an AI writes the answer. OH2GBA reads every line; when he answers himself, his call is on the line and Neo keeps quiet. What goes with a line, and what comes back, is in [messages.md](messages.md#neo).

With **Connect to the NeoAPRS server** off (Settings, Update check) there is no Neo: the top bar shows the address neo@oh2gba.eu in its place, and **Download logs** is in the Help group of the Settings tab.

## Check this computer

When a radio is not found or the page behaves oddly, let NeoAPRS look at the computer it runs on first. The **Help** group of the Settings tab has the row **Check this computer**: press **Check**. It reads "Checking…" for a moment, then a window shows the result, one line for each thing NeoAPRS needs, marked `ok`, `warn` or `FAIL`, with the step that cures it under each line that is not ok. A warning stands on a plate and a failure is orange.

**Copy** puts the whole text on the clipboard, for an e-mail or a forum. **Feedback** opens the Neo conversation, so that you can ask about it; the logs that go with your line carry the same check. **Close**, the cross or Esc close the window. The check changes nothing. It is the one of `neoaprs doctor` ([commands.md](commands.md#neoaprs-doctor)), without the desktop app's window, which only the command line looks at.

## Saving the file

**Download logs** stands at the head of the Neo conversation, at its right. The button reads "Collecting…" while the file is made, and your browser then saves a zip like any download, in its download folder; under the head it then says "Ready" and the name of the file, which holds your call and the time in UTC. E-mail it to **neo@oh2gba.eu** with a few words, or open an issue on [GitHub](https://github.com/oh2gba/neoaprs/issues).

If the file cannot be made, the line under the head says why:

- **No access:** this device is not let in. Reload the page and enter the access key ([network.md](network.md)).
- **Another file is being made:** NeoAPRS makes one at a time. Try again in a minute.
- **NeoAPRS could not be reached:** use the command below.

The page also tells NeoAPRS when it fails itself, and the file carries those errors.

## Without a working page

If the page does not open, or NeoAPRS does not run, the file can be made without it:

- `neoaprs support` makes the file on your Desktop and says where it put it. `--out FOLDER` puts it in another folder, and `--show` shows the file in your file manager when it is made ([commands.md](commands.md)).
- On Windows, the Start menu has an entry **NeoAPRS support logs**, which does the same.
- In the desktop app, the tray icon's menu has **Collect support logs**.

A file made this way is made from the data folder alone, so it lacks what only the page and the running program can tell: `page.json` and `page-errors.json` (the facts of the browser and its errors) and `state.json` (the live state). The page's download has them.

## What is in the file

The zip holds plain text files. `README.txt` inside it says the same as here. Open `summary.txt` first.

| file | what it has |
|---|---|
| `README.txt` | what the file is and what to do with it |
| `summary.txt` | one screen: the version, the system, the station, every radio (with a Mercury radio's frames, its stalls and restarts and what it said of its sound devices; the sound cards with the chosen one first, many combinations of one virtual mixer as one line), the GPS, the map layers' sources, the web page, the database, and the warnings and errors of the log, each message once with how many times and when last |
| `logs/` | the log of the program, the rotated ones too, the log of the desktop app when there is one, and on Linux what the system's journal has of the service |
| `settings.json` | every setting with its value, every radio and every stored pair of radios (whether it is the gateway, and whether its two radios can make one now); the access key is only said to be set |
| `state.json` | what the running daemon knows now: every radio, the GPS, the beacon, the base map, the update, the serial ports (each with its name, its description, the maker's and the model's numbers and which program holds it) |
| `doctor.txt` | the checks of `neoaprs doctor` ([commands.md](commands.md#neoaprs-doctor)) |
| `database.txt` | the version of the database, the number of rows in each table, the sizes of the files and whether the file is sound |
| `packets.txt` | the last packets heard and sent, and the last ones that could not be decoded |
| `page.json` | what the page told about itself: its build, the browser, the language, the size of the window, whether it is installed as an app, and whether the connection to the daemon is up |
| `page-errors.json` | the errors the page met and told the daemon about |

## What is not in the file

- **The access key.** It lets a device on your network into the page, and it is taken out of every file.
- **The key of the secure connection.** It is a secret, and nothing is wrong in it that the log does not say.
- **Your messages as the program keeps them,** and **the database file itself.** They are yours, and a fault is found without them. `database.txt` says what is in the database.
- **The base map.** It is large and a fault is not in it.
- **The serial numbers of your adapters and the addresses of your Bluetooth devices.** The maker and the model of each serial port stay, so a fault of an adapter can still be found; its serial number, in a port's name too, and the address of a Bluetooth device are a tag of their own, `<serial 1>`, `<mac 1>`, the same in every file, so the two ports of one adapter are still seen to be one.

Know what is in it before you send it; a line to Neo takes this same file along. The log and `packets.txt` have the packets heard and sent, which on APRS are public, with the texts of messages to and from other stations and their calls. `settings.json` has the position your beacon sends. No network address is in the file: each device that opened the page is a tag of its own, "device 1", "device 2", and the computer NeoAPRS runs on is "this computer". The packets in the log are left as they were, calls and paths and all.

## Other ways

Bugs and ideas can also go to [GitHub issues](https://github.com/oh2gba/neoaprs/issues) or to <neo@oh2gba.eu>. The checklist of `neoaprs doctor` and the usual causes of a silent radio are in [commands.md](commands.md#when-something-does-not-work).
