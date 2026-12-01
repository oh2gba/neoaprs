# Objects and items of your own

An object is a marker you put on the map for something that is not a station: a repeater, a meeting point, an event. Everyone near you sees it, as long as you send it. The (i) at the top of the tab says so with a picture.

The Objects tab makes an object, shows it on the map as yours, changes it and kills it. NeoAPRS sends it on the air by a schedule of its own. The tab is three group boxes one under the other: **Add an object**, the form, always first (with no object selected it adds a new one, with one selected it is **Edit NAME** and changes that one; a click on a row scrolls up to it), **My objects**, the list, and **Local info** ([below](#asking-for-local-info)), last. An object's category is the tag at the right of its row.

- An **object** (chapter 11 of the specification) has a name of 1 to 9 characters and a time stamp.
- An **item** has a name of 3 to 9 characters and no time stamp. The tab no longer makes new ones (objects are recommended on RF; the specification advises against the item format on the air), but an item you made before is still listed, can be changed and killed, and is sent as before.

Objects of other stations that you hear are stations of their own on the map, named by the object and marked with who reported them. A copy of one of yours that comes back is none of them ([below](#heard-back-and-taken-over)).

## Making one

The form is at the bottom of the tab, under the list of your objects (oldest first, scrolled to the newest, so that it is next to the form), and it is there all the time. It is the box that every tab writes in; its fields scroll on a short screen, and on a phone the list keeps its own share of the screen and scrolls. With no row selected it makes a new object, and it starts with no place at all: the map stays where it is until you choose one. The line under the fields has, at the right, "N left" for the comment, a plain **Cancel** and the main button, **Add**.

**Esc** and **Cancel** give up what is in the form: they leave the selected row, if there is one, drop what you changed, and empty the form without saving (name, place, symbol back to the repeater, comment, Moving and Advanced), and the pin of the place on the map goes. Esc works from inside a field of the form too, and while the map waits for a click it ends that first. **Cancel** is there for a screen without a keyboard.

- **Name.** Printable ASCII, case-sensitive, none of `!`, `_`, `|` and `~`, no blank at either end. It is never your own call, and never the call of a station that was heard.
- **Symbol.** The picture and its name, as in the My station tab: a click on it opens the picker.
- **Location.** As in the My station tab and the setup guide ([beacon.md](beacon.md#the-location)): a plain **Choose on map** button and a click on the map (Cancel while the map waits), the place as text beside the button, and the latitude, longitude and locator behind a click on the place (closed until you click it, and open by itself when a coordinate is wrong). A new object has no place until you give one: the map shows a pin where it is, and moves to it, only when you click the map or type a place or pick the locator, never just because the tab opens.
- **Comment.** 43 characters, 36 behind a course and speed.
- **Moving.** A closed heading with the **course** in degrees and the **speed** in km/h: each, both or neither. It is open when the object you change already has a course or a speed; empty, the object does not move. In either field Up and Down step the value by one, with Shift by ten; the course goes round at 360, the speed stops at 0 and at its most.
- **Advanced.** A closed heading, as in the My station tab, with the rarely needed fields under it. It is open by itself when the object you change has a path of its own, a category, the tick or radios other than those a new object starts with, and closed for a new object.
  - **Send on.** Only while several radios that can send are on: a tick for each of them, by its name, the radios the object goes out on, kept with the object and applied by the main button. A new object is ticked as the one saved last ([radio.md](radio.md#what-goes-on-which-radio)); the last tick ticked is greyed. With one radio on the row is not there and the object goes on that radio, whatever is kept.
    - An object none of whose radios is on has no tick ticked and none greyed, and its row says "waiting" until you tick one or its radio is on again.
    - While only radios that carry no path (Mercury) are ticked, the Path row below is greyed in its place, its value kept.
    - In My objects each object has the tags of its radios beside its category while several radios are on.
  - **Path.** Empty is **Default**: each radio's own path (at its Default `WIDE2-2` on a Packet radio, `WIDE1-1` on a LoRa radio and on Packet on HF). The placeholder names it while the radios ticked share it, "Default (WIDE2-2)", and says **Default** alone while they go by different paths. Up to 8 digipeaters, or the word `DIRECT` for none at all. `RFONLY` or `NOGATE` in it keeps the iGates from putting it on the internet. The button beside it opens the [path builder](messages.md#the-path-builder), whose **Default** empties the field again.
  - **Category.** What kind of place the object is, to offer it to the stations that ask for local info ([below](#objects-sent-only-when-asked)). The choice has the usual kinds in plain words (2 m repeater, 70 cm repeater, fuel station, food, hospital, ham radio club and more), **None** first, which offers nothing, and **Other…** last, which shows a field **Code** for a word of your own: 1 to 8 letters and digits, written in capitals, and not `INFO` or `NEXT`. What goes on the air is the standard code of the kind (`RP70`, `FOOD`), so that other programs find it too.
  - **Send only when asked.** Shown once there is a category. Off: the object is sent on the schedule as always. On: it is kept and shown, and sent only to a station that asks for it.

Each field has a small **i** after it that says in one line what it is for.

A field with something wrong is orange and says what. The main button waits until there is a name and a place and nothing is wrong (without a place its hint says "Choose a place first"). Adding a name that is there changes that object. You can have at most 50 objects and items at once, and nothing is made while the call is not set.

**On the map** an object of yours has a dashed ring and a marker that you can drag. Where you drop it is its new place (the same as a change in the form, with everything else as it was). It never times out. Its card has **Edit** (the Objects tab opens with the object selected) and **Kill**, in place of Message and Forget, and none of a station's fields.

**Changing one.** Click its row, as you would a row of the Nearby tab: the row is highlighted, the object is selected on the map (its card opens and the map goes to it; on a phone the tab stays, the map has it when you go there), and the form under the list has it. The name stays, as it is the object's identity; the main button now reads **Save**. When the daemon has the changed object the selection is let go of and the form is clear for the next one. **Esc** and **Cancel** leave the selection. An object whose kill is going out cannot be selected.

**In the Objects tab** each object has an x that asks twice (the second press after "sure?") and kills it. A row says how often the object was sent and when it goes out next ("sent 3 times, next in 12 min"), "waiting" when that time has passed because the radio is away, "killing" for an object whose kill is going out, "paused" for one you paused, and "sent only when asked" for one that is never sent on the schedule. An object with a category shows it after its kind.

**Pause** beside the x stops sending an object without killing it: it stays in your list and on your map, dimmed, and other stations keep seeing it until it fades from their maps by itself. **Resume** in the same place sends it again at once and starts its schedule anew; a change made while it was paused goes out then, and killing a paused object still sends the kill.

## The packet

A packet from your call to `APZNEO`, by the object's path, else the path of each radio it goes on. The information field is the object's `;`, its name padded with blanks to nine characters, `*` for a live object, the time stamp, the position, the course and speed when it has them, and the comment.

- The time stamp is the day, hour and minute of the moment of sending, in UTC with a `z`. Each copy carries its own.
- The position is the uncompressed form rounded to the hundredth of a minute.
- The course is `CSE/SPD`: three digits of degrees (360 is north, 000 is none) and three of knots.

These are the specification's own examples. An object at 2345 hours zulu on the 9th, heading 88 degrees at 36 knots:

```
OH2GBA>APZNEO,WIDE1-1,WIDE2-1:;LEADER   *092345z4903.50N/07201.75W>088/036
```

An item (`)`, the name, `!`, no time stamp; the Hurricane Brenda symbol `\@`):

```
OH2GBA>APZNEO,WIDE1-1,WIDE2-1:)BRENDA!4903.50N\07201.75W@088/036
```

A killed object or item is the same packet with `_` where the `*` or the `!` was: `;LEADER   _092345z4903.50N/07201.75W>088/036`. The specification's table of data types lists a `-` in front of the name for a killed object, which no program on the air reads. Every APRS program kills with the `_`, and so does NeoAPRS.

## When it is sent

The schedule is the decay algorithm of the specification's "Packet Timing" (chapter 2): transmit a new packet once and n seconds later, double n each time, and when n reaches the net cycle time continue at that rate. A new or changed object goes out at once, then after 1, 2, 4, 8 minutes and so on, never more than the net cycle time of its path apart, and on a Mercury or LoRa radio every 30 minutes at most once the first sends are out (the radio's beacon floor; an object on an FM and a Mercury radio together keeps that pace on both), until it is changed (the decay starts again) or killed.

The net cycle time follows the number of digipeaters of the path (chapter 2, point 4):

| digipeaters | net cycle time |
|---|---|
| none or one | 10 minutes |
| two (`WIDE2-2` is two, and so is `WIDE1-1,WIDE2-1`) | 20 minutes |
| three or more | 30 minutes |

A `WIDEn-N` counts the N hops it has left. `RFONLY`, `NOGATE` and the markers of the internet count none.

So with `WIDE1-1,WIDE2-1` the packets go out at minute 0, 1, 3, 7, 15, 31 and then every 20 minutes (51, 71 ...). With `WIDE2-2`, a Packet radio's Default, they go at 0, 1, 3, 7, 15, 31 and then every 20 minutes (51, 71 ...), as with `WIDE1-1,WIDE2-1`. With `WIDE2-1` they go at 0, 1, 3, 7, 15, 25 and then every 10. With `WIDE3-3` they go at 0, 1, 3, 7, 15, 31, 61 and then every 30. On a Mercury radio a frame goes direct, without the path, so an object on one alone goes every 10 minutes; one on several radios keeps the rate of the longest path among them, the same on each.

- No packet of one object goes out less than a minute after the one before it, a change included. A change asked for sooner waits.
- At most one packet of yours of this kind (an object or a bulletin) goes out every 10 seconds on each radio, whatever is due. A restart with many objects, or a radio that comes back, sends no burst. An object on two radios may go out on one a few seconds after the other.
- A **kill** is sent three times (at once, a minute later and three minutes after the kill). Then the object is forgotten: removed from the database and from the list. It leaves the map as soon as it is killed. The kill goes on every radio the object went out on, also one that carried it while its own radio was off. An object that was never sent is removed at once and nothing is said of it.

## The call and the radio

Nothing is made or sent while the call is not set (the log says `no object sent: set your call first`, once). Nothing is sent on a radio while it is not usable: not connected, silent, not yet confirmed, or settling after KISS ON.

What is due then is not skipped and not made up. The log says once for the outage `the object is due and the radio is silent: it goes out when the radio is back`. The first moment the radio is usable one packet goes out for each object that was due, however many intervals went by, and the schedule goes on from there.

A frame that cannot be made, such as a beacon path of more than 8 digipeaters, is told once. The objects that have a path of their own are not held up by it.

The first transmission is not tried by NeoAPRS's tests: make an object, then look for it on aprs.fi or on another station's screen, before you leave objects on the air.

## Objects sent only when asked

Some objects are not worth a place on the air all the time: the pubs, the petrol stations, the repeaters round the town. Give them a **category** and tick **Send only when asked**, and NeoAPRS keeps them and sends them to a station that asks. This is the local info of APRSISCE/32 and YAAC. APRS calls it QRU, the Morse abbreviation for "have you anything for me?": a station asks with a message to the addressee `QRU` (not to your call).

An object that has a category but is not ticked is sent on the schedule as well, and is also given to a station that asks. An object that is ticked is never sent on the schedule: nothing goes out when you make or change it, and killing it removes it at once.

Every station that keeps objects in a category answers, if it is in range. The older APRSISCE spelling with a `?` before the word (`?INFO`, `?POST 20000`) and small letters are understood too.

| the message | the answer |
|---|---|
| `INFO` (or `?`) | a message to the asker with the categories you have near it and how many objects each has: `de OH2GBA-10:FOOD(3) FUEL(1) Max 5@50km`. The last part is the most objects it will send and the distance. A long list is two messages, the first ending in `+`; what does not fit is left out |
| `FOOD` | the objects of the group, the nearest first, at most 5, as object packets 10 seconds apart, and then a message `Sent 3 FOOD Objects Max 5@50km de OH2GBA-10`. When more are near: `Sent 5 of 12 FOOD Objects, NEXT for more. de OH2GBA-10` |
| `NEXT` | the following objects of the group that station asked for last (for an hour) |
| `INFO 250`, `FOOD 250` | the same within 250 km instead of 50 km |

"Near" is the distance from the asker's last position that you heard to the object. A station whose position you do not know is offered every object, since it asked you and so can hear you. A server with nothing near the asker does not answer.

- The answers go back on the radio the request came in on, by the path of the station that asked with `RFONLY` added, so that iGates keep them off the internet, are not retried and have no message id. A request is a broadcast and is **never acked**, also when it carries an id: an ack from your call would match nothing at the asker. Nothing is sent while that radio is not connected or the call is not set.
- Only a request heard on the radio is answered. One that came over the internet is not (the asker is not in your radio range).
- The same request from the same station within 30 seconds is answered once.
- A request for local info is not kept in Messages. While you have no object with a category it is a message to another station like any, and is kept as one you overheard. Your own server waits about 5 seconds before its first answer, so that the digipeaters have finished repeating the request.
- `?APRSO` also gives these objects. A paused object is given to nobody.
- You can have 50 objects and items at once, these among them.

## Asking for local info

The group box **Local info**, the last of this tab, asks the stations round you for their objects: repeaters, events and places. **Ask** sends `INFO`, with the distance in km of the field (it starts at the map radius); each station that answers is listed with its categories in plain words and the number of objects in each, and a press on one asks for it (the code is in its hover text). The objects arrive as ordinary objects on the map and in the Stations tab, with the tag **Local info**. The answers of the stations are shown here only, not in Messages.

- A request is one message, sent once by radio only (`RFONLY` after your message path), with no id. It is not kept as a message of yours and not sent again.
- **Send on.** While several radios that can send are on, **Send on** stands under Ask, the beacon's row of ticks, as in the Nearby tab's Ask around. The request goes once on every radio ticked that is connected, and on none while none is ticked. The status row then begins with the names of the radios the request went on.
- While several radios are on, a station that answers has the tag of the radio it answered on. A press on one of its categories, and **Ask again**, go on that radio.
- Under Send on, closed, is **Advanced**, as in Ask around: the **Path** the request goes by, one for every radio. An empty path is the path of messages to the station `QRU` on each radio (its own path if you gave it one, else the radio's), shown in the field while the radios ticked share it ("Default (WIDE2-2)"), else **Default**. Type the calls of the digipeaters, `OH2RDK-7,OH2RCH-2`, when your station reaches the others only through a fill-in digipeater that relays it when it is named; `DIRECT` is none.
- The request always goes with `RFONLY` after the path, so that the iGates keep it off the internet; there is no tick for it.
- The browser remembers both, apart from Ask around's; a wrong path keeps Ask off. While no ticked radio carries a path (Mercury) they are greyed, their values kept.
  - The button beside the path opens the [path builder](messages.md#the-path-builder).
- Nothing is sent while the station is **RX only**, your call is not set or no ticked radio is connected. One request goes on the air per minute on each radio, whatever it says: Ask waits for the minute of every radio the request goes on, and the daemon refuses another sooner (the status row says why).
- Under a station's categories its row says **sent 1 · 1 arrived**: how many objects its closing line says it sent and how many were heard. When fewer arrived, once 30 seconds have passed since that line, the row is on a lime plate and **Ask again** asks for the same once more (the same waits as Ask: the same request once a minute, any two ten seconds apart). A request can lose an object to a collision with the stations still repeating it. **in Stations** opens the Stations tab and flashes the first of them.
- A station with nothing within its range (50 km unless you named a distance) stays silent: "no answer" in the status row means that, or that none is in radio range.
- The stations that answered are forgotten an hour after they answered.
- With the [Dummy packet radio](radio.md#the-dummy-packet-radio) the made-up club station Q1CLB answers with local info (the categories 70 cm repeater and Food), so that you can try it without a radio.

## Heard back, and taken over

A packet from your own call that comes back (a digipeater's copy of your object, an iGate's, the TNC's echo) is no report of an object. It counts as proof that you are heard (it moves the time you were last heard) and nothing else. So there is never a second object of the same name.

The specification's "Replacement" is kept: any station may take over reporting an object by sending it, and the original station ceases to transmit it. When another station reports a live object with the name of one of yours, yours is dropped without a kill (the log says who took it over) and the map shows theirs. Another station's kill of the name does not end yours.

## Kept

Your objects are kept in the database after every change and every packet. A restart goes on where the schedule stopped: the objects are on the map at once, nothing is sent for the restart, a kill that was not sent yet is sent, a paused object stays paused, and the next packet is due when the schedule says. They are not in the station cache.
