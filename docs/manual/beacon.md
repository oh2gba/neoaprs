# Beacon, status and digipeater

The My station tab holds what your station says on the air. A setting applies as you change it ([start.md](start.md#how-settings-apply)). From top to bottom:

- the **Station** group (call with its SSID, **Position**, location, symbol);
- the **Beacon** group (the **Beacon** choice, under it the state of the beacon and the row **Send now** with **Beacon now** ([Beacon now](#beacon-now)), what you travel as for a moving station, the comment, a closed **Antenna** heading for a fixed station and a closed **Advanced** heading with the path choice);
- the **Status** group (the choice, under it the status as a row, and **Send now** with **Send status now** at its end).

**Position** is the one choice that decides what kind of station you are, and the tab shows only what applies to it. **Fixed** is a fixed station: the beacon is the location below, sent at the interval of the Beacon group, with the antenna's PHG. **A GPS via gpsd** and **A GPS on a serial port** make a moving station: the beacon follows the GPS and goes when SmartBeaconing says, with no interval to choose and no PHG ([Mobile operation](#mobile-operation)).

The location (**Choose on map**, the place, the coordinates and the locator) is shown for **Fixed** only; with a GPS chosen it is hidden, and the location you gave stays stored. The choice is the setting `gps/source` (`off`, `gpsd` or `serial`).

A first transmission on the air is not tried by NeoAPRS's tests, which never open the radio. Check it live with **Beacon now**, then look for your call on aprs.fi or on another station's screen, before you leave a timer on.

## Beacon off

The **Beacon** choice is the one control that switches the beacon on and off. A fixed station chooses **Off**, **Every 30 min**, **Every 60 min** or **Every 3 hours**; a moving station (a GPS is chosen) chooses **Off** or **On (SmartBeaconing)**. The setting is `beacon/interval_min`, where 0 is off for both kinds of station. The default is off, so an upgrade never starts to transmit, and the setup guide gives a new station a beacon every 30 minutes.

The one Beacon choice is the station's, for every radio it goes out on ([below](#the-beacon-on-several-radios)).

While the beacon is **Off**:

* **No automatic beacon goes out.** There is no timer and no SmartBeaconing. **Beacon now** still sends, and so does **Send status now**, each with its usual second press: Off is no automatic beacon, not a lock.
* **No automatic status report goes out** either, because the status is the beacon's companion; a status that came due meanwhile is sent once, at the first poll after you switch the beacon on again.
* **Everything else goes on as it does.** Messages and emails are sent and acknowledged, queries to your call are answered, your objects and bulletins are sent, and the fill-in digipeater digipeats. Off is not [RX only](#rx-only): your station still takes part, it just does not announce itself by the clock.
* The **state of the beacon** under the Beacon choice reads **off: No automatic beacon · Beacon now still sends** for a fixed station. For a station that follows a GPS it keeps showing the GPS (its state and the fix line) and says the same behind its arrow, so that you can watch the fix while nothing is sent.
* Only the **timing** is shown **greyed out, with its value kept**: **Travelling** and the status's **Every**. What is sent (the location, the symbol, the comment, the antenna, the path, the status text) stays editable, for **Beacon now** sends it. A header mark **Beacon off** (grey) says so, and opens this tab.

Choosing an interval, or **On**, turns it all on again. Choosing **On** for a moving station that was off stores the interval of 30 minutes, which a moving station does not use but which keeps the setting valid.

## The beacon on several radios

With one radio on, the beacon goes out on it and nothing here applies. With several radios on that can send:

- **Send on**, under the Beacon choice, has a tick for each radio that is on and can send, by its name (a radio that only receives has none, [radio.md](radio.md#what-each-radio-does-and-what-the-station-does-once)). The beacon goes out on every radio that is ticked, and a change applies at once. The last tick that is ticked is greyed, so that the beacon is switched off by the Beacon choice alone; a radio switched off or removed can leave the beacon ticked for none of those that are on, and then it goes on none until you tick one. A new radio is ticked.
- **The interval** is the one you chose, raised for each radio to that radio's own floor. A fixed station's beacon on a Mercury or a LoRa radio goes every 30 minutes at the most often, a moving station's on a LoRa radio follows SmartBeaconing, as on a packet radio on VHF. A packet radio on VHF or UHF keeps the interval chosen: 20 minutes is 20 minutes there, beside a Mercury radio that sends every 30; a packet radio on HF is held to 30 minutes as a Mercury radio is. The random pause ([below](#the-random-pause)) is the radio's own.
- **The state of the beacon** says the latest and the soonest of the radios, and behind its arrow a line for each radio, by its name, with its last and next beacon and its own interval.
- **SmartBeaconing** is one plan for the station, the GPS's. It applies on each radio that allows it (a packet radio on VHF or UHF, and LoRa); a Mercury radio or a packet radio on HF sends the timed beacon with the latest fix, at the stored interval (On stores 30 minutes), and nothing without a fresh fix.
- **The path** is each radio's own: under Advanced there is a **Path** row for each radio that may carry one, labelled by its name ("Packet: path"). A Mercury radio has none: every frame of it goes direct.
- **Beacon now** goes on every ticked radio and is on while one of them is connected. **Send status now** goes on the radios of the status's own Send on ([The status](#the-status)), and so does the timed status.

## RX only

The switch at the top right of the page, on every tab, reads **RX + TX** while the station sends and **RX only** while it does not. One press makes the station **RX only**: nothing at all is transmitted, whoever asks and whatever is due: no beacon, status, message, ack, answer to a query, object, bulletin or digipeated packet.

Going back takes two presses: the first makes the switch read **sure?**, and the second, within 5 seconds, makes the station send again. It is the setting `station/transmit`, takes effect at once with no restart, is shown on every open page, and holds after a restart of the daemon. While the only radios that are on can only receive, the switch reads **RX only** and a press leads to the radio. It is not the same as the beacon being off ([Beacon off](#beacon-off)), which only silences the clock.

While you are RX only the switch has a lime plate, the beacon's fields on this tab are greyed, and every button that sends is off with the title "RX only: nothing is sent": **Beacon now**, **Send status now**, a message, an email, an object, a bulletin and the queries of a station's menu. The daemon refuses the same with the code `transmit.off`.

* A message that was already being sent waits: no attempt is used up and it does not fail, and the waits that were running are moved on by the time transmitting was off. It goes on when transmitting is switched on again. A message you receive is kept, but its ack is not sent and not kept for later; the station that sent it will try again.
* Timers do not catch up. A beacon or a status that came due meanwhile goes out once, at the first moment after transmitting is switched on, and the next one an interval after that; objects and bulletins that are due follow one at a time, with the usual pause between frames, so there is never a burst.

## The beacon

This is the timed beacon of a fixed station (**Position** at **Fixed**); a moving station has no interval but On and Off, see [Mobile operation](#mobile-operation).

Set the beacon to [Off](#beacon-off), or to every 30 minutes, every 60 minutes or every 3 hours. The setting `beacon/interval_min` takes 0 (off) or 20 to 1440: 20 minutes is the net cycle of the APRS specification for a path of two hops, and 30 is routine operation. A stored value that the page does not offer, such as 20 or 45, is shown as one more choice until you pick another, and one below 20 is raised to 20 (the log says so).

The first beacon goes out 30 seconds after the daemon starts, so that the radio and the TNC settle first, plus the random pause ([below](#the-random-pause)). After that one goes out every interval, counted from the latest beacon, however it was sent.

- **A restart does not send another.** The time of each beacon is kept. A daemon that starts less than an interval after the last beacon sends its first one an interval after that one, not 30 seconds after the start.
- **A beacon that falls due while the radio is away is not skipped.** If a radio is not connected or is silent (switched off at night), the beacon stays due on it. The log says once `the beacon is due and the radio is silent: it goes out when the radio is back`. The first second the radio is usable again one beacon goes out on it, however many intervals went by, and the next is an interval after it.
- **A frame the TNC refuses** (it is settling after entering KISS, or the write failed) is tried again 5 seconds later, six refusals in all. Then that interval is skipped and the next is the first interval boundary after now.
- **Beacon now** and a changed interval count from the kept time. Saving a new interval takes effect at once, and 0 (Off) stops the timer.

The beacon is a packet from your call to the tocall `APZNEO`, by the digipeaters of that radio's **Path** (Advanced; `radio/<id>/path`). Its information field starts with `=` (a station that takes messages), then your position rounded to the hundredth of a minute, your symbol and your comment. With the defaults (a house, the recommended path of a fixed station) it is:

```
OH2GBA>APZNEO,WIDE2-2:=6010.20N/02456.40E-NeoAPRS
```

A station that stays sends the plain uncompressed form, which every receiver reads; a moving station sends a compressed position ([Mobile operation](#mobile-operation)). `APZNEO` is in the experimental range of destination calls; a registered one is requested. Every frame NeoAPRS sends carries it: the beacon, status, messages and their acks, answers to queries, objects and bulletins.

The **path** (Advanced) is one choice, for each radio that may carry a path (with several radios on, one row for each, labelled by its name):

- **Recommended**, the default, which goes by your station's type. The type is the **symbol** of your station; there is no setting for it. The choice names the path of the symbol you have, and follows it when you change the symbol.
  - A moving or carried station is **Recommended (WIDE1-1,WIDE2-1)**: a small digipeater nearby picks the packet up first and a wide-area one carries it on. Its symbol is a car, truck, van, bus, jeep, motorcycle, bicycle, jogger, wheelchair, boat, ship, canoe, yacht, aircraft, helicopter, glider, balloon, snowmobile, horse, farm vehicle, recreational vehicle, ambulance, fire truck or police car, with any overlay.
  - Any other symbol is a fixed station, which reaches a wide-area digipeater directly and needs no fill-in hop: **Recommended (WIDE2-2)**.
  - On a LoRa radio, Recommended is WIDE1-1, whatever the symbol.
- **Direct only (no digipeaters)**, for a station that everyone you talk to hears directly.
- **Custom...**, which shows a field for up to 8 calls separated by commas, each a call with an optional SSID: `WIDE2-1`, say. A path that is neither of the first two shows as Custom, `WIDE1-1,WIDE2-1` typed in included, and stays as it is when you change the symbol.

Recommended and Direct only apply at once; the custom calls apply on Enter or when the field is left. An empty custom field is the recommended path again. The button beside the choice opens the [path builder](messages.md#the-path-builder), which starts from the path in force; **Use** applies the path built at once (no digipeater is Direct only, any other path Custom).

In the database each radio's own setting `radio/<id>/path` is the calls, `DIRECT` for direct only, and empty means the recommended path of the symbol (on a LoRa radio `WIDE1-1`): **an empty path is never "no digipeaters"**, that is always said with the word `DIRECT`.

Older versions took an empty path to mean none; a database that has one is changed once to `DIRECT` by the update, so that nothing starts to digipeat. Older versions also stored `WIDE1-1,WIDE2-1` as the default of every save, so the update changes that stored value to empty, and your path then follows your symbol; any other path you have is kept.

The same path is what status reports, objects without a path of their own, bulletins and the answers to queries use, and what a message goes by for its last two attempts (below, in [messages](messages.md#how-the-path-of-a-message-is-chosen)).

The **comment** is printable ASCII without `|` and `~`, at most 43 characters, and 36 when the PHG extension is sent. Right of the field the counter says how many are left, as in the box of a message, and the field takes no more: a paste is cut at the limit. A comment that is already longer (a power was set after it) is shown as it is, the counter says how many are over, and it can only be shortened. A save that breaks this is refused with the reason, and a beacon whose comment is too long is not sent.

Your own row on the map is your settings (position, symbol and comment), or the GPS fix for a moving station, never what a packet says. A packet with your own call that you hear back (the TNC may echo what it sends, a digipeater repeats it) only updates the time you were last heard.

### The random pause

What goes out by the clock waits a random time first, drawn anew each time, so that stations that keep the same time do not send together: the beacon, the status, the repeats of your objects and bulletins, and the first beacon after a start. The pause is up to 30 seconds on a packet radio on VHF or UHF and up to 5 minutes on a packet radio on HF, a Mercury or a LoRa radio. The next send is an interval after the slot, not after the pause, so the interval holds on average.

Beacon now, Send status now and the first packet of a new or changed object or post go at once, with no pause.

## Power, height and gain (PHG)

With a power set (`beacon/power_w`, 0 to 9999 watts) the beacon carries the PHG extension right after the symbol. The My station tab asks for the antenna's height above the average terrain around it (HAAT, not above sea level; 0 to 9999 m), gain (0 to 9 dBi) and direction (`omni` or N, NE, E, SE, S, SW, W, NW) only once there is a power. With no power set no PHG is sent. The Antenna heading is for a fixed station: **Position** at **A GPS via gpsd** or **A GPS on a serial port** hides it, and a moving station sends no PHG.

PHG is written `PHGphgd`:

- `p` is the square root of the power in watts;
- `h` is the base-2 logarithm of the antenna height above average terrain in tens of feet;
- `g` is the gain in dBi;
- `d` is the direction: 0 omni, 1 NE, 2 E, 3 SE, 4 S, 5 SW, 6 W, 7 NW, 8 N.

`p` and `h` are rounded and held to 0 to 9. For 2 W, 3 m, 2 dBi and omni it is `PHG1020`. For 25 W, 6 m, 3 dBi and east it is `PHG5132`, the specification's example.

## Beacon now

The **state of the beacon** is one row under the Beacon choice, the same row as the radio's on the Settings tab: the state in its colour, one quiet line, and an arrow that opens the details.

**Beacon now** is the row under it, **Send now**: a button that asks twice ("Really send?"). It is off while no radio it goes out on is connected (its title then says "The TNC is not connected", or "Packet: not connected" with the radio's name while several are on), while a change of the settings is being saved (so what is sent is what is in force), and in [RX only](#rx-only), with a tip that says so; [Off](#beacon-off) does not. The next beacon of the timer is then an interval later.

For a fixed station the state is **on** while the timer runs and **off** while it does not, and the line says when the last beacon went and when the next is due: **Last beacon 4 min ago · next in 56 min (every 60 min)**. The full time of the last beacon is behind the arrow. With the beacon off it reads **No automatic beacon · Beacon now still sends**; in RX only the state is **off** in the warn colour and the line reads **RX only: nothing is sent**. Before the first beacon of a run it reads **No beacon sent yet · next in 5 min (every 30 min)**.

For a moving station the state is the state of the GPS (fix, no fix) and the line is the fix; what SmartBeaconing does and why there is no fix are behind the arrow ([Mobile operation](#mobile-operation)); with the beacon off the GPS is still shown, and **No automatic beacon · Beacon now still sends** is there in place of what SmartBeaconing does.

A beacon you send is in the Packets tab as a packet with direction `out`.

## Mobile operation

For a car, a bicycle, a walker or a boat the beacon can follow a GPS receiver. Choose **Position**: **A GPS via gpsd** or **A GPS on a serial port**. The position, course, speed and altitude then come from the GPS, and the beacon goes when SmartBeaconing says: often when you move fast or turn a corner, rarely when you stand still. Nothing else needs switching on: the choice of Position alone makes the station a moving one, and **Fixed** makes it a fixed one again, with the location you gave before shown again.

What to set (the Station and Beacon groups of the My station tab):

1. **Position**: **A GPS via gpsd** reads a gpsd daemon (on this computer or another one on the network; its address, **gpsd address**, is `gps/host`, `127.0.0.1:2947` by default). **A GPS on a serial port** reads the NMEA sentences of a GPS receiver (**GPS port**, `gps/device`, such as `/dev/ttyUSB1`, at **GPS speed**, `gps/baud`: 4800 is NMEA's own speed, and many USB receivers speak 9600). Keep the GPS apart from the radio's port.

   The port is picked from the serial ports of the computer, as the radio's is: **not set** first, then the ports listed, **Refresh** for a cable just plugged in, and **Other...** to type a path or a `socket://host:port`. Choosing a GPS is never refused for a missing port or address: the GPS state then reads Connecting and says what to give (**no port set** or **no address set**), and nothing is opened until it is given.
2. **Travelling** in the Beacon group (`beacon/travel`), if you are not going by car: see below. It is there while a radio that is on does SmartBeaconing (a packet radio on VHF or UHF, or a LoRa radio).
3. A symbol of a moving station (a car, say), which also makes the recommended path `WIDE1-1,WIDE2-1`.

The GPS is read as soon as a source is chosen, so you can see the fix before the first beacon, and also while the beacon is Off. The log says `gps: reading` and the address or port when the GPS is read, and `gps: off` when you choose Fixed again.

**What the My station tab shows.** Under the choice of Position stand only the fields that apply: the gpsd address for gpsd, the port and speed for a serial receiver. The Location row of the Station group is not shown, because the GPS position is what is sent; the location you gave stays stored, and it is where your station is on the map before the first fix and whenever you choose **Fixed** again.

In the Beacon group the **Beacon** choice is **Off** or **On (SmartBeaconing)**, in the place of the intervals; the Antenna heading is not shown, because a moving beacon has no PHG, and **Travelling** is shown below the choice. While the choice is **Off** nothing is sent, but the beacon status goes on reporting the GPS and its fix, and the line under it says that no automatic beacon goes ([Beacon off](#beacon-off)); choose **On** to send.

The beacon status at the top of the tab then reads as the GPS, in the look of the radio's: the label **GPS**, a coloured word (off, connecting, no fix, fix or fix lost) and one line in plain words, with Beacon now at its end:

- **Off**, while no source is set (a daemon that has not yet caught up with the choice).
- **Connecting to gpsd at 127.0.0.1:2947**, or **Opening /dev/ttyUSB1 at 4800 baud** for a receiver on a port. When it cannot, the reason stands under the lines, such as Connection refused.
- **No fix yet**, with the reason the receiver gives.
- **Fix: 60.4295 N 24.1452 E, 48 km/h, course 215°, 103 m, 9 satellites, 2 s ago.** What the receiver does not tell (the speed of one that stands still, say) is left out.
- **Fix lost 3 min ago**, once the latest fix is more than 2 minutes old. Nothing is sent on it.

Under that line a second says what SmartBeaconing does: **SmartBeaconing: next timed beacon in 42 s, last sent 12 s ago (turn)**. The reason is first fix, timer, turn or Beacon now; a turn goes sooner than the timed beacon shown. With no fix it says **No beacon: no GPS fix**. Beacon now stays as it is, and is refused with the reason while there is no fix.

**Travelling.** The way you travel sets the numbers of SmartBeaconing, so that a walker does not beacon like a car. There are four presets, **By car** (the default), **By bicycle**, **On foot** and **By boat**; there are no separate numbers to set. Each says how often the beacon goes and which turns it sends:

| travelling | goes every minute from | stands still (every 30 minutes) at | a turn is more than | and not sooner than |
|---|---|---|---|---|
| By car | 100 km/h | 8 km/h or slower | 30° | 15 s after the last beacon |
| By bicycle | 30 km/h | 4 km/h or slower | 35° | 20 s |
| On foot | 7 km/h, every 2 minutes | 1.5 km/h or slower | 45° | 60 s |
| By boat | 40 km/h | 3 km/h or slower | 20° | 30 s |

The car's are Dire Wolf's numbers; the others are NeoAPRS's own choice for a slower way of moving. Between the two speeds the time falls with the speed: a car at 50 km/h beacons every 2 minutes. The turn is the angle in the table plus a slope divided by the speed in miles per hour (255 for a car, a bicycle and a boat, 100 for a walker, who turns more sharply at a slow pace), so the faster you go, the smaller a turn counts. The presets are in the daemon.

**What is sent.** A packet from your call to `APZNEO` by your path, like the fixed beacon, but with a compressed position, which is shorter and carries the course and speed:

```
OH2GBA-9>APZNEO,WIDE1-1,WIDE2-1:=//w5#TW?M>eM[/A=000103NeoAPRS mobile
```

After the position comes the altitude in feet (`/A=000103`) and then your comment. A compressed position and its comment may be 40 characters in all, so a long comment is cut at the end to fit (a station with an altitude has 31 characters of its own). There is no PHG: a compressed position cannot carry it, and it is for a station that stays where it is. A GPS that gives no speed or course sends the position alone.

**When it is sent (SmartBeaconing).** The method is HamHUD's SmartBeaconing, as Dire Wolf and APRSdroid have it, with the numbers of what you move as (above):

- The first fix after the daemon starts is sent at once.
- A station that stands still (at or below the slow speed) sends every 30 minutes. One that goes fast (at or above the fast speed) sends every minute (a walker every 2 minutes). Between the two the time falls with the speed.
- A turn is sent at once: when the course differs from the course of the last beacon by more than the turn angle plus the slope divided by the speed in miles per hour, and the turn time has passed since the last beacon. A station that is not above the slow speed sends no turns.
- **Beacon now** sends the position as it is, and the times count from it.

The 20-minute floor of the fixed beacon does not apply to a moving station. While a GPS is chosen `beacon/interval_min` is only On or Off: 0 is off, and any other value is on and is not used as an interval. Keep the channel in mind: a beacon a minute from every car makes a busy channel busier.

**No fix, no beacon.** With no fresh GPS fix nothing is sent: not at the start, while the receiver is looking for satellites, not when gpsd or the port is away, and not once the latest fix is more than 2 minutes old. Your home position is never sent in its place, because a station that seems to jump home is worse than a silent one. Beacon now is refused with the reason, and a query for your position (`?APRSP`) is not answered. The page says why in the state of the GPS. A fix lost for less than 2 minutes (a tunnel) is still the latest one, and the beacon goes on by the clock.

**On the map.** While a GPS is chosen, your own station follows the GPS fix, with its course, speed and altitude, moving every few seconds once you have gone 10 metres, and the distance and bearing of the other stations follow. If the GPS is lost your station stays where it was last seen. With **Fixed** it is the location of the settings, as before. The location is hidden while a GPS is chosen but kept: your station stays there on the map until the first fix. A query for your position (`?APRSP`) is answered with the position as it is now.

**Follow my position.** While a GPS is chosen and has a fix, a **Follow my position** button at the top right of the map keeps the map centred on you, at a close zoom at least. Dragging the map lets go, and so does the loss of the fix or choosing **Fixed**; press the button again to take hold.

To try it without a vehicle, `neoaprs gps-replay` plays a drive as a gpsd ([commands.md](commands.md#the-tools)); the [development guide](../development.md#trying-mobile-operation-without-a-vehicle) describes it.

## The call and its SSID

The Call row of the Station group has the call in its field and, beside it, a dropdown **SSID**, so that nobody has to look up the number. The field takes the call only, letters and digits in capitals; on a narrow screen the dropdown stands under it. The setting stays one text, `station/call`, such as `OH2GBA-9`: the page puts the two together when it saves and takes them apart when it shows. Typing or pasting `OH2GBA-9` into the field moves the 9 into the dropdown.

One call may be several stations, and the number tells the others what kind. The choices are the recommendations of the APRS specification:

| SSID | for |
|---|---|
| none | your main station (home) |
| -1 to -4 | another station: a digipeater, a second home |
| -5 | other networks (D-STAR, a phone app) |
| -6 | special activity, satellite, camping |
| -7 | a handheld radio |
| -8 | a boat, a motorhome, a second car |
| -9 | a car (mobile) |
| -10 | the internet: an iGate, EchoLink |
| -11 | a balloon, an aircraft, a spacecraft |
| -12 | a one-way tracker |
| -13 | a weather station |
| -14 | a truck |
| -15 | another station |

Nothing is chosen for you: with a GPS as the position and no SSID, the station stays as it is. Each SSID is a station of its own; a message to `OH2GBA` is not one to `OH2GBA-9` ([messages.md](messages.md)).

## The location

The Location is a row of the Station group under the call, like the call itself: the word Location bold in the label column and, in the input column, a plain **Choose on map** button with the place beside it on the same line, as text ("60.42945 N, 24.14524 E · KP20le", with the Maidenhead locator after the dot; "Not set" while there is none). On a narrow screen the text wraps under the button; it is never cut off. The next click on the map becomes your position, applied at once as latitude and longitude together. The button says Cancel while the map waits.

The place is also a button: a click on it (or Enter with the keyboard on it) opens the entry under the row, with two ways to give the place.

- The **latitude** and **longitude** are decimal degrees, north and east positive, south and west negative.
- The **locator** is a Maidenhead locator of 6 characters (`KP20ie`; 4 or 8 work too): it takes the centre of its square.

Each follows the other, and the entry is the same in the Objects form and in the setup guide. It is closed until you click the place ("Not set" while there is no position, and it is still the thing to click), except in the setup guide's Position step, where a new station has no position and it is open from the start; it also opens when a coordinate you applied is wrong. A second click on the place closes it. What you type applies together, when you leave the fields and both are right (Enter does the same, **Esc** puts the place in force back).

With no position there is no beacon, no station of your own on the map, and the map opens on the world.

## The symbol

The symbol is a picture and its name, and a click on it (it is shown as plain content with no frame or arrow, and lights up when the pointer or the keyboard is on it, as the place of the Location does; its name for a screen reader is "Change symbol") opens a picker with every symbol of both tables, the usual ones first, searchable by name (`house`, `car`, `digi`, `wx`). Your own symbol is the setting pair `station/symbol_table` and `station/symbol_code`. The default is a house.

A symbol made to carry a letter or a digit (a digipeater, a car, a gateway) has a small field "Letter or digit on it", which sets the overlay.

## The status

A status report is a text line that tells what you are doing. It goes out on the radios its Send on ticks ([radio.md](radio.md#what-goes-on-which-radio)), as one packet from your call to the tocall, by the beacon's path: `>`, the day, hour and minute in UTC and a `z`, then the text.

**Where it comes from** is the choice **Status**, the setting `status/source`:

| choice | what it sends |
|---|---|
| **off** | nothing |
| **a text of my own** | the text of `station/status`: printable ASCII without `\|` and `~`, at most 55 characters (the time takes the rest of the specification's 62) |
| **the frequency from my radio (rigctld)** | the frequency and mode of a radio that a [Hamlib rigctld](https://hamlib.github.io/) can read, made into text by a template |

**The frequency.** Start a text of your own with the voice frequency you listen on, written as `145.500MHz` and optionally followed by a tone (` T088`) or an offset (` -060`), so that radios which read APRS can tune to it: `145.500MHz T088 QRV`. When the text has a frequency written another way (`QRV 144.800 MHz FM`) or not at the start, the field says in a quiet line how a radio would read it; nothing is blocked.

The tab shows only the fields the choice needs, with **Every** directly under the choice. For a text: **Every** and **Text**. For the radio: **Every**, **Rigctld** and **Text** (the template). While the choice is off only the choice is shown: **Every**, the fields of the sources and the status line with **Send status now** appear as soon as another choice is made. Left empty, the setting follows the others: the radio while `status/rigctld` is set, else the text while there is one, else off. Choosing the radio without a rigctld address is refused with the reason.

**Send on.** While several radios that can send are on, the Status choice is followed by **Send on**, the beacon's row of ticks: the status goes out on every radio ticked, at the interval raised to that radio's own floor (30 minutes on HF and LoRa), the same text on each, and on none while none is ticked; behind the status row's arrow is a line for each radio it goes out on.

**From the radio.** NeoAPRS connects to `host:port` of the rigctld (Hamlib's default is `127.0.0.1:4532`) every 30 seconds, asks the frequency and the mode, and fills in the template. The default template is `QRV {freq} {mode}`. `{freq}` is megahertz with three decimals (`14.074 MHz`), `{mode}` is the mode as rigctld names it (`USB`, `LSB`, `CW`, `FM`). No other field in braces, and at most 55 characters with the widest values (`1296.000 MHz`, `PKTUSB`): the counter of **Text** counts them so, and it takes no more. With `14074000` Hz and `USB` the frame at 12:00 UTC on the 21st is:

```
OH2GBA>APZNEO,WIDE2-2:>211200zQRV 14.074 MHz USB
```

**The rule.** A status goes out when the interval (`status/interval_min`, a choice of 30 min, 60 min or 2 hours, at least 15) has passed since the last one, whether what it says has changed or not. For a radio the status is made from the frequency and the mode as they are then. So:

- nothing goes inside the interval however the dial moves;
- a status that has not changed goes out again at every interval, so a station that hears yours sees that it is still there;
- the first status goes out at the first poll after the start;
- a restart does not send it again: the time and text of the last status are kept, so a daemon started inside the interval sends nothing, and one started after it sends a status at its first poll.

**The beacon off.** While the beacon is [Off](#beacon-off) no status is sent, whatever its source; the whole Status group is greyed out and keeps its values.

**The radio off.** If rigctld answers with an error (a radio that is switched off), refuses the connection or does not answer within 5 seconds, the radio is off or rigctld is away. Nothing is sent. The log says so once when it begins (`rigctld at 127.0.0.1:4532: connection refused: no status while it is away`) and once when the radio answers again.

The status row says when the last status went and when the next is due (**Last sent 4 min ago · next in 26 min (every 30 min)**, or **Not sent yet**); in RX only it is **off: RX only: nothing is sent**.

**Send status now** is a button at the top of the Status group, beside the status line, there only while the status is not off. It asks twice, acts on the saved settings and sends the status at once, inside the interval. The interval counts from it. It goes out on each radio the status goes out on that takes it then, and is disabled, with a tip, only in [RX only](#rx-only) and while none of them is connected; [Off](#beacon-off) does not stop it.

It is refused when the call is not set, when none of its radios is connected, when the text is over 55 characters, when the status is off or the text empty, and with the radio as the source when rigctld is away; it says why.

The status line at the top of the group shows the status last sent and, with the radio as the source, whether rigctld answers. The last text sent is also the answer to the query `?APRSS`.

## Answers to queries

A message to your call whose text is one of these queries is answered by NeoAPRS. The text is read without regard to case or blanks. The answers are packets of their own, not messages: none is kept as a message, retried or waited for. They go back on the radio the query came in on, by the path of the station that asked on that radio (its own path, else the beacon's; for a packet an iGate wrapped, the sender inside). On a Mercury radio that is no path, or `RFONLY` alone where the answer is Radio only.

| query | the answer |
|---|---|
| `?APRSP` | your position packet, the beacon's own frame (a moving station's with the position as it is now, and nothing while it has no GPS fix) |
| `?APRSS` | your status report as it was last sent, with the time of the answer; nothing while none has been sent |
| `?APRSD` | a message to the asker with the calls the radio it was asked on heard direct in the last hour (on a Mercury radio every call it heard, since every frame comes direct there), the one heard last first: `Directs= OH2RCH-2 OH2PU-9`, or `Directs= none`. At most 67 bytes; if the calls do not fit it is two messages, each starting `Directs=`, and what does not fit in two is left out |
| `?APRST`, `?PING?` | a message to the asker with the header of the query as you heard it, with the digipeaters it went by and their stars, as the specification's example writes it: `OH2RDG>APZNEO,WIDE1*,OH2RCH-2*,WIDE2-1:`. The last digipeaters go when it would be over 67 bytes |
| `?APRSH N0QBF` | a message to the asker that tells in which of the last 8 hours that station was heard, as the specification's example has it: `N0QBF HEARD: 1 3 2 . . 4 5 6`. The numbers are the packets heard from it, the last 60 minutes first, then the 60 before them, and so on; a dot is an hour with none. A station you never heard is answered `N0QBF NOT HEARD`. The call may follow the query with or without a blank. The specification also has the answer carry the station's position as an object; NeoAPRS leaves that out, because an object named like a station is the one thing it never makes |
| `?APRSO` | your live objects and items, each once as it is now, at most 5, 10 seconds apart; also those you keep to send only when asked ([Objects](objects.md#objects-sent-only-when-asked)) |
| `?APRSM` | your messages to the asker that are not acked (being sent, failed or unconfirmed), each once more, the latest 5, 10 seconds apart. They stay as they were: an ack that comes settles them |

All the answers of your station together, the QRU server's too, are at most ten frames a minute, whoever asks. An answer that does not fit whole is not given.

The general query `?APRS?` is a packet and not the text of a message (a message with that text is not answered, whoever it is for). It is answered with your position packet and then your status report, after a random wait of 0 to 120 seconds. Once one is taken, another is not taken for 10 minutes.

It may carry the specification's target footprint, `?APRS?V34.02,-117.15,0200`: latitude and longitude in degrees (the `V` stands for a space and may be left out; a west or south value has its minus) and the radius in miles. Then you answer only when your position is inside the circle, and a footprint that does not read is not answered.

The general query `?IGATE?` asks the iGates for their capabilities. It is answered only while your iGate puts what the radios hear on APRS-IS: **Send what I hear** ticked, logged in and verified ([Internet (APRS-IS)](igate.md#answering-igate)).

The answer to `?IGATE?` is one packet, `<IGATE,MSG_CNT=0,LOC_CNT=3,UPL_CNT=812`: no message sent from the internet to the radio (the iGate is receive only), the stations heard direct in the last hour on the radios that may carry a path, Packet and LoRa and the packets put on APRS-IS since NeoAPRS started. It is taken as `?APRS?` is: a packet and not the text of a message, after a random wait of 0 to 120 seconds, not again for 10 minutes (its own 10 minutes, apart from those of `?APRS?`), with the same footprint.

The general query `?WX?` (asking the weather stations for a weather report) is recognised and never answered: NeoAPRS has no weather report of its own to send, and a station that has nothing relevant need not answer. The log notes it at the debug level and the packet is an ordinary packet in the packet log.

A request for local info is not a query to you; if you keep objects in a category, NeoAPRS answers it ([Objects](objects.md#objects-sent-only-when-asked)).

- The answers are not retried and not sent while the radio they go back on is not connected (the log says so). They have no message id.
- The same query from the same station within 30 seconds (copies of one transmission by different digipeaters, an impatient asker) is answered once.
- A query that cannot be answered, because the settings make no frame, is told in the log.
- Try the queries live with a station that can ask, such as `?APRSP` from another radio or from the message form of aprs.fi.

## The fill-in digipeater

The digipeater is off until you tick its **Enable** in the Settings tab, group Digipeater (with an (i)): the radio's own `radio/<id>/digipeat`. It is a fill-in digipeater for a spot with poor coverage, where nearby stations cannot reach a digipeater of their own. There is nothing else to set.

Each packet radio on VHF or UHF that is on and can send has its own Enable and its own counts; with several radios on, each is in a box named after its radio. A radio repeats only what it heard, on itself. A packet radio on HF, a Mercury or a LoRa radio repeats nothing as a fill-in; a packet reaches one from another radio only through a [pair](#passing-a-packet-between-two-radios).

When it is on, NeoAPRS sends a packet that radio heard again, once, when the first digipeater of the packet's path that is not yet marked as used is:

- `WIDE1-1`. Your call, marked as used, takes its place: `OH2XYZ>APRS,WIDE1-1,WIDE2-1` goes out as `OH2XYZ>APRS,OH2GBA*,WIDE2-1`.
- your own call with your SSID (a station routing through you on purpose). That hop is marked as used where it stands.

Nothing else is repeated:

- not a path whose first unused hop is anything else (`WIDE2-1`, `WIDE2-2` and the like are for the digipeaters on a high site);
- not a packet from your own call, or one that already shows your call as used;
- not a duplicate: the same source, destination (its SSID does not count) and information field heard or sent in the last 30 seconds, whatever the path;
- not a packet whose path has `TCPIP` or `TCPXX` (it came from the internet). `NOGATE` and `RFONLY` ask iGates only and are repeated. A third-party packet (`}`, which an iGate sends to put a message from the internet on the air) is repeated like any other: only its own path counts.

The frame is the one that was heard, byte for byte, with only the path changed. It goes through the same checks as every transmission: nothing at all while no call is set or the radio is not usable. A fill-in is of use only at once, so it does not wait for the 10 seconds between your scheduled frames. At most 4 digipeated frames go out in any 10 seconds, and the rest are dropped.

A KISS TNC still waits for a free channel by its own rules, a random delay set by its PERSIST and SLOTTIME, before it sends what NeoAPRS hands it. So the repeat comes a moment after the original, not at once as from a digipeater built into a TNC.

Each one is a line in the log (`digipeated OH2XYZ>APRS: the path WIDE1-1,WIDE2-1 is sent as OH2GBA*,WIDE2-1`) and is in the Packets tab as a packet with direction `out`. The radio status of the Settings tab says "digipeated N" once N is more than 0.

## Passing a packet between two radios

Two radios of the station that both send, and are both real radios or both Dummy radios, can be set as a **pair** in the Settings tab, group Digipeater: each pair has its own box, named after its two radios, with an **Enable** and, once it is ticked, the **Call** of the pair. A station with three radios has three pairs, one with four has six. The pair is off until you tick it. The (i) beside the box's title opens a short explanation with pictures, with the pair's own call and radios.

The Call is your call with an SSID of its own, `OH2GBA-12`. On Enable NeoAPRS takes the highest SSID from 15 down that is neither your station's nor another pair's, and the list of the Call offers only the free ones. You tell the call yourself to the stations that want to reach the other radio. A packet whose path does not name the call is not passed.

**What is passed.** A packet a radio of the pair heard goes out once on the other radio, both ways, when the first hop of its path that is not yet marked as used is the pair's call exactly. The frame is the one that was heard, byte for byte, with only the path changed: the pair's call is marked as used where it stands and the rest of the path is left as it was. Nothing crosses without the call: a `WIDE1-1` or `WIDE2-2` path alone, your station's call and another SSID of yours are not requests. It is one crossing: a packet that shows the pair's call as used is not passed again.

**What is never passed.**

- a packet from your own call or from a pair's call;
- a packet that has `TCPIP` or `TCPXX` in its path, or is a third-party packet (it came from the internet);
- a duplicate: the same source, destination and information field heard or sent on the other radio in the last 30 seconds;
- a message, an ack or a query to your station or to a pair's call, and a query to all stations (an information field that starts with `?`);
- a frame too long for the radio it goes out on: it is dropped and counted, never cut.

A radio that is not connected, not enabled or ticked RX only takes nothing. A pair whose radios no longer fit (one of them only receives) passes nothing and keeps its settings.

**The limits of the radio it goes out on.**

- A packet radio on VHF or UHF takes at most 4 frames sent again in any 10 seconds, the fill-in's frames and the pair's together; the rest are dropped.
- A radio that sends slowly, an HF radio or a LoRa radio, takes from the pairs at most 4 frames in any 5 minutes. Other packets (positions, status, objects, bulletins, telemetry) take at most 2 of the 4, so that messages and acks always keep the other 2; from one station at most 2 messages in those 5 minutes (its acks do not count in its 2). A packet other than a message or an ack goes at most once in 30 minutes for a station. What is over a limit is dropped, not kept for later.
- A directed query (`?APRSP` to one station) is not passed onto a radio that carries no path, because its answer goes back without a path and could not cross: HF is one. A query to all stations is passed nowhere.
- A slow radio is handed one frame at a time: a frame passed while the radio is keyed or the channel is busy, or within 3.8 seconds of the previous frame handed to it, waits for it, one frame for each radio, and is sent when the radio is free if that is within 30 seconds of when the packet was heard; else it is dropped.

**Messages and acks.** An ack of a message that went across comes back across once by itself, when it is heard on the radio the message went out on within 10 minutes. It goes back with the hops it has already been through and the pair's call marked as used; its unused hops are dropped (a Kenwood's `WIDE1-1,WIDE2-1` ack heard direct goes back as `OH2GBA-12*`).

**An answer goes back the way its message came.** This is the one case where the pair changes more of the path than its own call. When the pair passes a message, an ack or a rej from a radio that carries no path (HF) onto one that does, to a station whose packet the pair passed the other way in the last 10 minutes, and the path after the pair's call is empty or only `WIDE1-1`, `WIDE2-1` and the like, those hops are replaced by the digipeaters the station's packet came by, in reverse.

A message of OH2DPN that came `OH2RDK-7,OH2RCH-2*,OH2GBA-12` is answered on 40 m by `OH2GBA-12,WIDE2-1`, and that answer goes out on 2 m as `OH2GBA-12*,OH2RCH-2,OH2RDK-7`. `RFONLY` and `NOGATE` stay after them. A path that names a call after the pair's is sent as it is. A second copy of the same message, ack or rej, a retry, goes as its sender wrote it, and the copies after it take turns, so a way that does not get through costs one try.

A radio that carries no path, HF, sends a message or an ack of ours to a station it heard through a gateway back the way the station's latest packet there came: the gateway's call, then the digipeaters before it in reverse order (`OH2GBA-12,OH2RCH-2,OH2RDK-7`). From a hop that names no digipeater (a `WIDE1` marked used, a call without an SSID) on, `WIDE2-1` stands for the rest. A message, or an answer to a station marked Radio only, too long for that path goes whole by the gateway's call and `WIDE2-1`. A station heard direct gets none.

A path you set for the station on that radio in its Route is used instead ([what to type](messages.md#the-radio-of-a-message)). Beacons, objects and the status on HF stay without a path. What is Radio only (a station marked Radio only, an answer to a query, Ask around, Local info) gets `RFONLY`, after the path where there is one and alone where there is none.

**Counts.** The radio status of the Settings tab, in each pair's box, says how many frames were passed and how long ago the latest went, and behind the arrow how many went each way, how many were held back by a limit and how many were too long. A passed frame is in the Packets tab as a packet of the radio it went out on, direction `out`, with the pair's call marked as used in its path, and a line of the log (`passed OH2XYZ>APRS from <radio> to <radio>: the path OH2GBA-12,WIDE1-1 is sent as OH2GBA-12*,WIDE1-1`).

**What to tell a sender.** To have OH2GBA pass your packet between 2 m and 40 m, put **OH2GBA-12** in your path: `OH2GBA-12` if you reach OH2GBA direct, `WIDE1-1,OH2GBA-12` if you need a digipeater first. Your packet goes out once on the other band, with OH2GBA-12 marked as used.

- Messages and acks go each time, up to four frames in five minutes onto 40 m, two messages of them yours.
- A position, status or object goes onto 40 m at most once in 30 minutes, and at most two of the four frames are of that kind.
- A query to a station is not passed onto 40 m, and a query to all stations is not passed.
- A packet too long for 40 m (about 90 characters after the path) is not sent.
- To reply, put the same call in your path. A WIDE path alone is never passed across.
- A reply from 40 m that names the call alone, or with `WIDE2-1`, goes out on 2 m through the digipeaters your packet came by, in reverse, for 10 minutes after the pair passed your packet; a retry of it goes as it was sent, and the copies after it take turns.
- A sender who wants two crossings in a row names both pair calls in turn; a reply from a NeoAPRS on a radio that carries no path comes back across both.

The words 2 m, 40 m and the call are the example; the call is the one you set in the pair's box, and you tell it to the stations yourself.
