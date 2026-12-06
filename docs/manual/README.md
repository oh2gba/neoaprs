# The NeoAPRS manual

NeoAPRS is an APRS client for your radios: one or several, of any kind, a packet radio with its TNC or on a sound card, an SSB radio with the Mercury modem, a LoRa board. It reads them, keeps every packet and station in a database on your computer, and shows them in a page: a map, a table of stations, the packets as they arrive, your messages as conversations, the state of each radio and the settings.

It sends your position (the beacon: of a fixed station at its place, or of a moving one that follows a GPS) and your messages, email through the APRS gateway, objects and bulletins of your own, and a status text. It answers messages and queries sent to you, and can repeat packets as a digipeater or pass them between two of your radios through a gateway.

Switched on, it also shows the stations of APRS-IS round you, and puts what your radios hear on APRS-IS as an iGate. A Nearby tab lists the digipeaters, voice frequencies, iGates and stations in simplex range that you have heard, and asks the stations round you who is there.

The program is a daemon with a web page. You can use it as a desktop app (a window and a tray icon) or as a service on a Raspberry Pi that you reach from a laptop or a phone.

This is the manual for the person who runs it. How NeoAPRS is built and released is in [`docs/development.md`](../development.md), and the front page is [`README.md`](../../README.md).

## Contents

| file | what is in it |
|---|---|
| [`install.md`](install.md) | installing on Windows, macOS, Linux (AppImage, .deb, Docker), the desktop app, starting at login, updating |
| [`start.md`](start.md) | the first start, the setup guide, after an update, the data folder, how settings apply, trying it without a radio |
| [`page.md`](page.md) | the page: the tabs, the Stations table and its menu, [the Nearby tab](page.md#nearby), the Packets tab, the Settings tab, the map (the range circle, Follow my position), [the Layers box](page.md#layers) (the locator grid, satellites, aircraft and ships), the station cards you can move, the header, the language, a phone, a tablet and a desktop, the base map |
| [`desktop.md`](desktop.md) | the desktop app: a window and a tray icon |
| [`radio.md`](radio.md) | the radios: adding, naming and removing them, each radio's path, what goes on which radio, what each radio does; each type (a sound card, a TNC on a serial port, your own Direwolf or soundmodem, the Mercury modem, a LoRa APRS board, a Yaesu FTM that only receives, the Dummy radios); the port, finding the radio, the TNC types, the keep-alive and a silent radio |
| [`radio-control.md`](radio-control.md) | radio control (CAT): choosing the radio's model and its CAT port, or your own rigctld or flrig, Test, the frequency on the radio's mark and its menu, following the dial, the mode warning, keying by the control, a silent radio, PSK Reporter's frequency |
| [`beacon.md`](beacon.md) | the My station tab: the beacon status, where the position comes from (fixed, or a GPS), the Beacon choice and Off, the beacon on several radios (Send on), RX only, mobile operation with SmartBeaconing, the location and the symbol, the status, answers to queries (and the QRU server) |
| [`repeating.md`](repeating.md) | the Repeating tab: the digipeater of each radio (Fill-in or Wide), the gateway between two of your radios, what is not sent on, and the list of what was repeated and passed |
| [`messages.md`](messages.md) | the Messages tab: sending, acks and retries, the path each message chooses, the radio of a message and its Path box, services (APRS Thursday, ANSRVR, APRS OTA), encrypted messages, deleting |
| [`igate.md`](igate.md) | Internet (APRS-IS): stations from the internet on the map, and what your radios hear sent to APRS-IS as an iGate |
| [`email.md`](email.md) | email through the APRS gateway |
| [`bulletins.md`](bulletins.md) | the message board and posting to it |
| [`hf-tests.md`](hf-tests.md) | the HF tests tab: meeting another station on HF to try APRS, the board on the project page, planning, joining and deleting a test |
| [`objects.md`](objects.md) | objects and items of your own, and the QRU server that sends them to a station that asks |
| [`weather.md`](weather.md) | weather stations, the graphs and what else NeoAPRS reads |
| [`notifications.md`](notifications.md) | being told of a new message |
| [`network.md`](network.md) | opening the page from another device, the access key, https, installing the page as an app |
| [`settings.md`](settings.md) | every setting with its default |
| [`support.md`](support.md) | getting help and giving feedback: the Send feedback / logs button, Download logs, `neoaprs support` for when the page does not open, what is in the file you e-mail and what is left out |
| [`commands.md`](commands.md) | the `neoaprs` command line (the daemon, `service`, `map`, `db`, `open`, `stop`, `replay`, `gps-replay`, `capture`, `app`), troubleshooting with `neoaprs doctor`, a program of your own that talks to NeoAPRS |

The radios and how to connect each (and a GPS receiver for a moving station) are in [`docs/RADIOS.md`](../RADIOS.md).

## Words

- A **setting** is a row of the database that you change on the page or with `neoaprs db set`.
- A **radio** is what you transmit with, and the station may have several, each a box in Settings → Radio with a name; each thing the station sends has its own radios. The **TNC** is the box that turns a packet into sound or the other way, built into some radios; the **rig** is a radio whose frequency NeoAPRS reads and sets over its CAT port, its **Radio control**.
- A **path** is the list of digipeaters a packet asks to be repeated by; each radio has its own, and a station may have one of its own for your messages to it. The **route** is what a received packet actually went by, and the **chain** is the same for a message of yours, hop by hop.
- The **timeout** of a station is how long it stays on the map after its last position: 1, 3, 6, 12 or 24 hours as you choose in the Stations tab (3 by default), the same for every station.
- A **gateway** is two of your radios that pass a packet from one to the other when its path names your call. The **email gateway** is the APRS-IS station `EMAIL-2`.
- A **fixed** station beacons from the location you gave; a **moving** station beacons from a GPS, and a GPS is chosen by the My station tab's **Position**. The **Beacon** choice switches the automatic beacon off (**Beacon now** still sends). The **RX only** switch at the top right of the page sends nothing at all.
