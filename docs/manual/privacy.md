# What leaves your computer

NeoAPRS works without the internet: the radios, the map of your area once it is downloaded, the messages and the database are on your computer.

Every connection NeoAPRS makes to the internet is in the tables below, and what the radios transmit is under [On the air](#on-the-air). A GPS, receiver or rig program at an address you set is reached at that address. The page itself asks only the program on your computer.

Every request shows the server your network address and names NeoAPRS. The company that hosts neo.oh2gba.eu keeps the network address of each request in its access log for a time. The rest that a host gets about NeoAPRS:

- version and kind of system ([the kinds](install.md#the-update-check)): the project's server, GitHub's release notes, adsb.fi, adsb.lol, Fintraffic;
- version and the project's web address: EOX, Open Waters;
- program name and version: APRS-IS (in the login), PSK Reporter (in each report);
- name and the project's web address: GitHub's update files;
- name only: the source of the detailed map.

## The project's server

Host neo.oh2gba.eu. The tick **Connect to the NeoAPRS server** (Settings tab, Update check group; also in the setup guide; setting `update/server`, default on) ends all contact with it at once. Turning it off asks once. While the station has no call, nothing is sent to it, whatever the tick says.

| what | what is sent | when | off |
|---|---|---|---|
| **The update check** ([details](install.md#the-update-check)) | the version, the kind of system, a random number made once for this installation | a minute after the start, then every 6 hours | the tick |
| **Neo**, a line you write | the line, the installation's number, the chat's key, the language of the page, the version, the kind of system, a text cut from the logs and the packets of the last hours, and the file **Download logs** makes (up to 10 MB; a larger one is left out) ([what is in it](support.md#what-is-in-the-file)) | each line you send | the tick, or write no line |
| **Neo**, reading the chat | the installation's number and the chat's key | only while there is a chat: after your first line, or when the update check says the project wrote to you first. At the start, every hour, every 5 seconds for 5 minutes after a line, and when you open Neo | the tick |
| **Sked**, the chat | reading: nothing of yours. A line: your call, the text, the installation's number | read every 15 seconds while NeoAPRS runs; a line when you send one | the tick |
| **Sked**, the test board | reading: nothing of yours. A test you add: your call, from and to times, the frequency, the note, the installation's number and a key that lets only this installation delete it | read a minute after the start, every 6 hours and when you open it, at most every 15 minutes; a test when you add or delete one | the tick |
| **Register** and your call, in Sked or Neo, only where the server requires approval of each installation | the installation's number, your call, the version | when you press the button; while a page shows **Waiting for approval**, the number alone, at most once a minute | the tick |
| **The suggested frequencies** | nothing of yours | a minute after the start, at each update check, and when a page shows the box of an HF radio; at most every 15 minutes | the tick |
| **The satellites** (the file of the **Satellites** layer) | nothing of yours | while the layer is on and a page looks at it, once a day (hourly after a failed or too small answer) | untick the layer, or the tick |

- The Sked chat can be read on the web by anyone, and every station that runs NeoAPRS reads it. The test board is public.
- The server passes your line to Neo, its language, the version, the kind of system, the conversation so far and the support file sent with the line (the settings with every password, key and token only said to be set, and the newest part of the logs) on to an outside AI service that writes the answer. The project reads every line.
- The server keeps the logs and the file of a line for 7 days and a conversation for 180 days after its last line.
- The project keeps each line you send to Neo, with its answer, the version and the language, with no end date: in its own list on the server (the older half goes once the list is large) and as a mail in its mailbox.

## Other services

| what | what is sent | when | off |
|---|---|---|---|
| **What's new**: the notes of a version, from GitHub | nothing of yours | when a page asks for them (the update window) | the tick of the project's server |
| **Update now**: the release file, its checksums and their signature, from GitHub | nothing of yours | when you press **Update now** | the tick: with it off no newer version is known and nothing is fetched |
| **The detailed map**: build.protomaps.com, or the address in `map/source` (a file on this computer sends nothing) | the area of the map tiles round your station, as far as the **Radius** | begun by itself when the station gets a position or a new one and no map covers it (tried again at the next start after a failure); when you press **Download map** or **Download again** | **Cancel** ends a download; after it nothing begins by itself until the station gets a new position. The world map that comes with NeoAPRS stays |
| **The Aerial look** of the map (Layers, Map): pictures from EOX (tiles.maps.eox.at) | which map tiles are looked at, inside the area round your station | as the map shows a part of that area not seen before while the look is chosen | choose another look; off until you choose it |
| **Aircraft**: adsb.fi or adsb.lol | your latitude and longitude to one decimal, and the radius of the map's circle | every 30 seconds (adsb.fi) or 60 (adsb.lol), while the layer is on and a page looks at it | **None** or **Radarcape** or **My own receiver** in the row **Source** of the Aircraft box (Settings, Map); `map/aircraft` is `none` until you choose |
| **Ships**: Fintraffic | nothing of yours | positions every minute and ship details every 15 minutes, while the layer is on and a page looks at it | **None** or **My own receiver** in the row **Source** of the Ships box; `map/ships` is `none` until you choose |
| **Ships**: Open Waters | a box round the map's circle, its corners to a tenth of a degree | one open connection while the layer is on and a page looks at it | as for Fintraffic |
| **Show Internet stations**: the APRS-IS server (`igate/server`, [the server](igate.md#the-server)) | your call, the program name and version, and the filter: a circle of your position to two decimals and the **Radius**, sent again when the radius changes or you move over 10 km (a filter you wrote is sent as written, [the filter](igate.md#the-filter)); the passcode -1, which only listens, unless **Send what I hear** is on | while the tick is on | the tick; off until you tick it |
| **Send what I hear**: the same server | the passcode of your call (`igate/password` if set) in the login line, unencrypted as all of APRS-IS is; the packets your radios hear, by the rules in [igate.md](igate.md#send-what-i-hear); your position from the settings (at each verified login, then every 30 minutes for a fixed station; a moving station's beacons at most once a minute); your messages and acks to `ANSRVR`, `OTA` and `EMAIL-2` while the Internet is their way ([email.md](email.md)) | while the tick is on | the tick; off until you tick it |
| **PSK Reporter**: report.pskreporter.info, UDP | your call without SSID and the locator of your position; for each station a Mercury radio heard directly: its call, its locator if known, the frequency, the time and the signal if known ([radio.md](radio.md#psk-reporter)) | about every 5 minutes, only when a report waits | **Enable** in the radio's **PSK Reporter** box; off until you tick it |

- `NEOAPRS_UPDATE_CHECK=0` in the environment ends, for one run, everything of the project's server, the aircraft and ship services, the Aerial pictures and PSK Reporter ([install.md](install.md#the-update-check)).

## On the air

What your radios send is public, as all APRS is: your beacon and its position, your status, messages and their acks, objects, bulletins, and the mail you send through the email gateway (its text and the address go as an APRS message to `EMAIL-2`). Any station in range hears it, and an iGate near you may put it on APRS-IS and on the maps of the internet.

**RX only** at the top right of the page makes every radio transmit nothing ([beacon.md](beacon.md#rx-only)). It does not stop **Send what I hear**: what is put on APRS-IS does not go through a radio.
