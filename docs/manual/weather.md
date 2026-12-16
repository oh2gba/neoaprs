# Weather and what else NeoAPRS reads

## Weather stations

A weather report is a position packet with the weather symbol `_`, a positionless weather report, or an object or item with the weather symbol (the observation belongs to the object's name). It is dated by when it was heard, not by the time it carries.

- A field the report did not have is left out. A report whose fields are all missing is no weather and makes no observation.
- Ultimeter and Peet Bros raw data show as a **Weather report** packet with no readings and make no observation.

### Units

Readings are metric. With **Non-metric units** (Settings) the page shows mph, °F, inHg and inches; what you type stays metric and nothing sent changes.

| reading | metric | non-metric |
|---|---|---|
| temperature | °C, 1 decimal | °F, whole |
| wind, gusts | km/h, whole in the panel, 1 decimal in the graph heading | mph, whole in the panel, 1 decimal in the graph heading |
| pressure | hPa, 1 decimal | inHg, 2 decimals |
| rain | mm, 1 decimal | in, 2 decimals |
| snow | mm, 1 decimal | in, 1 decimal |

### The weather card

The card of a weather station (the weather symbol, or any station that has sent weather) has its weather panel at the top.

- Without a report: **No weather report heard yet.**
- Rows: the temperature large; the wind (an arrow turned to where the wind goes, only when a direction was sent; the speed, `-` when not sent; "from 123° ESE" and "gusts 20 km/h", each only when sent); **Humidity**; **Pressure**; **Rain 1 h**; **Rain 24 h**; **Rain today**; **Light** and **Snow 24 h** only when sent. A reading not sent shows `-`.
- Under them, how long ago the report was heard (the hover gives the date and time).
- The buttons **24 h** and **7 days** set the span of the graphs. The choice is remembered in the browser and is one for every open card.
- While the graphs load: **Loading the observations…**; with none in the span: **No observations in this period.**

Graphs, each only when the span has a reading of it: **Temperature**, **Pressure**, **Wind and gusts** (gusts as a lighter band) and **Rain, last hour** (bars, none for an hour with no reading). Humidity has no graph.

- Each line is one smooth curve through the readings, across the hours with none. It never rises above or falls below the readings it runs between, starts at the first reading and ends at the last. A single reading is a dot. Wind and rain axes start at 0.
- The heading of a graph shows the value and time of the reading nearest the pointer, else of the latest.
- The card asks for the graphs when it opens, when the span changes and when a new report arrives.
- With two or more weather cards open, each graph has the same value axis and time span on all of them ([page.md](page.md#several-cards)).

Elsewhere: the small card at a weather station's marker has a **Temperature** row when the report had one, and the marker keeps its symbol. The map's **Weather** tick under **Kinds** shows or hides them ([page.md](page.md#layers)). **Ask for weather** is in the station panel of a weather station only ([page.md](page.md#the-station-panel)). The statistics card counts **Weather stations** ([page.md](page.md#the-statistics-card)).

## What is kept

Every weather observation heard is kept for the graphs, with the time it was heard, from radio or internet.

- The same values again from a station less than 60 seconds after the last one kept are not kept twice: the copies of one transmission that come by several digipeaters count once.
- Observations older than 7 days are removed at the start and every 6 hours after.
- At the start, when no observations are kept yet, they are made from the weather packets of the last 7 days that are kept (packets from the internet are kept only 2 days), copies included. Then every station is given its newest observation.

The track of a moving station is made again at the start from the latest 5000 position, object and item packets heard within 7 days, oldest first. A point joins the track when the station moved more than 10 m or 5 minutes passed since the last one on it; the latest 50 are kept. Your own station has no track.

## What else is read

How the parser reads each form is in [`docs/daemon.md`](../daemon.md#what-the-parser-reads). The station card shows these on rows of their own; **Storm**, **Sign**, **Locator**, **Telemetry** and **Bits** are inside **Details**.

- **Data extensions** of an uncompressed position: **PHG** (power, height, gain, range, an arrow for the direction), **Range**, **DF signal**, **DF bearing**, and **Area** (shape and colour) of an area object. The last one given stays until another comes.
- **A voice frequency** at the start of the comment of a position, object or item, or of a status text (`145.775MHz T118 -060 R40k`, or an object named by its frequency such as `145.775-A`): the **Frequency** row shows it with the tone, offset and range, and it does not show in the comment. NeoAPRS only shows it; nothing is sent to a radio.
- **Storm data** of a hurricane, tropical storm or tropical depression object: **Storm**, in words, in the page's units.
- **A signpost** (an object or item with the signpost symbol and `{55}` at the start of its comment): its characters show on the map and as **Sign**.
- **Extra precision.** `!DAO!` at the end of a comment (`!W12!`, `!wAB!`) makes an uncompressed or Mic-E position finer, to a metre or two, and does not show in the comment. It is read from any sender, not only the TH-D74, TH-D75 and APRSdroid.
- **Raw NMEA** sentences (GGA, GLL, RMC, WPL, any talker): a position with course, speed, altitude and time. A wrong checksum makes the packet unreadable. Its symbol comes from the destination, else from the sender's SSID.
- **Telemetry:** the latest report of each station and the names, units and equations it sent, shown as **Telemetry** and **Bits** with the equations applied (A1 to A5 and B1 to B8, raw, without a definition).
- **A Maidenhead locator** at the start of a status report: **Locator** (the grid and the centre of the square). It does not move the station.
- **Mic-E** positions: the **Mic-E** row shows the message (Off Duty is not shown); altitude, frequency, telemetry and `!DAO!` in the comment are read.
- A timestamp with `/` is the sender's local time. The packet's detail shows it as sent ("09 23:45 local") as **Time in the packet**, never converted.
- **Other packets**, named in the Packets list: **Test packet**, **Station capabilities**, **Shelter report**, **Space weather report**, **Direction finding report**, and a Maidenhead locator beacon (a position at the centre of the square).
- At the start the latest 2000 packets are read again for telemetry, locators, extensions and frequencies.
