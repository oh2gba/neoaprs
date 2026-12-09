# The page

NeoAPRS serves a page at `http://127.0.0.1:7303/` (the port is `web/port`). The [desktop app](desktop.md) shows the same page in a window. On this computer it opens from NeoAPRS: the window, **Open in browser**, or `neoaprs open`. The colours follow the system's light or dark scheme.

The page has a **map** of the area round your station and, at its right, a **panel** with its tabs: Messages, Stations, Nearby, Email, Bulletins, Objects, My station, Packets, Repeating and Settings. A new page opens on Messages. Repeating is there while a radio may repeat or two radios can make a gateway.

## The panel and its tabs

- The tabs are in one row as far as they fit the width the panel has. This is measured, not a breakpoint, because the panel beside the map can be narrow on a wide screen. At the default width of a wide screen (760 px) most of them are in the row. The tab on show is not bold or wider, so none moves when you switch.
- The tabs are kept in the order above, the ones you come for first at the left. When they do not all fit, Repeating goes first under one button, **More**, at the end of the row, then the others from the right; Settings stays while the row holds four tabs. It carries the number of everything that has a badge among the tabs under it: messages and mail not seen, and new bulletins. It opens a menu of those tabs in their order, each with its badge. A pick closes the menu, and so do Esc and a click outside. The arrow keys, Home and End move in it, and Enter picks.
- The tab on show is always in the row. When you pick a tab from **More**, it takes the place of the last tab in the row, and that one goes under **More**; the other tabs keep their order, and a wider panel brings them back. On a phone the **Map** button is first in the bar and the same rule fills the rest of it.
- The panel can be folded away and dragged to another width (from 280 px up to 80 % of the window, the map keeping at least 360 px, so on a narrow window the most is less). A remembered width that is too much for the window is shown clamped.

