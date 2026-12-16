# Repeating: the digipeater and the gateway

The **Repeating** tab comes after Packets. It is there while a radio that is on may repeat, or two of your radios can make a gateway. Groups, from the top:

- **Digipeater**: one row for each radio that is on and may repeat, named after the radio;
- **Gateway**: one row, **Radios**, that makes your station's gateway of two radios;
- **Repeated and passed**: the list of what the digipeater and the gateway dealt with.

A choice applies as you make it ([start.md](start.md#how-settings-apply)). While the station is RX only, or has no valid call, nothing is repeated or passed; with RX only a status row at the top reads "off" and "RX only: nothing is sent", with the link to the switch.

## The digipeater

A radio repeats only what it heard on itself, and only a packet whose path asks for it. It is off until you choose. To carry a packet from one radio to another, make a [gateway](#gateways).

- A Packet radio at 1200 baud has a list: **Disabled**, **Fill-in**, **Wide**.
- A Mercury radio, a LoRa radio and Packet on HF have a list of **Disabled** and **Enabled**. Enabled repeats as a [fill-in](#fill-in), at the slow pace of a shared channel ([below](#what-every-digipeater-does)). A Wide stored there works as Fill-in.

The (i) of the group shows with a picture how a packet is sent on.

### Fill-in

For a spot with poor coverage, where nearby stations cannot reach a digipeater of their own. A fill-in repeats a packet once when the first hop of its path that is not yet used is:

- `WIDE1-1`. Your call, marked used, takes its place (your call is Q2HOME here, a made-up one): `OH2XYZ>APRS,WIDE1-1,WIDE2-1` goes out as `OH2XYZ>APRS,Q2HOME*,WIDE2-1`;
- your own call with your SSID. The hop is marked used where it stands. On the two radios of your [gateway](#gateways) your call means across instead, and the digipeater leaves it to the gateway.

On a Packet radio at 1200 baud a fill-in waits 5 seconds first, and stays quiet when another digipeater repeats the packet in that time.

### Wide

**Wide** is for a station on a high site that many stations hear, and is offered on a Packet radio at 1200 baud only. It repeats what a fill-in repeats, and the hops of the wide-area network, `WIDE2-1`, `WIDE2-2`, `WIDE3-3` and the like, at once.

- `WIDE2-2` goes out as `Q2HOME*,WIDE2-1`; the last hop, `WIDE2-1`, as `Q2HOME*`.
- A path that asks for more than 3 hops (`WIDE4-4`, `WIDE7-7`), or has more hops left than it asked for (`WIDE2-3`), is sent on once with your call in its place and goes no further. The list says how many hops it asked for.
- `TRACE`, `RELAY` and a `WIDE` without its numbers are not answered.
- A path holds at most 8 digipeaters: where your call would be the ninth, the hop is counted down without it.

Choosing **Wide** asks first: "Wide is meant for a station with a very good range: a high antenna and a wide view." **Keep Wide** sets Wide. **Back to Fill-in** sets Fill-in. Esc and a click beside the window leave the choice as it was. Nothing changes before you answer.

### What every digipeater does

- The frame is the one heard, byte for byte, with only the path changed.
- Your own packets, and a packet that already shows your call as used, are never repeated. The rest is held to [what is not sent on](#what-is-not-sent-on). A Packet radio at 1200 baud also sends at most 4 repeated frames in any 10 seconds, with the gateway's.
- On a Mercury radio, a LoRa radio and Packet on HF, every station on the frequency hears every frame and a frame holds the channel for seconds. A repeat waits a random 4 to 27 seconds and stays unsent when another station's copy is heard meanwhile.
- Such a radio repeats at most 2 frames in any 5 minutes, within the 4 it sends for other stations together with the gateway ([the limits](#the-limits-of-the-radio-it-goes-out-on)). It repeats no packet from the Internet, no message to your station, no query, and no frame too long for the radio.

Each repeat is in the list [below](#repeated-and-passed), in the Packets tab as a packet of that radio with direction `out`, and a line in the log (`digipeated OH2XYZ>APRS: the path WIDE1-1,WIDE2-1 is sent as Q2HOME*,WIDE2-1`).

## Gateways

A gateway passes a packet from one of your radios to the other, once, when the packet's path names your station's call. It is no digipeater: `WIDE1-1` or `WIDE2-2` alone never crosses.

Q2HOME has a Packet radio on 2 m and a Mercury radio on 40 m, and the two are its gateway. A station on 2 m that wants its packet on 40 m puts **Q2HOME** in its path: `Q2HOME` when it reaches you direct, `WIDE1-1,Q2HOME` or `WIDE2-2,Q2HOME` when it needs digipeaters first. It works both ways: a Mercury station puts Q2HOME in the path of its Mercury radio.

The gateway has no call of its own: it is your station, by the call your beacon carries. Digipeaters on both sides learn your station from its beacon.

### Making the gateway

The group **Gateway** has one row, **Radios**, with two lists. Each starts with **None**, and the second leaves out the radio chosen in the first. The lists offer radios that are on and send: two real radios, or two Dummy radios. With a radio chosen in both lists the two are your station's gateway at once; **None** in either switches it off. A station has one gateway. A refusal shows under the row, and the lists go back to the gateway in force.

Making the gateway ticks the beacon's **Send on** for both radios ([beacon.md](beacon.md#the-beacon-on-several-radios)), so that digipeaters on both sides learn your station from its beacon. You may untick one again.

The (i) of the group shows with a picture how a packet with your call crosses. The gateway passes nothing while one of its radios is off or only receives.

### What is passed

A packet heard on a radio of the gateway goes out once on the other when your call, SSID and all, is among the hops of its path not yet used. The frame is the one heard: your call and the hops before it are marked used, the hops after it stay as the sender wrote them. `OH2XYZ>APRS,WIDE2-2,Q2HOME,WIDE1-1` heard on 2 m goes out on 40 m as `OH2XYZ>APRS,WIDE2-2*,Q2HOME*,WIDE1-1`.

Never passed:

- a packet from your own call, or one that shows your call as used;
- a packet from the Internet (`TCPIP`, `TCPXX` or a `q` hop in its path), or a third-party packet;
- a message, an ack or a query to your station: a message to Q2HOME is simply a message to you ([messages.md](messages.md#receiving));
- a query to all stations (an information field that starts with `?`), and a directed query onto a slow radio (Mercury, LoRa or Packet on HF);
- a frame too long for the radio it goes out on; it is counted and its text is never cut. On a Mercury radio it is packed first, and the oldest calls it went through are left out of its path where that makes it fit ([packed frames](radio.md#packed-frames));
- what [what is not sent on](#what-is-not-sent-on) holds back.

### The limits of the radio it goes out on

Messages and acks that the gateway passes are held by none of these limits.

- A Packet radio on VHF or UHF takes at most 4 frames sent again in any 10 seconds, its digipeater's and the gateway's together.
- A slow radio (Mercury, Packet on HF, LoRa) takes at most 4 frames for other stations in any 5 minutes, at most 2 of them repeats of its digipeater. Of the 4, at most 2 are packets that are no message or ack.
- On a slow radio the digipeater repeats at most 2 messages and 2 acks of one station in 5 minutes.
- On a slow radio a packet that is no message or ack goes at most once in 30 minutes for a station.
- What is over a limit is not sent, and not kept for later.
- A slow radio is handed one frame at a time. A frame passed while the radio is keyed or the channel is busy, or within 3.8 seconds of the frame before, waits, one frame for each radio, and goes when the radio is free if that is within 30 seconds of when the packet was heard. A gateway frame takes the place of a waiting repeat.

### Messages and their answers

An ack or reject of a message that went across comes back across once by itself, when it is heard on the radio the message went out on within 10 minutes. It goes with the hops it has been through and your call marked used; its unused hops are dropped (a Kenwood's `WIDE1-1,WIDE2-1` ack heard direct goes back as `Q2HOME*`).

A message the gateway passed is sent once more by the gateway when no ack, reject or answer from the station it is for is heard within 20 to 24 seconds. A fresh copy from the sender in that time goes in place of that retry.

An ack is the frame most easily lost, and its sender then tries again. For 10 minutes after an ack or reject went back, a further copy of its message (same text, same id) heard on the radio the message first came in on does not cross again: the gateway sends the same ack again on that radio, through the same digipeaters.

An answer goes back the way its message came. The path the sender wrote is kept: the way back is put in only where nothing but `RFONLY` or `NOGATE` follows your call (or `WIDE2-1` alone), and those two stay after it. It is chosen in this order:

- the way the first copy of the same message, ack or reject went, for every copy of it;
- the digipeaters by which the station's own packet came in the last 10 minutes, in reverse;
- the path your station has learned to that station on that radio ([how](messages.md#how-the-path-of-a-message-is-chosen)).

A message of OH2DPN that came `OH2RDK-7,OH2RCH-2*,Q2HOME` is answered on 40 m by `Q2HOME`, and that answer goes out on 2 m as `Q2HOME*,OH2RCH-2,OH2RDK-7`.

Your own messages and acks on a Mercury radio go back the same way to a station heard there through another station's gateway: that station's call, then the digipeaters before it in reverse order (`Q2GATE,OH2RCH-2,OH2RDK-7` for OH2DPN heard through Q2GATE). From a hop that names no digipeater on, `WIDE2-1` stands for the rest. Where that is too long for the frame, the gateway's call and `WIDE2-1` go. A station heard direct gets the Mercury radio's own path.

A path set in the station's **Path** box on that radio is used instead of all this ([what to type](messages.md#the-radio-of-a-message)); **Radio only** adds `RFONLY` ([Radio only](messages.md#radio-only)).

Each frame passed is in the list [below](#repeated-and-passed), in the Packets tab as a packet of the radio it went out on with direction `out`, and a line in the log (`passed OH2XYZ>APRS by the gateway Q2HOME from Packet to Mercury: the path Q2HOME,WIDE1-1 is sent as Q2HOME*,WIDE1-1`).

### What to tell a sender

- Put the gateway's call in the path, as above: `Q2HOME`, `WIDE1-1,Q2HOME` or `WIDE2-2,Q2HOME`. On Mercury, put it in your Mercury radio's path, or in the **Path** box of one station for your messages to it.
- Messages and acks go every time. When no ack comes back, the gateway sends your message once more itself, and a retry of a message that already crossed is answered with its ack again.
- Onto 40 m, a position, status or object goes at most once in 30 minutes for a station, and at most 2 such packets in 5 minutes from all stations together.
- Queries are not passed onto 40 m. A packet is packed to fit a Mercury frame; a message always fits.
- A message, ack or reject from 40 m that names Q2HOME alone goes out on 2 m through the digipeaters your packet came by, in reverse, for 10 minutes after the gateway passed your packet.

## What is not sent on

The digipeater and the gateway share one list. It is kept for each radio a packet goes out on and for each station, and it starts empty when NeoAPRS starts. Not sent on:

- the same packet again within 30 seconds, whatever its path;
- a station's position within 2 minutes of its last one sent on by a Packet radio on VHF or UHF, within 5 minutes on a Mercury radio, a LoRa radio or Packet on HF;
- a position from a station that has moved less than 100 m since its last one sent on, within 15 minutes of it;
- a station's weather, status or telemetry, and an object or an item by its name: one of each in 15 minutes. A killed object or item always goes;
- more from one station than its share: 10 packets at once, then one more every 30 seconds;
- a packet from the Internet.

Messages, acks, rejects, bulletins and queries are under none of the time rules. Messages, acks, rejects and bulletins have a share of their own: 30 at once, then one more every 10 seconds. After a station's message went through on this radio (within 15 minutes), its next position is not held by the 15-minute rule for a position that has not moved; a directed query to a station does the same, within 15 minutes, for that station's next packet, whatever its kind. The 2 and 5 minute rule still holds. A sender who wants two crossings in a row names both gateways' calls in turn in the path.

## Repeated and passed

The list shows the latest 200 packets the digipeater or the gateway dealt with, the newest last: repeated, passed, or left unsent with the reason. Columns: **Time**, **Station**, **Kind**, **Radios** (the radio it was heard on and the one it went out on, with your call between them when the gateway passed it), **Path heard** and **Path sent**. A packet left unsent is in italics, with the reason in the place of the path sent ("Not sent on: its position was sent on 1 min ago (one every 2 min)"). Where the list is narrow each packet is one block.

The list follows the newest row; new rows wait while the pointer is over it.

The group folds by the arrow in front of its name. **Repeated and passed** in the map's right-click menu puts the list on the map as a card, moved and sized as the [Packets card](page.md#the-packets-card) is.

The log has a line for each packet left unsent, with the station, what it was and the reason: `not repeated on Packet: OH2XYZ's position: its last position went on 1 min ago (2 min between positions)`, `not passed by the gateway Q2HOME from Packet to Mercury: ...`.
