# Repeating: the digipeater and the gateways

A walker in the valley below your house sends a position with a handheld, and no digipeater hears it. Your station on the hill does: with its digipeater on, it sends the packet again, and the network takes it from there. Or a friend on 40 m wants to reach a station on 2 m, and your station has both radios: with a gateway, a packet that names your gateway's call goes across.

The **Repeating** tab holds both. It comes after Packets, and it is there while a radio that is on may repeat or two of your radios can make a gateway. It has three groups, from the top:

- **Digipeater**: one row for each radio that may repeat;
- **Gateways**: the row that makes a gateway, and a box for each gateway you made;
- **Repeated and passed**: the list of every packet the digipeater or a gateway dealt with.

A choice applies as you make it, as in the Settings tab ([start.md](start.md#how-settings-apply)). While the station is RX only nothing is repeated or passed, and the status rows say so.

## The digipeater

The group **Digipeater** has a row for each radio that is on and may repeat, named after the radio. It is off until you choose.

- A Packet radio at 1200 baud (VHF or UHF) has the choice **Disabled**, **Fill-in** or **Wide**.
- A Mercury radio, a LoRa radio and Packet on HF have a tick. Ticked, the radio repeats as a [fill-in](#fill-in) does, at the slow pace of a shared channel ([below](#what-every-digipeater-does)). A radio that was set to Wide before is Fill-in, its tick ticked.

The (i) in the group's title says what Fill-in and Wide repeat, with a picture.

Under the row of a radio whose digipeater is on is its status: "None repeated yet", or how many packets it repeated and when the last went ("12 packets repeated · last 3 min ago"). Behind its arrow is how many frames were held back.

A radio repeats only what it heard, on itself. To carry a packet from one radio to another, make a [gateway](#gateways).

### Fill-in

A fill-in digipeater is for a spot with poor coverage, where nearby stations cannot reach a digipeater of their own: a valley, a town behind a hill. Leave it Disabled where the stations round you are heard well.

It repeats a packet once when the first hop of its path that is not yet marked as used is:

- `WIDE1-1`. Your call, marked as used, takes its place (your call is Q2HOME on this page, a made-up one): `OH2XYZ>APRS,WIDE1-1,WIDE2-1` goes out as `OH2XYZ>APRS,Q2HOME*,WIDE2-1`, and a wide-area digipeater takes the `WIDE2-1` that is left;
- your own call with your SSID, from a station that routes through you on purpose. That hop is marked as used where it stands.

On a Packet radio at 1200 baud the fill-in waits 5 seconds first. When another digipeater repeats the packet in those seconds, yours stays quiet: it fills in only where no other digipeater did.

### Wide

**Wide**, on a Packet radio at 1200 baud only, is for a station on a high site that many stations hear. It repeats what a fill-in repeats, and also the hops of the wide-area network: `WIDE2-1`, `WIDE2-2`, `WIDE3-3` and the like. It repeats at once.

- `WIDE2-2` goes out as `Q2HOME*,WIDE2-1`: your call goes before the hop, which has one hop left.
- `WIDE2-1`, the last hop, goes out as `Q2HOME*`.
- A path that asks for more than 3 hops (`WIDE4-4`, `WIDE7-7`), or more hops left than it asked for (`WIDE2-3`), is sent on once with your call in its place and goes no further.

`TRACE`, `RELAY` and a `WIDE` without its numbers are not answered. A path already holds at most 8 digipeaters: where your call would be the ninth, the hop is counted down without it.

A wide digipeater in the wrong place sends every packet over a wide area that it does not reach, so choosing **Wide** asks first: "Wide is meant for a station with a very good range: a high antenna and a wide view." **Keep Wide** sets Wide. **Back to Fill-in** sets Fill-in, and so do Esc and a click beside the window. Nothing changes before you answer.

### What every digipeater does

- The frame is the one that was heard, byte for byte, with only the path changed.
- Your own packets, and a packet that already shows your call as used, are never repeated. The rest is held to the list of [what is not sent on](#what-is-not-sent-on).
- A Packet radio at 1200 baud sends at most 4 repeated frames in any 10 seconds. A KISS TNC still waits for a free channel by its own rules before it sends, so a repeat comes a moment after the original.
- On a Mercury radio, a LoRa radio and Packet on HF every station on the frequency hears every frame, and a frame holds the channel for seconds, so two digipeaters that heard one packet would send at once. A repeat there waits a random 4 to 27 seconds, and stays unsent when another station's copy is heard meanwhile. The radio sends at most 4 frames for other stations in any 5 minutes, its repeats and its gateways' together, at most 2 of them repeats. A packet from the Internet, a message to your station and a query are not repeated there, and neither is a frame too long for the radio.

Each repeat is in the list [below](#repeated-and-passed), in the Packets tab as a packet of that radio with direction `out`, and a line in the log (`digipeated OH2XYZ>APRS: the path WIDE1-1,WIDE2-1 is sent as Q2HOME*,WIDE2-1`).

## Gateways

A gateway passes a packet from one of your radios to another, once, and only when the packet's path names the gateway's call. It is no digipeater: a `WIDE1-1` or `WIDE2-2` path alone never crosses. The sender asks for the gateway on purpose.

Say your station Q2HOME has a Packet radio on 2 m and a Mercury radio on 40 m, and its gateway between them has the call Q2HOME-12. A station on 2 m that wants its packet on 40 m puts **Q2HOME-12** in its path: `Q2HOME-12` when it reaches you direct, `WIDE1-1,Q2HOME-12` when it needs a digipeater first. The packet goes out once on 40 m, with Q2HOME-12 marked as used. It works both ways.

### Making a gateway

The group **Gateways** starts with one row: **First radio**, **Second radio** and **Add**. The second list leaves out the first radio and each radio that already makes a gateway with it; Add is off until both are chosen. Two radios make a gateway when both send and both are real radios or both Dummy radios.

Add makes the gateway, and its box comes under the row. The box is named after its two radios ("Packet and Mercury"), with its (i) and a trash can, which removes the gateway at once, without a question. The (i) shows with pictures that a packet addressed to the gateway's call crosses and one that is not stays on its radio. The box has:

- **Call**: your call with an SSID of its own. NeoAPRS takes the highest SSID from 15 down that is neither your station's nor another gateway's, and the list offers only the free ones. A gateway you remove and add again keeps its call.
- **Path for a sender**: the call to tell the stations that want to reach the other radio. You tell it yourself.
- Its status: how many frames were passed and how long ago the latest went, and behind the arrow how many went each way, how many were held back by a limit and how many were too long.

A gateway one of whose radios is off or only receives passes nothing, and keeps its call.

### What is passed

A packet a radio of the gateway heard goes out once on the other radio when the first hop of its path that is not yet marked as used is the gateway's call exactly. The frame is the one that was heard, byte for byte: the gateway's call is marked as used where it stands and the rest of the path is left as it was. Your station's call and your other SSIDs are not requests. A packet that shows the gateway's call as used is not passed again.

Never passed:

- a packet from your own call or from a gateway's call;
- a packet from the Internet: `TCPIP` or `TCPXX` in its path, or a third-party packet;
- a message, an ack or a query to your station or to a gateway's call, and a query to all stations (an information field that starts with `?`);
- a frame too long for the radio it goes out on: it is not sent and is counted, never cut;
- what the list of [what is not sent on](#what-is-not-sent-on) holds back.

### The limits of the radio it goes out on

- A Packet radio on VHF or UHF takes at most 4 frames sent again in any 10 seconds, its digipeater's and the gateways' together.
- A radio that sends slowly, a Mercury radio, a Packet radio on HF or a LoRa radio, takes at most 4 frames for other stations in any 5 minutes. Positions, status, objects, bulletins and telemetry take at most 2 of the 4, so that messages and acks always keep the other 2; from one station at most 2 messages in those 5 minutes (its acks do not count in its 2). A packet other than a message or an ack goes at most once in 30 minutes for a station. What is over a limit is not sent, and not kept for later.
- A directed query (`?APRSP` to one station) is not passed onto a radio that carries no path, because its answer could not come back across: Mercury is one.
- A slow radio is handed one frame at a time. A frame passed while the radio is keyed or the channel is busy, or within 3.8 seconds of the frame before, waits for it, one frame for each radio, and goes when the radio is free if that is within 30 seconds of when the packet was heard.

### Messages and their answers

An ack of a message that went across comes back across once by itself, when it is heard on the radio the message went out on within 10 minutes. It goes back with the hops it has already been through and the gateway's call marked as used; its unused hops are dropped (a Kenwood's `WIDE1-1,WIDE2-1` ack heard direct goes back as `Q2HOME-12*`).

An answer goes back the way its message came. When the gateway passes a message, an ack or a reject from a radio that carries no path (Mercury) onto one that does, to a station whose packet it passed the other way in the last 10 minutes, and the path after the gateway's call is empty or only `WIDE1-1`, `WIDE2-1` and the like, those hops are replaced by the digipeaters the station's packet came by, in reverse.

A message of OH2DPN that came `OH2RDK-7,OH2RCH-2*,Q2HOME-12` is answered on 40 m by `Q2HOME-12,WIDE2-1`, and that answer goes out on 2 m as `Q2HOME-12*,OH2RCH-2,OH2RDK-7`. `RFONLY` and `NOGATE` stay after them. A path that names a call after the gateway's is sent as it is. A second copy of the same message, a retry, goes as its sender wrote it, and the copies after it take turns, so a way that does not get through costs one try.

Your own messages on a radio that carries no path go back the same way to a station heard there through a gateway: the gateway's call, then the digipeaters before it in reverse order (`Q2HOME-12,OH2RCH-2,OH2RDK-7`). From a hop that names no digipeater (a `WIDE1` marked used, a call without an SSID) on, `WIDE2-1` stands for the rest. A message, or an answer to a station marked Radio only, too long for that path goes by the gateway's call and `WIDE2-1`. A station heard direct gets none.

A path you set for the station on that radio in its Path box is used instead ([what to type](messages.md#the-radio-of-a-message)). Beacons, objects and the status on Mercury stay without a path. What is Radio only gets `RFONLY`, after the path where there is one and alone where there is none.

Each frame passed is in the list [below](#repeated-and-passed), in the Packets tab as a packet of the radio it went out on, direction `out`, and a line in the log (`passed OH2XYZ>APRS by the gateway Q2HOME-12 from Packet to Mercury: the path Q2HOME-12,WIDE1-1 is sent as Q2HOME-12*,WIDE1-1`).

### What to tell a sender

To have Q2HOME pass your packet between 2 m and 40 m, put **Q2HOME-12** in your path: `Q2HOME-12` if you reach Q2HOME direct, `WIDE1-1,Q2HOME-12` if you need a digipeater first.

- Messages and acks go each time, up to four frames in five minutes onto 40 m, two messages of them yours.
- A position, a status or an object goes onto 40 m at most once in 30 minutes, and at most two of the four frames are of that kind.
- A query to a station is not passed onto 40 m, and a query to all stations is not passed.
- A packet too long for 40 m (about 90 characters after the path) is not sent.
- To reply, put the same call in your path. A WIDE path alone is never passed across.
- A reply from 40 m that names the call alone, or with `WIDE2-1`, goes out on 2 m through the digipeaters your packet came by, in reverse, for 10 minutes after the gateway passed your packet.
- A sender who wants two crossings in a row names both gateway calls in turn.

## What is not sent on

The digipeater and the gateways share one list, so that no station fills a channel through your station, whatever it sends. It is counted for each radio a packet goes out on and for each station, and it starts empty when NeoAPRS starts. Not sent on:

- the same packet again within 30 seconds, whatever its path;
- a station's position within 2 minutes of its last one sent on by a Packet radio, within 5 minutes on a Mercury radio;
- the position of a station that has not moved 100 m: once in 15 minutes;
- a station's weather, status or telemetry, and an object or an item by its name: one of each in 15 minutes. An object or an item that is killed always goes;
- more from one station than its share: 10 packets at once, then one more every 30 seconds;
- a packet from the Internet.

Messages, acks, rejects and bulletins are under none of the time rules: they go through, with a share of their own three times as large. After a station's message went through, its next position goes through once, so that the one who got the message sees where it came from.

## Repeated and passed

The last group of the tab lists every packet the digipeater or a gateway dealt with, the newest first: what was repeated, what was passed, and what was left unsent with the reason. Its columns are **Time**, **Station**, **Kind**, **Radios** (the radio it was heard on and the one it went out on, with a gateway's call between them), **Path heard** and **Path sent**. A packet left unsent is in italics, with the reason in the place of the path sent ("Not sent on: its last position went on 1 min ago (2 min between positions)"). Where the list is narrow each packet is one block.

New rows wait while the pointer is over the list, so the row you read does not move. The group folds by the arrow in front of its name, as the Settings groups do.

**Repeated and passed** in the map's right-click menu puts the same list on the map as a card, which is moved and sized as the [Packets card](page.md#the-packets-card) is.

The log has a line for each packet left unsent, with the station, what it was and the reason: `not repeated on Packet: OH2XYZ's position: its last position went on 1 min ago (2 min between positions)`, `not passed by the gateway Q2HOME-12 from Packet to Mercury: ...`.