| tab | what it is |
|---|---|
| **Messages** | the conversations with other stations; on top the CQ chat of each radio, and in the box **On the Internet** Sked (the chat over the internet) and Neo, where you ask questions and give feedback ([messages.md](messages.md#the-messages-tab)) |
| **Stations** | the table of stations, below |
| **Nearby** | what is around you: Ask around, then the digipeaters, voice frequencies, iGates and stations heard direct |
| **Email** | mail through the gateway ([email.md](email.md)) |
| **Bulletins** | the message board and the box to post to it ([bulletins.md](bulletins.md)) |
| **Objects** | your objects and items, and Local info, where you ask the stations near you for theirs ([objects.md](objects.md)) |
| **My station** | the state of the beacon with Beacon now, where your position comes from (fixed, or a GPS), the Beacon choice that switches the beacon off, and what your station says on the air ([beacon.md](beacon.md)) |
| **Packets** | the log, newest first, below |
| **Repeating** | the digipeater of each radio, the gateway between two of your radios, and the list of what they repeated and passed ([repeating.md](repeating.md)) |
| **Settings** | the radios and everything else, below ([settings.md](settings.md)) |

### Stations

The table has the symbol, the call, the distance from you, the bearing as a small arrow with north up ("NE, 47°" is its hover text) and **Last heard**, the newest time of anything the station sent, with the full time as hover text. Every row is one line high and the table fills the panel, as every tab does; the column of the tags takes the free width and the others fit what they hold, so that the tags start at one place. The Nearby tab's lists have the same columns.

- The columns Call, km (mi with Non-metric units) and Last heard sort on a click. Your own station is on top.
- A station heard without a position says **no position**, in muted type, where the distance and the bearing would be, and its card says so too.
- A small check mark right after a call means the station was heard direct, on any radio ("Heard direct", also on its card).
- A small NeoAPRS mark after the call means the station runs NeoAPRS too: its packets carry NeoAPRS's destination call. Its card has the mark beside the call, and the map draws it at the corner of its symbol. It is NeoAPRS's own sign, so other programs do not show it. A station heard only by Mic-E positions has none, since those do not say.
- A digipeater says which kind it is, "Fill-in digipeater" or "Wide-area digipeater", in place of its symbol's name: in the hover text of its symbol here and in the Nearby tab, on the map and on its card, and the filter finds it by those words. NeoAPRS knows it from the station's beacon (its symbol's overlay, the words of its comment) and from what it was heard to repeat: only `WIDE1-1` makes a fill-in, a `WIDE2-2` and the like a wide one. Where it is not known, the symbol's name stays.
- In a column of its own after the call, as a small quiet tag, is how the station was heard: the **radio** that heard it (on the air, direct or by digipeaters), **iGate** (on the radio, from an iGate that took it from the internet), **Internet** (received over the internet, not on the radio) or two side by side, such as **Packet** and **Internet** for a station heard both ways. **Dummy** is a station made up by the Dummy radio.
- A radio's tag is its name, in the tone of its kind, with one radio on as with several: **Packet**, **Mercury**, **LoRa** for a radio with no name of its own, else the name you gave it, **20 m** (hover text: "Heard on radio 20 m"). The row has the tags of the two radios that heard the station last, then **+1**, **+2** and so on, a tag whose hover text lists the other radios with their times; on a narrow table, one radio's tag and the +. iGate, Internet and Local info are not counted among them.
- A station heard on a radio that is now off or removed keeps that radio's tag, by its name. A station heard on a Mercury radio with no digipeater between has the check too.
- An object that came as an answer to Local info has the tag **Local info** too; the station that sent it is in its hover text. Your own station and your own objects have none. Hover text says what the word means. A station known from the internet alone has its label in italics.
- The filters are in a group box, **Filter**, with the tab's (i) beside its title: the filter field, up to three tickboxes and a choice that wrap onto a second line: "hide timed out", "direct only" (stations heard direct at some time), "heard by radio only" (leaves out the stations known only from the internet; it is there once a station has been received over it, and off until you tick it) and **On map for** (1, 3, 6, 12 or 24 hours, [below](#the-map)).
- The tickboxes are remembered by your browser; the hours are a setting of the daemon. A station heard on the radio as well as over the internet stays when "heard by radio only" is ticked, whichever radio heard it.
- A click on a row flies the map to the station and shows its card, with the marker above the card and not under it.
- The same click shows the station in the **station panel** at the bottom of the tab ([below](#the-station-panel)); the row stays marked, and nothing in the list opens or moves. With Ctrl held, a click adds the card and leaves the panel as it is.
- From the keyboard, Enter on a row does what a click does, and Up and Down go to the station before or after it in the table, selecting it as a click does and showing it in the panel (with Ctrl held, adding its card to the open ones); Home and End go to the first and the last.
- At the right end of a row are two small buttons, as on the card.
  - The envelope, **Message OH2XYZ**, opens the conversation with the station (on a phone, straight into the conversation); it is there for the stations a message can go to, not for your own station, an object, an item or the email gateway.
  - The trash can, **Forget OH2XYZ**, takes the station out of the station book and asks twice like the card's Forget ("sure?", taken back after 5 seconds); your own station and your own objects have none (an object is killed on its card).
  - A click on either does not select the row. On a phone the row has only the envelope: Forget is in the panel.
- The box **Stations** has the count in its head, after the title, and at its foot **Forget all**, at the right, which asks twice like the trash can ("Really forget all?", taken back after 5 seconds). It removes every station heard with its packets and their weather, from the list, the map and the data folder, for a fresh start. Your own station, your objects and bulletins, messages, settings and maps stay, and so do the packets you sent.
- **The menu of a row** opens with a right-click on the row or a long press on a touch screen (from the keyboard: the menu key on the row), where the pointer is, kept inside the window. It is as short as the Packets tab's: **Copy call**, **Show on map** (**Open its card** for a station with no position) and the **QRZ page**; the rest is in the panel. Up, Down, Home and End move in it; Esc, a click outside it or Tab closes it.
- A station past its timeout is dim, listed last, with "timed out" after the time it was heard.

### The station panel

The panel is fixed at the bottom of the tab, as the box to write in is on the Bulletins and Email tabs, with the station's call as its title and a cross at its right that closes it (Esc anywhere in it too, and the focus goes back to the row). It takes half the tab whichever station it shows, and what does not fit scrolls inside it, so the list above keeps its place. It has, in this order:

- **Message** and the questions to the station, **Ask for position**, **Ask for status**, **Ask what it hears direct** and **Trace the route** (the directed queries `?APRSP`, `?APRSS`, `?APRSD` and `?APRST` of the APRS specification), and for a weather station **Ask for weather** (`?WX?`, a general query in the specification; its hover text says many stations do not answer it by name). They are there only for a station a message can go to. A toast says "Asked OH2XYZ for its status" and the conversation with the station gets a grey line, "You asked for its status".
- The questions go on the station's radio, and are off while it is not connected.
- Under them a box for a question of your own, such as `?APRSH OH2RDK-7` or `?PING?`, and **Ask**; its hover text names the other directed queries (`?APRSO`, `?APRSM`, `?APRSH`, `?PING?`). It begins with `?`, is plain ASCII without `|`, `~` or `{` and at most 67 characters, and goes in capitals; a text that is not one has an orange edge, says why in its hover text, and Ask stays off.
- A question is sent once, with no message number, and is never repeated. The same question to the same station is refused for 60 seconds (the toast says "wait 42 s").
- **Show on map** (or **Open its card**), **Copy call**, the **QRZ page** and, at the end of the line, **Forget**, which asks twice like the trash can ("Really forget?").
- **Packets**: the station's packets and the messages you sent it, newest first, the latest 50, each as one line: Time, Dir, Via, **Packet** (the packet as it went over the air), **Route** (how it reached you) and **Summary** (what it says, with the packet's SNR where the radio measured one); a block for each packet in a narrow panel, and the same facts under a packet you click as in the Packets tab. They reach back past what the Packets tab holds, and new ones come in as they are heard. While Show Internet stations is off none from the internet is listed.
- A question you asked says after it **waiting…**, then **answered** once the station sent what it asks for (a position, a status, a message, its weather; any packet for a question of your own) or **no answer** after two minutes.
- **Path**: the **Radio** messages to the station go on (while several radios that can send are on), the **Path** they go by (with the button of the [path builder](messages.md#the-path-builder) beside it) as under **Path** in its conversation ([messages.md](messages.md#the-radio-of-a-message)), and **Alert me when…** ([below](#alerts-on-a-station)), each saved when it is changed.

Your own station has Show, Copy call and the QRZ page, an object or an item of yours Show and Copy call, an object of someone else's Show, Copy call and Forget; a station a message cannot go to has no questions and no route. Objects and items have no traffic list.

### Alerts on a station

**Alert me when…** is in the station panel ([above](#the-station-panel)), for that station; each choice is saved as it is ticked or cleared. Tick any of three:

- **comes on the air**: a packet of it is heard after it was silent for 30 minutes or more, or for the first time.
- **comes within N km of me** (10 km to start with, 1 to 1000; a distance outside that has an orange edge and is not saved): its position comes from farther to that near. It needs your position, and the box says so when there is none. A station that is near already when you set it is told only after it has been outside and comes in again. It is outside again only a little beyond N km (a tenth more, at least 0.5 km), so a station whose positions wander on the edge is not told again and again.
- **is heard direct**: a packet of it is heard with no digipeater after none was for 30 minutes or more.

Each is told once each time it happens, not for every packet. A packet over the internet counts only while Show Internet stations is on. Untick all three to take the alert away.

The daemon keeps the alerts and watches the stations, so an alert works with no page open. It runs the alert command of Settings → Notifications as for a new message ([notifications.md](notifications.md)), and every page that is open alerts as its choice for messages says, with a notification of its own ("APRS alert: OH2XYZ", "OH2XYZ is on the air") and a bell in the browser tab, and the toast shows what happened with the time. A station with an alert has a small grey bell after its call in the table and on its card; its hover title says what is watched.
- On the map a station known from the internet alone has a dotted outline round its symbol and its call in italics, in the light and the dark theme alike (its screen-reader name says "heard over the internet"; the hover card says how it was heard). A station heard on the radio, an iGate's too, is drawn as ever.
- **The card** says when the station was last heard for each way it was heard ("Packet 3 min ago · Internet 40 s ago"; every radio that heard it, "Packet 3 min ago · Mercury 40 min ago", and with a colon once a radio has a name of its own, "FM: 3 min ago · 20 m: 1 h ago"), counts the packets of each under Details, and for a station known from the internet alone says that a message to it is not possible (messages go out by radio only) and has no Message button and no route.
- **The Packets tab** has a **Via** column with how each packet came: the name of the radio it came or went on (Packet, Mercury, 20 m; the packets you sent too), iGate (its hover text says which radio heard it) or Internet, and a packet's detail says how it came; a packet from the internet shows the path of its line (`TCPIP*,qAC,T2FINLAND`). The filter finds a radio's name, "internet" or "igate" too.

### Nearby

What the local APRS infrastructure is, at a glance. The tab has four lists made from the stations you have heard, each in a group box. Each is in the order of the distance from you, the nearest first and a station with no position last, and each row has the distance and the bearing as the Stations table shows them. A list with nothing in it says "none yet". A click on a row does what a click on a row of the Stations table does: the station's card opens and the map flies to it (with Ctrl it adds a card). A station past its timeout is dim.

The tab lists only what was on the air near you: a station known from the internet alone is in none of the four lists, whatever its symbol or its frequency say.

- **Digipeaters** are the stations that repeated packets you heard, and the stations whose symbol is a digipeater's. A row says how many packets it repeated (the packets whose last hop it was), and the range it gave when its position carried a PHG or a range. A call that was heard repeating but never sent a packet of its own is listed too, with "no packet of its own heard", and has nothing to open.
- The **range circle** of a digipeater is drawn on the map while its card is the selected one, whether you picked it in this tab, in the Stations table or by its marker on the map. The map then zooms in or out to show all of it instead of flying to the point. The range of a PHG report is the one the APRS specification works out from the power, the height and the gain (the Details of a station's card shows it).
- There is one circle at a time, the selected station's. There is none when nothing is selected, when the selected station is not a digipeater of this list or gave no range, or after you let go of the selection (Esc, or a click on the map), which leaves the map where it is. A selected digipeater past its timeout has its circle, as its marker is shown.
- **Voice frequencies** are the stations, objects and items that gave a frequency to call on, with the line the card shows ("145.775 MHz, tone 118 Hz, -600 kHz") and, for an object or an item, "reported by" the station that sent it. Nothing is tuned.
- **iGates** are the stations that put packets from the internet on the air (the row says how many packets it gated from the internet), the stations that said they are an iGate in a capabilities packet, and the stations that have the iGate symbol. The count is of the packets NeoAPRS heard since it started and in the latest 2000 it kept, for a station that is in the station book. A station that is only ever heard wrapping other stations' packets is not counted.
- **Heard direct** are the stations heard with no digipeater between you, the ones in simplex range, with when each was last heard direct. Stations at the same distance (and those with none) are listed with the newest first.

The tab has no count on it: nothing in it is waiting to be seen.

#### Ask around

The first box of the tab asks the stations in radio range to make themselves known. It has two lists and a button:

- **What to ask**, one of the general queries of APRS: **Who is around** (`?APRS?`: the stations answer with their position, and their status if they have one), **iGates** (`?IGATE?`: the iGates answer with what they do) or **Weather stations** (`?WX?`: they answer with their weather). The query is in the hover text of each choice.
- **Send on**, the radio the query goes on, with **Ask** right after it. It is there while several radios that can send are on; with one, the query goes on that one.
- **Ask** sends the query once. The answers are ordinary packets: they arrive on the map, in the Stations tab and in the lists of this tab.

The browser remembers both choices.

- The query goes by the path of the radio ([radio.md](radio.md#the-path)), always with `RFONLY` after it, so that the iGates keep it off the internet; there is no tick for it.
- Nothing is sent while the station is **RX only**, your call is not set or the radio is not connected. One query of each kind goes on the air per minute on each radio. Ask is off then, and its hover text says why; a query that is refused says why under it.
- Under it, two quiet lines say what was asked, when and by what path ("Asked who is around at 18:05 by OH2RDK-7,OH2RCH-2; answers arrive on the map and in Stations"), and how many stations were heard on that radio in the two minutes after the query that had not been heard there in the ten minutes before it.
- The calls are in the hover text of the count. Most of them are answers, but a station cannot be told to answer: one whose own beacon fell in those two minutes counts too, and the answer of a station heard a minute before the query does not. NeoAPRS forgets the queries when it stops.

### Packets

The log of packets, newest first, each taken apart so that you can read it without knowing the format by heart: who sent it, to what, by which digipeaters, and what it says.

A packet is one line for each radio it was on. A further copy of it on the same radio within 30 seconds (a digipeater's, or your own packet heard back) makes no new line: the line keeps its place and its time, and shows the path of the newest copy. A packet your gateway passes on has a line for each of the two radios. The columns are:

- **Time** and **Via**, the radio or the internet it came by, as a tag;
- **Source**, the call that sent it, as it was sent;
- **Destination**, the program or radio that sent it, by its name, when NeoAPRS knows the destination call (`APDW18` reads DireWolf, `APK004` Kenwood TH-D74, and your own `APZNEO` NeoAPRS); else the call as it was sent. The hover text of a name has the call. A Mic-E packet carries its position in its destination, so it shows the radio it names instead (Kenwood TH-D74, a Yaesu), else **Mic-E**, and its Data is its comment, with its status (En Route, In Service) in front;
- **Path**, the digipeaters as blocks, one for each hop in the path's colour. The hop that sent the packet last, the one your radio heard, carries small waves; the hops before it are plain blocks, and a hop not used yet is an outline. A packet with no digipeater has one block, **Direct**, and one that came from the internet one block, **Internet**, after the hops it took on the air before an iGate put it there. A dotted block with three dots in front of the hops means the path was shortened to make the packet fit a Mercury frame: calls already used were dropped;
- **Type**, one word: Position, Weather, Message, Ack, Bulletin, Object, Item, Status, Telemetry, Query and so on;
- **Data**, what the packet carries after its type, as it came, cut with an ellipsis where it does not fit.

**Show raw**, a tickbox beside the filter, shows each packet as the one line of text that went over the air, in place of its parts, every copy on a line of its own; the columns are then Time, **Dir** (`in` for a packet heard, `out` for one you sent), Via and **Packet**. A packet your digipeater or your gateway sent on stands above the one it heard, also when both are of the same second. Your browser remembers the tick.

A click on a packet tells it in a few facts: who sent it, what kind it is, the position or the text, how it reached you or the path you sent it by, the signal the radio measured of it ("SNR −3 dB", only for a packet that has a reading), and when.

The box **Filter** over the list has the tab's (i) beside its title. It finds a call, a text or a kind of packet; **Show raw** and **Columns** are in it too. The box **Packets** under it has the list, and its head has the count after the title ("12 of 40 packets").

**Columns** opens a box with a tick for each column of the form shown; the last ticked column cannot be unticked. The edge of a column's head can be dragged, or moved with the arrow keys, to set the width of the columns before it, and a double click on an edge puts the widths back. Your browser remembers the columns and the widths.

The tab is laid out by its own width. When it is too narrow for the columns (a phone, or a panel dragged narrow) each packet is one block instead of a row: its parts follow one another over a line or two, the data taking what is left of the last line; with Show raw, the time, the direction and the radio, then the packet line. Nothing scrolls sideways. The click, the detail and the filter work as in the table.

A beacon, message or answer you sent is in the log too, with direction `out` under Show raw.

### Settings

The tab has no Save button ([start.md](start.md#how-settings-apply)). Each group folds by the arrow in front of its name, and the page remembers in this browser which ones you folded. A group opens by itself when it has an error to show, and when the page leads you to a setting in it (a mark in the header). The boxes of the radios in the Radio group fold the same way, each by the arrow in front of its name, and are remembered the same way.

A right-click on a tab whose boxes fold, such as this one, opens a small menu with **Collapse all** and **Expand all** for the boxes of that tab. In a text field or on a link the right-click keeps the browser's own menu. From the top the tab has:

- **Language**, **Non-metric units** (miles, feet, mph, °F, inHg and inches on every page of this station; aircraft in feet and knots, ships in knots; what you type and what is sent stay metric), **Use UTC** (every time on every page of this station in UTC; unticked, each page shows the time of the device it is open on), and **Run the setup guide again** ([start.md](start.md#the-setup-guide));
- **Radio**: a box for each radio, and **Add radio** last ([radio.md](radio.md#the-radio-group));
  - a box has its **Enable** tickbox, its **Name** and **Remove** once the station has more than one box, and while the radio is on its **Radio type**, its **Path** ([radio.md](radio.md#the-path)) and its status line;
  - then rows that open by their arrow: **Spectrum** and **PSK Reporter** for a Mercury radio, **Terminal**, and **Timetable** for a radio whose frequency is chosen on its mark;
  - last **Set-up**, with the fields of that type (a **Port** and **Speed**, an **Address** and **Port**, a **Sound card**, **Radio control** and **Keying**) and what the type can do (**Find my radio**, **Tune**, **Transmit level**, **Receive level**, **Suggested frequencies**); it is closed while the radio is connected and opens by itself while it is not;
  - where Set-up holds rows of more than one kind, a thin line with a word parts them: **Connection**, **Sound**, **Control**, **Keying** and **Level** (the tuning tone and the levels);
  - the Enable of the only radio that is on is greyed, with the hover text "The station's only radio that is on";
- **Internet (APRS-IS)**: the tickboxes **Show Internet stations** (the stations of APRS-IS within the map's radius) and **Send what I hear** (what your radios hear goes to APRS-IS: your station is an iGate), and the status row under them while either is on ([igate.md](igate.md)); without a call they cannot be ticked;
  - **Show Internet packets heard by radio** leaves out, when unticked, what an iGate put on the air from the internet ([igate.md](igate.md#show-internet-packets-heard-by-radio));
  - the row **Filter**, with a call set: **Change** opens a small window with the whole filter NeoAPRS asks APRS-IS for, your own circle until you write another, with **Default** to put the circle back; a filter that does not fit the filter language says "The filter is not valid" and can still be saved ([igate.md](igate.md#the-filter));
- **Web page**: **Allow access from the network**, with the access key, the code a phone opens the page from and the same **Link** as text with **Copy** once it is on, and the secure connection ([network.md](network.md));
- **Notifications** ([notifications.md](notifications.md)):
  - on top **Notify me of**, with **Messages** and **Chats**, for the whole station on every device;
  - in a browser, the box **In this browser**, with the **Sound** and the browser's **Notification**, which each device chooses for itself; in a browser on the NeoAPRS computer also the box **On the NeoAPRS computer**, with NeoAPRS's own silent pop-up (**Notification**, on Linux and Windows) and a **Command** of your own;
  - in the app's window one box, **Alert me by**, with the Sound, the Notification and the Command;
- **Map**: the **Radius**, on the row under it **Detailed map** with the **Download map** button ([The base map](#the-base-map)), and the rows **Aircraft** and **Ships**, where those on the map come from ([Layers](#layers));
- **Update check**: **Check now** ([install.md](install.md#the-update-check));
- **Help**: **Check this computer**, whose **Check** looks at what NeoAPRS needs and shows the result in a window ([support.md](support.md#check-this-computer)); the window's **Feedback** opens the Neo conversation in the Messages tab;
- **About**: what NeoAPRS is, the version, who made it, the licence, with **Source code** on the same line, the modems that come inside (Mercury, Dire Wolf) and the radio control (Hamlib), with their versions, a thanks, and where to ask: **Help & feedback** at the top. **Download logs**, which saves the file of logs to send when something does not work, is at the head of the Neo conversation ([support.md](support.md)).

What the station says on the air, the call and the position are on the My station tab. [settings.md](settings.md) lists every setting and where it is.

## The map

A marker for every station that has a position shows the APRS symbol with the call under it.

- Your own station is ringed. An object or an item of yours is ringed with a dashed line and can be dragged to another place.
- While a GPS is chosen ([beacon.md](beacon.md#mobile-operation)) your own station is at the GPS fix and moves with it, and a **Follow my position** button at the top right of the map, there while the GPS has a fix, keeps the map centred on you. Dragging the map lets go of it.
- The track of a station that moved is a line that fades with age along its length: the newest stretch full, the oldest faint. The track of the station you pick is drawn above the others, orange, heavier and solid whatever its age, on a pale edge so that it shows on any ground, with a dot at each position the station was heard at; the dots fade with the age of the position, so the trail of a moving station is read at a glance, each beacon on it.
- The selected station, when it is a digipeater of the Nearby tab that gave a range, has a pale blue circle of that range round it, under the markers (one at a time; the map is fitted to the circle when the station is picked).
- Your own station, when it is the selected one, has the same pale circle at the distance of the farthest station you have heard direct on a Packet or LoRa radio: your simplex reach as far as the stations heard tell it. A station heard direct on a Mercury radio, hundreds of kilometres away, does not count. The map is fitted to it when you pick your station, and the circle goes with the selection. There is none until a station has been heard direct.
- A thin dashed circle round your own station is the ALOHA circle of Bob Bruninga, WB4APR: the distance within which the stations a packet radio on VHF or UHF hears would fill its channel (1200 baud takes about 60 packets a minute), so a packet meant for a station beyond it is hard to receive reliably. Each such radio that is on has its own, from the stations it heard. The statistics card gives each circle's radius ([below](#the-statistics-card)).
- NeoAPRS works the circle out every minute from the stations heard in the last hour, nearest first, each by what it sends in half an hour: a moving car 15 packets, a parked one 7, a weather station 6, a digipeater 3, a home station 2, and each digipeater nearer than a station makes the packets of the stations beyond it count once more. The circle ends at the station where the sum reaches 1800. Stations an iGate put on the air from the internet do not count.
- While the stations heard do not fill the channel, the circle reaches the farthest of them: all you hear fits. There is no circle until your position is set and a station is heard, and none while no such radio is on.
- A marker dims in four steps on the way to the station's timeout.
- **A right-click on the map** (a long press on a touch screen) opens a small menu where the pointer is: **Copy position** puts the place under the pointer on the clipboard as decimal degrees ("60.17345, 24.94123"), **Copy locator** its Maidenhead locator ("KP20le"); the page says what it copied.
- Under them in the same menu **Statistics** opens the statistics card ([below](#the-statistics-card)), **Packets** the Packets tab as a card over the map ([below](#the-packets-card)), **Repeated and passed** the list of the Repeating tab as a card ([repeating.md](repeating.md#repeated-and-passed)), **Monitor** a radio's waterfall as a card, one item for each radio that has one, named "Mercury: Monitor" while several radios are on ([below](#the-monitor-card)) and **Replay**, last, plays back how the stations moved ([Replay](#replay)). Esc, a click outside the menu or an item closes it.
- A station heard direct within the last hour, on any radio, has a green ring round its marker.
- A mouse resting on a marker for a quarter of a second shows a small card beside it with the call and the symbol's name, when the station was last heard, its status and comment, the distance and bearing from you, the temperature of a weather station, and how its packets reach you ("heard direct" or "via OH2RCH-2"). Only rows that have something to say are shown, and it is gone when the pointer leaves. A click still opens the full card. A touch screen has no resting pointer, so a tap opens the station as before.
- The station you pick has its latest route drawn as a solid blue line from the station through each digipeater that has a position to your own station, with a dot and the call on each digipeater, and the route of the packet before it, if that came another way, as a thinner grey dashed line; no others. A moving station's routes start where it was when each packet was heard.
- A packet that an iGate heard on the radio and put on the internet runs through its digipeaters to the iGate, which ends the line with its call and "→ internet". If the iGate's position is not known the line ends at the last digipeater that has one, and the card says so. A packet heard direct, or sent from the internet and never on the air, has no line. The drawing goes when the selection does.
- When the route most of its packets came by is another one, that is drawn too, dashed and fainter. Nothing is drawn for a station heard direct. When its latest packet was a copy an iGate gated back from the internet, the line is its best route by radio instead (from the iGate only when no radio route is known).

A station whose last position is older than its timeout is left off the map, marker and track, and stays in the Stations table. Selecting its row still flies the map to its last position and shows its card, and its marker for as long as it is selected.

The timeout is chosen in the Stations tab, in the filter row: **On map for** 1, 3, 6, 12 or 24 hours (3 by default). It applies at once, with an Undo, to the map, the track and the dimming of the table, and it is the same for every station and for every browser and device that shows this daemon (the setting `map/station_hours`; it replaces the fixed 3 hours of earlier versions). Your own station and your own objects never time out.

The map has the world from the first start. With only the world, a line over the map says "No detailed map" with a Download button (not while the setup guide is open or a download runs). If no map at all can be shown, or a map file cannot be read, the line says "No base map" or "The map file cannot be read" over a blank background, above the setup guide too, and the stations are drawn all the same ([The base map](#the-base-map)).

## Layers

The **Layers** button is in the map's top left corner, under + and −. It opens a box that chooses what the map shows, in four groups. Every choice is kept by the browser, so a phone and a desktop that show the same station can have different ones.

**Stations heard on** has a tick for each radio, by its name, and one for **Internet**. **Kinds** has four ticks: **Mobile**, **Fixed**, **Weather** and **Digipeaters**. They are for a busy map: during a session on Mercury, untick the Packet radio and only what Mercury heard is left.

- A station, object or item is on the map when one of the ticked radios (or the internet) heard it and its kind is ticked.
- Every one of them is of exactly one kind, by its symbol: the digipeater symbol is a digipeater; the weather symbol, or weather it sent, is weather; the symbol of something that moves (a car, a person, a boat, an aircraft) is mobile; everything else is fixed.
- Your own station and objects, the stations whose card is open, and a station heard only on a radio that has since been removed are always shown, so that nothing is left out for good.
- While any of these ticks is off, the Layers button has a small dot, so you see that the map is not showing everything.
- These ticks are for the map only: the Stations tab lists every station as before.

Under a line is a tickbox row for each thing the map can draw, each row with the mark it is drawn by, so this part of the box is the map's key:

| row | what the tick does | ticked out of the box |
|---|---|---|
| **Tracks** | the lines that fade with age, behind the stations that moved. Off, only the tracks of the stations whose card is open stay | yes |
| **ALOHA circle** | the dashed circles above | yes |
| **Locator grid** | the Maidenhead grid, below | no |
| **Day and night** | the night and the twilight, below | no |
| **Satellites** | the ISS and the satellites with an APRS digipeater, below | no |
| **Aircraft** | the aircraft, below | no |
| **Ships** | the ships, below | no |

Last, **Map** chooses the look of the base map, one of six. Each has a light and a dark form that follow the page's scheme, and the first five draw the same map files and need no download:

- **Standard**;
- **Quiet**, nearly white (nearly black in the dark scheme) with few names, so that the stations stand out;
- **Grey**, all in greys;
- **Contrast**, with strong roads and water and large names, for sunlight and small screens;
- **Street**, in the colours of the OpenStreetMap website, with shops, fuel stations, churches and other places by name, house numbers, runways and ferries where the detailed map has them;
- **Satellite**, below.

**Satellite** shows the land as seen from space, with the names of places and roads on top. The pictures are EOX's Sentinel-2 cloudless of 2016: 10 m to the pixel, so fields, lakes, forests and towns, not single houses. They come over the internet as you look, only for the map's Radius round your station and to zoom 13 (closer in they are magnified), and NeoAPRS keeps up to 300 MB of them in the data folder, dropping those looked at longest ago. Outside the Radius, and without a connection where nothing was kept, the ordinary map shows. Nothing is fetched until you choose the look.

### The locator grid

Lines of the Maidenhead locator cells, with the name of each cell in it. The names are the ones **Copy locator** gives. The grid has three steps: fields (two letters, 20 by 10 degrees) while the map is zoomed out, squares (four characters) from zoom 5, and subsquares (six characters) from zoom 10.

At most 400 cells are named at a time; when more would be in view the grid uses the next coarser step. Between zoom 7 and 9 the subsquares are too many to name, and their lines are drawn without names once they are wide enough on the screen to be told apart. The cell under the middle of the map always has its name in sight.

### Day and night

With **Day and night** ticked, the night is a soft shade over the map, with a lighter band for the twilight, where the sun is up to 6 degrees below the horizon. It moves with the sun and is redrawn every minute. It shows only while the map is zoomed out, to zoom 6; closer in, it is gone.

### Satellites

With **Satellites** ticked, the map shows the ISS and the satellites that carry a working APRS digipeater, each where it is now, moving as it goes round. They are drawn wherever they are: zoom the map out to see them all. There is nothing to set.

- **A click** on a satellite opens its card. Several can be open at once, beside the stations' cards, on a phone too.
- **The next pass** over your station: when it rises, how long it lasts, when it sets and how high it gets. While it is up, the card shows the time left, its elevation now and the Doppler shift now instead. A pass that stays below 10 degrees is not listed. Without a position of your station the card has no pass.
- **The frequencies, the mode and the path** to put in a packet, each only where the project's list is sure of it: a frequency or path that has not been confirmed is not shown. **Copy** beside the path copies it.
- **Where to tune**: with a pass, a small table gives the downlink frequency to listen on at the rise, the highest point and the set, and the uplink frequency to send on, which goes the other way.
- **The footprint and the track**: for each open card the map draws the circle on the ground from which the satellite is above the horizon, and the way it will go for one orbit. The radio is not tuned and nothing is sent.
- **The list and the orbits** come from the project's server once a day, while the layer is on: `https://neo.oh2gba.eu/api/v1/satellites.php`, asked with the User-Agent of [the update check](install.md#the-update-check) and nothing else. The last file is kept in the data folder and used while the network is away; a satellite whose orbit is older than 14 days is not drawn. With **Connect to the NeoAPRS server** off (Settings, Update check), or `NEOAPRS_UPDATE_CHECK=0` in the environment for one run, nothing is fetched and the last file kept is used.

### Aircraft and ships

The two rows under the thin line are there only once a source is chosen for them in **Settings, Map** ([settings.md](settings.md#aircraft-and-ships)). Out of the box both are **None**: nothing is listed, nothing is asked and nothing is fetched. With a source chosen, the row is in the box, after its name the service's name where the source is a service, and it is ticked there like the others. The tick is what makes the map show them: choosing or changing a source in Settings ticks the row in the browser it was chosen in, and leaves other browsers as they were.

- **Aircraft** come from adsb.fi, adsb.lol, your Radarcape or your own ADS-B receiver (**My own receiver**, one that runs tar1090, dump1090 or readsb). **Ships** come from Fintraffic, Open Waters or your own AIS receiver. Fintraffic is in the list only while the map's circle (the **Radius** of the Map group, 10 to 300 km) reaches Finnish waters. A station elsewhere is not offered it, and a Fintraffic that was chosen before the station moved counts as None. Open Waters is offered everywhere and needs no key or account.
- A service shows what is inside the map's circle, the 300 nearest at most (an aircraft with an emergency is kept beyond them). Your own receiver shows everything it hears with a position, whatever its distance (at most 2000, the newest, if a receiver sends more than that). An aircraft on the ground, and a vehicle or obstacle an ADS-B receiver lists, are left out.
- **A mark** shows what kind of aircraft it is, as flight trackers draw them: an airliner, a heavy one with two or four engines, a business jet, a twin, a light aircraft, a helicopter, a glider, a balloon, a drone, or a plain aircraft where the source says nothing of its kind. The kind is read from what the aircraft itself sends (its emitter category) and, where that says only how heavy it is, from its type. A ship is a hull, and a thing that gives no direction is a diamond (a balloon stays a balloon).
- **The colours**: aircraft are yellow with a dark outline, as flight trackers draw them, ships purple; the Layers box shows the same marks.
- **Between reports** an aircraft, and a ship that reports its course and speed, glides on from where it was reported, along its course at its speed, and slides onto the next report instead of jumping. One that has not been reported for a while (20 seconds for an aircraft, 2 minutes for a ship) stops where it got to; one without course or speed stays where it was reported.
- **The mark** points where the thing is heading and fades in four steps as its position gets old: an aircraft is dropped after 60 seconds from your own receiver or 90 from a service, a ship after 30 minutes. An aircraft that has declared an emergency is drawn in the page's warning colour, over the others. From zoom 10 the name or flight is written beside the mark, giving way to the base map's names. A mark is never hidden by another mark or by a name.
- **The count** stands in the row, after its name. It is empty until the first answer, and a dash (–) while the source does not answer: the last question failed or was not in the form expected, the connection is down, or there is no position of yours to ask with.
- **A mouse** resting on a mark shows a small box with the thing's mark and what the source says at a glance: for an aircraft the altitude, the speed and the age of the position, for a ship the speed, the course, the destination and the age. A touch screen has no resting pointer.
- **A click** on a mark opens a card on the map, one at a time, with the flight (else the registration, else the hex code, the aircraft's own address) or the ship's name (else its MMSI, its transmitter's number) as the title, then the rows the source gave: for an aircraft the registration, type, where it came from and where it goes (**From** and **To**, as **Stockholm (ESSA)**), altitude (in metres), **Vertical speed** (in metres a second, plus climbing, minus descending), speed, heading and age, for a ship its kind, speed, course, destination and age, and last the **Source**.
- **The card closes** with its cross, **Close all**, Esc, a click on the map elsewhere, or the thing leaving the map. It has no message, no path and no packets, and nothing opens in a tab.
- **From and To** are shown for an aircraft whose source tells its airports, which a Radarcape does: the place, then the airport's four-letter code in brackets, the code alone for an airport that is not in the table of airports that comes with NeoAPRS (from OurAirports, public domain). The services and **My own receiver** tell no airports, so those cards have no such rows.
- **The way it has gone**: while a card is open, a thin line in the layer's colour shows the way that aircraft or ship has gone in the last 30 minutes, fading toward its old end; it goes with the card. Only the open card's thing has one. The way is kept while you are in another tab or program, and NeoAPRS itself keeps what it saw while it was asking, so a page that comes back, is reloaded or is opened on another device starts with it; a stretch nobody saw (more than 5 minutes) is a break, not a line across the map. Switching the layer off in the Layers box forgets it.
- **Nothing of them is kept.** Aircraft and ships are held in memory only, and are not in the Stations table, the tabs, the Packets tab, the statistics, the replay or the database, and are never sent on a radio or to APRS-IS. A restart starts them empty.
- **The credit** of a service (adsb.fi, adsb.lol, Fintraffic, Open Waters) is in the map's (i) while its things are on the map, with its links ([Credits](#credits)); Open Waters' credit also names the sources it had the ships on the map from, where they ask for it (Fintraffic, AISHub, AISStream, BarentsWatch, the Norwegian Coastal Administration). Your own receiver is owed none.

A page asks for aircraft and ships only while the layer's tick is on, the page is in front, it is connected and the replay is closed. The one exception is your own AIS receiver, whose connection is kept for as long as it is the source of Ships, ticked or not and looked at or not. A service is asked while that holds, no more often than its limit below; a failed question is repeated after a longer and longer wait, and a service that answers that it will not serve (400, 401, 403 or 404) is not asked again until NeoAPRS starts again.

NeoAPRS goes on asking for 2 minutes after the last page stopped, so that a page that comes back from another tab finds the source going.

What each source is asked, in the form of [the update check](install.md#the-update-check):

- **adsb.fi**: asks `https://opendata.adsb.fi/api/v3/lat/<latitude>/lon/<longitude>/dist/<nautical miles>`, at most every 30 seconds. The address carries your latitude and longitude to one decimal and the radius of the map's circle (a little more than the circle, at most 250 nautical miles, a nautical mile being 1.852 km); a User-Agent, the line by which a program names itself to a server, with the version of NeoAPRS and the kind of system comes with it. Back come the aircraft in that circle with their position, altitude, speed, heading, flight, registration and type.
- **adsb.lol**: asks `https://api.adsb.lol/v2/lat/<latitude>/lon/<longitude>/dist/<nautical miles>`, at most every 60 seconds, carrying the same and answered in the same way.
- **Fintraffic**: asks `https://meri.digitraffic.fi/api/ais/v1/locations` every minute and `https://meri.digitraffic.fi/api/ais/v1/vessels` every 15 minutes. These are the feed for all ships in Finnish waters and carry no position of yours, only the User-Agent and a header `Digitraffic-User: NeoAPRS`. Back come the positions, and the ships' names, kinds and destinations; NeoAPRS keeps those inside the map's circle.
- **Open Waters**: one connection to `wss://ais.openwaters.io/v1/stream` while the Ships tick is on and a page looks, closed 2 minutes after none does. It carries a User-Agent `NeoAPRS/<version> (https://neo.oh2gba.eu)`, as the service asks of every program, and no key.
- **What goes to Open Waters**: after the service's welcome, a box round the map's circle (its corners to a tenth of a degree; where the box would be larger than the area the service allows, 100 square degrees without an account, the box of a smaller circle); a changed Radius or position sends a new box.
- **What comes back**: the ships in the box with their positions and what they say of themselves (name, kind, destination), and where the service had each from; NeoAPRS keeps the 300 nearest inside the map's circle.
- **Open Waters' connection**, lost, is made again after a few seconds, then after longer, up to 5 minutes; after an error from the service, or a connection it closes with a reason (a limit), the next one waits a minute, then longer, up to an hour. The log has the service's words; the page shows only the dash in the count.
- **Your own aircraft receiver (My own receiver)** is asked for its `aircraft.json` (tar1090, dump1090 and SkyAware keep it) every 5 seconds, on the address given in Settings. That is a computer of yours, not the internet.
- **Your Radarcape** is asked for its own list of aircraft, `aircraftlist.json`, every 5 seconds, on the address given in Settings. That is a device of yours, not the internet.
- **Your own AIS receiver** is not asked: NeoAPRS opens a connection to the TCP port that sends its AIS sentences (the lines in which ships' transmitters report where they are) and keeps it for as long as My own receiver is the source of Ships, whether the tick is on or not. A lost connection is tried again after 5 seconds, then after longer, up to 5 minutes. NeoAPRS itself listens on no port for it.
- **The AIS receiver's state** is *connected* while the connection is open and nothing has come (a receiver with no ship in range is quiet), *receiving* from the first AIS sentence, and *no AIS* when the source sends something else or closes without one (for instance a web page's address typed in place of the receiver's).

## Replay

**Replay** in the map's menu plays back how the stations moved over the last hours or days, from the packets the daemon keeps (the command `position_history`). A bar at the bottom of the map (at the top on a phone) has play and pause, a slider over the span to go to any time in it, the time of the replay as a clock (with the date when the span crosses midnight), the speed (60× to 3600×: at 300× a second is five minutes, at 3600× a day takes 24 seconds and a week under three minutes) and the span (1, 3, 6, 12 or 24 hours, or 2, 3 or 7 days, 3 hours at first).

It plays from the start of the span as soon as the positions have come and stops at the end; play again starts over. The speed and the span are chosen while it is paused or at its end: while it plays they are greyed out, and their tooltip says so.

While it is open the live markers, tracks and route give way: each station heard with a position in the span is drawn where it was at the time of the replay, with its symbol and call, from its first position on, and stays at its last. A station moves along the line between two positions up to 15 minutes apart; across a longer silence it waits, then jumps. Behind it its trail fades over a quarter of the span. Objects and items are there by their names, your own station by your call (the positions you sent, and those of your objects).

While Settings → Internet (APRS-IS) → Show Internet stations is off the replay has nothing from APRS-IS, though the daemon still keeps what came from there while it was on: only what was heard on the radio (an iGate's packets too: they were on the air), as the map and the Stations tab show. Turning it on or off while the replay is open asks for the replay again, and it plays on from the same time.

The cross or Esc closes it, and the map is live again as it was. The station cards and the statistics card stand above the bar while it is open.

The daemon keeps packets for 7 days (those from the internet for 2), so a span that reaches back further than the oldest packet it has (a daemon that started two days ago, asked for a week) simply begins at that packet: the slider starts there.

The longer the span, the fewer positions are sent: up to a day a position closer than 10 m or 30 s to the one before is left out; up to three days, 200 m or 2 minutes; a week, 300 m or 5 minutes, which is a few hundred KB for a busy APRS-IS feed. Where a station still was just before it moved off is always kept, and so is its last position. At most the latest million position packets are read: on a feed busier than that (a week of more than about twice a busy one) the replay begins at the first of them.

## The statistics card

**Statistics** in the map's menu opens a card at the bottom right of the map, clear of the station cards, with what this page has heard, counted up. It moves as packets come, its cross closes it (so does Esc, with the station cards), and the browser remembers that it is open, so it comes back with the page. On a tablet and a desktop it can be dragged by its head anywhere over the map, or moved with Alt and the arrow keys while it has the focus (Shift for a big step), and it stays inside the map; the browser remembers where you left it.

At the top is a graph of the packets heard in each of the last 24 hours, a bar for each hour of the clock, the last one the hour that is running. Each bar is made of the part each radio heard and the part from the internet, each in its own colour; the pointer on a bar shows the hour's whole count and its hour.

The counts come from the daemon's database (the command `packet_stats`), asked for again every minute; until they come the graph is an empty frame of the same size. Under it are sections, each a heading that folds what is under it (the browser remembers which you folded), and the lines of the daemon's counts show a dash until they come, so nothing moves when they do:

- **Stations**: how many were heard (not you, not objects), how many are on the map now, how many were heard direct, how many are known from the internet only, the objects and items, the digipeaters and the iGates as the Nearby tab counts them, the weather stations, and the three devices most run ("APRSdroid (5), Kenwood TH-D74 (2)").
- **Reach**: the radius of each ALOHA circle (after its radio's name while several radios are on), the farthest station heard direct and the farthest heard on the radio, each with its distance, and the three digipeaters that repeated the most packets for you.
- **Packets**: how many the database holds, how many came in the last hour, the five busiest stations of the last hour ("OH2PU-9 (12), OH2RDG (2)"), the busiest and the quietest hour of the day in your own time (by the packets heard an hour on average over the days the database keeps, once a whole day is kept), and the latest packets the page has (the daemon keeps 200) by kind, by channel (each radio on its own, by its name: "4 Packet · 1 Internet"), the share heard direct among those on the radio, and the rate a minute over the time they span.
- **The last 24 hours**: each radio that is on by its name (and one that is off with something in the day), with the colour of its part of the bars, and what it heard and what went out on it ("1 204 heard · 45 sent"), the internet with what it brought (while its link is on), and how many packets came again by another way ("6 copies of 400 packets": the same packet heard direct and through a digipeater, through two digipeaters or on two radios, within the same minute).
- **Sent by us, the last 24 hours**: your beacons (positions and statuses), messages, acks, objects and items, and anything else of yours, on every radio together.
- **Through us**: the frames your digipeater repeated for other stations and the packets your iGate put on the internet, each in the last hour and since NeoAPRS started ("3 in the last hour · 120 since the start"); the iGate's only while it is on, the digipeater's while a radio repeats or once one has repeated.
- **Since NeoAPRS started**: how long it has run, the frames from the radios with the unreadable ones, and the bytes in and out.

## The Packets card

**Packets** in the map's menu opens the Packets tab as a card over the map: the same list, with the same filter (the text typed in one is in the other): the box Filter, with the count in its head, and the lines under it, a click on a packet opening it in plain facts and a right-click offering to copy its line or its sender's call, as in the tab. It is the log of every radio and the internet, decoded; a Monitor card is one radio's signal. The card has a height of its own, so it does not grow as packets come: the list scrolls.

It stands at the bottom right of the map, beside the statistics card when both are open (the map needs 920 pixels for the two, 1490 for these two and a Monitor card; where it is narrower, and on a phone, opening one closes those it has no room beside). Its cross closes it, and so does Esc with the station cards; the browser remembers that it is open and where you left it, as with the statistics card.

Drag its edges or its corners to make it larger or smaller (it never gets smaller than the table can be read at, or larger than the map), or press **Ctrl** and **Alt** with an arrow key while it has the focus (Right and Down make it larger, Left and Up smaller, always on the side that has room; **Shift** for bigger steps); a wider card gives the packets room to take fewer lines. The browser remembers its size beside its place, so both are there when you choose Packets again and after a reload. On a phone it is a card at the bottom of the screen.

## The monitor card

**Monitor** in the map's menu, beside Statistics, opens a card over the map with a radio's waterfall, the frequency scale, the spectrum line and the receive level: the Spectrum of the radio's box in Settings ([radio.md](radio.md#the-mercury-radios-box)), larger. While several radios are on, the menu and the card's head name the radio ("Mercury: Monitor"). The menu has it only while a radio has a scope.

The card is at the bottom right of the map (beside the statistics card when both are open and the map is at least 920 pixels wide; on a narrower map and on a phone opening one closes the other). Its cross closes it, and so does Esc with the station cards. The browser remembers that it is open and where you left it, as with the statistics card. On a phone it is a card at the bottom of the screen.

Its edges and corners size it as the Packets card's do ([above](#the-packets-card)), and the picture takes the height that is given and is full at once, up to ten minutes back; made taller, it keeps its top and goes on down. The browser remembers the size too.

The pictures are made only while the card or the box in Settings shows them and this page is in front.

A right-click on the card (a long press on a touch screen) opens its menu: **Speed** is Slow, Normal or Fast, and this browser remembers it.

## A station's card

A click on a marker opens a card over the map. It is above the markers, clear of the map's zoom buttons, and the map moves so that the station's marker is not under it. It has the facts a person asks for:

- the symbol's picture and name, and a small QRZ link beside the call (the base call's page on qrz.com, the SSID off, in a new tab; for a station, yours included, not for an object or an item);
- a check mark beside the call when the station was heard direct, and the NeoAPRS mark when it runs NeoAPRS ([Stations](#stations)); a digipeater whose kind is known has "Fill-in digipeater" or "Wide-area digipeater" for its symbol's name;
- when the station was last heard ("6 min ago", the full time on hover);
- the signal of the latest packet heard direct from it that a radio measured, with when ("SNR −3 dB, 5 min ago"; the Mercury modem gives the SNR, a LoRa board the SNR and the strength where its firmware says them, a KISS TNC none), the full time on hover; a station with no such reading has no row;
- its position, how far and in which direction it is from you;
- its speed and course (only a station that moves has them) and the altitude;
- the PHG or the range it gave, one line each: the power, height, gain and the range worked out from them, with the antenna drawn as a small arrow after the figures (the direction it favours, north up) or a small circle when it is omni, the compass point and the degrees as its hover title; a DF report or an area the same way. The last given stays until the station gives another;
- the status and the comment;
- what the station runs, one line ("Kenwood TH-D74", "APRSdroid"), only when it is known;
- one line of how its packets reach you ("Reached us via OH2RCH-2", or "direct"), and, for a station that was heard over the internet, one line for that, read from the packet's APRS-IS path: "Heard by iGate OH2GW-10 via OH2RCH-2", "Heard by iGate OH2GW-10 directly", or "Sent over the internet, not heard on the air" (for an object, "Sent over the internet by OH2HCY, not heard on the air", the station that reported it). A station heard both ways has both lines.

A row with nothing to say is left out: a station that stands still has no speed whatever course it gave, a station that sent no altitude has none, and so on. An altitude of 0 that the station did send is shown.

Under these facts, above Details, is a graph of the station's packets heard in each of the last 24 hours, a bar for each hour of the clock, the last one the hour that is running: the statistics card's graph for this station alone. The pointer on a bar shows its count and hour. The daemon counts them from its database by the station's call (the command `packet_history` with the call), when the card opens and every minute after; until the counts come the graph is an empty frame of the same size, so the card does not grow. Your own station, an object and an item have no such graph.

A station that moves has under it a second graph, the line of its speed over the last 24 hours, read by the daemon from the speeds in the station's positions (a course and speed after the position, a compressed position's, a Mic-E's; the command `speed_series`), asked for when the card opens and at each new position. A station moves when its speed now is above 0, or when its track of the last 24 hours went more than 100 m, so a car that has parked keeps the graph of its trip. A fixed station has no speed graph and no room kept for one; your own station has none either.

A station whose radio measured the signal of its packets has a graph of that too, the SNR of each packet heard direct from it over the last 24 hours (the RSSI in dBm for a radio that gives that and no SNR), asked for with `signal_series` when the card opens and at each new reading. A station with no reading in the last 24 hours has no graph; with only one, the graph is its empty frame.

The buttons are **Message**, which opens the Messages tab on the station, and **Forget**, the trash can at the right ("Forget OH2XYZ" on hover), which asks twice (it says "sure?" after the first press, and takes it back after 5 seconds). How long stations stay on the map is one choice for all of them, **On map for** in the Stations tab.

**Message** is there only for a station that can do messages. There is none for an object or an item, and none for a station that sent its positions with `!` or `/` (the identifiers of a station without messaging) or Mic-E positions whose comment starts with `'` (a tracker without messaging), unless it has sent a message or an ack that you heard (overheard ones too). Positions with `=` and `@`, other Mic-E positions, and a station of which nothing is known yet all have it.

NeoAPRS finds this again at its start from the packet log. The bulletins and telemetry definitions of a station do not count as a message.

**Details**, closed, has the rest:

- the locator and the telemetry the station sent;
- when it was first heard;
- the path of its latest packet as it was sent;
- how its packets reach you ("Heard: 12 direct, 30 via OH2RCH-2, 4 via OH2RCH-3", "from the internet" for third-party packets);
- the best route with the path to send by;
- the number of packets, all of them and those of the last hour ("Packets: 312 · 14 in the last hour"). The total is what NeoAPRS has counted since it first heard the station; the last hour is counted from the packet log at the start and as packets come, and moves on every minute.

What a station runs is read from the destination call of its packets (`APDR15` is APRSdroid) or, for a Mic-E tracker, from the type code at the ends of its comment. A station whose software is not in the list shows nothing.

The path (with its Radio only tick in the path builder) is set in the header of the conversation in the Messages tab, not on the card ([messages.md](messages.md#a-path-for-each-station)).

A weather station's card has its weather panel at the top ([weather.md](weather.md)). The card of an object of yours has **Edit** and **Kill** ([objects.md](objects.md)).

### Several cards

A click on a marker or on a row of the Stations table opens that station's card and closes the others. With **Ctrl** held (**Cmd** on a Mac) the click adds the card to the open ones, or closes it when it is open already. This is for comparing, for instance several weather stations.

- The cards are side by side in a row over the map, from its left, the oldest at the left and the newest at the right. **Every card is the whole card**, with its graphs when it is a weather station: opening more cards makes none of them smaller.
- While two or more weather cards are open each graph is on the same value axis and the same time span on all of them. A single card keeps its own axis.
- When the row is wider than the map has room for, the oldest card closes: up to four on a desktop, two on a tablet, one on a phone (a tap replaces it). Each card has its own cross (a pinned card never closes for that: see below).
- **Drag a card by its head** (the symbol and the call, not the buttons and the QRZ link) to move it anywhere over the map, with the mouse, a finger or a pen. The card stays inside the map, and the map does not move while you drag. **Alt** with an arrow key moves the card that has the focus (with **Shift** in bigger steps). The card on a phone is a bottom sheet and cannot be dragged.
- **Moving a card never moves another.** When you start to move one, every other open card stays exactly where it is on the screen, and the place the card left stays empty. Closing a card does not make the others close up either.
- A card that you open later goes to the first free place in the row, from the left, where it covers no other card (the empty place of a card you moved, or room to the right of the cards); with no free place in the row it goes to a row above. It is never put on top of a card (you can put one there yourself). All the open cards count against the room above, wherever they stand: the oldest closes when there are too many.
- A card keeps its place as long as it is open, and places are not remembered, except those of pinned cards (below): **Close all** and **Esc**, and then a new card, start the row again from the left. A card that grows where it stands (its **Details** opened, a weather card's graphs) moves up as far as it needs to be whole inside the map, and no further; only a card taller than the map is put at the top of it and scrolls. Another card never moves for it.
- **Pin** (the pin beside the cross, on a tablet and a desktop) keeps a card on the map: it stays where it is past **Esc**, **Close all**, a click on the map or on another station, and a reload of the page, until you click its **cross**, which unpins it and closes it. The pin is filled while it is on; click it again to take the pin away (the card stays open).
- A pinned card keeps its place, and a card that is opened later never goes on top of it. Which cards are pinned and where they stand are remembered in this browser, not in the daemon; a pinned card of a station that is forgotten is let go of. A phone's sheet has no pin.
- When you pick a station whose marker is under a card, wherever the card stands now, the map moves so that the marker is clear of it.
- With two or more open, **Close all** (it closes the cards that are not pinned, and is not there when all are pinned) and **Message these 3** are at the top left of the map beside the zoom buttons. The count is of the open cards that are stations that can be messaged, not yourself. The second button opens the Messages tab with a [group compose](messages.md#one-text-to-several-stations) for those stations.
- The marker and the row of every open card have the selected look, and the track of every open card is highlighted. The route to your station is drawn for the newest card only.
- A card added from the table does not fly the map to the station (a plain click does).
- A station past its timeout stays in the table, and a click on it, with Ctrl or without, shows its marker and track on the map for as long as its card is open.
- **Esc** closes all the cards that are not pinned at once and clears the selection. Not while a field has text in it: in the filter box of the Stations table the first Esc clears the text and the next closes the cards. And not while the setup guide or the update panel is open: they take the key.

## The header

The **header** is one calm line. It holds the title **NeoAPRS**, a link to the project page (https://neo.oh2gba.eu/, in a new tab; it looks like the title, with an underline on hover), with a small grey **beta** after it, and beside it **Masterclass**, a link to the project's short animated lessons that explain APRS, which opens in your browser, in the page's language.

At its right is the number of messages not seen as a small badge with an envelope. That is the messages and the gateway's mail not seen, one count that the handle of the folded panel and the title of the browser tab have too. A click opens the Messages tab, or the Email tab when all of them are the gateway's.

While no call is set a lime **no call set** button is beside the title, which opens the setup guide.

At the right, before the count of messages, are marks that say how things stand. Each has a hover text, and all but **NeoAPRS** open the place where they are set:

- **Update** (blue) while a newer version is out. Every ten seconds it blinks twice to a lighter blue, as the RX only switch does, and holds still under the pointer;
- **NeoAPRS** (mint, lime while the page connects, orange when NeoAPRS does not answer), in a browser only. In the desktop app page and daemon are one, so it is not there. The page connects again by itself;
- the radio, by its name (**Kenwood**, or **Packet** for a packet radio you have not named), with one radio on: mint while it is connected, grey and dashed for a Dummy radio, lime with the state in words otherwise. A radio whose frequency NeoAPRS reads has it after the name (**Mercury 14.107**). A click on the mark opens the radio's menu ([The radio's menu](#the-radios-menu));
- with two radios on, a mark for each in its place, by its name (**Packet**, **Mercury**), with the same colours and words, each with its own menu;
- with three or more, one mark **Radios**: mint while all are connected, lime naming the radio in trouble ("20 m: not connected") or the count when several are (**Radios: 2 offline**, which a screen reader says as "Radios: 2 not connected"); a radio whose mode warns is named with its mode ("20 m: USB"). Its hover text lists each radio that is on with its state. Its menu lists the radios with their frequencies, and a pick shows that radio's menu. It is dashed only while every radio is a Dummy;
- **Beacon off** (grey) while the Beacon choice is Off, whether the station is RX only or not ([beacon.md](beacon.md#beacon-off));
- **GPS**, only when a GPS is the position source: mint with a fix, lime without;
- **Internet** (blue) while either tick of Settings → Internet (APRS-IS) is on and connected; pointed at, it says which; lime when the server does not take what your radios hear ([igate.md](igate.md)).

After the count is the switch **RX + TX** / **RX only** ([beacon.md](beacon.md#rx-only)), on every tab. The switch is lime and reads **RX only** while the station sends nothing, and **sure?** after the first press back. While the station is RX only the switch blinks twice every ten seconds, so that a station that sends nothing does not go unnoticed, on every desktop, one that asks for less motion too (the blink changes only its colour). It holds still while the pointer is on it or it has the keyboard's focus. While the page is not connected to NeoAPRS it does not react.

Last, at the right end, is the button **Help & feedback**. It opens the Neo conversation in the Messages tab and flashes its name; there you ask a question or say what you think, and the answer comes back in the same conversation ([messages.md](messages.md#the-messages-tab)). On a phone **Help & feedback** and **Masterclass** are the last entries under **More** in the tab bar instead.

The marks keep their places whatever they say. On a narrow screen the ones that do not fit are left out, and Masterclass, the count, the switch and Help & feedback stay: first **NeoAPRS** while the page is connected, then the others, then the marks in trouble, and the radios' marks last of all; among those alike the last in the row goes first. Your call is not in the header; it is in the Settings tab and in every message you send.

The state of the radio in words after its name, when it is not connected (here for a radio named Packet):

- **Packet: searching…** while it looks for the port.
- **Packet: not connected** while it waits between two tries or is stopped. The hover text says why.
- **Packet: waiting…** while there is no word from the radio yet, or the page is not connected to NeoAPRS. Before NeoAPRS has said which radios there are, the mark reads **Radio: waiting…**.
- **Packet: silent** while the line is open and the radio does not answer. The hover text says "nothing heard since 18:43 (5 h)" in the browser's time.

NeoAPRS finds the radio again by itself: there is nothing to press. The port and when a packet was last heard are in the radio status of the radio's box, in the Radio group of the Settings tab.

Where a status row or a message says "RX only: nothing is sent", the words are a link to the RX only switch: it flashes the switch and opens no tab.

The name and version of the program are in Settings → Update check, next to **Check now**, with **What's new** after them: the release notes of the version you run ([install.md](install.md#updating)). Its hover text says what the daemon costs the machine, every 10 seconds: its share of one CPU core in percent, its memory and the uptime (a sentence in the page's language: "NeoAPRS uses 0.3 % of one processor core and 42 MB of memory, running for 3 h").

When the update check has found a newer version, an **Update** mark is the first of the marks; it opens the window of the update at once (as **Update** beside the version in Settings → Update check does): what is new, **Update now** where NeoAPRS can update itself, and the steps by hand ([install.md](install.md#updating)).

### The radio's menu

A click on a radio's mark opens its menu, the same for every kind of radio. It is how you send the beacon or the status on that one radio without going to another tab.

- **The frequencies**, for a radio whose frequency is set here: the suggested frequencies of the project, which NeoAPRS fetches again every six hours, the frequency the radio is on when it is none of them, **Timetable** while the radio has one, and **Other**, where you type one in MHz and press Enter. The one the radio is on is checked, or Timetable while the radio follows it ([radio-control.md](radio-control.md#the-frequency-on-the-radios-mark)).
- **Radio settings** opens the radio's box in Settings → Radio.
- **Beacon now** and **Send status now** send on this radio only. Each sends at once and closes the menu.

With three or more radios the **Radios** mark's menu first lists the radios, each with its frequency, and a pick shows that radio's menu. While the page is not connected to NeoAPRS, a click on a radio's mark opens Settings → Radio instead.

## The page's language

The page speaks English, Deutsch, Español, Suomi, Français, Italiano, 日本語, Nederlands and Português (Brasil). It starts in your browser's language when it has it, else in English. **Language**, at the top of the Settings tab, changes it for this browser. The translations have not all been read by native-speaking hams yet: corrections are welcome. The daemon's own words (the log, the radio's terminal, the packet summaries, the names of the radio types) and the manual stay English.

## What the page remembers

The panel's width and tab, the map's view, the table's "hide timed out", "direct only" and "heard by radio only", the pinned station cards and where they stand, whether the statistics and monitor cards are open and where they stand, the monitor's speed, which messages and bulletins were seen, the addresses used for mail, the choice of browser alert and the language are kept in your browser's local storage, and nothing else is. Each device keeps its own.

## A phone, a tablet and a desktop

The page chooses its layout from the size of the window.

| size | window | what it looks like |
|---|---|---|
| **phone** | under 700 px wide, or shorter than 500 px and under 1000 px wide (a phone held sideways) | One view at a time. A compact header, the tab bar under it (the tabs that fit, and **More** for the rest), and the rest of the screen is the open tab, or the map. The first button of the tab bar is **Map**: it shows the map on the whole screen, and a tab of the bar brings its tab back (the view is remembered). The cards are a bottom sheet: folded to the head and the first facts, a tap or a swipe up on its grip opens it, a swipe down folds it and a swipe down on the folded sheet closes the card on top. Each card has a close button too (held sideways it is a sheet at the left). A station's card, an aircraft's or a ship's and the satellites' cards stand in it together, the newest on top; with two or more the sheet takes at most 60 % of the map and scrolls. A tap on a row of the Stations tab shows the map with the card; **Message** and **Edit** on the card and the mail count of the header bring the tab. **Choose on map** shows the map with a bar ("Tap the place on the map", **Cancel**), and the tab comes back with the place filled in. The setup guide is the whole screen. One station's card at a time |
| **tablet** | 700 to 1100 px | The map and the panel side by side, the panel 380 to 420 px wide (40 % of the window between those; no handle, a finger cannot drag it), with the fold button. Both orientations are side by side: a portrait tablet (768 by 1024) keeps a map 388 px wide, which is enough for a pinch and a card, and the panel keeps its full height. Up to two cards |
| **desktop** | from 1100 px | The map and, at its right, the panel with the handle you drag. A panel you have not dragged is 760 px wide from a window of 1280 px (wide enough for the two columns of the Messages tab and the ten tabs with their badges), 480 px below that; a width you dragged is kept. Up to four cards side by side, as many as the width of the map has room for |

- On every size the page is the height of the window (it follows the toolbars of a phone), does not scroll sideways, and keeps clear of the notch and the home bar.
- On a touch screen every button, tab, field and row is at least 40 px high and a field has a 16 px font, so that a phone does not zoom the page in when one is focused.
- The installed app uses the same layout.

**One box to write in.** On the tabs Messages, Bulletins, Email and Objects the list or the board fills the tab and scrolls, and the box to write in is fixed at the bottom of it. It has the fields and under them one line with the counter ("67 left"; a field with a counter takes no more, and a paste is cut at the limit) and the buttons at the right: the secondary one (Cancel) left of the primary one (Send, Post, Add or Save), which is the last.

On a phone the box stays above the home bar, and the field being typed in is scrolled into view when the keyboard comes up. The form of an object is always there under the list; it scrolls inside the box on a short screen, its buttons always in sight, and the list keeps a share of the screen and scrolls on its own. A list of suggestions or the note of an (i) in the box opens upward.

## The base map

The base map is two maps that the daemon serves to the page:

- The world, drawn under everything so that there is a map from the first second, outside your area and when zoomed out: coastlines, borders, forests, the names of countries and big cities, to zoom 4 (6 MB). It ships with NeoAPRS in every package and needs no download. A world map of its own in the data folder (`basemap-world.pmtiles`, to zoom 5, made by an earlier version) is used instead.
- `basemap.pmtiles` in the data folder, the OpenStreetMap map of the area round your station: a square of `map/radius_km` (10 to 300 km, default 150) in every direction, down to zoom 12. The page draws the world magnified until it is there.

**The detailed map comes by itself.** When you leave the Position step of the [setup guide](start.md#the-setup-guide), and when a place is set that was not before or another one (on the My station tab too), NeoAPRS starts downloading the map of `map/radius_km` round your station (150 km unless you changed it, a few hundred MB). The guide says "Downloading the map of your area…", and a **Map** mark at the top of the page shows the percent of the step until it is done; it opens Settings → Map.

Not when the detailed map it has covers the place already: a move of a few km does not make the map again. A move to another town does, and so does the guide run again when the map is smaller than the radius asks (the 50 km map an earlier version made).

It needs the internet; without it the world map stays, the guide says "The detailed map will download when you are online.", and NeoAPRS tries again each time it starts. **Cancel** ends it, and nothing starts again until the guide or a new place asks. Nothing is downloaded by itself at an upgrade or at a start. The Radius below is read, not changed.

You make the detailed map again in the Settings tab, in the Map group. It has two rows: the **Radius** with its field and unit, and **Detailed map** with one plain button, **Download map** ("Download again" only when there is a detailed map; the world map that comes with NeoAPRS does not count). Under the button a quiet line such as "Map downloaded 23 Oct" says when the map was made, and the progress and a failure are shown there too. The same is `neoaprs map` on the command line.

1. The first press works out the size ("Checking size…"), and the button then asks "Download 493 MB?" with the real size.
2. The second press makes the detailed map. A bar shows the percent of the step and the size so far ("Map of the area 49% · 340 MB").
3. **Cancel** ends the job. The half-made file is removed and the map that was there stays.

A change of the radius takes the question back. One job runs at a time. The button waits for a change of the radius that is being saved and for the station to have a position. A radius above 300 km, which earlier versions allowed, is 300 km now, and the map already made stays as it is.

- The files are cut out of the daily build of build.protomaps.com (or the source in `map/source`) by NeoAPRS itself, which reads the directories of the archive and fetches only the tiles of the area (the same cut as `pmtiles extract` of [go-pmtiles](https://github.com/protomaps/go-pmtiles) makes), each file into a `.part` file that is moved into place when it is whole. Eight requests run at a time.
- A download that stands still, with neither the percent nor the size downloaded moving for 2 minutes, is ended and begun again from the start after 10 seconds, three times in all. The page says so ("no progress: trying again (2 of 3)"). When the last try stands still too, the job ends with "the map server is too slow now; try again later", and the map that was there stays.
- `map/maxzoom` (6 to 15, default 12: 10 shows towns, 12 streets, 14 houses) and `map/source` are not on the page. The estimate and the download use the stored values (`neoaprs db set map/maxzoom 14`). `map/source` is empty for the latest daily build (today's, else back up to a week), a web address (`https://...`) or the path of a PMTiles file, such as a planet file of your own. A deeper zoom of the page draws the last one magnified.
- By hand: with go-pmtiles on the PATH, run `pmtiles extract https://build.protomaps.com/YYYYMMDD.pmtiles data/basemap.pmtiles --bbox=WEST,SOUTH,EAST,NORTH --maxzoom=12`; the same with `--maxzoom=5` and no `--bbox` into `data/basemap-world.pmtiles` makes a finer world map than the one that ships. A file made that way is shown all the same, its area and zoom read from its header.

The names of places and roads are drawn with Noto Sans glyph files (Regular and Medium, made by the Protomaps `basemaps-assets` project, SIL Open Font License 1.1).

### Credits

The (i) on the map shows the credits: "© OpenStreetMap contributors, Protomaps" (the base map data is OpenStreetMap's, ODbL, in the Protomaps tile format) the symbol set and the list of device names, and while aircraft are on the map, where their shapes are from. MapLibre GL JS (BSD-3-Clause) and PMTiles (BSD-3-Clause) are in the page.

The aircraft's shapes are from tar1090 by Matthias Wirth (<https://github.com/wiedehopf/tar1090>), licensed under the GPL, version 2 or later; only its general shapes are taken, unchanged.

The places of the airports on an aircraft's card are from OurAirports (<https://ourairports.com/data/>), public domain.

The page's fonts are Atkinson Hyperlegible Next and Atkinson Hyperlegible Mono by the Braille Institute (<https://github.com/googlefonts/atkinson-hyperlegible-next>, <https://github.com/googlefonts/atkinson-hyperlegible-next-mono>), licensed under the SIL Open Font License 1.1; the page carries a part of each, the Latin letters and signs, with the licence beside them. Japanese text, and the few signs they lack, are in your system's fonts.

The symbols are the aprs.fi high-resolution symbol set by Heikki Hannikainen, OH7LZB (<https://github.com/hessu/aprs-symbols/>). The set is released to the APRS community for use by any APRS application, for free, with a request to give a pointer to the source, which is done in the (i) on the map and in a file beside the sheets. Where each symbol comes from and under what terms (many public domain or CC BY-SA, the old APRS set's originals without licence information, three company logos) is in a file beside the sheets. The sheets are unchanged.
