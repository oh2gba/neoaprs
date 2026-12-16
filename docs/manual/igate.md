# Internet (APRS-IS)

Settings → Internet (APRS-IS). Three independent ticks:

| Tick | Default | Effect |
|---|---|---|
| **Show Internet stations** | off | Stations of APRS-IS within the map radius appear on the map, in the Stations tab and in the Packets tab, marked as heard over the internet ([the page](page.md#stations)). |
| **Send what I hear** | off | Everything every radio hears is put on APRS-IS: your station is an iGate for all its radios. A station near you that only your radio reaches appears on the internet's maps. A message heard on the radio for a service such as `EMAIL-2` reaches the service this way. |
| **Show Internet packets heard by radio** | on | Whether [packets that an iGate put on the air from the internet](#show-internet-packets-heard-by-radio) are shown. |

The first two are shown but cannot be ticked until your call is set. The status row is under them while either is on.

**Nothing from the internet is ever sent on the air**, whatever the ticks. This is built in, not a setting. Data from the server goes only to the map and the logs:

- a message for you sent from the internet is not kept or answered;
- no query from the internet is answered;
- the radio repeats no APRS-IS packet;
- a station known only from the internet cannot be messaged.

## Show Internet stations

Unticked, everything it added is hidden, as if it had never been on:

- no station known only from the internet, and no packet from it;
- a station heard both ways shows only what the radio heard: no Internet tag or time, the radio's place;
- the map's [replay](page.md#replay) plays only what was on the air, whenever the internet's packets came.

Nothing is deleted; ticking again restores it at once.

- Login to APRS-IS is with your call. The request is for stations within the **Radius** (Settings tab, Map group) round your position.
- The request is repeated when the radius changes and when your position moves more than 10 km.
- With only this tick on, the login only reads; nothing of yours is sent.

## Show Internet packets heard by radio

Some iGates put internet packets on the air as third-party packets (`}SRC>DST,TCPIP,IGATE*:`). The radio hears them like any packet.

Unticked, they are in no list, not on the map, in no count of the Statistics and Stations tab, in no replay, and fire no station alert. A station heard only that way is not shown.

A message or ack to your call is always shown and answered, however it came. This is how an internet station or a service such as `EMAIL-2` reaches you.

Not affected: packets heard direct or through digipeaters, and what your station repeats and gates. Nothing is deleted; ticking again restores everything, including what was heard meanwhile. A station heard both ways whose last position came in such a packet has no map place until it gives a position on the air.

## Send what I hear

- Gates every radio, your own position, and receive-only radios (a Yaesu FTM), Mercury and LoRa radios included.
- Without **Show Internet stations**, NeoAPRS requests no stations from APRS-IS; nothing from it is shown or kept except service answers (below).
- Passcode: worked out from the call without its SSID. Nothing to type or request.

Services on APRS-IS: `ANSRVR`, `OTA`, `EMAIL-2` (the Services list of the Messages and Email tabs). A message to one goes over the Internet connection, not a radio, when the Internet way is chosen (the **Send on** choice of the Email tab is **Internet**, or no radio can send) and **Send what I hear** is on with the login verified. Then:

- a message to a service goes over the Internet connection, not a radio, so it reaches the service from anywhere, over Mercury too;
- its ack and the service's answers to your call return the same way and are acked there; the chain under the message and the answer's tag say **Internet**;
- a message from any other APRS-IS station is never taken.

With a radio chosen as the way, the message goes on that radio as usual. With **Internet** chosen and the connection not up, the message waits.

A heard packet is not put on APRS-IS when:

- its path has `TCPIP` or `TCPXX` (already from the internet);
- its path has `NOGATE` or `RFONLY` (it asks to stay off the internet);
- it is a general query (information field starts with `?`);
- it is a third-party packet whose inner packet came from the internet. Other third-party packets go as the inner packet, header removed;
- its source is not a station (`N0CALL`, `WIDE2`, `TCPIP` and the like) or is your own call;
- it contains a line break (APRS-IS has one packet to a line), or would make a line over 512 bytes;
- the same source, destination and text were put on APRS-IS in the last 30 seconds (digipeater copies go once);
- it was heard while the APRS-IS connection was down;
- it did not come from the air: packets from the internet and from a Dummy radio are never put there. While a Dummy radio is on, your own position is not put there either.

**RX only** (`station/transmit`) is unrelated: gating makes the radio transmit nothing, because nothing of the internet is ever sent on the air.

## The status row and the Internet mark

Status row, as for a radio:

- **connected**: the server and the number of stations within the radius; with only **Send what I hear**, the number of packets sent;
- **connecting**;
- **waiting**, with the reason.

The arrow opens the server, the filter (while stations are shown) and what was sent (while sending).

With **Send what I hear** on, the arrow also opens the list of packets put on APRS-IS since start: newest 200, newest at the bottom, each with time and hearing radio, as sent. The daemon sends it to the page only while open.

- Reconnect after loss: after 5, 10, 20 and then 30 seconds.
- A server silent for three minutes counts as lost.
- The header's **Internet** mark shows while the login is up; hovering says which tick it is for. It turns lime if the server does not take what your radios hear.

Log: one line at each tick change ("igate: on, gating what the radios hear, showing nothing of the internet"), then the login ("logged in as OH2GBA, verified, server T2FINLAND"). At debug level (`neoaprs --debug`): a line per packet read and per packet gated. Hourly: packets read and, while gating, packets gated and why others were not.

## The server

`igate/server`, default `rotate.aprs2.net:14580`: a name that picks a volunteer-network server per login; 14580 is the filtered port. Not on the page, because the default suits nearly everyone. Change with `neoaprs db set igate/server host:port`.

## The filter

The filter says which stations APRS-IS sends. Default: the circle of the **Radius** round your position (for example `r/60.43/24.15/300`), following both. Most stations never need another.

Change: **Change** on the row **Filter** of the Internet group opens the window **Internet filter**, one field holding the whole filter.

- Left alone, it shows NeoAPRS's own filter.
- Anything else is sent as written, replacing it; stations it brings in are shown also outside the Radius.
- **Default** restores NeoAPRS's filter, **Save** keeps the field, **Cancel** keeps the previous filter.

A filter not shaped like the APRS-IS filter language shows "The filter is not valid" but can be saved. A filter the server refuses is only a log line. The filter applies while **Show Internet stations** is on.

## Advanced: a passcode set by hand

`neoaprs db set igate/password NUMBER` (0 to 32767) replaces the passcode worked out from the call. It is stored in the database on your computer, like the page's access key, and appears in no log line. `neoaprs db set igate/password ""` restores the worked-out one.

## Answering `?IGATE?`

The general query `?IGATE?`, which stations on the air send to find the iGates near them (as the specification asks), is answered while **Send what I hear** gates (logged in, verified, status row **connected**). The answer is one packet of yours, by radio:

```
<IGATE,MSG_CNT=0,LOC_CNT=3,UPL_CNT=812
```

- `MSG_CNT`: messages sent from the internet to the radio; always 0, because nothing of the internet is ever sent on the air.
- `LOC_CNT`: stations heard direct (no digipeater) in the last hour, on the Packet and LoRa radios (not Mercury).
- `UPL_CNT`: packets put on APRS-IS since start (a Dire Wolf count).

Sent after a random 0 to 120 s wait, by the asking station's path; once one is taken, no other for 10 minutes, as for `?APRS?` ([Answers to queries](beacon.md#answers-to-queries)). Not answered with **Send what I hear** off, while the login is connecting or was refused, or under **RX only**.
