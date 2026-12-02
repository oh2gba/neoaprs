# Getting help

When something does not work, or you have an idea or any other feedback, NeoAPRS sends your words to the project with one button, and the logs with them, so that the developer sees what happened. Or you can save the file and e-mail it yourself. The file is made on your computer, and you can open it and read every part of it before you send it, or send your words without it.

It helps most to say:

- what you did,
- what you expected,
- what happened instead,
- and roughly when (the time lets the developer find it in the log).

## Send feedback / logs

Press **Feedback** in the top bar of the page, on every tab; on a phone it is the last but one entry under **More**. Settings → Help has the same window behind **Send feedback / logs**. A small window opens with one text, **Your message**, the field **Email for a reply**, and under them the logs file that goes with your words, by its name. Give your email address there if you want an answer, or leave it empty.

Press the name to download the file and look inside: while the window stays open, what you downloaded is what **Send** sends (for an hour). The **×** beside the name takes the file off, so that only your message goes (write something first); **Attach** puts it back. The (i) beside the button says what the file holds.

**Send** sends your words, and the file unless you took it off, with the email address if you gave one, your call, the version and the kind of system, over a secure connection to the project's server. The server keeps them for the developer and tells him that something has come; it does not keep your network address. **Cancel** closes the window and keeps what you wrote for the next time.

While it is sent the button reads "Sending…". Then the page says "Sent" with a short reference such as NEO-20261103-1015-7F3A; quote it if you write about the problem. If it could not be sent, the page says why: there is no internet connection, the server refused it, or too many came from your connection in the last hour (five at most, with or without the file). Saving the file and e-mailing it still works then.

## Check this computer

When a radio is not found or the page behaves oddly, let NeoAPRS look at the computer it runs on first. The **Help** group of the Settings tab has the row **Check this computer**: press **Check**. It reads "Checking…" for a moment, then a window shows the result, one line for each thing NeoAPRS needs, marked `ok`, `warn` or `FAIL`, with the step that cures it under each line that is not ok. A warning stands on a plate and a failure is orange.

**Copy** puts the whole text on the clipboard, for an e-mail or a forum. **Send feedback / logs** opens the window above, so that you can send it with your words; the logs carry the same check. **Close**, the cross or Esc close the window. The check changes nothing. It is the one of `neoaprs doctor` ([commands.md](commands.md#neoaprs-doctor)), without the desktop app's window, which only the command line looks at.

## Saving the file

The last line of the About group, under Help, is **Download logs**. The button reads "Collecting…" while the file is made, and your browser then saves a zip like any download, in its download folder; the line then says "Saved" and the name of the file, which holds your call and the time in UTC. E-mail it to **neo@oh2gba.eu** with a few words, or open an issue on [GitHub](https://github.com/oh2gba/neoaprs/issues).

If the file cannot be made, the line says why:

- **No access:** this device is not let in. Reload the page and enter the access key ([network.md](network.md)).
- **Another file is being made:** the daemon makes one at a time. Try again in a minute.
- **The daemon could not be reached:** use the command below.

The page also tells the daemon when it fails itself, and the file carries those errors.

## Without a working page

If the page does not open, or the daemon does not run, the file can be made without it:

- `neoaprs support` makes the file on your Desktop and says where it put it. `--out FOLDER` puts it in another folder, and `--show` shows the file in your file manager when it is made ([commands.md](commands.md)).
- On Windows, the Start menu has an entry **NeoAPRS support logs**, which does the same.
- In the desktop app, the tray icon's menu has **Collect support logs**.

A file made this way is made from the data folder alone, so it lacks what only the page and the running daemon can tell: `page.json` and `page-errors.json` (the facts of the browser and its errors) and `state.json` (the live state). The page's download, which the daemon makes, has them.

## What is in the file

The zip holds plain text files. `README.txt` inside it says the same as here. Open `summary.txt` first.

| file | what it has |
|---|---|
| `README.txt` | what the file is and what to do with it |
| `summary.txt` | one screen: the version, the system, the station, every radio (with a Mercury radio's frames, its stalls and restarts and what it said of its sound devices; the sound cards with the chosen one first, many combinations of one virtual mixer as one line), the GPS, the map layers' sources, the web page, the database, and the warnings and errors of the log, each message once with how many times and when last |
| `logs/` | the log of the program, the rotated ones too, the log of the desktop app when there is one, and on Linux what the system's journal has of the service |
| `settings.json` | every setting with its value, every radio and every stored pair of radios (whether it is the gateway, and whether its two radios can make one now); the access key is only said to be set |
| `state.json` | what the running daemon knows now: every radio, the GPS, the beacon, the base map, the update, the serial ports and who holds them |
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

Know what is in it before you send it; Send feedback / logs sends exactly this file. The log and `packets.txt` have the packets heard and sent, which on APRS are public, with the texts of messages to and from other stations and their calls. `settings.json` has the position your beacon sends. No network address is in the file: each device that opened the page is a tag of its own, "device 1", "device 2", and the computer NeoAPRS runs on is "this computer". The packets in the log are left as they were, calls and paths and all.

## Feedback

Feedback and ideas: **Send feedback / logs** first, **Feedback** at the top or the button in Settings → Help (the end of Settings → About points to it), then [GitHub issues](https://github.com/oh2gba/neoaprs/issues) or <neo@oh2gba.eu>.

## Other ways

Bugs and ideas can also go to the issues above. The checklist of `neoaprs doctor` and the usual causes of a silent radio are in [commands.md](commands.md#when-something-does-not-work).
