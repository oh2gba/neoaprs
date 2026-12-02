# Messages

The Messages tab sends APRS text messages to other stations and shows the ones sent to you, as conversations, one for each other call. Every message is kept in the database, so a restart goes on where the daemon stopped.

Messages to bulletins and groups belong to the [message board](bulletins.md), and mail to the [email gateway](email.md) has its own tab. A first message on the air is not tried by NeoAPRS's tests: check it live with a station that answers, and look at the Packets tab for the message, the ack and the repeats.

## Sending

The addressee is a call with an optional SSID, written in upper case. Your own call is refused (the base call of yours with another SSID is another station).

The text is at most 67 characters of printable ASCII, the specification's text. A letter with an accent is refused, because the radios that read it would show it wrongly. The text has no `|`, `~`, `{` or control character, and does not begin like an ack or a reject (`ack12`). A refusal names the reason.

The message gets the next message id: two characters, `01` to `99`, then `A0` to `ZZ`, `0A` to `9Z` and `00`, 1296 in all, one after the other, skipping the ids of messages still being sent. It goes out at once as a packet from your call to `APZNEO` by the digipeaters of the station's path (below). The text is followed by `{` and the id and `}`; the braces say that you know reply-acks (below). With the defaults your first message, "Hello Pekka" to OH2RDG, is:

```
OH2GBA>APZNEO,WIDE2-2::OH2RDG   :Hello Pekka{01}
```

A message to a bulletin or a group (`BLN0` to `BLNZ`, `BLN3HAMS`, `ALL`, `CQ`, `QST`, `NWS-xxxxx`, `SKY`, `CWA`) goes out once, without an id, and is never retried. It is kept as *unconfirmed* with one attempt.

A query that you ask from the menu of the Stations table (`?APRSP`, `?APRSS`, `?APRSD`, `?APRST`: see [Page](page.md)) is the same: a message to the station sent once, with no id, never retried, kept as *unconfirmed*. The thread shows it as a small grey line in the middle, "You asked for its status" and the time, and not as a bubble with the query in it. The answer is the station's own: a packet, or a message that is a bubble like any other. The same query to the same station is not sent twice within 60 seconds.

### Attempts

The same frame is sent again until the addressee answers: 4 times in all, and 2 times for the email gateway, because its acks rarely reach you. There is no setting for this. The waits double: the 4 attempts are made 0, 32, 64 and 128 seconds after the first, the 2 to the gateway at 0 and 32 (not 30: the digipeaters drop a copy of the same packet within 30 seconds). The answer to the last attempt is waited for 240 seconds, then the message has *failed*. A message that was given only 1 or 2 attempts (the gateway's, a bulletin's) is *unconfirmed* instead, since no ack was expected.

An ack from the addressee that quotes your id makes the message *acked*. A reject makes it *rejected*. Either ends the attempts, and one that comes late still settles a message that has failed, is unconfirmed or was cancelled.

**Cancel** stops a message that is being sent or is queued. **Retry** sends a failed, unconfirmed, rejected or cancelled one again from the first attempt, with the same id. The small trash can beside Retry deletes such a message from the conversation (press it twice).

