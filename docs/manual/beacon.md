# Beacon and status

The My station tab holds what the station says on the air. A setting applies as it is changed ([start.md](start.md#how-settings-apply)). Top to bottom:

- **Station** group: call with SSID, **Position**, location, symbol.
- **Beacon** group: the **Beacon** choice; under it **Send on** (several radios), then the state of the beacon ([Beacon now](#beacon-now)), **Travelling** (moving station), the **Comment**, and a closed **Antenna** heading (fixed station).
- **Status** group: the **Status** choice and its fields.

**Position** decides the kind of station, and the tab shows only what applies:

| **Position** | station | beacon | location rows | **Antenna** |
|---|---|---|---|---|
| **Fixed** (default) | fixed | the location, at the interval chosen | shown | shown, each radio's antenna is its PHG |
| **A GPS via gpsd**, **A GPS on a serial port** | moving | follows the GPS, SmartBeaconing says when ([Mobile operation](#mobile-operation)) | hidden, the location stays stored | hidden, no PHG |

Setting key `gps/source`: `off` (Fixed), `gpsd`, `serial`. Check a first transmission with **Beacon now** ([Beacon now](#beacon-now)) and look for the call on aprs.fi or another station's screen before leaving a timer on.

The **Beacon** choice is shown while a radio is on.

## Beacon off

The **Beacon** choice is the one control that switches the beacon on and off, for every radio ([below](#the-beacon-on-several-radios)). Setting `beacon/interval_min`; 0 is off for both kinds of station. Default off: an update never starts to transmit; the setup guide gives a new station every 30 minutes.

| station | choices |
|---|---|
| fixed | **Off**, **Every 30 min**, **Every 60 min**, **Every 3 hours** |
| moving | a tickbox **Beacon**: unticked is off, ticked is SmartBeaconing (stores 30 minutes, which a moving station does not use) |

While the beacon is off:

- **No automatic beacon** goes out: no timer, no SmartBeaconing. **Beacon now** and **Send status now** in a radio's menu still send.
- **No automatic status** goes out either. A status that came due meanwhile is sent once, at the first poll after the beacon is switched on.
- Everything else goes on: messages, emails, acks, answers to queries, objects, bulletins, digipeater and gateway ([repeating.md](repeating.md)). Off is not [RX only](#rx-only).
- The state of the beacon reads **No automatic beacon · Beacon now still sends** (**off**). A moving station keeps showing the GPS and its fix, and says the same behind its arrow.
- Only the timing is greyed, value kept: **Travelling** and the status's **Every**. Location, symbol, comment, antenna and status text stay editable, because **Beacon now** sends them.
- A grey header mark **Beacon off** opens this tab.

Choosing an interval, or ticking **Beacon**, turns it all on again.

## The beacon on several radios

With one radio on, the beacon goes out on it and nothing here applies. With several radios on that can send:

- **Send on** (under the Beacon choice) lists the radios that are on and can send, by name, then **All radios**. A receive-only radio is not in it ([radio.md](radio.md#what-each-radio-does-and-what-the-station-does-once)). A choice applies at once. If the radios switched off or removed leave none chosen, the beacon goes on none until one is chosen. A new radio sends the beacon.
- The interval is the one chosen, raised per radio to that radio's floor:

  | radio | floor |
  |---|---|
  | Packet radio on VHF or UHF | none: the interval chosen (at least 20) holds |
  | Packet radio on HF, Mercury, LoRa | 30 min |

  The random pause ([below](#the-random-pause)) is the radio's own.
- The state of the beacon shows the latest and soonest time of the radios; behind its arrow is a line per radio with its last, next and interval.
- SmartBeaconing is one plan, the GPS's, on each radio that allows it: a packet radio on VHF or UHF, and LoRa. A Mercury radio or a packet radio on HF sends the timed beacon with the latest fix at the stored interval (**Beacon** ticked stores 30 min), and nothing without a fresh fix.
- The path is each radio's own: row **Path** in its box in Settings, Radio ([radio.md](radio.md#the-path)).
- The timed status goes on the radios of the status's own Send on ([The status](#the-status)).
- To send the beacon or status now on one radio, use its menu in the top line ([below](#beacon-now)).

## RX only

The switch at the top right of every tab reads **RX + TX** while the station sends and **RX only** while it does not. One press makes the station **RX only**: nothing is transmitted, whoever asks and whatever is due (beacon, status, message, ack, answer to a query, object, bulletin, digipeated packet).

Going back takes two presses: the first makes the switch read **sure?**, the second within 5 seconds sends again. Setting `station/transmit`: immediate, no restart, shown on every open page, kept over a restart. While every radio that is on only receives, the switch reads **RX only** and a press leads to the radio. It is not the beacon being off ([Beacon off](#beacon-off)), which only silences the clock.

While **RX only** the switch has a lime plate; **Comment**, the antenna fields, **Travelling** and the whole Status group (**Status**, **Every**, **Text**) are greyed; every button that sends is off with the title "RX only: nothing is sent" (**Beacon now**, **Send status now**, message, email, object, bulletin, a station's queries). The state of the beacon reads **off** in the warn colour with the line **RX only: nothing is sent**.

- A message already being sent waits: no attempt is used up, it does not fail, running waits are moved on by the time transmitting was off, and it goes on when transmitting is switched on. A message received is kept; its ack is neither sent nor kept for later, so the sender tries again.
- Timers do not catch up. A beacon or status that came due goes out once at the first moment after transmitting is on; the next is an interval later. Due objects and bulletins follow one at a time with the usual pause between frames, never a burst.

## The beacon

The timed beacon of a fixed station. A moving station has only on and off ([Mobile operation](#mobile-operation)).

Interval: **Off**, **Every 30 min**, **Every 60 min**, **Every 3 hours** ([Off](#beacon-off)). Setting `beacon/interval_min` takes 0 (off) or 20 to 1440. A stored value the page does not offer (20, 45) shows as one more choice until another is picked; one below 20 is raised to 20 (the log says so).

Timing:

- The first beacon goes 30 seconds after the daemon starts plus the random pause ([below](#the-random-pause)); then one every interval, counted from the latest beacon however it was sent.
- **A restart does not send another.** The time of each beacon is kept; a daemon that starts less than an interval after the last beacon sends its first an interval after that one.
- **A beacon that falls due while the radio is away is not skipped.** On a radio not connected or silent, it stays due; the log says once `the beacon is due and the radio is silent: it goes out when the radio is back`. When the radio is usable one beacon goes out, however many intervals went by; the next is an interval after it.
- **A frame the TNC refuses** (settling after KISS, or a failed write) is tried again after 5 seconds, six refusals in all; then that interval is skipped and the next is the first interval boundary after now.
- **Beacon now** and a changed interval count from the kept time. Saving a new interval takes effect at once; 0 stops the timer.

The beacon is from the call to the tocall `APZNEO`, by the digipeaters of that radio's **Path** (Settings, Radio; `radio/<id>/path`). The information field starts with `=` (a station that takes messages), then the position to the hundredth of a minute, the symbol and the comment. With the defaults (house, Packet radio, Default path):

```
OH2GBA>APZNEO,WIDE2-2:=6010.20N/02456.40E-NeoAPRS
```

A fixed station sends this plain form; a moving one a compressed position. Every frame NeoAPRS sends carries `APZNEO`. The radio's path is also used by status reports, objects, bulletins and answers to queries, and a message's wide path starts from it from the third attempt on ([messages](messages.md#how-the-path-of-a-message-is-chosen)).

**Comment** (setting `station/comment`, default `NeoAPRS`): printable ASCII without `|` and `~`, at most 43 characters; 36 while any radio of the station that is there (on or off, any type) has a power set. The counter right of the field shows what is left; a paste is cut at the limit. A comment already longer (a power was set after) shows as it is, the counter says how many are over, and it can only be shortened. A save that breaks this is refused with the reason. A beacon whose comment is over 43 is not sent; one over 36 goes without its PHG, and the log says so once.

The own row on the map is the settings (position, symbol, comment), or the GPS fix for a moving station, never what a packet says. A packet with the station's own call that it hears back (TNC echo, a digipeater) only updates the time last heard.

### The random pause

What goes out by the clock first waits a random time, drawn anew each time, so stations on the same time do not send together: the beacon, the status, repeats of own objects and bulletins, and the first beacon after a start. Up to 30 seconds on a packet radio on VHF or UHF; up to 5 minutes on a packet radio on HF, Mercury or LoRa. The next send is an interval after the slot, not after the pause. **Beacon now**, **Send status now** and the first packet of a new or changed object or post go at once.

## Power, height and gain (PHG)

Each radio has its own antenna. Under the closed **Antenna** heading each radio (on or off, any type) has a line named as the radio: **Power**, **Height**, **Gain**, **Direction**. On a narrow screen the four fields stack under the name.

| field | setting | range |
|---|---|---|
| **Power** | `radio/<id>/power_w` | 0 to 9999 W; empty: no PHG for that radio |
| **Height** | the antenna above the average terrain around it (HAAT, not sea level) | 0 to 9999 m |
| **Gain** | the antenna's gain | 0 to 9 dBi |
| **Direction** | where it points | **omni**, N, NE, E, SE, S, SW, W, NW |

With a power set, that radio's beacon carries the PHG extension after the symbol, from that radio's figures. **Height**, **Gain** and **Direction** are greyed on a line without a power. A receive-only iGate's position on APRS-IS carries the PHG of the first radio that is on and has a power. The heading is for a fixed station: a GPS as **Position** hides it and sends no PHG. A station that had one antenna before the update keeps it: every radio got those figures.

PHG is written `PHGphgd`:

- `p`: square root of the power in watts;
- `h`: base-2 logarithm of the height in tens of feet;
- `g`: gain in dBi;
- `d`: direction, 0 omni, 1 NE, 2 E, 3 SE, 4 S, 5 SW, 6 W, 7 NW, 8 N.

`p` and `h` are rounded and held to 0 to 9. 2 W, 3 m, 2 dBi, omni is `PHG1020`; 25 W, 6 m, 3 dBi, east is `PHG5132`.

## Beacon now

The state of the beacon is one row under the Beacon choice, like a radio's row on the Settings tab: the state in its colour, one quiet line, an arrow that opens the details.

| station and case | state | line |
|---|---|---|
| fixed, timer running | **on** | **Last beacon 4 min ago · next in 56 min (every 60 min)** |
| fixed, none sent yet in this run | **on** | **No beacon sent yet · next in 5 min (every 30 min)** |
| fixed, no timed beacon | **off** | **Last beacon 4 min ago · no timed beacon** |
| beacon off | **off** | **No automatic beacon · Beacon now still sends** |
| **RX only** | **off** (warn colour) | **RX only: nothing is sent** |
| fixed, none sent, no timed beacon | **off** | **No beacon sent yet · no timed beacon** |
| moving | the GPS state (fix, no fix) | the fix; behind the arrow the SmartBeaconing line, or **No automatic beacon · Beacon now still sends** (off), or **RX only: nothing is sent** ([Mobile operation](#mobile-operation)) |

The full time of the last beacon is behind the arrow. A beacon sent is in the Packets tab with direction `out`.

**Beacon now** and **Send status now** are in a radio's menu: a click on its mark in the top line opens it ([the radio's menu](page.md#the-radios-menu)). Each sends at once with no second press, on that radio alone, whether or not Send on chooses it: to check one radio, or to make yourself known on a band just tuned to. It is refused, with the reason, when the radio is off, only receives or is not connected, when the call or position is not set, and in [RX only](#rx-only).

## Mobile operation

For a car, bicycle, walker or boat the beacon can follow a GPS. Choose **Position**: **A GPS via gpsd** or **A GPS on a serial port**. Position, course, speed and altitude then come from the GPS, and the beacon goes when SmartBeaconing says: often when moving fast or turning, rarely when standing still. **Fixed** makes it a fixed station again, with the stored location shown again.

Settings (Station and Beacon groups):

1. **Position**:
   - **A GPS via gpsd**: **gpsd address** (`gps/host`, default `127.0.0.1:2947`; this computer or another).
   - **A GPS on a serial port**: **GPS port** (`gps/device`, e.g. `/dev/ttyUSB1`) and **GPS speed** (`gps/baud`, 300 to 921600, default 4800: NMEA's own speed; many USB receivers speak 9600). Keep it apart from the radio's port.
   - The port is chosen as the radio's is: **not set**, the ports listed (one held by a radio is greyed with the holder's name), **Refresh** for a cable just plugged in, **Other...** to type a path or `socket://host:port`.
   - A GPS is never refused for a missing port or address: the state reads **Connecting** and names what to give (**no GPS port set: choose the receiver's port in the settings**, **no gpsd address set: give its address in the settings**).
2. **Travelling** (`beacon/travel`), below. Shown while a radio that is on does SmartBeaconing (packet radio on VHF or UHF, LoRa).
3. A symbol for a moving station (a car, say). The path stays as it is: Default is `WIDE2-2` for every symbol.

The GPS is read as soon as a source is chosen, so the fix is visible before the first beacon and while the beacon is off. The log says `gps: reading` with the address or port, and `gps: off` on **Fixed**.

**The tab.** Only the fields that apply stand under **Position** (the address for gpsd; port and speed for serial). The Location row is hidden (the stored location is where the station is on the map before the first fix). In the Beacon group the choice is the tickbox **Beacon** ([Beacon off](#beacon-off)); the Antenna heading is hidden. The beacon status reads as the GPS: label **GPS**, a coloured word (**off**, **connecting**, **no fix**, **fix**, **fix lost**) and a line:

- **Off**: no source set yet.
- **Connecting to gpsd at 127.0.0.1:2947**, or **Opening /dev/ttyUSB1 at 4800 baud**. The reason that it cannot stands behind the arrow: Connection refused; **no GPS port set: choose the receiver's port in the settings**; **no gpsd address set: give its address in the settings**; **the receiver's port is in use by a radio**; **the GPS does not answer**.
- **No fix yet**, with the receiver's reason.
- **Fix: 60.4295 N 24.1452 E, 48 km/h, course 215°, 103 m, 9 satellites, 2 s ago.** What the receiver does not tell is left out.
- **Fix lost 3 min ago**, once the latest fix is more than 2 minutes old. Nothing is sent on it.

Behind the arrow a line says what SmartBeaconing does: **SmartBeaconing: next timed beacon in 42 s, last sent 12 s ago (turn)**. The reason is **first fix**, **timer**, **turn** or **Beacon now**; a turn goes sooner than the timed beacon shown. Other forms: **SmartBeaconing: the first beacon goes now**, **No beacon: no GPS fix**. **Beacon now** is refused, with the reason, while there is no fix.

**Travelling** sets SmartBeaconing's numbers; there are no separate numbers to set. **By car** (default), **By bicycle**, **On foot**, **By boat**:

| travelling | goes every minute from | stands still (every 30 min) at | a turn is more than | and not sooner than |
|---|---|---|---|---|
| By car | 100 km/h | 8 km/h or slower | 30° | 15 s after the last beacon |
| By bicycle | 30 km/h | 4 km/h or slower | 35° | 20 s |
| On foot | 7 km/h, every 2 minutes | 1.5 km/h or slower | 45° | 60 s |
| By boat | 40 km/h | 3 km/h or slower | 20° | 30 s |

Between the two speeds the time falls with the speed: a car at 50 km/h beacons every 2 minutes. The turn is the angle in the table plus a slope divided by the speed in miles per hour (255; 100 for a walker), so the faster you go, the smaller a turn counts.

**What is sent.** From the call to `APZNEO` by the radio's path, with a compressed position (shorter, carries course and speed):

```
OH2GBA-9>APZNEO,WIDE2-2:=//w5#TW?M>eM[/A=000103NeoAPRS mobile
```

After the position come the altitude in feet (`/A=000103`) and the comment. Position and comment may be 40 characters in all, so a long comment is cut at the end (31 characters with an altitude). No PHG. A GPS that gives no speed or course sends the position alone.

**When (SmartBeaconing).**

- The first fix after the daemon starts is sent at once.
- At or below the slow speed: every 30 minutes. At or above the fast speed: every minute (walker 2 minutes). Between: falling with the speed.
- A turn is sent at once: the course differs from the last beacon's by more than the turn angle plus the slope divided by the speed in miles per hour, and the turn time has passed. A station not above the slow speed sends no turns.
- **Beacon now** sends the position as it is; times count from it.

The 20-minute floor does not apply. While a GPS is chosen `beacon/interval_min` is only on or off: 0 off, any other value on and not used as an interval.

**No fix, no beacon.** With no fresh fix nothing is sent: not at start, not while the receiver looks for satellites, not when gpsd or the port is away, not once the latest fix is over 2 minutes old. The home position is never sent in its place. **Beacon now** is refused with the reason, and a `?APRSP` query is not answered. A fix lost for under 2 minutes (a tunnel) is still the latest and the beacon goes on by the clock.

**On the map.** With a GPS chosen, the own station follows the fix with course, speed and altitude, moving every 5 seconds once 10 metres have been covered; distance and bearing of other stations follow. If the GPS is lost the station stays where it was last seen. `?APRSP` is answered with the position as it is now.

**Follow my position.** While a GPS has a fix, the button **Follow my position** at the top right of the map keeps the map centred on you, at a close zoom at least. Dragging the map lets go, so does losing the fix or choosing **Fixed**; press again to take hold.

To try it without a vehicle, `neoaprs gps-replay` plays a drive as a gpsd ([commands.md](commands.md#the-tools)); the [development guide](../development.md#trying-mobile-operation-without-a-vehicle) describes it.

## The call and its SSID

The Call row has the call in its field and a dropdown **SSID** beside it (under it on a narrow screen). The field takes the call only, letters and digits in capitals. The setting stays one text, `station/call`, such as `OH2GBA-9`: typing or pasting `OH2GBA-9` into the field moves the 9 into the dropdown.

The dropdown: **none · main station**, **-1** to **-4 · other station**, **-5 · other network**, **-6 · special, satellite**, **-7 · handheld**, **-8 · boat, RV**, **-9 · car**, **-10 · internet, iGate**, **-11 · balloon, aircraft**, **-12 · tracker**, **-13 · weather station**, **-14 · truck**, **-15 · other station**.

The choices follow the APRS specification: -1 to -4 a digipeater or second home; -5 another network (D-STAR, a phone app); -6 special activity, satellite, camping; -8 a boat, motorhome or second car; -10 internet (iGate, EchoLink); -11 balloon, aircraft, spacecraft; -12 a one-way tracker.

Nothing is chosen for you: with a GPS as the position and no SSID the station stays as it is. Each SSID is a station of its own; a message to `OH2GBA` is not one to `OH2GBA-9` ([messages.md](messages.md)).

## The location

The Location row (Station group) has a plain **Choose on map** button and the place beside it as text ("60.42945 N, 24.14524 E · KP20le": the Maidenhead locator after the dot; **Not set** while none). On a narrow screen the text wraps under the button. The next click on the map becomes the position, applied at once as latitude and longitude together; the button reads **Cancel** while the map waits.

The place is also a button (click, or Enter): it opens the entry under the row (the same in the Objects form and the setup guide):

- **Latitude** and **Longitude**: decimal degrees, north and east positive, south and west negative.
- **Locator**: Maidenhead, 6 characters (`KP20ie`; 4 or 8 work too), the centre of its square.

Each follows the other. The entry is closed until the place is clicked (also when it reads **Not set**), except in the setup guide's Position step, where a new station has no position and it starts open; it also opens when an applied coordinate is wrong. A second click closes it. What is typed applies together when the fields are left and both are right (Enter does the same, **Esc** restores the place in force).

With no position there is no beacon, no own station on the map, and the map opens on the world.

## The symbol

The symbol is a picture and its name. A click on it (plain content, no frame or arrow; lights up under the pointer or keyboard; name for a screen reader **Change symbol**) opens a picker with every symbol of both tables, the usual ones first, searchable by name (`house`, `car`, `digi`, `wx`). Settings `station/symbol_table` and `station/symbol_code`; default a house. A symbol made to carry a letter or digit (digipeater, car, gateway) has a small field **Letter or digit on it** for the overlay.

## The status

A status report is a text line telling what you are doing. It goes out as one packet from the call to the tocall by each radio's path, on the radios its Send on chooses ([radio.md](radio.md#what-goes-on-which-radio)): `>`, day, hour and minute in UTC and `z`, then the text.

**Status** (`status/source`) chooses where it comes from:

| choice | sends |
|---|---|
| **off** | nothing |
| **a text of my own** | `station/status` (field **Text**): printable ASCII without `\|` and `~`, at most 55 characters |
| **the frequency from my radio** | the frequency and mode of the radio it goes on, from that radio's own control, made into text by the template (field **Text**) |

Left empty, the choice follows the text: the text while there is one, else off. The tab shows only the fields the choice needs, with **Every** directly under it (not for **off**; its other fields and the status line appear when another choice is made).

**Every** (`status/interval_min`): **Every 30 min**, **Every 60 min**, **Every 2 hours**; setting range 15 to 1440. On a radio the interval is raised to the radio's floor (30 minutes on a packet radio on HF, Mercury and LoRa), the same text on each. Default **Every 30 min**.

**Send on.** While several radios that can send are on, **Send on** follows the Status choice, as the beacon's: the status goes on the radios chosen and on none while none is; behind the status row's arrow is a line per radio.

**The frequency in a text.** Start a text with the voice frequency listened on, `145.500MHz`, optionally followed by a tone (` T088`) or an offset (` -060`), so radios that read APRS can tune to it: `145.500MHz T088 QRV`. When the frequency is written another way (`QRV 144.800 MHz FM`) or not at the start, the field says in a quiet line how a radio would read it; nothing is blocked.

**From the radio.** Each radio's status is made from its own frequency: what its **Radio control** reads ([radio-control.md](radio-control.md)); the last read while the radio is silent; else the frequency last chosen for it (a Mercury radio's PSK Reporter Frequency, in USB). There is no separate address for the status.

The default template is `QRV {freq} {mode}`: `{freq}` is megahertz with three decimals (`14.074 MHz`), `{mode}` the mode as the radio reports it (`USB`, `PKTUSB`, `FM`). No other field in braces; at most 55 characters with the widest values (`1296.000 MHz`, `PKTUSB`): the counter counts them so and the field takes no more. With 14074000 Hz and USB, at 12:00 UTC on the 21st:

```
OH2GBA>APZNEO,WIDE2-2:>211200zQRV 14.074 MHz USB
```

On a radio whose frequency is not known, `{freq}` and `{mode}` are empty and the spaces they leave are folded: `QRV {freq} {mode}` sends `QRV`; a template of only those two sends nothing there.

**When.** A status goes out when the interval has passed since the last one, whether what it says has changed or not:

- nothing goes inside the interval however the dial moves;
- an unchanged status goes again at every interval, so stations that hear it see the station is still there;
- the first status goes out at the first poll after the start (after the random pause);
- a restart does not send it again: the time and text of the last status are kept, so a daemon started inside the interval sends nothing and one started after it sends at its first poll.

**The beacon off:** no status is sent, whatever its source. Only **Every** is greyed; the choice and text stay editable ([Beacon off](#beacon-off)).

The status row says when the last status went and when the next is due (**Last sent 4 min ago · next in 26 min (every 30 min)**, **Last sent 4 min ago · no timed status**, or **Not sent yet**); in RX only it is **off: RX only: nothing is sent**. The status line at the top of the group shows the status last sent and, with the radio as the source, **Frequency from the radio** or **No frequency from a radio**. The last text sent is also the answer to `?APRSS`.

**Send status now** (radio's menu, top line; [Beacon now](#beacon-now)) sends the status at once on that radio, inside the interval; the interval counts from it. [Off](#beacon-off) does not stop it. It is refused, with the reason, when the call is not set, none of its radios is connected, the text is over 55 characters, the status is off or the text empty, and (radio as source) the status is empty for want of a frequency ("the radio's frequency is not known").

## Answers to queries

A message to the call whose text is one of these queries is answered. Case does not matter; a trailing `?` is optional. The answers are packets, not messages: none is kept as a message, retried or waited for, and none carries a message id. A query that came from the internet (APRS-IS) is not answered.

The answer goes back on the radio the query came in on (a radio that sends), by the path of the station that asked on that radio (its own path, else the beacon's; for a packet an iGate wrapped, the sender inside). If the path back holds **Radio only** (`RFONLY` or `NOGATE`), `RFONLY` comes after the path. Not sent while that radio is not connected (the log says so).

| query | the answer |
|---|---|
| `?APRSP` | the position packet, the beacon's own frame (a moving station's with the position as it is now; nothing without a GPS fix) |
| `?APRSS` | the status report as last sent, with the time of the answer; nothing while none was sent |
| `?APRSD` | a message with the calls the radio heard direct in the last hour, last heard first: `Directs= OH2RCH-2 OH2PU-9` or `Directs= none`. At most 67 bytes; if the calls do not fit, two messages each starting `Directs=`; the rest is left out |
| `?APRST`, `?PING?` | a message with the header of the query as heard, digipeaters and their stars: `OH2RDG>APZNEO,WIDE1*,OH2RCH-2*,WIDE2-1:`. The last digipeaters go when it would be over 67 bytes |
| `?APRSH N0QBF` | a message telling in which of the last 8 hours that station was heard: `N0QBF HEARD: 1 3 2 . . 4 5 6`. The numbers are packets heard, the last 60 minutes first, then the 60 before; a dot is an hour with none. A station never heard: `N0QBF NOT HEARD`. The call may follow with or without a blank. The station's position as an object is left out: an object named like a station is never made. Not answered about the own call |
| `?APRSO` | the live objects and items, each once as now, at most 5, 10 seconds apart, also those kept for sending only when asked ([Objects](objects.md#objects-sent-only-when-asked)) |
| `?APRSM` | the messages to the asker not acked (being sent, failed or unconfirmed), each once more, the latest 5, 10 seconds apart. They stay as they were: an ack that comes settles them |

All answers of the station together, the QRU server's too, are at most ten frames a minute, whoever asks. An answer that does not fit whole is not given. The same query from the same station within 30 seconds (copies by different digipeaters, an impatient asker) is answered once.

The general query `?APRS?` is a packet, not a message text (a message with that text is not answered). It is answered with the position packet and then the status report, after a random wait of 0 to 120 seconds; once one is taken, another is not taken for 10 minutes. It may carry a footprint, `?APRS?V34.02,-117.15,0200`: latitude and longitude in degrees (the `V` may be left out; west or south has its minus) and the radius in miles. Then the station answers only inside the circle; a footprint that does not read is not answered.

The general query `?IGATE?` asks iGates for their capabilities. It is answered only while **Send what I hear** puts what the radios hear on APRS-IS (logged in and verified, iGate status **connected**; [Internet (APRS-IS)](igate.md#answering-igate)), with one packet, `<IGATE,MSG_CNT=0,LOC_CNT=3,UPL_CNT=812`: no message from the internet to the radio (receive only), the stations heard direct in the last hour on the Packet and LoRa radios (not Mercury), and the packets put on APRS-IS since NeoAPRS started.

Taken as `?APRS?` is (random wait of 0 to 120 seconds, not again for 10 minutes of its own), with the same footprint.

The general query `?WX?` is recognised and never answered: there is no weather report of its own to send. The log notes it at debug level; the packet is an ordinary packet in the packet log.

A request for local info is not a query to the station; objects in a category answer it ([Objects](objects.md#objects-sent-only-when-asked)). A query that cannot be answered because the settings make no frame is told in the log. To try queries live, ask from another radio or from the message form of aprs.fi.
