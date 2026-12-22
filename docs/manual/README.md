# The NeoAPRS manual

NeoAPRS is an APRS client for one or more radios of any kind: a packet radio with its TNC or on a sound card, an SSB radio with the Mercury modem, LoRa board. It keeps every packet and station in a database on your computer and shows them in a page: map, table of stations, packets as they arrive, messages as conversations, radio states, settings.

- It sends your beacon (fixed station at its place, or moving station following a GPS), messages, email through the APRS gateway, your own objects and bulletins, and a status text. It answers messages and queries sent to you, and can repeat packets as a digipeater or pass them between two of your radios through a gateway.
- Switched on, it shows APRS-IS stations round you and puts what your radios hear on APRS-IS (iGate). The Nearby tab lists the digipeaters, voice frequencies, iGates and stations in simplex range that you have heard, and asks the stations round you who is there.
- It is a daemon with a web page: a desktop app, or a service on a Raspberry Pi. A laptop or phone opens the page only once network access is on, at `https://NAME.local:7304` with the access key ([a Raspberry Pi without a screen](install.md#open-the-page-from-a-laptop-or-phone)).

This is the manual for the person who runs it. Building is in [`docs/development.md`](../development.md); the front page is [`README.md`](../../README.md).

## Contents

| file | what is in it |
|---|---|
| [`install.md`](install.md) | installing on Windows, macOS, Linux (AppImage, .deb, Docker), starting at login, updating |
| [`start.md`](start.md) | first start, setup guide, after an update, data folder, how settings apply, trying it without a radio, stopping |
| [`page.md`](page.md) | the page: tabs, the Stations table and its menu, [the Nearby tab](page.md#nearby), Packets, Settings, the map (range circle, Follow my position), [the Layers box](page.md#layers) (locator grid, satellites, aircraft, ships), movable cards, header, language, phone, tablet, desktop, base map |
| [`desktop.md`](desktop.md) | the desktop app: window and tray icon |
| [`radio.md`](radio.md) | the radios: adding, naming, removing; each radio's path, what goes on which radio, each type (sound card, TNC on a serial port, your own Direwolf or soundmodem, Mercury modem, LoRa APRS board, receive-only Yaesu FTM, Dummy radios); port, finding the radio, TNC types, keep-alive, a silent radio |
| [`radio-control.md`](radio-control.md) | radio control (CAT): the radio's model and CAT port, or your own rigctld or flrig, Test, the frequency on the radio's mark and menu, following the dial, the mode warning, keying by the control, a silent radio, PSK Reporter's frequency |
| [`beacon.md`](beacon.md) | the My station tab: beacon status, position (fixed or GPS), the Beacon choice and Off, **Send on**, RX only, SmartBeaconing, location and symbol, status, answers to queries (and QRU server) |
| [`repeating.md`](repeating.md) | the Repeating tab: each radio's digipeater (Fill-in or Wide), the gateway between two radios, what is not sent on, what was repeated and passed |
| [`messages.md`](messages.md) | the Messages tab: CQ chats, Sked and Neo, sending, acks and retries, the path and radio of each message, its Path box, services (APRS Thursday, ANSRVR, APRS OTA), encrypted messages, deleting |
| [`igate.md`](igate.md) | Internet (APRS-IS): stations from the internet on the map, and what your radios hear sent to APRS-IS as an iGate |
| [`email.md`](email.md) | email through the APRS gateway |
| [`bulletins.md`](bulletins.md) | the message board and posting to it |
| [`objects.md`](objects.md) | your own objects and items, and the QRU server that sends them to a station that asks |
| [`weather.md`](weather.md) | weather stations, the graphs, what else NeoAPRS reads |
| [`notifications.md`](notifications.md) | being told of a new message |
| [`network.md`](network.md) | opening the page from another device, access key, https, installing the page as an app |
| [`settings.md`](settings.md) | every setting with its default |
| [`support.md`](support.md) | help and feedback: Neo, Download logs, `neoaprs support` for when the page does not open, what the e-mailed file holds and leaves out |
| [`privacy.md`](privacy.md) | what leaves your computer: what is sent, to whom, when, how to switch it off |
| [`commands.md`](commands.md) | the `neoaprs` command line (daemon, `service`, `map`, `db`, `open`, `stop`, `replay`, `gps-replay`, `capture`, `app`), troubleshooting with `neoaprs doctor`, a program of your own that talks to NeoAPRS |

How to connect each radio (and a GPS receiver for a moving station) is in [`docs/RADIOS.md`](../RADIOS.md).

## Words

- A **setting** is a row of the database that you change on the page or with `neoaprs db set`.
- A **radio** is what you transmit with; a station may have several, each a named box in Settings → Radio. Each thing the station sends has its own radios. The **TNC** turns a packet into sound or back (built into some radios). The **rig** is a radio whose frequency NeoAPRS reads and sets over its CAT port: its **Radio control**.
- A **path** is the list of digipeaters a packet asks to be repeated by; each radio has its own, and a station may have one for your messages to it. The **route** is what a received packet went by; the **chain** is the same for a message of yours, hop by hop.
- The **timeout** of a station is how long it stays on the map after its last position: 1, 3, 6, 12 or 24 hours (3 by default), chosen with **On map for** in the Stations tab, the same for every station.
- A **gateway** is two of your radios that pass a packet from one to the other when its path names your call. The **email gateway** is the APRS-IS station `EMAIL-2`.
- A **fixed** station beacons from the location you gave; a **moving** station beacons from a GPS, chosen by the My station tab's **Position**. The **Beacon** choice switches the automatic beacon off (**Beacon now** still sends). The **RX only** switch at the top right of the page sends nothing at all.