While the station is RX only (the top right switch on RX only, [beacon.md](beacon.md#rx-only)) a new message is refused with "RX only: nothing is sent", and the messages being sent wait in the same way as for a TNC that is away: no attempt is used up and none fails, and they go on when transmitting is switched on. The acks of messages you receive are not sent meanwhile.

While the message's radio is not connected, an attempt that is due waits for it. None is used up, the waits that were running are moved on by the time the radio was away, and the log says so once. A message written then is kept and its first attempt goes out when the radio is back. After a restart the schedule goes on from the latest attempt that was made.

### One message to a station at a time

Only one of your messages to a station is on the air at a time. When you write a second one while the first has not been acked, the second waits, with no attempt made, and goes as soon as the first is acked, rejected, failed or cancelled. So the station gets them in the order you wrote them, and a station that does not answer is not sent several at once to fill the channel. The waiting message is *queued*: a quiet bubble with a clock, "waits for the message before". **Cancel** on the first lets the next one go at once; Cancel on a queued one stops it before it was ever sent.

Messages to different stations do not wait for each other (another SSID is another station). A message that is not expected to be acked never waits and holds nothing up: the email gateway's, a bulletin, a group message and a query. A failed message that you Retry while another to the station is on the air waits its turn too, and goes before the messages written after it.

### The pace

Your attempts, of any messages, go out one at a time, at least 10 seconds apart. The first goes at once. Messages written together, such as one text to several stations, wait their turn in the order they were written, in the state *sending* with no attempt used. The retries of different messages keep the pause too. Acks and answers to queries are not held back.

### A message that waits

A message of yours that cannot go yet says why in the place of its state:

- **waits for the message before**: an earlier message to the same station is still on the air ([above](#one-message-to-a-station-at-a-time));
- **waits: the channel is busy**: another station's signal is on the channel ([radio.md](radio.md#the-mercury-radios-box));
- **waits: the radio is transmitting**: a frame is on the air, of another message or of yours;
- **waiting for the radio**: its radio is not connected, or no attempt is made yet.

**Send now**, a small button before **Cancel**, makes the next attempt at once. It skips the wait for the message before and the wait before a retry, once, and counts as one of the attempts. It never talks over a busy channel or a frame on the air: the attempt then goes as soon as the channel is free, and a press that could not be used within half a minute lapses, and the message waits its turn again. The 10 seconds between your frames still hold.

Send now is off while the station is RX only, while the radio is not connected and when no attempt is left. After a press it is off for 10 seconds.

### Unconfirmed

Some stations never ack to you. The email gateway's acks reach you only if an iGate within reach puts them on the air, and a station that is not listening will never answer however often it is told. A message with 1 or 2 attempts that has used them without an ack is not a failure. It becomes *unconfirmed* (a hollow check on the page; the thread says "sent once, no ack" or "sent twice, no ack"). The cross is kept for a message that was given 3 attempts or more. An ack or a reject that comes later still settles it, and Retry sends it again.

## Receiving

A message is for you when its addressee is your call with its SSID, exactly. No SSID and `-0` are the same. With OH2GBA-7, a message to OH2GBA-7 is yours; those to OH2GBA and OH2GBA-9 are other stations'.

- A text that is a [query](beacon.md#answers-to-queries), or the definition of the channels of a telemetry station (it begins `PARM.`, `UNIT.`, `EQNS.` or `BITS.`), is neither kept nor acked, whatever id it carries. The Packets tab has it.
- Any other message is kept (direction in, from the packet's source). When it carries an id it is answered with an ack by the sender's path. For message 12 from OH2RDG-7: `OH2GBA>APZNEO,WIDE2-2::OH2RDG-7 :ack12`.
- The ack goes out at once for a message heard direct, and for one heard on a Mercury radio, a LoRa radio or Packet on HF. A message that came through a digipeater or an iGate is acked a few seconds later: 4 to 6 seconds after the last copy of it was heard, never more than 10 seconds after the first. Other digipeaters and iGates send their copies of the message in those seconds, and an ack sent in the middle of them is lost on the air, so the sender would never see it.
- A copy heard direct while the ack waits sends it at once. An ack that could not go out (RX only, no radio ready) is dropped a minute after it was due: the sender has tried again by then.
- A text that reads as an ack or a reject (`ack12`, `rej12`) is one only when it quotes the id of a message of yours to that station. Otherwise it is the words of a person ("rejoin", "ackbar"), kept as a message without an id and not acked.
- One ack goes out for each burst of copies: the copies heard while the ack waits get that one ack. A further copy of the same message (same sender, id and text, such as a digipeater's copy or an iGate's) is acked again only when it arrives 30 seconds or more after your last ack of it, which is a sender that did not hear you and tries again (the digipeaters drop a copy of the same packet within 30 seconds). So three copies in six seconds cost one ack on the air.
- The same id and text from the same station within 30 minutes is a repeat and is kept once. After 31 minutes it is a new message and is acked at once, and so is a new text with an id that was used (a sender that began its numbering again).
- A message without an id is kept and not acked. A repeat of it within 30 minutes (the same sender, addressee and text, which is what two digipeaters' copies of an auto-reply look like) is not kept again.
- The time of your last ack of a message is held in memory, so after a restart the first copy is acked again.

A station that sends a flood of messages could otherwise keep your radio sending acks. So each radio acks a limited number: 10 at once, then one more every 6 seconds; a Mercury radio, a Packet radio on HF and a LoRa radio, where each ack holds the channel for seconds, 5 at once, then one more every 20 seconds. The last of them is kept for the stations you wrote to. A message over the limit is kept and shown as any other, but its ack is not sent: its sender sees no ack, and its program sends the message again. The log says how many acks were left unsent.

### Reply-acks

An ack that has to cross several hops is the likeliest frame to be lost. So, following WB4APR's reply-ack addendum, a message may carry an ack for the other station's latest message in its own number: `{MM}AA`, where `MM` is its id and `AA` the id of a message of the other station. `{MM}` alone says that the sender knows the form.

Every message you send has the number in that form, and the normal ack frames go out too: the reply-ack is extra. With the defaults, a message 05 from OH2RDG that said `{05}` and your answer to it, message 01:

```
OH2GBA>APZNEO,WIDE2-2::OH2RDG   :ack05}
OH2GBA>APZNEO,WIDE2-2::OH2RDG   :Moikka{01}05
```

- Every attempt of a message to a station carries the id of the latest message that station sent you with such a number, until the station acks or rejects a message of yours.
- A message is acked with an exact copy of its number: `{05}` as `:ack05}`, `{05}01` as `:ack05}01`, and the old form `{05` as `:ack05`. The `AA` of `{MM}AA` settles your message with that id to that station as an ack does.
- An ack of the form `ackMM}AA` acks your message `MM`.
- A message from a station that sent it as `{MM`, without the closing brace, is owed nothing.
- The `AA` is not part of the text that is kept, so a repeat with another `AA` is a repeat.

## The Messages tab

The tab is laid out by its own width, not the window's, because the panel beside the map can be narrow on a wide screen.

- **600 px or more:** two columns, the list of conversations at the left and the open conversation at the right, a vertical line between them. With no conversation open the right side says "Choose a conversation, or a station's Message button".
- **Under 600 px** (a phone, a narrow panel): one of them fills the tab at a time. The list shows until you pick a conversation. Then the conversation shows with a back arrow `‹` at the left of its header; Esc does the same, and the focus returns to the row you came from.

Resize the panel and the layout follows, with the same conversation open.

### The list

- The conversations are listed with the newest message first. A row has the call (an overheard pair as "OH2AAA > OH2BBB"), the age, the last text on one line ("You: " before one of yours; "You asked for its status" for a query you sent), the number of messages that came in since you last looked, and a trash can at its right end.
- The open conversation is the filled row. A conversation with messages not seen that is not the open one has its text in bold and a bar at its left. A row is a button, so Tab walks the list.
- A chat starts from a station: the **Message** button of its card on the map or in the Stations table opens the conversation, or creates it.
- **+** at the top of the list opens the window **New conversation**, for any call: type the **Call**, and while several radios that can send are on, the **Radio** the messages go on. For a station already heard the radio is filled in, the one its messages would go on now. For a call no radio heard the list says **Choose** until you pick one. **Write** (or Enter) opens the conversation; **Cancel**, the cross or Esc close the window.
- Write is off while the call is not one a message can go to, or is your own, and while no radio is chosen. A radio you choose there is kept for the call, as a choice in its **Path** is; the radio filled in for a station heard is not stored, so the rule [below](#the-radio-of-a-message) goes on choosing. A message to the email gateway goes on the radio of the Email tab, shown in the window and not chosen there.
- **Show overheard** (with an (i)) at the top of the list is off by default and remembered.
- **Services** under it starts a message to a service station without remembering its format ([below](#messages-to-services)).

### Messages to services

Pick a service in **Services** at the top of the list and press **Write**: the conversation with the service's station opens with the fixed start of the text in the box, and you complete it and press Send. When that box already holds text, Write leaves it as it is. It is an ordinary message, acked like any other. The choice is remembered.

| entry | to | the text starts with | what you add |
|---|---|---|---|
| APRS Thursday | `ANSRVR` | `CQ HOTG ` | your greeting; it counts on a Thursday (UTC) and must reach the internet through an iGate |
| ANSRVR | `ANSRVR` | `CQ ` | the group, then your text: everyone in the group gets it, and you join it |
| APRS OTA, Who is on the air | `OTA` | `CQ` | nothing: the answer lists the stations hosting an op |
| APRS OTA, Chase an op | `OTA` | `CHASE ` | the host's call and a short text; then send your position within 5 minutes |
| APRS OTA, Host an op | `OTA` | `HOST ` | a short description of your op; then send your position over the radio within 5 minutes |

- A message counts as seen only while its conversation is open and visible: the Messages tab is the tab on show, the panel is not folded, the page is visible (a page in a background browser tab keeps counting), and on a narrow tab the conversation is shown and not the list. What was seen is kept in the browser.
- The count of messages not seen is a badge on the Messages tab, on the handle of the folded panel, in the header (a click opens the newest conversation with something new) and in the title of the browser tab (`(2) NeoAPRS`).

### The conversation

- The header has the call (and the back arrow on a narrow tab) and a small **Path** button at its right. It opens a box under the header with the radio the messages go on (while several radios that can send are on), the path they go by and the **Radio only** tickbox ([below](#the-radio-of-a-message)); Esc or a click outside closes it. A dot on the button says that something in it is not the default. An overheard pair has no Path.
- While several radios that can send are on, the tag of the radio the messages go on stands after the call, such as **Packet** or **20 m**. Its hover text says "Messages to this station go on radio 20 m". The tag keeps the room of the longest name, so nothing beside it moves when the radio changes.
- The thread is bubbles, yours at the right and theirs at the left, filling the height and scrolled to the newest. Under your message, small, are the time, the mark and state with the attempts ("attempt 3 of 4" while it is being sent), **Retry** or **Cancel** where they apply, and the chain of digipeaters its packet went by. A message that came in shows the route it came by in small type ("via OH2RCH-2"), and while several radios are on the tag of the radio it came on before its route words.
- When the radio measured the signal of a packet that came in, the SNR ends that line ("Mercury direct · SNR −3 dB", in whole dB; RSSI in dBm too for a radio that gives it, a LoRa board); a radio that measures none, a KISS TNC, leaves it out.
- Each message of yours has a mark: a clock while it is being sent or is queued; a check once it is acked (the title has the time of the ack and the SNR of the ack, when the radio measured it); a hollow check, a ring with a check in it, when it was sent and no ack is expected; a cross when it failed or was rejected; a dash when it was cancelled. A message that came in has its time only.
- The box to write in is at the bottom, always in view, in one line: the text, the bytes left of the 67 ("67 left") and **Send**. Send is off while the radio the messages go on is not connected (its title says "The TNC is not connected", or "Mercury: not connected" with the radio's name while several are on), or the text is empty or too long. There is no To field: the conversation is the station.
- An overheard pair has no box to write in and no Path, only the bubbles, since the messages are not yours to answer.
- What you typed stays in its own conversation when you go back to the list or open another one, and is there again when you come back.
- **Esc** deselects the open conversation, on a wide tab as on a narrow one. The Path box, if it is open, takes the first Esc. A text box with text in it keeps the text and the conversation; with it empty, Esc goes through.
- The **trash can** on a row deletes the whole conversation after two clicks ("sure?" for 5 seconds). On an overheard pair it deletes every overheard message of the pair. A single message has no delete button.

### The chain of a message

Under a message of yours the thread shows the digipeaters its latest attempt went by, as a chain: `you → OH2RCH-2 → OH2RDG → OH2CUB-7`. The line above it already says which attempt it is ("attempt 3 of 4"), so only the latest attempt's chain is shown.

- A copy of your message that the radio hears again (also one an iGate gated back) is linked to the attempt it belongs to, and each hop of the path that a copy was heard with is marked as used. A hop that is used implies the hops before it, so `OH2RCH-2,OH2RDG*` shows both.
- A hop heard has a check. A hop not heard is grey with a `?`; its title says "beyond what this station can hear" when that digipeater was never heard direct. A hop seen only in a copy gated back from the internet is blue with `internet`.
- The recipient at the end is plain on the ack, orange on failure and grey while the message waits.
- While several radios are on, the chain says the radio of the attempt after the first chip ("sent 12:03 on radio Mercury" is its hover text): `you Mercury → OH2CUB-7`. An attempt on a Mercury radio shows the path it went by: the radio's, the way back to a station heard through a gateway ([how](repeating.md#messages-and-their-answers)), or a path you set for the station there.
- Acks and copies of other messages are not linked. The chain goes with the message when it or its conversation is deleted, and a retry starts a new chain.

### One text to several stations

Press Ctrl+click (Cmd+click on a Mac) on several stations, then **Message these 3** on the map. The Messages tab opens a **group compose** in place of a conversation. A call that is not a call, `EMAIL-2` or a repeat is left out.

Its header has the recipients as chips, each taken out by a click (the last one out closes the compose), and a close button. At the bottom are the text, "67 left" and **Send to 3**. Esc closes it, except while its text box has text in it.

Send makes one ordinary message to each recipient, each with its own id, ack, attempts and conversation, exactly as if sent one by one. They leave one after the other at the pace above. The compose then closes and nothing is opened. What you typed in it is kept apart from the drafts of the conversations.

## How the path of a message is chosen

You do not have to choose. Each attempt of a message to a station picks its path when it is sent:

1. If you gave the station a path of its own (below), every attempt goes by it.
2. Otherwise, if there is a **good heard path** to the station, attempts 1 and 2 go by it and attempts 3 and 4 by the path of the radio the message goes on.
3. Otherwise every attempt goes by the path of the radio (its **Path** in Settings, Radio; at **Default** that is `WIDE2-2` on a Packet radio, `WIDE1-1` on a Mercury radio, a LoRa radio and Packet on HF).

On a Mercury radio step 2 is the way back through a gateway, for a station heard there through one ([below](#the-radio-of-a-message)); a path heard on Mercury is not used.

A heard path is **good** when it is recent and repeated, in plain words:

- The station was heard **direct** (no digipeater repeated its packet) at least twice in the last 60 minutes: the path is then no digipeaters at all.
- Otherwise, take the latest route by which at least two of its packets came within the last 60 minutes, and send by it turned round (heard "via OH2RCH-1 → OH2RCH-3", send by `OH2RCH-3,OH2RCH-1`). A route with a hop that has no call (`WIDE1*`), a packet that came through an iGate from the internet, or more than 3 digipeaters is never used.

One packet is luck, an hour-old route may be gone, so the choice is made again at every attempt: a route learned while the message is being sent counts for the next attempt, one that has gone stale does not. The message to the email gateway `EMAIL-2`, bulletins and groups, and the answers to queries always go by the radio's path. The path of each attempt is in the delivery chain of the message (the chips of its details). An ack goes by the station's own path, else the radio's.

The numbers (60 minutes, 2 packets, 3 digipeaters, 2 attempts) are fixed in the program; they are not settings.

## A path for each station

A station can have a path of its own, which overrides the Default choice above: the digipeaters that everything you send to it goes by, which means its messages (every attempt), their repeats and the acks of the messages it sends you.

It is up to 8 digipeater calls separated by commas, checked as a radio's path is, or the word `DIRECT` for no digipeaters at all. An empty field is not a path: it is **Default**, the choice above. The requests to all stations round you (the Nearby tab's Ask around and the Objects tab's Local info) go by the path of each radio they go on.

The path belongs to the call as written, so OH2RDG and OH2RDG-7 have one each, and to the radio it was set on: with several radios a station may have one path on each. A change counts from the next frame, and a message that is being sent goes on by the new path. The paths are yours, kept in the database apart from the station cache, so they survive a rebuilt cache and a restart.

Set it in the field under **Path** of a conversation, or build it with the [path builder](#the-path-builder) beside the field. It is saved when you change the field and leave it (Enter does it). The x beside the field, the builder's **Default**, or emptying the field gives the choice back to Default.

One line under the field says what the messages go by:

- **Default: via OH2RDG,OH2RCH-2, then WIDE2-2**: the heard path for attempts 1 and 2, then the radio's.
- **Default: direct, then WIDE2-2**: the station is heard direct.
- **Default: WIDE2-2**: nothing good was heard.
- **Your path: ...** when you set one.

`WIDE2-2` is the path of a Packet radio at Default, as in these examples; on a Mercury radio, a LoRa radio or Packet on HF it is `WIDE1-1`.

The line is worked out when the station's row is sent, so it follows the station's next packet.

### The path builder

You are about to set a path and want to see what it does before it goes on the air: will a small digipeater near you pick it up, how far will it go? 

Every field that takes a path has a small button beside it, the same everywhere: a station's path under **Path** (in its conversation and in the Stations tab's panel) and each radio's **Path** (Settings, Radio). It opens the **path builder** over the page. It starts from the path in the field, or, while the field is at **Default**, from the path Default sends, and changes nothing until you press **Use**. From the top:

- **The picture** draws the path as the packet travels: you at the left, one station for each hop, and the station it is for at the right. A fill-in digipeater (`WIDE1-1`) is a house with an antenna, a wide-area digipeater or one named by its call a tower. Under each is the element as it reads when the packet reaches it, so `WIDE2-2` is two towers, `WIDE2-2` and then `WIDE2-1`, and under that, while there is room, **fill-in**, **wide-area** or **digipeater**.
- The picture plays in a loop: the reach and the waves of each station that sends, one after the other, then a tick at the far station. The x on a hop takes it out (of `WIDE2-2`, one hop: it becomes `WIDE2-1`).
- **PATH** is the path as text, to read or to type in; it is written in capitals, and Enter is **Use**. The line under it says the first thing that is wrong with it, and at its right the hops in all ("2 hops", or **Direct** for none). The line keeps its room, empty while all is well.
- **Digipeaters heard** lists the digipeaters your station hears direct: the calls that were the last hop of a route you heard, and the stations with a digipeater's symbol whose packets came direct. The one that repeated the most packets for you comes first; each line has that number, when it was last heard direct and how far it is. A click names it in the path in the place of the generic hops, keeping the hops in all (two at most): `WIDE1-1,WIDE2-1` becomes `OH2RDK-7,WIDE2-1`.
- With a digipeater named, the list becomes **Next to OH2RDK-7**: the digipeaters seen next to it in the routes NeoAPRS counted for the stations, the one seen there for the most stations first, for a second named hop. With two named it is off.
- **Fill-in digipeater** puts `WIDE1-1` in the path, which any digipeater near you takes, the small fill-in ones too. It is there only while the path has no hop: `WIDE1-1` goes first, and once.
- **Wide-area digipeater** adds `WIDE2-1`, a hop that only the wide-area digipeaters take; a second press makes it `WIDE2-2`. It is off once the path has two hops, and where it would make a path that is not recommended (after `RELAY`, say).
- **Direct** takes every hop out: the packet goes with no digipeater.
- **Default** puts the field back to Default: what NeoAPRS sends by itself, which the PATH then shows. It is off while the path is at Default.
- **As its packets come**, in a station's Path only, takes the route most of its packets came by, turned round (the suggested path of its card). It is off while no route of the station is known. When a station's packets reach you via `OH2RCH-2 → OH2RDK-7` (a wide-area digipeater, then the fill-in one near you), the path back is `OH2RDK-7,OH2RCH-2`, which the plain `WIDE2-1` or `WIDE2-2` may not take, as a fill-in digipeater relays only a packet that names it.
- **Radio only** puts `RFONLY` last in the path, so that the iGates keep the packet off the internet. It is offered for a radio's path. A station's Path has its own Radio only tick beside it ([below](#radio-only)), so the builder has none there and takes a typed `RFONLY` out. Ask around and Local info always add `RFONLY`.

A path that is not usual is drawn as it is and gets a warning, never a refusal: **Use** still takes it.

The line says, for instance, "WIDE3-3 is not recommended" (as for any `WIDEn-N` past two, a hop with more left than it asked for, such as `WIDE2-3`, and the old `RELAY`, `WIDE` and `TRACE`), "3 hops are not recommended", "WIDE1-1 goes first, and once", "OH2RDK-7: a named digipeater goes before WIDE2-2", "RFONLY goes last", "OH2RDK-7 is named twice" or "OH2GBA is your own call". The other generic aliases of a region or an event (`SSn-N`, `TEMPn-N`, `HOPn-N`) and the satellites' `ARISS` and `APRSAT` are known and drawn, with no button of their own; so is `NOGATE`.

**Use** is off only for a path that cannot be sent: a word that is no call or alias (an SSID above 15 among them), more elements than a path holds ("A PATH has 8 elements at most": 7 for Ask around, Local info and a station that is Radio only, which leave room for `RFONLY`), and `TCPIP`, `TCPXX`, `NOTCP` or a q construct, which belong to the internet ("TCPIP never goes on the air").

**Use** puts the path into the field, which saves it as it saves what you type (a radio's path and a station's at once); at Default it empties the field, and with no hop it writes `DIRECT`. **Cancel**, the x, Esc and a click beside the builder leave the field as it was.

The (i) beside the title says in four lines what the PATH is, what the fill-in and the wide-area hops are, and that named digipeaters go before the generic aliases. Its last line opens the Masterclass's lesson on the PATH, in the page's language: the same pictures, step by step, and who repeats `WIDE1-1` and `WIDE2-N`.

### Radio only

The APRS-IS rules say that an iGate does not put on the internet a packet whose path holds `NOGATE` or `RFONLY`. An iGate may honour that; it is not required to.

A station marked **Radio only** (the tickbox beside the path, under **Path** in the header of a conversation) gets `RFONLY` as the last element of the path of every frame you send to it: each attempt of a message, each ack of one of its messages and each answer to one of its queries. With a path of Direct only `RFONLY` is the frame's only path entry. A path that holds `RFONLY` or `NOGATE` already gets no second one.

A message that came to you with `RFONLY` or `NOGATE` in its path is acked with `RFONLY` too.

A path of 8 digipeaters has no room for it. A message to the station is then refused with `path too long for Radio only`. An attempt that is due waits (it is not used up; the log says why once). An ack or an answer is not sent. The email gateway `EMAIL-2` is on the internet and can never be Radio only.

## The radio of a message

With one radio on, every message goes on it and nothing here applies. With several radios on that can send, each conversation has one radio, which the daemon chooses when a message goes:

1. the radio you chose for the station in Path, while it is on;
2. else, for half an hour after the station's last message to you that came direct, the radio that message came in on, so that your reply goes back the way the message came;
3. else among the radios that heard the station itself (not a copy through a digipeater or an iGate) the one that did in the last six hours, a local one (Packet, LoRa) before a Mercury radio when both did, else the one that did last;
4. else, for a station heard only through others, the radio that heard it in the last six hours, local first, else the one that heard it last. A copy that an iGate put on the air from the internet counts here, never as heard direct;
5. a call no radio heard goes on a radio that can send, by the order of the boxes in Settings → Radio: the topmost one that is on ([radio.md](radio.md#what-goes-on-which-radio)). So does a text to `CQ`, `ALL` or `QST`, which is no station.

A radio whose frequency has moved to another band since it heard the station counts as not having heard it, in steps 2 to 4 and for an answer back through a gateway: the station was heard on the band the radio has left. The band is that of the radio's frequency, as its Radio control reads it ([radio-control.md](radio-control.md)) or as it was chosen, and is followed only while NeoAPRS runs: after a restart what was heard before counts again.

A message keeps the radio of its first attempt for all its retries, after a restart too. It moves when you choose another radio in Path, or when its radio is switched off or removed; a message that went on another radio only because its own was off goes back to its own once that is on again. A message that no longer fits the radio it moves to fails with its reason.

- **Path** starts with the row **Radio**: **Automatic**, which names the radio it gives now ("Automatic: Mercury"), then each radio that is on and can send, by its name. A choice applies from the next attempt and is kept for the call across a restart; forgetting the station forgets it too.
- **Path and Radio only** under it belong to the radio in force. On a Mercury radio the line under the path says the radio's path ("Default: WIDE1-1"), or for a station heard there through a gateway the way back, "Default: via Q2GATE,OH2RCH-2".
- **A path on Mercury** is for that station only: its messages and acks go by it instead of the radio's. From a Mercury radio, to reach a station behind another station's gateway, put that station's call first and then the digipeaters on the far side in the order your message must take them: `Q2GATE,OH2RCH-2,OH2RDK-7`. The answer comes back by itself, through the same digipeaters.
- **The bytes left** under the text follow the path as you type it, and a path that leaves no room for any text is orange and not saved. The path you set for a station on one radio is not used on another.
- **A call that was never heard** has the same Path box. Automatic names the radio the message will go on ("Automatic: Packet"), so you see it before Send; the radio and the path you choose are kept for that call and stay once it is heard.
- **The station panel** of the Stations tab has the same Path box, and its questions go on the station's radio.
- **An ack or an answer** goes back on the radio the message came in on, whatever the conversation's radio is. A message heard only on a radio that receives, or on one switched off or removed since, is acked on the radio a message to that station would take; a query heard only there is not answered.
- **Email** (`EMAIL-2`) goes on the one radio chosen in the Email tab ([email.md](email.md#which-radio)). The Path box of the gateway shows that radio greyed: it is chosen there and nowhere else.
- **The length.** Every message of 67 characters fits a Mercury frame by the radio's Default path; each call of a longer path takes 7 bytes from it. A message that does not fit the frame of its radio fails at once, and its state reads "too long for the radio" in place of the attempts; **Retry** says by how many characters to shorten it.

## Encrypted messages

**For exceptional circumstances only.** The NeoAPRS you download does not include encrypted messages. They exist only in a build made from the source with the build switch `NEOAPRS_ENCRYPTION=1` ([development.md](../development.md#encrypted-messages-are-a-build-switch)), and even then only when the daemon is started with `--encryption` ([commands.md](commands.md#the-daemon)).

In such a build a message can be locked so that only one station can read it. Without the build switch and the flag there is no Key menu, no padlock and no **Encrypted messages** group in Settings, and nothing locked is sent. A download without the feature shows a locked message that arrives as the text it came as.

How it goes:

1. Each station has a key of its own, made the first time it is needed and kept in the data folder (`message.key`, private to your user). **Key** in the header of a conversation opens a box where **Send my key** sends yours to the station as an ordinary message. Nothing is sent by itself, and the station has to send you its key the same way.
2. The key a station sends is kept at once and shown in that box with its fingerprint, 16 characters in four groups, and when it was heard. Your own fingerprint is in Settings → Encrypted messages.
3. Compare the fingerprints with the other operator by voice, or some other way than the air. The same on both sides means the key is the station's. A key announcement is only a message from a call, and anyone can send one in another station's name.
4. When both keys are here a padlock stands before Send. Pressed, the message is locked: it is at most 34 bytes (the counter counts bytes), it may have letters such as ä and ö, and it goes to one station at a time. A locked message has a padlock beside its time.

What it does not protect:

- **The first key heard is trusted.** If someone sends a key in a station's name before the real one arrives, your locked messages to that call are for them until you press **Forget key** (twice, in the Key menu). The next key the station sends is then taken. A different key sent while one is kept is not taken; the thread shows "A different key: not taken".
- **A locked message that is recorded and sent again** is shown as new, and acked, when it comes with another message number or more than half an hour later. Nothing in it says when it was written.
- **A locked message that arrives before the sender's key stays shut.** It reads "Encrypted; no key to read it here" and is not opened when the key comes later: ask the sender to send it again.
- **The lock covers the text only.** The calls, the time and the length of every message are on the air for anyone to see.
- **A new key of yours** (Settings → Encrypted messages) is not known to the stations that have the old one. Each of them must forget your key and be sent the new one.

## How a packet reached us

The path of a received packet lists up to 8 digipeaters, and each has a has-been-repeated bit, written as a star (`OH2RCH-2*`). A digipeater that repeats a packet usually puts its own call in place of the alias it used (`WIDE1-1` becomes `OH2RCH-2*`). So the starred addresses, in order, are the **route**, and the last of them is the station whose transmission you heard.

- A starred alias (`WIDE1*`, `WIDE2-1*`, `TRACE2-1*`, and `WIDE`, `TRACE`, `RELAY`, `ECHO`, `GATE`, `TEMP`, `TRACK`, `SAR`, `ARISS`, `APRSAT` with a digit and an SSID, or a regional alias of two or three letters and a digit such as `SS3-3`, `FI2-2`, `HOP7-7`) is a hop whose call is not known: an anonymous one, written `?`.
- An address without a star has not been used and is not part of the route. A packet with no starred address came straight from its sender.
- Examples: `OH2RCH-2*` is "via OH2RCH-2"; `OH2RCH-3*,TRACE2-1` is also "via OH2RCH-3"; `WIDE1*,OH2RCH-2*,WIDE2-2` is "via ? → OH2RCH-2"; `OH2RCH-1*,OH2RCH-3*` is "via OH2RCH-1 → OH2RCH-3".

The route is worked out when the packet is heard. It is shown in the Packets tab and with every message that came in or was overheard. Of two copies of a message that arrive by different routes, the first heard is kept; both copies stay in the packet log with their own paths.

For each station NeoAPRS counts how many of its packets came direct and how many by each route, from the packets heard since the start and the latest 2000 that the database kept. It keeps the 8 most frequent routes of a station. When a ninth comes, the one with the fewest packets goes, the one heard longest ago first.

- The **best route** is the one most packets came by, direct included. With equal counts the one with fewer hops wins, then the one heard last.
- The **suggested path** (the Stations card says "send by ...") is that route turned round, because the station that repeated the packet last, nearest to you, is the first digipeater of a packet you send back. Direct suggests an empty path. "via OH2RCH-2" suggests `OH2RCH-2`. "via OH2RCH-1 → OH2RCH-3" suggests `OH2RCH-3,OH2RCH-1`.
- When the best route has an anonymous hop there is no call to name, and the suggestion is the Default path of the radio that heard the station last (`WIDE2-2` on Packet, `WIDE1-1` on LoRa and Packet on HF); the card says "unknown repeater".
- No route is known for an object or an item, for your own station and for a station none of whose packets are left.

**Heard direct.** NeoAPRS also keeps when each station last came direct: the time of its latest packet with no repeated address in its path (not a third-party packet). A station heard direct in the last hour has a green ring on the map. A station heard direct has a check mark after its call in the Stations table and on its card. The share of a station's packets that came direct is counted over the packets counted for the station (direct, by a digipeater, from the internet).

### Packets from the internet

An iGate that hears a station on the internet (the ack of a message you sent, a reply) puts it on the air wrapped in a frame of its own with its own call as the source. The information field starts with `}` and holds a whole packet in the text form. NeoAPRS opens the wrapper, one level only.

From then on the sender is the station inside the wrapper:

- an ack or a reject from it settles your message;
- a message from it is received and acked to it;
- a position or an object report updates its station and not the iGate's;
- a packet with your own call inside is ignored, as an echo is;
- a message heard both direct and from a gate is one message.

A station on the internet may have a name that is no radio call: a D-STAR gateway's `OH2XYZ-L`, an SSID above 15 (`OH2XYZ-20`), or more than six characters (`WINLINK`). Its messages are shown and acked like any other, and you can answer them; your answers go out on the radio for an iGate to pass on. Your own call and the stations you hear on the radio are always radio calls.

The route of such a packet starts at the gate: "via OH7JHF-1 (internet)", or "via OH7JHF-1 (internet) → OH2RCH-3" when the gate's frame was repeated. It counts as "from the internet" and **never for the suggested path**: the gate is not a digipeater of the way back, because the sender is on the internet and nothing says it can be reached by RF through that gate.

## What is kept

Every message is stored while the daemon runs: each message to you, each message you send with every change of its state and attempts, and the ack or reject you receive.

A message to another station that you only hear is kept too, as *overheard*. A message to a bulletin, announcement, group, `ALL`, `CQ`, `QST` or the weather service belongs to the board, not here. A query and a telemetry definition are in the packet log only. An overheard message is kept once for a repeat or a digipeater's copy within 30 minutes, and never acked. The acks and rejects of other stations are not messages.

Overheard messages are no conversation. The page lists them only when **Show overheard** is on, a pair of stations at a time.

Nothing is dropped. Every message, overheard ones included, is held and shown, and the daily clean-up leaves messages alone. A message goes only when you delete it. The one bound is a database with more than 10000 messages: a start then takes the latest 10000 and says so in the log as a warning, and the older ones stay in the database.

**Deleting.** The x of a conversation row removes every message of the conversation: the messages you sent to the station and the ones it sent you, from the database and from every page. Messages still being sent are cancelled first. Messages you only overheard stay, and so do the station's path and timeout. The call is read as a call (`oh2rdg` is `OH2RDG`), and SSIDs are different stations. For an overheard pair the x removes every overheard message from the first call to the second; your conversations are not touched.

A message that is deleted and heard again within 30 minutes is not kept again.
