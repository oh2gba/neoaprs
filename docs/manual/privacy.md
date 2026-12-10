# What leaves your computer

NeoAPRS works without the internet: the radios, the map of your area once it is downloaded, the messages and the database are all on your computer. This page lists everything it sends out, to whom, when, and how to switch it off.

Every request over the internet shows the server your network address, as any connection does, and names NeoAPRS. To the project's server, GitHub's release notes, adsb.fi, adsb.lol and Fintraffic it also gives its version and the kind of system; to EOX, Open Waters, APRS-IS and PSK Reporter its version only; to the source of the detailed map and to GitHub's files of an update only its name.

## The project's server

These go to neo.oh2gba.eu, the server of the NeoAPRS project. The tick **Connect to the NeoAPRS server** in the Update check group of the Settings tab ends all of them at once; turning it off asks once.

| what | to whom | when | switching it off |
|---|---|---|---|
| **The update check**: the version, the kind of system and a random number made once for this installation, so that installations can be counted ([the update check](install.md#the-update-check)) | the project's server, which keeps a line of it | a minute after the start, then every 6 hours; on a new installation not before the setup guide is finished | the tick above, also in the setup guide |
| **Neo**: your line, this installation's number, the language of the page, the version, the kind of system, and the file that **Download logs** makes: the settings (with your station's position), the logs, and the packets heard and sent of the last hours, and the serial ports with their makers and models but no serial number ([what is in it](support.md#what-is-in-the-file)) | the project's server, which passes your line, its language, the version and the kind of system, the newest ten lines of the conversation and part of the logs and packets on to an outside AI service that writes the answer; the project reads every line | each line you send; once there is a conversation, each read of it for its answers also gives this installation's number: at the start, every hour, every few seconds for five minutes after a line, and when you open Neo | do not write to Neo, or the tick above |
| **Sked**, the chat: your line with your call and this installation's number | the project's server; the chat, your call and your line with it, can be read on the web by anyone, and every station that runs NeoAPRS reads it | a line only when you send one; the chat is read every 15 seconds while NeoAPRS runs | the tick above |
| **Sked**, the test board: a test you add, with your call, the time, the frequency and its note, this installation's number, and a key that lets only this installation delete it | the project's server; the board is public | when you add or delete a test; the board is read a minute after the start, every 6 hours and when you open it | the tick above |
| **Registration**, only where the project's server asks for it: this installation's number, your call and the version | the project's server, whose owner approves the installation | when you press **Register** in Sked or Neo; while a page shows **Waiting for approval**, the number again at most once a minute | do not press it, or the tick above |
| **The suggested frequencies**: nothing of yours | the project's server | a minute after the start, and when a box of an HF radio is shown, at most every 15 minutes | the tick above |
| **The satellites**: nothing of yours | the project's server | once a day, while the Satellites layer is on | untick the layer, or the tick above |

Neo's server keeps the logs and the file of a line for 7 days, and a conversation for 180 days after its last line. The project also keeps, with no end date, each line you send to Neo with its answer, the version and the language, in its own list on the server (which drops its older half once it is large) and as a mail in its mailbox. The update check's line keeps the time to the minute, the version, the system and the first 16 characters of the number's SHA-256 checksum, not the number; the server also keeps the time it first saw the number, under that checksum.

Apart from what the project's own files keep, the company that hosts the server keeps the network address of each request in its access log for a time, as any web host does.

## Other services

| what | to whom | when | switching it off |
|---|---|---|---|
| **What's new** and **Update now**: nothing of yours; the notes and the files of a new version are fetched | GitHub, where NeoAPRS is released | the notes when a newer version is found; the files only when you press **Update now** | the tick above stops the notes; the files come only at your press |
| **The detailed map**: the area round your station, as the map tiles asked for | build.protomaps.com, or the source you set | when a place is set for the first time or changed, and when you press **Download map** | **Cancel**; without it the world map that ships with NeoAPRS stays |
| **The satellite pictures** of the map's **Aerial** look: which map tiles are looked at, round your station | EOX (tiles.maps.eox.at) | while that look is chosen and the map shows a part of your area not seen before | choose another look; off until you choose it |
| **Aircraft**: your latitude and longitude to one decimal and the radius of the map's circle | adsb.fi or adsb.lol, the one you choose | every 30 or 60 seconds, while the layer is on and a page looks at it | **None** or your own receiver as the source; off until you choose |
| **Ships**: from Fintraffic nothing of yours; from Open Waters a box round the map's circle, its corners to a tenth of a degree | Fintraffic or Open Waters, the one you choose | while the layer is on and a page looks at it | **None** or your own receiver as the source; off until you choose |
| **Show Internet stations**: your call and a circle round your position; the passcode -1, which only listens, unless **Send what I hear** is on | the APRS-IS server of the Internet group | while the tick is on | the tick; off until you tick it |
| **Send what I hear**: the passcode of your call, sent unencrypted as all of APRS-IS is, every packet your radios hear, your own position, and your messages to `ANSRVR`, `OTA` and `EMAIL-2` while the Internet is their way ([email.md](email.md)) | the APRS-IS server, which passes them to the whole APRS network | while the tick is on | the tick; off until you tick it |
| **PSK Reporter**: your call and locator, and each station a Mercury radio heard directly, with its locator, the frequency, the time and the signal | pskreporter.info, a public map | every five minutes or so, while it is ticked for a radio | the radio's **PSK Reporter** tick; off until you tick it |

## On the air

What your radios send is public, as all APRS is: your beacon and its position, your status, messages and their acks, objects, bulletins, and the mail you send through the email gateway (its text and the address go as an APRS message to `EMAIL-2`). Any station in range hears it, and an iGate near you may put it on APRS-IS and on the maps of the internet. **RX only** at the top right of the page sends nothing at all ([beacon.md](beacon.md#rx-only)).
