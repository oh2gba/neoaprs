# The page

NeoAPRS serves a page at `http://127.0.0.1:7303/` (the port is `web/port`). The [desktop app](desktop.md) shows the same page in a window. On this computer it opens from the window, **Open in browser**, or `neoaprs open`. Colours follow the system's light or dark scheme.

The page has a **map** round your station and, at its right, a **panel** with tabs: Messages, Stations, Nearby, Email, Bulletins, Objects, My station, Packets, Repeating, Settings. A new page opens on Messages. Repeating shows while a radio may repeat or two radios can make a gateway.

## The panel and its tabs

- The tabs are in one row as far as they fit the panel's width; the tab on show is not bold or wider, so none moves.
- When they do not all fit, Repeating goes first under one button, **More**, at the end of the row, then the others from the right; Settings stays while the row holds four tabs. **More** carries the sum of the badges of the tabs under it (messages and mail not seen, new bulletins) and opens a menu of them in tab order, each with its badge. A pick, Esc or a click outside closes it; arrow keys, Home, End and Enter work in it.
- The tab on show is always in the row: a tab picked from **More** takes the place of the last tab in the row, which goes under **More**; the others keep their order, and a wider panel brings them back. On a phone the **Map** button is first in the bar.
- The panel can be folded away and dragged to another width: 280 px up to 80 % of the window, the map keeping at least 360 px. Undragged: 760 px on a window of 1280 px or more, else 480 px. A remembered width too big for the window is shown clamped.

