# Objects and items of your own

An object is a marker on the map for something that is not a station: a repeater, a meeting point, an event. Other stations see it as long as you send it. The (i) in the head of **Add an object** shows this with a picture.

The Objects tab has three group boxes, one under the other, the tab scrolling as a whole:

| Box | Holds |
|---|---|
| **Add an object** | The form. With no object selected it adds one; with one selected it is **Edit NAME** and changes it. |
| **My objects** | The list, oldest first, with a count. The category is the tag at the right of a row. |
| **Local info** | Asks other stations for their objects ([below](#asking-for-local-info)). |

- An **object** has a name of 1 to 9 characters and a time stamp.
- An **item** has a name of 3 to 9 characters and no time stamp. The tab does not make new items; an existing item is listed, can be changed and killed, and is sent as before.
- Objects of other stations that you hear are stations of their own on the map, named by the object, with "reported by CALL" after its kind. A copy of one of yours that comes back is none of them ([below](#heard-back-and-taken-over)).

## Making one

The form is the first box. A new object starts with no place: a pin shows, and the map moves to it, only when you click the map, type a place or pick the locator. The last row is **Send on** and the main button (**Add**), with "N left" for the comment at its right end.

| Field | Rule |
|---|---|
| **Name** | Printable ASCII, case-sensitive, none of `!`, `_`, `|`, `~`, no blank at either end. Not your own call, not the name of a station you know. Read-only while changing an object. Adding a name that exists changes that object. |
| **Symbol** | As in the My station tab: a click opens the picker. A new object has the repeater symbol. |
| **Location** | As in the My station tab ([beacon.md](beacon.md#the-location)): **Choose on map** (**Cancel** while the map waits), the place as text, latitude, longitude and locator behind a click on the place (open by itself when a coordinate is wrong). |
| **Comment** | 43 characters, 36 behind a course and speed. Printable ASCII, no `|` or `~`. |
| **Moving** | Closed heading with **Course** (0 to 359 deg) and **Speed** (0 to 1850 km/h): each, both or neither. Open when the object already has one. Empty: the object does not move. Up and Down step by 1, with Shift by 10; the course goes round at 360, the speed stops at 0 and at the most. |
| **Advanced** | Closed heading; open by itself when the object has a category or the tick. Holds **Category** and **Send only when asked**. |
| **Send on** | Only while several radios that can send are on: each radio by name and, last, **All radios**. Kept with the object and applied by the main button, which stands right after the list. A new object starts with the radios of the one saved last ([radio.md](radio.md#what-goes-on-which-radio)). |

- **Category** offers the kinds in plain words (2 m repeater, 70 cm repeater, fuel station, food, hospital, ham radio club and more), **None** first (offers nothing; it also clears **Send only when asked**) and **Other…** last. **Other…** shows **Code**: 1 to 8 letters and digits, written in capitals, not `INFO` or `NEXT`. On the air goes the standard code of the kind (`RP70`, `FOOD`), so other programs find it too.
- **Send only when asked** shows once there is a category. Off: the object is sent on the schedule. On: it is kept and shown, and sent only to a station that asks ([below](#objects-sent-only-when-asked)). Its (i) has a picture.
- Name, comment, course, speed, category and code each have an (i) with one line; **Symbol** has its (i) with a picture, as in the My station tab.
- An object kept on some radios but not all shows them as one entry, "Packet and LoRa", until you pick another. One none of whose radios is on shows no radio, and its row says "waiting" until you pick one or its radio is on again.
- A field with something wrong is orange and says what. The main button waits until there is a name and a place and nothing is wrong; without a place its hover says "Choose a place first". While the station is **RX only** it is off, except when you change a paused object.
- At most 50 objects and items at once. Nothing is made while the call is not set.

**Esc** gives up the form: it leaves the selected row, drops unsaved changes and empties the form (name, place, symbol back to the repeater, comment, Moving, Advanced); the place pin leaves the map. It works inside a field, and while the map waits for a click it ends that first. There is no Cancel button: a tap on a row loads that object and drops unsaved input; a tap on the row being changed gives the blank form back.

**Changing one.** Click its row (or Enter or Space on it): the row is highlighted, the object is selected on the map (its card opens and the map goes to it; on a phone the tab stays; the map has it when you go there) and the form has it, scrolled into sight. Ctrl (Cmd on a Mac) adds its card to the open ones. The main button reads **Save**. Once the daemon has the changed object the selection is let go and the form is clear. **Esc**, or a click on the row again, leaves the selection. An object whose kill is going out cannot be selected.

**In the list** each row shows the symbol, name, "object" or "item", the comment, and a state line:

| State line | Meaning |
|---|---|
| "sent 3 times, next in 12 min" | Count and next send. "not sent yet", "sent once" also. |
| "sent 3 times, waiting" | The next send is more than 5 s past because the radio or call is not ready. |
| "killing, sent once" | The kill is going out. |
| "paused" | You paused it. |
| "sent only when asked" | Never sent on the schedule. |

With several radios on, a row has the tags of the radios it goes out on (first two, then "+n"). The x kills the object and asks twice (the second press after "sure?"). **Pause** beside it stops sending without killing: the object stays in the list and on the map, dimmed, and other stations keep it until it fades from their maps. **Resume** sends it again at once and restarts the schedule; a change made while paused goes out then. Killing a paused object still sends the kill.

**On the map** an object of yours has a dashed ring and a marker you can drag; where you drop it is its new place, all else unchanged. It never times out. Its card has **Edit** (opens the tab with the object selected) and **Kill** (asks again with "Really kill?") in place of Message and Forget, and none of a station's fields.

## The packet

From your call to `APZNEO`, by the path of each radio it goes on ([radio.md](radio.md#the-path)); an object has no path of its own. The information field is `;`, the name padded with blanks to nine characters, `*` for a live object, the time stamp, the position, the course and speed when it has them, and the comment.

- The time stamp is day, hour and minute of the moment of sending, in UTC with a `z`. Each copy carries its own.
- The position is uncompressed, rounded to the hundredth of a minute.
- The course is `CSE/SPD`: three digits of degrees (360 is north, 000 is none) and three of knots.

An object at 2345 zulu on the 9th, heading 88 degrees at 36 knots:

```
OH2GBA>APZNEO,WIDE1-1,WIDE2-1:;LEADER   *092345z4903.50N/07201.75W>088/036
```

An item (`)`, the name, `!`, no time stamp; the Hurricane Brenda symbol `\@`):

```
OH2GBA>APZNEO,WIDE1-1,WIDE2-1:)BRENDA!4903.50N\07201.75W@088/036
```

A killed object or item is the same packet with `_` where the `*` or the `!` was: `;LEADER   _092345z4903.50N/07201.75W>088/036`. The specification's table lists a `-` before the name for a killed object; no program on the air reads it. NeoAPRS kills with the `_`, as every APRS program does.

## When it is sent

The schedule is the decay of the specification's "Packet Timing": a new or changed object goes out at once, then after 1, 2, 4, 8 minutes and so on, never more than the net cycle time of its path apart, until it is changed (the decay starts again) or killed. On a Mercury radio, a LoRa radio and a Packet radio on HF the long interval is 30 minutes in place of the net cycle time (the radio's beacon floor): 0, 1, 3, 7, 15, 31, 61, then every 30. On two such radios the pace is kept on both.

The net cycle time follows the number of digipeaters of the path:

| digipeaters | net cycle time |
|---|---|
| none or one | 10 minutes |
| two (`WIDE2-2` is two, and so is `WIDE1-1,WIDE2-1`) | 20 minutes |
| three or more | 30 minutes |

A `WIDEn-N` counts the N hops it has left. `RFONLY`, `NOGATE` and the markers of the internet count none.

| Path | Minutes after the first send |
|---|---|
| `WIDE1-1,WIDE2-1` or `WIDE2-2` (a Packet radio's Default) | 0, 1, 3, 7, 15, 31, then every 20 (51, 71 ...) |
| `WIDE2-1` | 0, 1, 3, 7, 15, 25, then every 10 |
| `WIDE3-3` | 0, 1, 3, 7, 15, 31, 61, then every 30 |

On a Mercury radio, a LoRa radio and Packet on HF the Default path is `WIDE1-1`, one hop. An object on several radios keeps the rate of the longest path among them, the same on each.

- No packet of one object goes out less than a minute after the one before it, a change included; a change asked for sooner waits.
- At most one packet of yours of this kind (an object or a bulletin) goes out every 10 seconds on each radio, whatever is due. A restart with many objects, or a radio that comes back, sends no burst. An object on two radios may go out on one a few seconds after the other. Each timed send also has the radio's random pause ([beacon.md](beacon.md#the-random-pause)).
- A **kill** is sent three times (at once, a minute later, three minutes after the kill), then the object is forgotten: removed from the database and the list. It leaves the map as soon as it is killed. The kill goes on every radio the object went out on, also one that carried it while its own radio was off. An object that was never sent, or is **Send only when asked**, is removed at once.

## The call and the radio

Nothing is made or sent while the call is not set (the log says once `no object sent: set your call first`). Nothing is sent on a radio while it is not usable: not connected, silent, not yet confirmed, or settling after KISS ON.

What is due then is not skipped and not made up. The log says once for the outage `the object is due and the radio is silent: it goes out when the radio is back`. The first moment the radio is usable one packet goes out for each object that was due, however many intervals went by, and the schedule goes on from there. A frame that cannot be made is logged once, `the object NAME cannot be sent: REASON (it waits)`, and waits.

Before you leave objects on the air, make one and look for it on aprs.fi or on another station's screen.

## Objects sent only when asked

For objects not worth a place on the air all the time (pubs, petrol stations, repeaters round the town): give them a **category** and tick **Send only when asked**. This is the local info of APRSISCE/32 and YAAC. A station asks with a message to the addressee `QRU` (not to your call).

- An object with a category but not ticked is sent on the schedule and also given to a station that asks.
- A ticked object is never sent on the schedule: nothing goes out when you make or change it.
- A paused object is given to nobody. `?APRSO` also gives your live objects.
- Every station that keeps objects in a category answers, if in range. The older spelling with `?` before the word (`?INFO`, `?POST 20000`) and small letters are understood too.

| The message | The answer |
|---|---|
| `INFO` (or `?`) | A message to the asker with the categories you have near it and the count of each: `de OH2GBA-10:FOOD(3) FUEL(1) Max 5@50km`. The last part is the most objects sent and the distance. A long list is two messages, the first ending in `+`; what does not fit is left out. |
| `FOOD` | The objects of that category, nearest first, at most 5, as object packets 10 seconds apart, then `Sent 3 FOOD Objects Max 5@50km de OH2GBA-10`. When more are near: `Sent 5 of 12 FOOD Objects, NEXT for more. de OH2GBA-10`. |
| `NEXT` | The following objects of the category that station asked for last (kept for an hour). |
| `INFO 250`, `FOOD 250` | The same within 250 km instead of 50 km. |

- "Near" is the distance from the asker's last heard position to the object. A station whose position you do not know is offered every object. Nothing near the asker: no answer.
- Answers go back on the radio the request came in on, by the path of the asker with `RFONLY` added: iGates keep them off the internet, they are not retried and have no message id. A request is a broadcast and is never acked, also when it carries an id.
- Only a request heard on the radio is answered, not one from the internet. Nothing is sent while that radio is not connected or the call is not set.
- The same request from the same station within 30 seconds is answered once. The first answer waits about 5 seconds so the digipeaters have finished repeating the request.
- A request for local info is not kept in Messages. While you have no object with a category it is a message to another station like any, and is kept as one you overheard.
- The 50-object limit includes these.

## Asking for local info

**Local info** asks the stations round you for their objects: repeaters, events and places. The (i) in its head shows asking with a picture; the distance field has an (i) too.

- **Ask** sends `INFO` with the distance in km of the field (1 to 20000; starts at the map radius; empty: the stations' own, usually 50 km). Each station that answers is listed with its categories in plain words and the number of objects in each. A press on a category asks for it; its hover shows the name with the code. The answers of the stations show here only, not in Messages.
- The objects arrive as ordinary objects on the map and in the Stations tab, with the tag **Local info** (its hover names the server).
- The request is one message, sent once by radio only (`RFONLY` after the path), with no id, never kept as a message of yours, never repeated. It goes by each radio's path ([radio.md](radio.md#the-path)); there is no tick for `RFONLY`.
- **Send on:** the distance, the list of radios and **Ask** are one row, as **Ask around** in the Nearby tab. The list shows while several radios that can send are on: each radio by name and, last, **All radios**; a pick is kept at once. The request goes once on every chosen radio that is connected. The status row, headed **Asked**, then begins with the names of the radios.
- A station that answers has the tag of the radio it answered on while several radios are on. A press on one of its categories, and **Ask again**, go on that radio.
- Nothing is sent while the station is **RX only**, the call is not set or no chosen radio is connected. Per radio the same request goes once a minute and any two requests 10 seconds apart; a request waits for every radio it goes on. The button is off and its hover or the status row (**Not sent**) says why, such as "Next request in 40 s".
- Status row: "HH:MM · waiting for answers…" for the first minute, then "HH:MM · 2 servers answered" or "HH:MM · no answer". A fold under it shows "Last request: INFO 50". "no answer" means no station has anything within its range (50 km unless you named a distance), or none is in radio range.
- Under a station's categories its row says **sent 1 · 1 arrived** (how many objects its closing line says it sent, how many were heard; "1 arrived" when no closing line came). When fewer arrived, 30 seconds after that line the row is on a lime plate and **Ask again** repeats the same request (same waits as Ask). A request can lose an object to a collision with stations still repeating it. **in Stations** opens the Stations tab and flashes the first of them.
- Stations that answered are forgotten an hour after they answered.
- With the [Dummy packet radio](radio.md#the-dummy-packet-radio) the made-up club station Q1CLB answers (70 cm repeater and Food), so you can try it without a radio.

## Heard back, and taken over

A packet from your own call that comes back (a digipeater's copy of your object, an iGate's, the TNC's echo) is no report of an object. It only counts as proof that you are heard: it moves the time you were last heard. So there is never a second object of the same name.

Any station may take over reporting an object by sending it. When another station reports a live object with the name of one of yours, yours is dropped without a kill (the log says who took it over) and the map shows theirs. Another station's kill of the name does not end yours.

## Kept

Your objects are stored after every change and every packet. After a restart the objects are on the map at once and nothing is sent for the restart; a kill not yet sent is sent, a paused object stays paused, and the next packet is due when the schedule says. They are not in the station cache.