| tab | what it is |
|---|---|
| **Messages** | conversations; CQ chat of each radio on top; box **On the Internet**: Sked and Neo ([messages.md](messages.md#the-messages-tab)) |
| **Stations** | the table of stations, below |
| **Nearby** | Ask around, digipeaters, voice frequencies, iGates, stations heard direct |
| **Email** | mail through the gateway ([email.md](email.md)) |
| **Bulletins** | message board ([bulletins.md](bulletins.md)) |
| **Objects** | your objects and items, Local info ([objects.md](objects.md)) |
| **My station** | beacon state, Beacon now, position source, the Beacon choice that switches the beacon off, what your station says on the air ([beacon.md](beacon.md)) |
| **Packets** | the log, newest first, below |
| **Repeating** | digipeaters, gateways, what they repeated and passed ([repeating.md](repeating.md)) |
| **Settings** | radios and everything else, below ([settings.md](settings.md)) |

### Stations

Columns: symbol, call, distance from you, bearing (a small arrow, north up; hover text "NE, 47°"), **Last heard** (newest time of anything the station sent; full time in hover text). Nearby's lists have the same columns.

- Call, km (mi with Non-metric units) and Last heard sort on a click. Your own station is on top.
- A station heard without a position says **no position** in muted type where distance and bearing would be, and its card says so too.
- A small check mark after a call: heard direct, on any radio, Mercury too ("Heard direct", also on its card).
- A small NeoAPRS mark after the call (also on its card, and on the map at the symbol's corner): the station runs NeoAPRS too. Other programs do not show it; a station heard only by Mic-E positions has none.
- A digipeater is called "Fill-in digipeater" or "Wide-area digipeater" in place of its symbol's name (hover text, map, card; the filter finds them). Known from its beacon (symbol overlay, comment words) and from what it was heard to repeat (only `WIDE1-1` makes a fill-in, `WIDE2-2` and the like a wide one); else the symbol's name stays.
- A quiet tag column after the call says how the station was heard: the **radio** (on the air, direct or by digipeaters), **iGate** (on the radio, from an iGate that took it from the internet), **Internet** (received over the internet), or two side by side (**Packet** and **Internet**). **Dummy**: a station made up by the Dummy radio.
- A radio's tag is its name (**Packet**, **Mercury**, **LoRa** for a radio with no name of its own, else your name, **20 m**; hover text "Heard on radio 20 m"), with one radio on as with several. The row shows the tags of the two radios that heard it last, then **+1**, **+2** ...; its hover text lists the other radios with times (narrow table: one tag and the +). iGate, Internet and Local info do not count. A station heard on a radio now off or removed keeps its tag.
- An object that came as an answer to Local info has the tag **Local info** too (the sending station is in its hover text). Your own station and objects have none. A station known from the internet alone has its label in italics.
- The filters are in a group box, **Filter**, with the tab's (i): the filter field, up to three tickboxes and a choice, wrapping to a second line:
  - **hide timed out**;
  - **direct only** (stations heard direct at some time);
  - **heard by radio only** (leaves out stations known only from the internet; shown once a station was received over it; off until ticked). A station heard on any radio and over the internet stays under it;
  - **On map for** (1, 3, 6, 12 or 24 hours, [below](#the-map)).
  - The tickboxes are remembered by this browser; **On map for** is the daemon's setting.
- A click on a row flies the map to the station, shows its card and the **station panel** at the bottom of the tab ([below](#the-station-panel)); the row stays marked. With Ctrl a click adds the card and leaves the panel as it is.
- Keyboard: Enter = click; Up and Down select the station before or after (Ctrl adds its card); Home and End the first and last.
- At the right end of a row, as on the card:
  - the envelope, **Message OH2XYZ**, opens the conversation (on a phone straight into it); only for stations a message can go to, not your own station, an object, an item or the email gateway;
  - the trash can, **Forget OH2XYZ**, takes the station out of the station book and asks twice ("sure?", taken back after 5 seconds); your own station and objects have none (an object is killed on its card).
  - Neither selects the row. On a phone the row has only the envelope; **Forget** is in the station panel.
- The box **Stations** has the count in its head and at its foot **Forget all**, which asks twice ("Really forget all?", taken back after 5 seconds). It removes every station heard with its packets and their weather, from the list, the map and the data folder. Your station, objects, bulletins, messages, settings, maps and the packets you sent stay.
- **The menu of a row** (right-click, long press, or the menu key): **Copy call**, **Show on map** (**Open its card** for a station with no position) and the **QRZ page**.
  - It opens where the pointer is, inside the window; Up, Down, Home and End move in it; Esc, a click outside or Tab closes it. The rest is in the station panel.
- A station past its timeout is dim, listed last, with "timed out" after its time.

### The station panel

Fixed at the bottom of the tab, titled with the call, closed by its cross or Esc anywhere in it (the focus goes back to the row). It takes half the tab; what does not fit scrolls inside it. In this order:

- **Message** and the questions **Ask for position**, **Ask for status**, **Ask what it hears direct**, **Trace the route** (directed queries `?APRSP`, `?APRSS`, `?APRSD`, `?APRST`), and for a weather station **Ask for weather** (`?WX?`, a general query; many stations do not answer it by name). Only for stations a message can go to. A toast says "Asked OH2XYZ for its status" and the conversation gets a grey line, "You asked for its status". The questions go on the station's radio and are off while it is not connected.
- A box for a question of your own, such as `?APRSH OH2RDK-7` or `?PING?`, and **Ask**; its hover text names the other directed queries (`?APRSO`, `?APRSM`, `?APRSH`, `?PING?`). It begins with `?`, is plain ASCII without `|`, `~` or `{`, at most 67 characters, and goes in capitals; any other text has an orange edge, its hover text says why, and Ask stays off.
- A question is sent once, with no message number, never repeated. The same question to the same station is refused for 60 seconds (toast "OH2XYZ was asked the same a moment ago: wait 42 s").
- **Show on map** (or **Open its card**), **Copy call**, **QRZ page**, **Forget** (asks twice, "Really forget?").
- **Packets**: the station's packets and the messages you sent it, newest first, the latest 50, one line each: Time, Dir, Via, **Packet** (as it went over the air), **Route** (how it reached you), **Summary** (what it says, with the SNR where the radio measured one).
  - A narrow panel shows a block per packet; a click shows the same facts as in the Packets tab.
  - New packets come in as they are heard. They reach back past what the Packets tab holds. While **Show Internet stations** is off none from the internet is listed.
- A question you asked says **waiting…**, then **answered** once the station sent what it asks for (a position, a status, a message, its weather; any packet for a question of your own), or **no answer** after two minutes.
- **Path**: the **Radio** messages to the station go on (while several radios that can send are on), the **Path** they go by (with the [path builder](messages.md#the-path-builder) button, as in its conversation, [messages.md](messages.md#the-radio-of-a-message)) and **Alert me when…** ([below](#alerts-on-a-station)); each saved when changed.

Your own station has Show, Copy call, QRZ page; an object or item of yours Show and Copy call; someone else's object also Forget. A station a message cannot go to has no questions and no route. Objects and items have no traffic list.

### Alerts on a station

**Alert me when…** is in the station panel, for that station; each choice is saved as ticked or cleared. Tick any of three:

- **comes on the air**: a packet of it is heard after it was silent for 30 minutes or more, or for the first time.
- **comes within N km of me** (10 km to start with, 1 to 1000; outside that the box has an orange edge and is not saved): its position comes from farther to that near. Needs your position (the box says so when there is none). A station already near when you set it is told only after it has been outside and comes in again; it counts as outside again a tenth more than N km (at least 0.5 km), so one wandering on the edge is not told again and again.
- **is heard direct**: a packet of it is heard with no digipeater after none was for 30 minutes or more.

Each is told once per occurrence, not per packet. A packet over the internet counts only while **Show Internet stations** is on. Untick all three to take the alert away.

The daemon keeps the alerts: they work with no page open. It runs the alert command of Settings → Notifications as for a new message ([notifications.md](notifications.md)); every open page alerts as its choice for messages says, with a notification ("APRS alert: OH2XYZ", "OH2XYZ is on the air"), a bell in the browser tab and a toast with the time. A station with an alert has a small grey bell after its call (table and card; hover title says what is watched).

- On the map a station known from the internet alone has a dotted outline and its call in italics (hover card says how it was heard); radio-heard stations (an iGate's too) are drawn as ever.
- **The card** says when the station was last heard per way and per radio ("Packet 3 min ago · Internet 40 s ago"; with a colon once a radio has its own name, "FM: 3 min ago · 20 m: 1 h ago"), counts the packets of each under Details, and for a station known from the internet alone says a message to it is not possible (messages go out by radio only), with no Message button and no route.
- **The Packets tab**'s **Via** column: the radio's name (your sent packets too), iGate (hover text names the radio that heard it) or Internet; the detail shows an internet packet's line path (`TCPIP*,qAC,T2FINLAND`). The filter finds a radio's name, "internet" or "igate".

### Nearby

Four lists from the stations heard, each nearest first (no position last), rows with distance and bearing as in Stations; empty: "none yet". A click on a row = a click in the Stations table. A station past its timeout is dim. No count on the tab. A station known from the internet alone is in none of the lists.

- **Digipeaters**: stations that repeated packets you heard, and stations with a digipeater's symbol; a row gives the packets it repeated (last hop) and the range from a PHG or range in its position. A call heard repeating that never sent its own packet says "no packet of its own heard" and has nothing to open.
- The **range circle** of a digipeater is drawn on the map while its card is the selected one (picked anywhere); the map zooms to show all of it. A PHG range is worked out from power, height and gain (Details of the card shows it). One circle at a time; none when nothing is selected, the selection is not a digipeater of this list or gave no range, or after you let go (Esc or a click on the map; the map stays). A selected digipeater past its timeout keeps its circle.
- **Voice frequencies**: stations, objects and items that gave a frequency, as the card shows it ("145.775 MHz, tone 118 Hz, -600 kHz"), with "reported by" the sender for an object or item. Nothing is tuned.
- **iGates**: stations that put packets from the internet on the air (the row counts packets gated, among those heard since start and the latest 2000 kept), stations that said they are an iGate in a capabilities packet, and stations with the iGate symbol. Only a station in the station book is counted: one only ever heard wrapping other stations' packets is not.
- **Heard direct**: stations heard with no digipeater between you (simplex range), with when each was last heard direct. Equal distances (and those with none): newest first.

#### Ask around

The first box asks stations in radio range to make themselves known:

- **What to ask**: **Who is around** (`?APRS?`: stations answer with their position, and their status if they have one), **iGates** (`?IGATE?`: iGates answer with what they do) or **Weather stations** (`?WX?`: they answer with their weather). The query is in each choice's hover text.
- **Send on**, with **Ask** after it: the radio the query goes on, shown while several radios that can send are on; with one radio that can send, the query goes on that one. **Ask** sends the query once; answers are ordinary packets. Both choices are remembered.
- It goes by the radio's path ([radio.md](radio.md#the-path)) with `RFONLY` after it so iGates keep it off the internet (no tick).
- Nothing is sent while the station is **RX only**, your call is not set or the radio is not connected: Ask is off with the reason in its hover text; a refused query says why under it. One query of each kind per minute on each radio. Ask is off for that minute too, its hover text saying "Asked a moment ago: again in 42 s".
- Under it two quiet lines: what was asked, when and by what path ("Asked who is around at 18:05 by OH2RDK-7,OH2RCH-2; answers arrive on the map and in Stations"), and how many stations were heard on that radio in the two minutes after that had not been heard there in the ten minutes before (calls in its hover text; a station whose own beacon fell in those minutes counts too). Queries are forgotten when NeoAPRS stops.

### Packets

The log of packets, newest first, each taken apart. The tab holds the latest 200 packets.

A packet is one line for each radio it was on. Copies of one packet by different digipeaters are one line, not one line each, although their paths differ: a further copy on the same radio within 30 seconds (a digipeater's, or your own packet heard back) makes no new line; the line keeps its place and time and shows the path of the newest copy. The log file `neoaprs.log` does have a line for every copy.

A packet your gateway passes on has a line for each of the two radios. A beacon, message or answer you sent is in the log too. Columns:

- **Time**, **Via** (the radio or the internet, as a tag), **Source** (the call as sent).
- **Destination**: the program or radio that sent it by name when the destination call is known (`APDW18` reads DireWolf, `APK004` Kenwood TH-D74, your own `APZNEO` NeoAPRS), else the call as sent; the call is in the hover text. A Mic-E packet shows the radio its destination names (Kenwood TH-D74, a Yaesu), else **Mic-E**; its Data is its comment with its status (En Route, In Service) in front.
- **Path**: one block per hop in the path's colour. The hop your radio heard carries small waves; earlier hops are plain blocks; an unused hop is an outline. No digipeater: one block, **Direct**. From the internet: one block, **Internet**, after the hops it took on the air before an iGate put it there. A dotted block with three dots before the hops: the path was shortened to fit a Mercury frame (calls already used were dropped).
- **Type**: one word (Position, Weather, Message, Ack, Bulletin, Object, Item, Status, Telemetry, Query ...). **Data**: what follows, cut with an ellipsis where it does not fit.
- **Show raw** (tickbox beside the filter, remembered) shows each packet as the one line of text that went over the air, every copy on its own line; columns then Time, **Dir** (`in` heard, `out` sent), Via and **Packet**. A packet your digipeater or gateway sent on stands above the one it heard.
- A click on a packet gives its facts: sender, kind, position or text, how it reached you or the path you sent it by, the signal measured ("SNR −3 dB", where there is a reading), when.
- The box **Filter** (with the tab's (i)) finds a call, a text or a kind of packet; **Show raw** and **Columns** are in it. The box **Packets** under it has the list and the count ("12 of 40 packets").
- **Columns** opens a box with a tick for each column of the form shown; the last ticked column cannot be unticked. A column head's edge drags (or moves with arrow keys) to set widths; a double click puts them back. The browser remembers both.
- When the tab is too narrow for the columns (phone, narrow panel) each packet is one block of a line or two (with Show raw: time, direction, radio, then the packet line). The click, the detail and the filter work as in the table. Nothing scrolls sideways.

### Settings

No Save button ([start.md](start.md#how-settings-apply)). Each group folds by the arrow before its name (remembered in this browser) and opens by itself when it has an error or when the page leads you to a setting in it (a mark in the header); the radio boxes fold the same way. A right-click on a tab whose boxes fold opens **Collapse all** and **Expand all** (in a text field or on a link the browser's own menu stays). Every setting is in [settings.md](settings.md). From the top:

- **Language**, **Non-metric units** (miles, feet, mph, °F, inHg, inches on every page of this station; aircraft in feet and knots, ships in knots; what you type and what is sent stay metric), **Use UTC** (every page's times in UTC; unticked, each page shows its device's time), **Run the setup guide again** ([start.md](start.md#the-setup-guide)).
- **Radio**: a box per radio, **Add radio** last ([radio.md](radio.md#the-radio-group)): **Enable**, **Name**, **Remove** (with more than one box), and while on **Radio type**, **Path** ([radio.md](radio.md#the-path)), status line; rows that open by arrow: **Spectrum** (a radio with a scope), **PSK Reporter** (Mercury), **Terminal** (a radio that has one), **Timetable** (a radio whose frequency its **Radio control** sets), last **Set-up**. The Enable of the only radio on is greyed ("The station's only radio that is on").
  - **Set-up** is closed while the radio is connected, open by itself while not; thin lines name its groups: **Connection**, **Sound**, **Control**, **Keying**, **Level**.
  - Set-up holds the fields of the type (**Port** and **Speed**, **Address** and **Port**, **Sound card**, **Radio control**, **Keying**) and what the type can do (**Find my radio**, **Tune**, **Transmit level**, **Receive level**, **Suggested frequencies**); **Level** is the tuning tone and the levels.
- **Internet (APRS-IS)** ([igate.md](igate.md)): **Show Internet stations** (the stations of APRS-IS within the map's radius) and **Send what I hear** (what your radios hear goes to APRS-IS: your station is an iGate), neither can be ticked without a call; a status row while either is on; **Show Internet packets heard by radio** (unticked: leaves out what an iGate put on the air from the internet; [igate.md](igate.md#show-internet-packets-heard-by-radio)); and the row **Filter** (with a call set).
  - **Change** opens the whole filter NeoAPRS asks APRS-IS for (**Default** puts your circle back); a filter outside the filter language says "The filter is not valid" and can still be saved ([igate.md](igate.md#the-filter)).
- **Web page**: **Allow access from the network**, access key, phone code, **Link** with **Copy**, secure connection ([network.md](network.md)).
- **Notifications** ([notifications.md](notifications.md)): **Notify me of** (**Messages**, **Chats**; every device); **In this browser** (**Sound**, **Notification**, per device); on the NeoAPRS computer **On the NeoAPRS computer** (NeoAPRS's own silent pop-up, **Notification**, on Linux and Windows, and a **Command**); in the app's window one box, **Alert me by**, with **Sound**, **Notification** and **Command**.
- **Map**: **Radius**; **Detailed map** with **Download map** ([The base map](#the-base-map)); **Aircraft** and **Ships** sources ([Layers](#layers)).
- **Update check**: **Check now** ([install.md](install.md#the-update-check)).
- **Help**: **Check this computer** with **Check** ([support.md](support.md#check-this-computer)); its **Feedback** opens the Neo conversation.
- **About**: version, licence with **Source code**, bundled modems (Mercury, Dire Wolf) and Hamlib with versions, **Help & feedback** at the top; **Download logs** saves the file of logs to send when something does not work. **Download logs** is also at the head of the Neo conversation ([support.md](support.md)).

The call and position are on My station.

## The map

A marker for every station with a position: the APRS symbol with the call under it.

- Your own station is ringed. An object or item of yours is ringed with a dashed line and can be dragged to another place.
- While a GPS is chosen ([beacon.md](beacon.md#mobile-operation)) your station is at the fix and moves with it; **Follow my position** (top right of the map, there while the GPS has a fix) keeps the map centred on you; dragging the map lets go.
- The track of a station that moved is a line fading with age (newest stretch full, oldest faint). The picked station's track is drawn above the others: orange, heavier, solid whatever its age, on a pale edge, with a dot at each position it was heard at, fading with the age of the position.
- A marker dims in four steps toward the station's timeout. A station heard direct within the last hour, on any radio, has a green ring.
- A selected digipeater of the Nearby tab that gave a range has a pale blue circle of that range under the markers; the map is fitted to it.
  - Your own station, when selected, has the same circle at the distance of the farthest station heard direct on a Packet or LoRa radio (your simplex reach; Mercury does not count), none until one was heard. The map is fitted to it when you pick your station; it goes with the selection.
- A thin dashed circle round your station is the ALOHA circle (WB4APR): within it the stations a VHF/UHF packet radio hears fill its channel (1200 baud takes about 60 packets a minute), so a packet for a station beyond it is hard to receive. Each such radio that is on has its own; radii are on the [statistics card](#the-statistics-card).
  - Worked out every minute from the stations heard in the last hour, nearest first, each by the packets it sends in half an hour (moving car 15, parked car 7, weather station 6, digipeater 3, home station 2; stations beyond a nearer digipeater count once more per digipeater); it ends where the sum reaches 1800. Stations an iGate put on the air from the internet do not count. If the channel is not filled it reaches the farthest station heard. None until your position is set and a station is heard, or while no such radio is on.
- **A right-click on the map** (long press on a touch screen) opens a menu where the pointer is: **Copy position** (decimal degrees, "60.17345, 24.94123"), **Copy locator** (Maidenhead, "KP20le"); the page says what it copied. Under them: **Statistics** ([card](#the-statistics-card)), **Packets** ([card](#the-packets-card)), **Repeated and passed** ([repeating.md](repeating.md#repeated-and-passed)), **Monitor** (one item per radio that has a waterfall, "Mercury: Monitor" while several radios are on, [card](#the-monitor-card)) and last **Replay**. Esc, a click outside or an item closes it.
- A mouse resting on a marker for a quarter of a second shows a small card: call, symbol name, when last heard, status, comment, distance and bearing, a weather station's temperature, and how its packets reach you ("heard direct" or "via OH2RCH-2"); only rows with something to say. A click or tap opens the full card.
- The picked station's latest route is a solid blue line from the station through each digipeater that has a position to your station, a dot and the call on each digipeater; the route of the packet before it, if it came another way, is a thinner grey dashed line; no others. A moving station's routes start where it was when each packet was heard.
  - A packet an iGate heard on the radio and put on the internet runs through its digipeaters to the iGate, ending with its call and "→ internet" (iGate position unknown: the line ends at the last digipeater that has one, and the card says so). A packet heard direct, or from the internet and never on the air, has no line. The drawing goes with the selection.
  - When the route most of its packets came by is another, that is drawn too, dashed and fainter. If the latest packet was a copy an iGate gated back from the internet, the line is the best route by radio instead (from the iGate only when none is known).

A station whose last position is older than its timeout is off the map (marker and track) and stays in the Stations table. Selecting its row still flies the map to its last position and shows its card and marker while selected.

The timeout is **On map for** in the Stations tab's filter row: 1, 3, 6, 12 or 24 hours (3 by default); it applies at once to the map, tracks and the table's dimming, for every browser and device (setting `map/station_hours`). Your own station and objects never time out.

The map has the world from the first start; with only the world a line says "No detailed map" with a Download button (not while the setup guide is open or a download runs). If no map can be shown or a map file cannot be read the line says "No base map" or "The map file cannot be read" over a blank background; stations are drawn all the same ([The base map](#the-base-map)).

## Layers

The **Layers** button is in the map's top left corner, under + and −. Its box has four groups; every choice is kept by the browser.

**Stations heard on**: a tick for each radio by name, and **Internet**. **Kinds**: **Mobile**, **Fixed**, **Weather**, **Digipeaters**. For a busy map (untick the Packet radio and only what Mercury heard is left).

- A station, object or item is on the map when a ticked radio (or the internet) heard it and its kind is ticked. Each has one kind, by its symbol: digipeater symbol, weather (symbol or weather sent), mobile (car, person, boat, aircraft), else fixed.
- Always shown: your station and objects, stations with an open card, stations heard only on a radio since removed. While any tick is off the Layers button has a dot. The ticks are for the map only; Stations lists every station.

Under a line, a tickbox row for each thing the map draws, each with the mark it is drawn by (the map's key):

| row | what the tick does | ticked out of the box |
|---|---|---|
| **Tracks** | the fading lines behind stations that moved; off, only tracks of stations with an open card stay | yes |
| **ALOHA circle** | the dashed circles above | yes |
| **Locator grid** | the Maidenhead grid, below | no |
| **Day and night** | night and twilight, below | no |
| **Satellites** | the ISS and satellites with an APRS digipeater, below | no |
| **Aircraft** | below | no |
| **Ships** | below | no |

Last, **Map** chooses the base map's look, one of six, each light or dark with the page's scheme; the first five use the same map files, no download:

- **Standard**; **Quiet** (nearly white, few names); **Grey**; **Contrast** (strong roads and water, large names, for sunlight and small screens); **Street** (OpenStreetMap colours, with shops, fuel stations, churches, house numbers, runways and ferries where the detailed map has them); **Aerial**.
- **Aerial**: land seen from space with names of places and roads on top. EOX's Sentinel-2 cloudless of 2016, 10 m to the pixel (fields, lakes, forests, towns, not single houses). Fetched as you look, only inside the map's Radius and to zoom 13 (closer in magnified); up to 300 MB kept in the data folder (longest unseen dropped). Outside the Radius, and offline where nothing was kept, the ordinary map shows. Nothing is fetched until you choose the look.

### The locator grid

Maidenhead cells named as **Copy locator** gives them: fields (two letters, 20 by 10 degrees) while zoomed out, squares (four) from zoom 5, subsquares (six) from zoom 10. At most 400 cells are named at a time (more in view: the next coarser step). Between zoom 7 and 9 subsquare lines are drawn without names once wide enough on the screen. The cell under the map's middle always has its name.

### Day and night

A soft shade over the night with a lighter band for the twilight (sun up to 6 degrees below the horizon); moves with the sun, redrawn every minute, shown only to zoom 6.

### Satellites

The ISS and the satellites with a working APRS digipeater, each where it is now, moving. Drawn wherever they are (zoom out to see all). Nothing to set.

- **A click** opens its card; several can be open at once.
- **The next pass** over your station: rise, duration, set, highest elevation; while up, time left, elevation and Doppler shift now. A pass below 10 degrees is not listed; without your position, no pass.
- **Frequencies, mode, path** to put in a packet, only where the project's list is sure (**Copy** beside the path); with a pass, the downlink to listen on at rise, highest point and set, and the uplink to send on.
- **Footprint and track**: for each open card, the circle on the ground from which the satellite is above the horizon, and its way for one orbit. The radio is not tuned and nothing is sent.
- **List and orbits** come from `https://neo.oh2gba.eu/api/v1/satellites.php` once a day while the layer is on, asked as [the update check](install.md#the-update-check) is, nothing else. The last file is kept for offline use; an orbit older than 14 days is not drawn.
  - With **Connect to the NeoAPRS server** off (Settings, Update check), or `NEOAPRS_UPDATE_CHECK=0` for one run, nothing is fetched and the last file kept is used.

### Aircraft and ships

The two rows are there only once a source is chosen in **Settings, Map** ([settings.md](settings.md#aircraft-and-ships)); out of the box both are **None**: nothing listed, asked or fetched. The row shows the service's name; choosing or changing a source ticks the row in that browser only, and the tick makes the map show them.

- **Aircraft**: adsb.fi, adsb.lol, your Radarcape or **My own receiver** (tar1090, dump1090 or readsb). **Ships**: Fintraffic, Open Waters or your own AIS receiver. Fintraffic is listed only while the map's circle (**Radius** of the Map group, 10 to 300 km) reaches Finnish waters; a Fintraffic chosen before the station moved there counts as None. Open Waters is offered everywhere, no key or account.
- A service shows what is inside the map's circle, the 300 nearest at most (an aircraft with an emergency is kept beyond them). Your own receiver shows everything it hears with a position, at most 2000 (the newest). Aircraft on the ground, and vehicles or obstacles an ADS-B receiver lists, are left out.
- **A mark** shows the kind as flight trackers draw them (airliner, heavy, business jet, twin, light, helicopter, glider, balloon, drone, plain); a ship is a hull, a thing with no direction a diamond. Aircraft yellow, ships purple, as in the Layers box.
- **Between reports** a thing with course and speed glides on and slides onto the next report; after 20 seconds (aircraft) or 2 minutes (ship) without a report it stops; one without course or speed stays put.
- The mark points where the thing is heading and fades in four steps as its position ages; dropped after 60 seconds (own receiver) or 90 (service) for aircraft, 30 minutes for ships. An aircraft with a declared emergency is drawn in the warning colour, over the others.
  - From zoom 10 the name or flight is written beside the mark; names give way to the base map's names; a mark is never hidden by another mark or a name.
- **The count** stands in the row: empty until the first answer, a dash (–) while the source does not answer (failed or unexpected answer, connection down, or no position of yours to ask with).
- **A mouse** on a mark shows altitude, speed, age (aircraft) or speed, course, destination, age (ship).
- **A click** opens a card, one at a time, titled by the flight (else registration, else hex code) or the ship's name (else MMSI), with the rows the source gave: aircraft registration, type, **From** and **To** (**Stockholm (ESSA)**), altitude (metres), **Vertical speed** (m/s, plus climbing), speed, heading, age; ship kind, speed, course, destination, age; last the **Source**. It closes with its cross, **Close all**, Esc, a click elsewhere on the map, or the thing leaving the map. No message, path or packets.
- **From and To** only from a Radarcape (the services and **My own receiver** tell no airports): the place with the four-letter code in brackets, the code alone for an airport not in NeoAPRS's table (from OurAirports, public domain).
- **The way it has gone**: while a card is open, a thin line shows the last 30 minutes of that aircraft or ship, fading toward the old end; it goes with the card. NeoAPRS keeps it, so a reloaded page or another device starts with it; a stretch nobody saw (over 5 minutes) is a break. Switching the layer off forgets it.
- **Nothing of them is kept**: memory only; not in Stations, the Packets tab, statistics, replay or database; never sent on a radio or to APRS-IS. A restart starts empty.
- **Credit** of a service is in the map's (i) while its things are on the map ([Credits](#credits)), Open Waters' with the sources it had ships from where asked (Fintraffic, AISHub, AISStream, BarentsWatch, the Norwegian Coastal Administration). Your own receiver is owed none.

A page asks only while the layer's tick is on, the page is in front, connected and the replay closed. Exception: your own AIS receiver, kept connected for as long as it is the source of Ships, ticked or not. A failed question is repeated after longer and longer waits (a service up to 15 minutes, your own receiver or Radarcape up to a minute); a service answering 400, 401, 403 or 404 is not asked again until NeoAPRS restarts. NeoAPRS goes on asking for 2 minutes after the last page stopped.

What each source is asked (adsb.fi, adsb.lol, Fintraffic and your own receivers: a User-Agent with the NeoAPRS version and the kind of system; Open Waters: `NeoAPRS/<version> (https://neo.oh2gba.eu)`, as the service asks of every program):

- **adsb.fi** asks `https://opendata.adsb.fi/api/v3/lat/<latitude>/lon/<longitude>/dist/<nautical miles>` (at most every 30 seconds), **adsb.lol** `https://api.adsb.lol/v2/lat/<latitude>/lon/<longitude>/dist/<nautical miles>` (60 seconds); back come the aircraft with position, altitude, speed, heading, flight, registration and type.
  - Your latitude and longitude to one decimal and the circle's radius (a little more than the circle, at most 250 nautical miles) are in the address.
- **Fintraffic**: `https://meri.digitraffic.fi/api/ais/v1/locations` every minute and `.../vessels` every 15 minutes; back come the positions, names, kinds and destinations, and NeoAPRS keeps those inside the map's circle.
  - It is the feed for all Finnish waters, no position of yours, header `Digitraffic-User: NeoAPRS`.
- **Open Waters**: one connection to `wss://ais.openwaters.io/v1/stream` while the Ships tick is on and a page looks (closed 2 minutes after), no key.
  - It gets a box round the map's circle (the box's corners to a tenth of a degree), renewed when Radius or position changes; a box larger than the service allows (100 square degrees without an account) is that of a smaller circle. Back come the ships in the box and where the service had each from; NeoAPRS keeps the 300 nearest inside the circle.
  - A lost connection is remade after a few seconds, up to 5 minutes; after a service error or a close with a reason (a limit) the wait is a minute, up to an hour. The log has the service's words; the page shows only the dash.
- **My own receiver (aircraft)** (`aircraft.json`) and **Radarcape** (`aircraftlist.json`): every 5 seconds on the address given in Settings, your own device, not the internet.
- **Your own AIS receiver** is not asked: NeoAPRS connects to the TCP port that sends its AIS sentences and keeps the connection while My own receiver is the source of Ships, tick on or not; lost, retried after 5 seconds, up to 5 minutes. NeoAPRS listens on no port for it. State: *connected* (open, nothing yet; a receiver with no ship in range is quiet), *receiving* (from the first AIS sentence), *no AIS* (the source sends something else or closes without one, e.g. a web page's address typed in place of the receiver's).

## Replay

**Replay** in the map's menu plays back how stations moved. Its bar at the bottom of the map (top on a phone): play and pause, a slider, the clock (with the date when the span crosses midnight), the speed (60×, 300×, 900× or 3600×; 300× at first; at 300× a second is five minutes) and the span (1, 3, 6, 12 or 24 hours, or 2, 3 or 7 days; 3 hours at first).

- It plays from the start once the positions have come, stops at the end; play again starts over. Speed and span are greyed out while it plays.
- While open, live markers, tracks and route give way: each station heard with a position in the span is drawn where it was at the replay's time, from its first position on, staying at its last; it moves along the line between positions up to 15 minutes apart, across a longer silence waits, then jumps; its trail fades over a quarter of the span. Objects and items are there by name, your station by your call (positions you sent, and of your objects).
- While **Show Internet stations** is off the replay has only what was heard on the radio (an iGate's packets too), though the daemon still keeps the rest; turning it on or off while open asks again and plays on from the same time.
- The cross or Esc closes it; the map is live again as it was; the station cards and the statistics card stand above the bar while it is open.
- The daemon keeps packets 7 days (from the internet 2); a span reaching further back begins at the oldest packet, and the slider starts there.
- Longer spans send fewer positions: up to a day, one closer than 10 m or 30 s to the one before is left out; up to three days 200 m or 2 minutes; a week 300 m or 5 minutes (a station's last position and the one before it moved off are kept). At most the latest million position packets are read; on a busier feed the replay begins at the first of the million.

## The statistics card

**Statistics** in the map's menu opens a card at the bottom right of the map, clear of the station cards. Cross or Esc closes it; the browser remembers that it is open and where you put it (tablet and desktop: drag by its head, or Alt+arrows, Shift for a big step; it stays inside the map).

At the top, a graph of packets heard in each of the last 24 hours (one bar per clock hour, the last the running one), each bar split into the part each radio heard and the part from the internet in their own colours. Counts refresh every minute; the pointer on a bar shows that hour's whole count; until the counts come the graph is an empty frame of the same size and the lines show a dash. Sections fold by their heading (remembered):

- **Stations**: heard (not you, not objects), on the map now, heard direct, known from the internet only, objects and items, digipeaters, iGates, weather stations, the three most-run devices ("APRSdroid (5), Kenwood TH-D74 (2)").
- **Reach**: the radius of each ALOHA circle (after its radio's name while several radios are on), the farthest station heard direct and farthest on the radio with distances, and the three digipeaters that repeated the most packets for you.
- **Packets**: how many the database holds, how many in the last hour, the five busiest stations of the last hour ("OH2PU-9 (12), OH2RDG (2)"), the busiest and quietest hour of the day in your time (average over the days kept, once a whole day is kept), and for the latest 200 packets the page has (heard ones only): by kind, by channel ("4 Packet · 1 Internet"), the share heard direct among those on the radio, and the rate a minute.
- **The last 24 hours**: each radio that is on by name (and one that is off with something in the day) with its bar colour, what it heard and what went out ("1 204 heard · 45 sent"), the internet with what it brought (while its link is on), and how many packets came again by another way ("6 copies of 400 packets": the same packet heard by two routes or on two radios in the same clock minute; packets from the internet are not counted).
- **Sent by us, the last 24 hours**: your beacons, messages, acks, objects, items and anything else of yours, all radios together.
- **Through us**: frames your digipeater repeated and packets your iGate put on the internet, last hour and since start ("3 in the last hour · 120 since the start"); the iGate's while on, the digipeater's while a radio repeats or once one has.
- **Since NeoAPRS started**: run time, frames from the radios (with the unreadable ones), bytes in and out.

## The Packets card

**Packets** in the map's menu opens the Packets tab as a card over the map: the same list and filter (text typed in one is in the other), the count in its head, a click on a packet opening it in plain facts, a right-click offering to copy its line or its sender's call. It is every radio and the internet, decoded; a Monitor card is one radio's signal. Its height is its own, so the list scrolls instead of growing.

At the bottom right of the map, always on the side that has room; a wider card lets the packets take fewer lines. It stands beside the statistics card when both are open (920 px of map for two cards, 1490 for these two and a Monitor card; narrower, and on a phone, opening one closes those it has no room beside). Cross or Esc (with the station cards) closes it; the browser remembers that it is open, where you left it and its size. On a phone it is a card at the bottom of the screen.

Size: drag its edges or corners (within what reads and what the map holds), or **Ctrl+Alt** with an arrow key while focused (Right and Down larger, Left and Up smaller; **Shift** for bigger steps).

## The monitor card

**Monitor** in the map's menu, beside Statistics, opens a card with a radio's waterfall, frequency scale, spectrum line and receive level: the Spectrum of the radio's box in Settings ([radio.md](radio.md#the-mercury-radios-box)), larger. The menu has it only while a radio has a scope; while several radios are on, the menu and card head name the radio ("Mercury: Monitor").

Placement, closing, remembering, narrow-map rule and sizing are as for the Packets card ([above](#the-packets-card)). The picture is full at once, up to ten minutes back; made taller, it keeps its top and goes on down. Made only while the card or the Settings box shows it and this page is in front.

A right-click on the card (long press on a touch screen) opens a menu: **Speed**, Slow, Normal or Fast (remembered by the browser).

## A station's card

A click on a marker opens a card over the map, clear of the zoom buttons; the map moves so that the marker is not under it. A row with nothing to say is left out (a station that stands still has no **Speed** whatever course it gave; an altitude of 0 that was sent is shown).

| Part | Content |
|---|---|
| Head | The symbol and its name (a known digipeater: "Fill-in digipeater" or "Wide-area digipeater"; yours: "(our station)", your objects "(ours)"); the call; a check mark once the station was heard direct (not you or an object); the NeoAPRS mark ([Stations](#stations)); **QRZ**, the base call's page on qrz.com (SSID off, new tab; any station incl. yours, no object or item); the bell of an alert ([Alerts on a station](#alerts-on-a-station)); the pin and cross. A right-click on the head copies the call |
| **Kind** | Objects and items: "object, reported by OH2HCY" |
| **Last heard** | One time per way it was heard, "Packet 3 min ago · Internet 40 s ago" (a radio by name, **iGate**, **Internet**); a plain age only when nothing was counted. Full time on hover |
| **Signal** | A heard station only: the SNR (and RSSI where given) of the latest packet heard direct that a radio measured, "SNR −3 dB, 5 min ago" (full time on hover). The Mercury modem gives the SNR, a LoRa board the SNR and strength where its firmware says them, a KISS TNC none. No reading, no row |
| **Position** | Coordinates, then "- timed out" past the station's timeout; "no position" when none |
| **From us** | Distance and direction from you |
| **Speed** | A speed above 0 only: "85 km/h, course 96° E" |
| **Altitude**, **Frequency** | Only when sent; the voice frequency is MHz, tone, offset, range |
| PHG, **Range**, **DF signal**, **DF bearing**, **Area** | One row each, the last given kept until another comes. PHG: power, height, gain and the range worked out from them, then a small arrow for the direction the antenna favours (north up; compass point and degrees on hover), or a small circle when it is omni (**omni** on hover). An area: shape, colour, offset |
| **Status**, **Mic-E**, **Comment** | **Mic-E** is a Mic-E tracker's status word (Emergency, Priority, Special, Committed, Returning, In service, En route, Custom n) |
| **Device** | What it runs ("Kenwood TH-D74", "APRSdroid"), only when known: read from the packets' destination call or, for a Mic-E tracker, the type code ending its comment |
| **Reached us** | Heard stations: how its latest packet came: "direct", "via OH2RCH-2", "via a digipeater → OH2RCH-2", "via OH7JHF-1 (internet)" |
| **Internet** | After a packet that came over the internet: "Heard by iGate OH2GW-10 via OH2RCH-2", "Heard by iGate OH2GW-10 directly" ("(iGate position unknown)" added when it has no place), or "Sent over the internet, not heard on the air"; for an object "Sent over the internet by OH2HCY, not heard on the air". Heard both ways: both lines |
| **Messages** | A station heard only over the internet: "Not possible: heard only over the internet, and messages go out by radio" |

Above **Details** are up to three graphs, each an empty frame of its size until its numbers come:

- **Packets an hour, the last 24 hours**: a bar for each of the last 24 hours (the last is the hour running; pointer: count and hour), counted at the card's opening and every minute. Not for you, objects, items.
- **Speed along its track**, for a station that moves: its speed over its trip, from the oldest point of the track the map draws to now (15 minutes to 7 days), read from the speeds in its positions and asked for at the card's opening and each new position. A station moves when its speed is above 0 or its track of the last 24 hours went over 100 m, so a parked car keeps its trip's graph. You, objects and items, and a fixed station have none.
- **Signal-to-noise of its packets** over the last 24 hours (**Strength of its packets**, RSSI in dBm, for a radio that gives no SNR), for a station whose latest reading is that recent; asked for at the card's opening and each new reading. One reading gives an empty frame.

A weather station's card has its weather panel on top ([weather.md](weather.md)).

**Details**, closed, has the rest. A row with nothing to say is left out.

| Row | Content |
|---|---|
| **Storm**, **Sign**, **Locator**, **Telemetry**, **Bits** | What it sent beyond its position (telemetry time on hover) |
| **First heard**, **Path** | Date and time; the path of its latest packet as sent |
| **Heard** | "12 direct, 30 via OH2RCH-2, 2 via an iGate, 5 over the internet" |
| **Best route** | The route most packets came by and the path to send by: "via OH2RCH-2; send by OH2RCH-2", "direct; send direct" |
| **Packets** | "312 · 14 in the last hour": all since NeoAPRS first heard it, and the last hour (the hour counted from the packet log at the start, then as packets come; it moves on every minute). Your own station and your own objects and items: the total only |

The path to send by is set in the header of the conversation in the Messages tab, not on the card ([messages.md](messages.md#a-path-for-each-station)).

Buttons, at the foot:

- **Message** opens the Messages tab on the station: for a station (no object or item), not you, not one heard only over the internet. A station whose last position says it takes no messages (sent with `!` or `/`, or a Mic-E position whose comment starts with `'`) and that never sent a message or an ack you heard (overheard ones too; bulletins and telemetry definitions do not count) has it too; its conversation says **This station may not take messages**. NeoAPRS finds this again at its start from the packet log.
- **Forget**, the trash can at the right ("Forget OH2XYZ" on hover), for every station but yours and your objects. It asks twice (**sure?**, taken back after 5 s). How long stations stay on the map is one choice for all: **On map for**, Stations tab.
- A card of your own object has **Edit** and **Kill** (asks twice, "Really kill?") instead ([objects.md](objects.md)).

### Several cards

A click on a marker or a Stations row opens that station's card and closes the others. With **Ctrl** (**Cmd** on a Mac) it adds the card, or closes it when open, for comparing (weather stations, say).

- Cards stand side by side from the map's left, the oldest at the left, aircraft, ship and satellite cards in the same row. **Every card is whole**, graphs included: opening more makes none smaller.
- With two or more weather cards open each graph has the same value axis and span on all of them; one card keeps its own.
- When the row is wider than the map the oldest card closes (a satellite's first while two or more are open); a moved card takes no room in the row. Four station cards at most are open on a desktop, two on a tablet, one on a phone (a tap replaces it), moved ones included. A pinned card never closes for either.
- **Drag a card by its head** (not buttons or QRZ) with mouse, finger or pen: it stays inside the map, which does not move. **Alt** with an arrow key moves the card in focus (**Shift**: bigger). A phone's sheet cannot be dragged.
- **Moving a card never moves another**: its old place stays empty, and closing a card does not close the others up. A new card goes to the first free place from the left where it covers no card, else to a row above, never on top of one (you may put one there yourself).
- Places are not remembered but pinned cards': after **Close all** or **Esc** a new card starts the row at the left. A card that grows where it stands (**Details**, a weather card's graphs) moves up only as far as it needs to be whole in the map; one taller than the map goes to the top and scrolls. No other card moves for it.
- **Pin** (beside the cross; tablet and desktop only, a phone's sheet has none) keeps a card past **Esc**, **Close all**, a click on the map or on another station, and a reload, until you click its **cross**, which unpins and closes it. The pin is filled while on; click it to take it away (the card stays open). Pins and places are remembered in this browser, not in NeoAPRS; a forgotten station's pinned card is let go.
- Picking a station whose marker is under a card moves the map to clear it.
- With two or more cards open (not on a phone), at the top left beside the zoom buttons: **Close all** (closes the cards that are not pinned and the aircraft, ship and satellite cards; absent when all are pinned) and, when more than one open card can be messaged, **Message these 3** (the count) which opens the Messages tab with a [group compose](messages.md#one-text-to-several-stations).
- The marker, table row and track of every open card are highlighted; the route to your station is drawn for the newest card only. A card added from the table does not fly the map to the station (a plain click does). A station past its timeout stays in the table; a click on it shows its marker and track while its card is open.
- **Esc** closes all unpinned cards and clears the selection; not while a field has text (in the Stations filter box the first Esc clears the text), a choice list is in focus, or the setup guide or update window is open.

## The header

One line. At its left, the title **NeoAPRS**, a link to the project page (https://neo.oh2gba.eu/, new tab), a small grey **beta**, and **Masterclass**, a link to the project's short animated APRS lessons in the page's language (in your browser). While no call is set, a lime **no call set** button beside the title opens the setup guide. Your call is not in the header: it is in Settings.

At the right, in this order, are marks that say how things stand. Each has a hover text and, except **NeoAPRS**, opens the place where it is set. They keep their places.

| Mark | Shown | Colour and meaning |
|---|---|---|
| **Update** | A newer version is out | Blue; blinks like the RX switch below, to a lighter blue. Opens the update window, as does **Update** in Settings → Update check ([install.md](install.md#updating)) |
| **NeoAPRS** | In a browser only (the desktop app is page and daemon in one) | Mint while connected; lime **NeoAPRS: connecting…**; orange **NeoAPRS: offline** when NeoAPRS does not answer (the page connects again by itself). |
| The radio, by its name | One radio on: **Kenwood**, or **Packet** for a packet radio you have not named | Mint while connected; grey dashed for a Dummy; lime with the state in words otherwise (below). A frequency NeoAPRS reads follows the name (**Mercury 14.107**). A click opens the radio's menu ([below](#the-radios-menu)) |
| One mark per radio | Two radios on | The same, each by its name (**Packet**, **Mercury**), each with its own menu |
| **Radios** | Three or more radios on | Mint while all are connected, grey dashed while all are Dummies. Lime naming the radio in trouble ("20 m: not connected") or the count (**Radios: 2 offline**, said "Radios: 2 not connected"); a radio whose mode warns is named with it ("20 m: USB"). Hover lists each radio's state; the menu lists the radios with frequencies, a pick showing that radio's menu |
| **Beacon off** | The Beacon choice is Off, whether the station is RX only or not ([beacon.md](beacon.md#beacon-off)) | Grey. Opens My station |
| **GPS** | A GPS is the position source | Mint with a fix, lime without. Opens My station |
| **Internet** | Either tick of Settings → Internet (APRS-IS) is on and connected | Blue; the hover says which tick; lime when the server does not take what your radios hear ([igate.md](igate.md)) |
| **Map 49 %** | The detailed map is downloading ([The base map](#the-base-map)) | Blue; **Map…** until a percent is known. Opens Settings → Map |

With no radio there is no radio mark; before NeoAPRS has said which radios there are, it reads **Radio: waiting…**.

A radio not connected shows its state after its name (here a radio named Packet):

- **Packet: searching…** while it looks for the port.
- **Packet: not connected** while it waits between two tries, is stopped, or has a problem on an open line; the hover text says why.
- **Packet: waiting…** while there is no word from the radio yet or the page is not connected.
- **Packet: silent** while the line is open and the radio does not answer; the hover says "nothing heard since 18:43 (5 h)" in the browser's time.

NeoAPRS finds the radio again by itself. The port and the last packet's time are in the radio status of its box (Settings → Radio).

After the marks:

- **The count** of messages not seen, a small badge with an envelope: messages and the gateway's mail in one count, shared by the folded panel's handle and the browser tab's title. A click opens the Messages tab, or the Email tab when all are the gateway's. On a phone the tab bar carries it, not the header.
- **The switch RX + TX / RX only** ([beacon.md](beacon.md#rx-only)), on every tab, never folded away. While the station sends nothing it is orange and reads **RX only**; a press while sending goes to RX only, one on RX only shows **sure?**, the next goes back to **RX + TX**. When it is set to send but no radio that is on can, it reads **RX only** too and a press opens Settings → Radio.
- While RX only it blinks twice every ten seconds so that a silent station is noticed (colour only; not under reduced motion; still under the pointer or keyboard focus). It does not react while the page is not connected.
- **Help & feedback** opens the Neo conversation in the Messages tab and flashes its name ([messages.md](messages.md#the-messages-tab)). With contact to the project's server off ([install.md](install.md#the-update-check)) a mail link to neo@oh2gba.eu stands in its place.

On a narrow header, in this order:

- A radio's mark with a frequency first shortens to the frequency alone ([radio-control.md](radio-control.md#the-frequency-on-the-radios-mark)).
- Then **Masterclass** and **Help & feedback** go to the end of the panel's tab menu (**More**; on a phone they are always there).
- Only then are marks left out: first **NeoAPRS** while connected, then the others, then marks in trouble, a radio's mark that chooses a frequency last; among equals the last in the row goes first. One always stays.

Where a status row or a message says "RX only: nothing is sent", the words are a link that flashes the switch and opens no tab.

The version is in Settings → Update check beside **Check now** and **What's new** (the release notes of the version you run) ([install.md](install.md#updating)). Its hover says, every 10 seconds, its share of a core, memory and uptime ("NeoAPRS uses 0.3 % of one processor core and 42 MB of memory, running for 3 h").

### The radio's menu

A click on a radio's mark opens its menu, the same for every kind of radio (Settings → Radio instead while the page is not connected).

- **The frequencies**, for a radio whose frequency is set here: the suggested ones, the frequency the radio is on when it is none of them, **Timetable** while it has one, and **Other**, where you type MHz and press Enter. The one the radio is on is checked, or **Timetable** while the radio follows it ([radio-control.md](radio-control.md#the-frequency-on-the-radios-mark)). A mode that warns is shown beside the frequency.
- **Radio settings** opens the radio's box in Settings → Radio.
- **Beacon now** and **Send status now** send at once on this radio only and close the menu. Off while the station is RX only or the radio cannot send now (not connected, or receive only).

## The page's language

English, Deutsch, Español, Suomi, Français, Italiano, 日本語, Nederlands and Português (Brasil). It starts in your browser's language (`de-AT` is Deutsch), else English. **Language**, at the top of Settings, changes it for this browser. Not all translations have been read by native-speaking hams yet: corrections are welcome. The daemon's own words (log, radio terminal, packet summaries, radio type names) and the manual stay English.

## What the page remembers

In the browser's local storage, per device, and nothing else:

- the panel's width, tab and fold; folded settings groups; the map's view and layers; the Stations table's "hide timed out", "direct only" and "heard by radio only"; the Messages tab's overheard switch; the Packets tab's raw/parts choice, hidden columns and widths;
- whether the statistics, Packets, monitor and Repeating cards are open, their places and sizes, the monitor's speed, the weather graphs' span, the pinned station cards and their places;
- the monitor's radio, the conversations that are cards over the map, the folded parts of the statistics card, the last query kind and radio of Ask around;
- which messages, bulletins, Neo lines and chats were seen, the mail addresses used, the version whose notes were seen;
- the browser alert's choice (sound, its name, pop-up) and the language;
- the last units (km or miles) and clock (UTC or local) the daemon told, drawn before the settings arrive (the daemon's value wins).

## A phone, a tablet and a desktop

The layout follows the window's size.

| size | window | what it looks like |
|---|---|---|
| **phone** | under 700 px wide, or shorter than 500 px and under 1000 px wide (sideways) | One view at a time: a compact header, the tab bar (tabs that fit, **More** for the rest), the rest of the screen the open tab or the map. The bar's first button is **Map**, the map on the whole screen; a tab brings its tab back (remembered). Cards are a bottom sheet: folded to the head and first facts; a tap or swipe up on its grip opens it, a swipe down folds it, a swipe down on the folded sheet closes the card on top. One view at a time; see below. |
| **tablet** | 700 to 1100 px | Map and panel side by side, the panel 380 to 420 px wide (40 % of the window between those; no handle, a finger cannot drag it), with the fold button. Portrait too (768 by 1024 keeps a 388 px map); the panel keeps its full height. Up to two cards |
| **desktop** | from 1100 px | Map and, at its right, the panel with the handle you drag. An undragged panel is 760 px from a window of 1280 px (the two columns of Messages and the ten tabs with badges), else 480 px; a dragged width is kept (280 px up to 80 % of the window, the map keeping 360 px). Up to four cards side by side, as many as the map's width holds |

- On a phone each card has a close button too (sideways the sheet is at the left). All kinds of card stand in the sheet, the newest on top; with several it takes at most 60 % of the map and scrolls.
- On a phone a tap on a Stations row shows the map with the card; **Message** and **Edit** on the card and the mail count bring the tab.
- On a phone **Choose on map** shows the map with a bar ("Tap the place on the map", **Cancel**); the tab returns with the place filled in. The setup guide fills the screen.
- On every size the page is the window's height (following a phone's toolbars), does not scroll sideways and keeps clear of notch and home bar; the installed app is the same.
- On a touch screen every button, tab, field and row is at least 40 px high and a field has a 16 px font, so that a phone does not zoom in.

**One box to write in.** On Messages, Bulletins, Email and Objects the list fills the tab and scrolls; the box to write in is fixed at the bottom: the fields, then one line with the counter ("67 left"; a field with a counter takes no more, a paste is cut at the limit) and the buttons at the right, the secondary (Cancel) left of the primary (Send, Post, Add or Save).

On a phone the box stays above the home bar and the field typed in scrolls into view when the keyboard comes up. The Objects form is always under the list; on a short screen it scrolls inside the box, its buttons in sight, and the list keeps a share of the screen and scrolls itself. Suggestions and an (i)'s note in the box open upward.

## The base map

The daemon serves the page two maps:

- **The world**, under everything so that there is a map from the first second, outside your area and when zoomed out: coastlines, borders, forests, names of countries and big cities, to zoom 4 (6 MB). It ships in every package. A `basemap-world.pmtiles` of its own in the data folder (to zoom 5, made by an earlier version) is used instead.
- **The detailed map**, `basemap.pmtiles` in the data folder: OpenStreetMap round your station, a square of `map/radius_km` (10 to 300 km, default 150) in every direction, down to zoom 12 (the world, magnified, shows until it is there).

A note over the map says when a map is missing or unusable: "No base map", "No detailed map" (not while the setup guide is open or a download runs), "The map file cannot be read", "The map could not be loaded". The first three have **Download** (to Settings → Map).

**The detailed map comes by itself.** When you leave the Position step of the [setup guide](start.md#the-setup-guide), or a place is set that was not before or is another (also on My station), NeoAPRS downloads the map of `map/radius_km` round your station (a few hundred MB at 150 km). The guide says "Downloading the map of your area…" and a **Map** mark in the header shows the percent.

- Not when the detailed map it has holds 90 % of that radius round the place: a move of a few km makes no new map, a move to another town does, and so does the guide run again when the map is smaller than the radius asks.
- It needs the internet. Without it the world map stays, the guide says "The detailed map will download when you are online." and each start tries again until a map exists. **Cancel** ends it until the guide or a new place asks. An upgrade or start downloads nothing otherwise. The Radius is read, not changed.

You make the detailed map again in Settings, Map group: **Radius** (field and unit) and **Detailed map** with one button, **Download map** (**Download again** when there is a detailed map; the shipped world map does not count). Under it a quiet line, "Map downloaded 23 Oct", says when it was made, and shows progress and failures. `neoaprs map` does the same ([commands.md](commands.md)).

1. The first press works out the size ("Checking size…"), then asks "Download 493 MB?".
2. The second press makes the map; a bar shows the step and percent ("Finding the latest build", "World map", "Map of the area 49% · 340 MB" with the size so far).
3. **Cancel** ends the job; the half-made file is removed and the old map stays.

A radius change takes the question back. One job runs at a time. The button waits for a radius change being saved and for a station position. A radius above 300 km (allowed before) is 300 km now; the map made stays.

- The files are cut from the daily build of build.protomaps.com (today's, else back up to a week; or `map/source`) by NeoAPRS itself, fetching only the area's tiles (the cut `pmtiles extract` of [go-pmtiles](https://github.com/protomaps/go-pmtiles) makes). A cut over 50 GB is refused.
- A download that stands still (percent and size unmoved for 2 minutes) is ended and begun again after 10 seconds, three tries in all: "no progress: trying again (2 of 3)"; when the last stands still too, the job ends with "the map server is too slow now; try again later" and the old map stays.
- Other lines under the button: "the station has no position yet: set Latitude and Longitude (the map is cut round them)", "a map job is running", "the map server could not be reached; is there a connection?", "no daily build of the map was found in the last 8 days (is there a connection?)", "the map would be N MB, more than the M MB it may be", "the map could not be made: the disk is full", "the map could not be made; the log says why".
- `map/maxzoom` (6 to 15, default 12: 10 shows towns, 12 streets, 14 houses) and `map/source` are not on the page; the estimate and download use the stored values (`neoaprs db set map/maxzoom 14`). `map/source` is empty (latest daily build), a web address (`https://...`) or the path of a PMTiles file, such as your own planet file. A deeper page zoom draws the last map magnified. 
- By hand, with go-pmtiles: `pmtiles extract https://build.protomaps.com/YYYYMMDD.pmtiles data/basemap.pmtiles --bbox=WEST,SOUTH,EAST,NORTH --maxzoom=12`; with `--maxzoom=5` and no `--bbox`, into `data/basemap-world.pmtiles`, a finer world map. Such a file is shown as it is (area and zoom from its header).

Names of places and roads use Noto Sans glyphs (Protomaps `basemaps-assets`, SIL Open Font License 1.1).

### Credits

The (i) on the map shows the credits: "© OpenStreetMap contributors, Protomaps" (OpenStreetMap data, ODbL, in the Protomaps tile format), the symbol set, the device names, the aircraft shapes while aircraft are shown, and the credit of each layer's service while its things are on the map. MapLibre GL JS and PMTiles (both BSD-3-Clause) are in the page.

- Aircraft shapes: tar1090 by Matthias Wirth (<https://github.com/wiedehopf/tar1090>), GPL 2 or later; general shapes, unchanged.
- Airports on an aircraft's card: OurAirports (<https://ourairports.com/data/>), public domain.
- Fonts: Atkinson Hyperlegible Next and Mono by the Braille Institute (<https://github.com/googlefonts/atkinson-hyperlegible-next>), SIL Open Font License 1.1; the page carries their Latin letters and signs with the licence beside them. Japanese text and signs they lack use your system's fonts.
- Symbols: the aprs.fi high-resolution set by Heikki Hannikainen, OH7LZB (<https://github.com/hessu/aprs-symbols/>), released to the APRS community for free use with a request to name the source (done in the map's (i) and in a file beside the sheets, which gives each symbol's origin and terms: many public domain or CC BY-SA, the old APRS set's originals without licence information, three company logos). Sheets unchanged.
- Device names: the APRS device identification list by Hessu, OH7LZB (<https://github.com/aprsorg/aprs-deviceid>), CC BY-SA 2.0.
