# Messages

The **Messages** tab holds APRS text messages: one conversation for each other call. On top of the list each radio has a CQ chat (a line to everyone who hears that radio). Under it, in the box **On the Internet**, are two conversations over the internet: Sked (chat of the NeoAPRS stations) and Neo (questions and feedback).

- Every message is kept in the database; a restart goes on where NeoAPRS stopped.
- Bulletins: [message board](bulletins.md). Mail: [email gateway](email.md) (own tab).

## Sending

| Item | Rule |
|---|---|
| Addressee | Call with optional SSID, upper case. Your own call is refused (your base call with another SSID is another station). |
| Text | At most 67 characters of printable ASCII. An accented letter is refused. No `\|`, `~`, `{` or control character. Must not begin like an ack or reject (`ack12`). A refusal names the reason. |
| Id | Next free id: `01` to `99`, then `A0` to `ZZ`, `0A` to `9Z`, `00` (1296 in all), skipping ids of messages still being sent. |
| Packet | From your call to `APZNEO` by the digipeaters of the station's path ([below](#how-the-path-of-a-message-is-chosen)). The text is followed by `{id}`; the closing brace says you know reply-acks ([below](#reply-acks)). |

With the defaults, "Hello Pekka" to OH2RDG is:

```
OH2GBA>APZNEO,WIDE2-2::OH2RDG   :Hello Pekka{01}
```

Sent once, without id, never retried, kept as *unconfirmed* with one attempt:

- a line to `CQ` from a CQ chat ([below](#the-cq-chats));
- a message to a bulletin (`BLN0` to `BLNZ`, `BLN3HAMS`, `NWS-xxxxx`, `SKY`, `CWA`);
- a query from the menu of the Stations table (`?APRSP`, `?APRSS`, `?APRSD`, `?APRST`: see [Page](page.md)). The thread shows it as a small grey line "You asked for its status" with the time, not a bubble. The answer is the station's own packet or message. The same query to the same station is not sent twice within 60 seconds.

### Attempts

No setting. A message is sent again until the addressee answers: 4 attempts, 0, 32, 64 and 128 seconds after the first. To the email gateway 2 attempts, at 0 and 32 (its acks rarely reach you). The answer to the last attempt is waited for 240 seconds, then the message has *failed*.

- The first two attempts go by the path known to reach the station, the third and fourth by a wider one ([below](#how-the-path-of-a-message-is-chosen)).
- An ack quoting your id makes the message *acked*; a reject makes it *rejected*. Either ends the attempts. One that comes late still settles a message that has failed, is unconfirmed or was cancelled.
- **Cancel** stops a message that is being sent or queued. **Retry** sends a failed, unconfirmed, rejected or cancelled one again from the first attempt, same id. The small trash can beside Retry deletes such a message from the conversation (press twice).
- RX only (top right switch, [beacon.md](beacon.md#rx-only)): a new message is refused with "RX only: nothing is sent"; messages being sent wait with no attempt used and no failure, and go on when transmitting is switched on. Acks of messages you receive are not sent meanwhile.
- Radio not connected: a due attempt waits, none is used up, running waits move on by the time the radio was away, the log says so once. A message written then is kept and its first attempt goes out when the radio is back. After a restart the schedule goes on from the latest attempt made.

### One message to a station at a time

Only one of your messages to a station is on the air at a time. A second one waits (*queued*: quiet bubble with a clock, "waits for the message before"; no attempt made) and goes when the first is acked, rejected, failed or cancelled, so the station gets them in order. **Cancel** on the first lets the next go at once; **Cancel** on a queued one stops it unsent.

- Messages to different stations do not wait for each other (another SSID is another station).
- A message not expected to be acked never waits and holds nothing up: the email gateway's, a bulletin, a line to CQ, a query.
- On a Mercury radio, a LoRa radio and Packet on HF the second and third attempts come up to 20 seconds later (a random pause).
- A failed message you **Retry** while another to the station is on the air waits its turn, ahead of messages written after it.

### The pace

Your attempts, of any messages, go out one at a time, at least 10 seconds apart; the first at once. Messages written together (such as one text to several stations) wait in order of writing in the state *sending* with no attempt used. Retries of different messages keep the pause too. Acks and answers to queries are not held back.

### A message that waits

A message that cannot go yet says why in the place of its state:

| Text | Cause |
|---|---|
| **waits for the message before** | An earlier message to the same station is still on the air ([above](#one-message-to-a-station-at-a-time)). |
| **waits: the channel is busy** | Another station's signal is on the channel ([radio.md](radio.md#the-mercury-radios-box)). |
| **waits: the radio is transmitting** | A frame is on the air, of another message or of yours. |
| **waiting for the radio** | Its radio is not connected, or no attempt is made yet. |

**Send now** (small button before **Cancel**) makes the next attempt at once, once: it skips the wait for the message before and the wait before a retry, and counts as one attempt. It never talks over a busy channel or a frame on the air: the attempt then goes when the channel is free, and a press not usable within 30 seconds lapses (the message waits its turn again). The 10 seconds between your frames still hold. Send now is off while RX only, while the radio is not connected, when no attempt is left, and for 10 seconds after a press.

### Unconfirmed

A message given 1 or 2 attempts (the gateway's, a bulletin's, a CQ line, a query) that used them without an ack is *unconfirmed*, not failed: a hollow check on the page; the thread says "sent once, no ack" or "sent twice, no ack". The cross (*failed*) is for 3 attempts or more. An ack or reject that comes later still settles it; Retry sends it again. The email gateway's acks reach you only if an iGate within reach puts them on the air.

## Receiving

A message is for you when its addressee is your call with its SSID exactly (no SSID and `-0` are the same). With OH2GBA-7, a message to OH2GBA-7 is yours; those to OH2GBA and OH2GBA-9 are other stations'.

- A [query](beacon.md#answers-to-queries) is not kept; one with an id is acked. The channel definition of a telemetry station (begins `PARM.`, `UNIT.`, `EQNS.` or `BITS.`) is neither kept nor acked, whatever id it carries. The Packets tab has both.
- Any other message is kept (direction in, from the packet's source). With an id it is answered with an ack by the sender's path. For message 12 from OH2RDG-7: `OH2GBA>APZNEO,WIDE2-2::OH2RDG-7 :ack12`.
- Without an id it is kept and not acked. A repeat within 30 seconds (same sender, addressee and text, such as two digipeaters' copies of an auto-reply) is not kept again.
- A text that reads as an ack or reject (`ack12`, `rej12`) is one only when it quotes the id of a message of yours to that station. Otherwise it is a person's words ("rejoin", "ackbar"): kept as a message without id, not acked.

**When the ack goes:**

| Message heard | Ack |
|---|---|
| Direct, or on a Mercury radio, a LoRa radio or Packet on HF | At once. |
| Through a digipeater or from an iGate | 4 to 6 seconds after the last copy was heard, never more than 10 seconds after the first (an ack in the middle of other digipeaters' copies is lost). |

- A copy heard direct while the ack waits sends it at once.
- Under RX only no ack is sent. An ack whose radio cannot send for a moment waits, and is dropped a minute after it was due; the sender has tried again by then.
- One ack goes out for each burst of copies. A further copy (same sender, id and text) is acked again only 30 seconds or more after your last ack of it (a sender that did not hear you); a copy by the same route as the one acked, 10 seconds or more. Three copies in six seconds cost one ack.
- Same id and text from the same station within 30 minutes is a repeat, kept once. After 31 minutes it is a new message and acked at once; so is a new text with an id already used (a sender that restarted its numbering).
- The time of your last ack is held in memory: after a restart the first copy is acked again.

Ack budget for each radio, against a flood of messages:

| Radio | At once | Then one more every |
|---|---|---|
| Packet (not on HF) | 10 | 6 seconds |
| Mercury, Packet on HF, LoRa | 5 | 20 seconds |

The last ack of the budget is kept for stations you wrote to. A message over the limit is kept and shown as any other, but not acked: its sender sees no ack and its program sends it again. The log says how many acks were left unsent.

### Reply-acks

A message may carry an ack for the other station's latest message in its own number: `{MM}AA` (`MM` its id, `AA` the id of the other station's message). `{MM}` alone says the sender knows the form. Every message you send has the number in that form; the normal ack frames go out too. Message 05 from OH2RDG that said `{05}`, and your answer, message 01:

```
OH2GBA>APZNEO,WIDE2-2::OH2RDG   :ack05}
OH2GBA>APZNEO,WIDE2-2::OH2RDG   :Moikka{01}05
```

- Every attempt of a message to a station carries the id of the latest message that station sent with such a number, until the station acks or rejects a message of yours, and for 30 minutes at most.
- A message is acked with an exact copy of its number: `{05}` as `:ack05}`, `{05}01` as `:ack05}01`, the old form `{05` as `:ack05`. The `AA` of `{MM}AA` settles your message with that id to that station as an ack does.
- An ack `ackMM}AA` acks your message `MM`.
- A message sent as `{MM` without the closing brace is owed nothing.
- The `AA` is not part of the kept text: a repeat with another `AA` is a repeat.

## The Messages tab

Laid out by the tab's own width (the panel beside the map can be narrow on a wide screen).

| Width | Layout |
|---|---|
| 600 px or more | Two columns: list at the left, open conversation at the right, a vertical line between. With none open the right says "Choose a conversation, or a station's Message button". |
| Under 600 px (phone, narrow panel) | One at a time. The list shows until you pick a conversation; then the conversation shows with a back arrow `‹` at the left of its header (Esc does the same; focus returns to the row). |

Resizing keeps the same conversation open.

### The list

Box **Messages**: head has the (i) beside the title, the count of conversations and **+** at the right end. From the top:

1. **The CQ chats**, one for each radio that can send, always first ([below](#the-cq-chats)). While several radios can send, each is named by its radio's tag.
2. Under a line, the conversations with stations, newest message first.
3. **Show overheard** and **Services**.
4. Foot line: only **Delete all**, at the right ([below](#deleting)).

Box **On the Internet** under it has **Sked** and **Neo** ([Sked](#sked), [Neo](#neo)); they stay in sight whatever came in last. With the project's server off (`update/server` false, [settings.md](settings.md)) the page has neither, and the top bar shows the project's mail address in place of **Help & feedback**.

- A row has: name (call, overheard pair, CQ, Sked or Neo), age, last text on one line ("You: " before one of yours; "You asked for its status" for a query), the number of lines in since you last looked, and a trash can at the right end.
- Open conversation: filled row. One with unseen messages that is not open: bold text and a bar at the left. A row is a button, so Tab walks the list. Right click on a row copies its call (both calls of an overheard pair).
- A conversation starts from a station: the **Message** button of its card on the map or in the Stations table opens or creates it.
- **+** opens the window **New conversation**, for any call: type the **Call**, and while several radios that can send are on, pick the **Radio**. For a station already heard it is filled in (the radio its messages would go on now; not stored, so the rule [below](#the-radio-of-a-message) goes on choosing). For a call no radio heard it says **Choose** until you pick one; that choice is kept for the call, as a choice in its **Path** is. **Write** (or Enter) opens the conversation; **Cancel**, the cross or Esc close the window.
  - **Write** is off for a call a message cannot go to, your own call, and while no radio is chosen. A message to the email gateway goes the way the Email tab sends mail, shown in the window and not chosen there.
- **Show overheard** (with an (i)): off by default, remembered. On, the messages two other stations sent each other are listed as one conversation for the pair, "OH2AAA > OH2BBB", named by the one who wrote first; its thread has both directions in order heard, each line with who wrote it.
- **Services**: folded until opened, remembered. Starts a message to a service station ([below](#messages-to-services)).
- Seen: a message counts as seen only while its conversation is open and visible (Messages tab on show, panel not folded, page visible (a page in a background browser tab keeps counting), and on a narrow tab the conversation shown, not the list). What was seen is kept in the browser.
- The count of unseen messages is a badge on the Messages tab, on the handle of the folded panel, in the header (a click opens the newest conversation with something new) and in the browser tab title (`(2) NeoAPRS`).

### A conversation on the map

A conversation with a station, a CQ chat or Sked can stand over the map as a card, beside the Packets and Monitor cards. Drag its row onto the map (mouse: press and move; touch: press and hold a moment, then move; a plain drag on touch scrolls the list). Ctrl+Enter or Ctrl+click on a row makes its card. A plain click still opens it in the tab.

- The card has the lines and the box to write in; it moves, resizes and closes (its cross, or Esc) like other cards; place and size are remembered for each.
- A conversation is one card at most; at most six cards: a seventh replaces the oldest. Esc closes the card the focus is in.
- A conversation on the map is not also open in the tab: opening it in the tab takes its card off the map.
- On a phone there are no such cards.

### Messages to services

Open **Services**, pick a service, press **Write**: the conversation with the service's station opens with the fixed start of the text in the box; you complete it and press **Send**. A box that already holds text is left as it is. An ordinary message, acked like any other. The choice is remembered.

| Entry | To | Text starts with | What you add |
|---|---|---|---|
| APRS Thursday | `ANSRVR` | `CQ HOTG ` | your greeting; it counts on a Thursday (UTC) and must reach the internet through an iGate |
| ANSRVR | `ANSRVR` | `CQ ` | the group, then your text: everyone in the group gets it, and you join it |
| APRS OTA, Who is on the air | `OTA` | `CQ` | nothing: the answer lists the stations hosting an op |
| APRS OTA, Chase an op | `OTA` | `CHASE ` | the host's call and a short text; then send your position within 5 minutes |
| APRS OTA, Host an op | `OTA` | `HOST ` | a short description of your op; then send your position over the radio within 5 minutes |

### The conversation

- Header: the call (and the back arrow on a narrow tab) and a small **Path** button at the right. It opens a box with the radio the messages go on (while several radios that can send are on) and the path they go by, which ends in `RFONLY` while the station is [Radio only](#radio-only) ([below](#the-radio-of-a-message)); Esc or a click outside closes it. A dot on the button says something in it is not the default. An overheard pair has no Path and no box to write in (only bubbles).
- While several radios that can send are on, the tag of the radio the messages go on stands after the call (**Packet**, **20 m**); hover: "Messages to this station go on radio 20 m".
- Thread: bubbles, yours at the right and theirs at the left, scrolled to the newest. Under your message, small: time, mark and state with the attempts ("attempt 3 of 4" while being sent), **Retry** or **Cancel** where they apply, and the chain of digipeaters ([below](#the-chain-of-a-message)). A message in shows its route in small type ("via OH2RCH-2"), preceded by the tag of its radio while several radios are on.
- When the radio measured the signal of a packet in, the SNR ends that line ("Mercury direct · SNR −3 dB", whole dB; also RSSI in dBm for a radio that gives it, a LoRa board). A radio that measures none, a KISS TNC, leaves it out.
- Marks on your messages: clock = being sent or queued; check = acked (title: time of the ack and the ack's SNR when measured); hollow check (ring with a check) = sent, no ack expected; cross = failed or rejected; dash = cancelled. A message in has its time only.
- Box to write in: bottom, one line: text, bytes left of the 67 ("67 left"), **Send**. Send is off while the radio the messages go on is not connected (title "The radio is not connected", or "Mercury: not connected" with the radio's name while several are on) and while the text is empty or too long. No To field: the conversation is the station.
- What you typed stays in its own conversation when you go back to the list or open another.
- **Esc** deselects the open conversation (wide tab as narrow). An open Path box takes the first Esc. A text box with text keeps text and conversation; empty, Esc goes through.
- The **trash can** on a row deletes the conversation after two clicks ("sure?" for 5 seconds) ([below](#deleting)). A single message of yours that failed, was rejected, was cancelled or got no ack has its own small trash can beside **Retry**.

### The chain of a message

Under a message of yours the thread shows the digipeaters its latest attempt went by: `you → OH2RCH-2 → OH2RDG → OH2CUB-7`. Only the latest attempt's chain is shown (the line above says which attempt).

- A copy of your message heard again (also one an iGate gated back) is linked to its attempt, and each hop of the path it was heard with is marked used. A used hop implies the hops before it, so `OH2RCH-2,OH2RDG*` shows both.
- A hop heard has a check. A hop not heard is grey with `?`; its title says "beyond what this station can hear" when that digipeater was never heard direct. A hop seen only in a copy gated back from the internet is blue with `internet`.
- The recipient at the end: plain on the ack, orange on failure, grey while the message waits.
- While several radios are on, the chain names the radio of the attempt after the first chip (`you Mercury → OH2CUB-7`; hover "sent 12:03 on radio Mercury"). An attempt on a Mercury radio shows the path it went by: the radio's, the way back to a station heard through a gateway ([how](repeating.md#messages-and-their-answers)), or a path you set for the station there.
- Acks and copies of other messages are not linked. The chain goes with the message when it or its conversation is deleted; a retry starts a new chain.

### One text to several stations

Ctrl+click (Cmd+click on a Mac) several stations, then **Message these 3** on the map. The tab opens a group compose in place of a conversation. A call that is not a call, `EMAIL-2` or a repeat is left out.

Header: recipients as chips (a click takes one out; the last one out closes the compose) and a close button. Bottom: text, "67 left", **Send to 3**. Esc closes it, except while its text box has text. Send makes one ordinary message to each recipient, each with its own id, ack, attempts and conversation, leaving one after the other at [the pace](#the-pace). The compose then closes and nothing is opened. Its text is kept apart from the conversations' drafts.

### The CQ chats

A party line on one radio: what you write, every station that hears that radio reads. Each radio that can send has one, named **CQ**, at the top of the list; its head says "Chat for everyone".

- Shows the lines heard on that radio written to `CQ`, `ALL` or `QST`, oldest first, each with time, writer and text. A digipeater's copy of a line is the same line, shown once. The first line of each day has the day above it. Right click on a line copies its text or its call.
- Lines that reach NeoAPRS only over the internet are not shown (Sked is the chat of the internet).
- A line you write goes out once on that radio as a message to `CQ` by that radio's path. At most 67 characters, the counter shows what is left, nobody acks it, so no mark. **Send** is off while RX only.
- Digipeaters repeat these lines like any packet. A gateway between two of your radios does not pass them (it passes only what is addressed to it, [repeating.md](repeating.md)).
- A line from another station counts as new and tells you under the tick **Chats** ([notifications.md](notifications.md)).
- The trash can on the row empties the chat after two clicks; the chat stays.

### Sked

Chat of the stations that run NeoAPRS, over the internet (through the project's server, never on the air), to agree a time and frequency for a test. The frequencies the project suggests are in the menu of the radio in the top bar ([radio-control.md](radio-control.md)).

- Lines oldest first, each with time on the page's clock (whole date in the hover), call and text. The list shows its newest line; while you scroll back it stays where you are when a line comes. The first line of each day has the day above it. Right click on a line copies its text or call.
- Head: "Chat of NeoAPRS operators over the Internet, to arrange tests", and **Connected** or **Not connected**.
- Write in the line at the bottom, Enter or **Send**. Lines carry the call of the My station tab with its SSID. Without a call the line is off; reading works.
- Type `@`: a list of the calls in the chat opens; pick one with arrows and Enter or Tab, or a click.
- A line is at most 200 characters. Emoji are welcome (flags and joined ones too); characters that show nothing are taken out. Other people's lines are shown as text.
- The text stays until the chat has your line. If it could not be said (too many lines from here in a minute, chat closed, server not reached), the short note at the bottom of the page says why and the text stays to send again.
- The chat keeps the newest 100 lines. The project can close it: it then says "Sked is closed.", the line is off, what was said stays to read.
- NeoAPRS reads the chat every 15 seconds while it runs, a page open or not. A line of another station counts as new and tells you under the tick **Chats** ([notifications.md](notifications.md)), once for lines that came together and at most once a minute. Your own lines, and those there when you first started NeoAPRS, never tell you.
- Only a line you write is sent, with your call and the number your installation sends with its update check. A new installation can write about ten minutes after its first start.
- Sked's row has no trash can; **Delete all** leaves it alone.

### Neo

Where you ask how to do something, say what does not work, or send an idea. In the box **On the Internet**. **Help & feedback** in the top bar opens it and flashes its name (on a phone the button is under **More**), as does **Feedback** in the window of **Check this computer** ([support.md](support.md#check-this-computer)).

The conversation starts with a line from NeoAPRS and a few examples. Write in the line at the bottom (at most 1000 characters), **Send**.

- State under your line: **Sent**, **Queued** (waits its turn), **Working** (answer being made).
- The answer comes back in the same conversation, in the page's language, and tells you as a message does ([notifications.md](notifications.md)). Feedback is thanked and kept for the developer. When no answer can be made at once, Neo says "Thank you, received." and the developer answers there later.
- An older version than the latest is asked to update first.
- With each line goes, unasked: the line, the logs and the radio traffic of the last hours (packets heard and sent, and the file **Download logs** makes, [support.md](support.md#saving-the-file)), the installation's number, the page's language, the NeoAPRS version and the kind of system. Your home folder and the names of your account and computer are taken out of the logs first.
- The project's server passes your line, the conversation so far and the support file sent with the line (passwords, keys and tokens only said to be set; the newest part of the logs) on to an outside AI service that writes the answer; Neo says so when asked what it can see. The server keeps the logs and the file of a line for 7 days, the conversation for 180 days after its last line. The project keeps each line with its answer in its own list and as a mail, with no end date ([What leaves your computer](privacy.md)).
- NeoAPRS reads the conversation with a key it makes with your first line. An installation that never wrote reads it only when the update check says the project wrote first.
- **Download logs** at the head of the conversation saves the file of logs ([support.md](support.md#saving-the-file)).
- Without internet the line stays as sent and goes when the connection is back.
- At most 20 lines a day from one installation; past that a line of ours says so, your text stays in the field, and the next UTC day it works again. At most 12 answers a day; past that a line gets "Thank you, received." and the developer answers later.
- A copy run from the source code, or with the update check off, cannot write to Neo: its line is off.
- Neo's row has no trash can; **Delete all** leaves it alone.

### Deleting

- **Trash can of a row**, two clicks: removes every message of the conversation (sent and received) from the database and every page. Messages still being sent are cancelled first. Overheard messages, the station's path and Radio only stay. On an overheard pair it removes the pair's overheard messages, both ways (your conversations untouched). On a CQ chat it empties the chat, which stays.
- **Delete all** in the foot line, pressed twice ("Really delete all?"): removes every conversation, overheard ones too, and empties the CQ chats (they stay). It leaves Sked, Neo, the mail of the Email tab, and the paths and Radio only you set for stations. Off while there is nothing to delete.
- A message deleted and heard again within 30 minutes is not kept again.

## How the path of a message is chosen

No choice is needed. NeoAPRS learns, for each station and radio, the path that reaches it. Each attempt picks its path when sent:

1. A path of its own for the station on that radio ([below](#a-path-for-each-station)): every attempt goes by it.
2. Else, with a **learned** path on that radio: attempts 1 and 2 go by it, attempts 3 and 4 by a **wide path**.
3. Else every attempt goes by the path of the radio (its **Path** in Settings, Radio). At **Default** that is `WIDE2-2` on a Packet radio, `WIDE1-1` on a Mercury radio, a LoRa radio and Packet on HF.

The choice is made again at every attempt, so a path learned while a message is being sent counts for the next attempt. The numbers (an hour, 2 attempts) are not settings.

The **learned path** to a station on a radio is, in this order:

- The path of the attempt the station last acked on that radio, so the next message starts on a path that worked. Kept while NeoAPRS runs; on a Mercury radio for an hour.
- Else the way its packets come on that radio, turned round: no digipeaters when most of its packets of the last hour came direct, else the latest route they came by (heard "via OH2RCH-1 → OH2RCH-3", sent by `OH2RCH-3,OH2RCH-1`). With nothing heard in the last hour, the latest of the routes kept for the station counts.
- On a Mercury radio, for a station heard there through a gateway: the way back through it ([below](#the-radio-of-a-message)).

A route with a hop whose call is not known (`WIDE1*`), and a packet that came from the internet through an iGate, are never used. Copies of one packet that came by several digipeaters count as one packet.

The **wide path** of attempts 3 and 4 is the radio's path with the digipeater that first carried the station's packets added after it, so a fill-in digipeater near the station that takes only a packet naming it still takes this one: `WIDE2-2` and a station heard via `OH2RCH-1 → OH2RCH-3` give `WIDE2-2,OH2RCH-1`. On a Mercury radio it is the gateway nearest you and `WIDE2-2`. Where the station was heard direct, or the call would not fit, it is the radio's path alone.

- `RFONLY` or `NOGATE` in the radio's path stays at the end of every one of these paths.
- An ack goes back the way the station's packets come, else by the path last acked, else by the radio's path; a path you set for the station comes first.
- The message to the email gateway `EMAIL-2`, bulletins, lines to CQ and answers to queries always go by the radio's path.
- The path of each attempt is in the delivery chain ([above](#the-chain-of-a-message)).

## A path for each station

A station can have a path of its own, which overrides the choice above: the digipeaters that everything you send to it goes by (its messages, every attempt, their repeats, and the acks of the messages it sends you). The requests to all stations round you (Nearby tab's Ask around, Objects tab's Local info) go by the path of each radio they go on.

- Up to 8 digipeater calls separated by commas, checked as a radio's path is, or `DIRECT` for no digipeaters. An empty field is **Default**, the choice above.
- It belongs to the call as written (OH2RDG and OH2RDG-7 have one each) and to the radio it was set on: with several radios a station may have one path on each.
- A change counts from the next frame; a message being sent goes on by the new path. The paths are yours, kept apart from the station cache: they survive a rebuilt cache and a restart.
- Set it in the field under **Path** of a conversation (and of the Stations tab's panel), or with the [path builder](#the-path-builder) beside the field. Saved when you change the field and leave it (Enter does it). The x beside the field, the builder's **Default**, or emptying the field gives the choice back to Default.

The empty field shows in grey the path the next message takes. One line under it says what messages go by (`WIDE2-2` is a Packet radio's Default, as in these examples):

| Line | Meaning |
|---|---|
| **Default: via OH2RDG,OH2RCH-2, then WIDE2-2** | Learned path for attempts 1 and 2, then the radio's path (which the wide path starts with). |
| **Default: direct, then WIDE2-2** | The station is heard direct. |
| **Default: WIDE2-2** | Nothing learned. |
| **Your path: ...** | You set one. |

The line is worked out when the station's row is sent, so it follows the station's next packet.

### The path builder

Every field that takes a path has the same small button beside it: a station's **Path** (conversation and Stations tab panel) and each radio's **Path** (Settings, Radio). It opens the **path builder** over the page, starting from the path in the field (while at **Default**, from the path Default sends). Nothing changes until you press **Use**.

- **The picture** draws the path as the packet travels: you at the left, one station per hop, the destination at the right. A fill-in digipeater (`WIDE1-1`) is a house with an antenna; a wide-area or named digipeater a tower. Under each is the element as it reads when the packet reaches it (`WIDE2-2` is two towers: `WIDE2-2` then `WIDE2-1`) and, while there is room, **fill-in**, **wide-area** or **digipeater**. The picture loops (each sending station's reach and waves, then a tick at the far station). The x on a hop takes it out (`WIDE2-2` becomes `WIDE2-1`).
- **PATH** is the path as text, upper case, to read or type; Enter is **Use**. The line under it names the first thing wrong (it keeps its room, empty while all is well); at its right the hops in all ("2 hops", or **Direct**).
- **Digipeaters heard** lists the digipeaters the radio of the path heard: calls that were the last hop of a route it heard, and stations with a digipeater's symbol. Those heard in the last hour come first, the one that repeated most packets for you first; each line has that number, when it was last heard direct and how far it is. A click names it in the path in place of the generic hops, keeping the hops in all (two at most): `WIDE1-1,WIDE2-1` becomes `OH2RDK-7,WIDE2-1`.
- With a digipeater named, the list becomes **Next to OH2RDK-7**: digipeaters seen next to it in the routes counted for the stations, the one seen for the most stations first, for a second named hop. With two named it is off.
- **Fill-in digipeater** puts `WIDE1-1` in the path (any digipeater near you takes it). Only while the path has no hop: `WIDE1-1` goes first, and once.
- **Wide-area digipeater** adds `WIDE2-1`, a hop only wide-area digipeaters take; a second press makes it `WIDE2-2`. Off once the path has two hops, and where it would make a path that is not recommended (after `RELAY`, say).
- **Direct** takes every hop out.
- **Default** puts the field back to Default; the PATH then shows what NeoAPRS sends by itself. Off while at Default.
- **As its packets come** (a station's Path only) takes the route most of its packets came by, turned round (the suggested path of its card). Off while no route is known. Packets reaching you via `OH2RCH-2 → OH2RDK-7` give `OH2RDK-7,OH2RCH-2`, which plain `WIDE2-1` or `WIDE2-2` may not take, since a fill-in digipeater relays only a packet that names it.
- **Radio only**, a tick under the buttons, puts `RFONLY` last ([below](#radio-only)). Every builder has it. In a station's builder it can go with **Default**: the station keeps the Default path plus `RFONLY`. Ask around and Local info always add `RFONLY`.

A path that is not usual is drawn as it is with a warning, never a refusal: **Use** still takes it.

Warnings, for instance: "WIDE3-3 is not recommended" (any `WIDEn-N` past two, a hop with more left than asked such as `WIDE2-3`, and the old `RELAY`, `WIDE`, `TRACE`), "3 hops are not recommended", "WIDE1-1 goes first, and once", "OH2RDK-7: a named digipeater goes before WIDE2-2", "RFONLY goes last", "OH2RDK-7 is named twice", "OH2GBA is your own call". Regional or event aliases (`SSn-N`, `TEMPn-N`, `HOPn-N`), the satellites' `ARISS` and `APRSAT`, and `NOGATE` are known and drawn, with no button of their own.

**Use** is off only for a path that cannot be sent:

- a word that is no call or alias (an SSID above 15 among them);
- more elements than a path holds ("A PATH has 8 elements at most"; 7 for Ask around, Local info and a station that is Radio only, to leave room for `RFONLY`);
- `TCPIP`, `TCPXX`, `NOTCP` or a q construct, which belong to the internet ("TCPIP never goes on the air").

**Use** puts the path into the field, which saves it as typing does (a radio's path and a station's at once); at Default it empties the field; with no hop it writes `DIRECT`. **Cancel**, the x, Esc and a click beside the builder leave the field as it was.

The (i) beside the title says in four lines what the PATH is, what the fill-in and wide-area hops are, and that named digipeaters go before the generic aliases; its last line opens the Masterclass lesson on the PATH in the page's language.

### Radio only

An iGate may keep off the internet a packet whose path holds `NOGATE` or `RFONLY`; it is not required to.

Radio only is part of the path. Tick **Radio only** in the builder of a station's **Path**, or type `RFONLY` at the end of the field: it then shows last (`OH2RCH-2,RFONLY`, or `DEFAULT,RFONLY` for a station left on Default, which keeps following the Default path). Kept for each radio apart. The x beside the field takes the path and Radio only off together.

- A station marked so gets `RFONLY` as the last element of the path of every frame you send to it on that radio: each attempt of a message, each ack of one of its messages, each answer to one of its queries. With Direct, `RFONLY` is the only path entry. A path that holds `RFONLY` or `NOGATE` gets no second one.
- A radio's own **Path** can end in `RFONLY` the same way (same tick); everything that radio sends by its path then carries it.
- A message that came to you with `RFONLY` or `NOGATE` in its path is acked with `RFONLY` too.
- A path of 8 digipeaters has no room for it: a message to the station is refused with `path too long for Radio only`; a due attempt waits (not used up; the log says why once); an ack or answer is not sent.
- The email gateway `EMAIL-2` is on the internet and can never be Radio only.

## The radio of a message

With one radio on, every message goes on it and nothing here applies. With several radios on that can send, each conversation has one radio, chosen when a message goes:

1. The radio you chose for the station in Path, while it is on.
2. For half an hour after the station's last message to you that came direct: the radio that message came in on (your reply goes back the way it came).
3. Among the radios that heard the station itself (not a copy through a digipeater or an iGate): of those that did in the last six hours a local one (Packet, LoRa) before a Mercury radio, else the one that heard it direct last.
4. For a station no radio heard direct: the same among the radios that heard it at all. A copy an iGate put on the air from the internet counts here, never as heard direct.
5. A call no radio heard: the radio of the latest message with it (received or acked) while that radio is on; else the topmost radio that is on and can send, in the order of the boxes in Settings, Radio ([radio.md](radio.md#what-goes-on-which-radio)). A line to `CQ` goes on the radio of its CQ chat.

A radio whose frequency moved to another band since it heard the station counts as not having heard it (steps 2 to 4, and for an answer back through a gateway). The band is that of the radio's frequency as its Radio control reads it ([radio-control.md](radio-control.md)) or as chosen, and is followed only while NeoAPRS runs: after a restart what was heard before counts again.

A message keeps the radio of its first attempt for all its retries, after a restart too. It moves when you choose another radio in Path, or when its radio is switched off or removed; one that went on another radio only because its own was off goes back once its own is on again. A message that does not fit the radio it moves to fails with its reason.

- **Path** starts with the row **Radio**: **Automatic**, naming the radio it gives now ("Automatic: Mercury"), then each radio that is on and can send. A choice applies from the next attempt, is kept for the call across a restart, and is forgotten with the station.
- **Path**, with Radio only in it, belongs to the radio in force. On a Mercury radio the line under the path says the radio's path ("Default: WIDE1-1"), or for a station heard there through a gateway the way back ("Default: via Q2GATE,OH2RCH-2"). A path set for a station on one radio is not used on another.
- **A path on Mercury** is for that station only: its messages and acks go by it instead of the radio's. To reach a station behind another station's gateway, put that gateway's call first, then the digipeaters on the far side in order: `Q2GATE,OH2RCH-2,OH2RDK-7`. The answer comes back by itself through the same digipeaters. The way-back rule is in [repeating.md](repeating.md#messages-and-their-answers).
- **The bytes left** under the text follow the path as typed; a path that leaves no room for any text is orange and not saved.
- **A call never heard** has the same Path box. Automatic names the radio ("Automatic: Packet") before Send; the radio and path you choose are kept for that call and stay once it is heard.
- **The station panel** of the Stations tab has the same Path box; its questions go on the station's radio.
- **An ack or answer** goes back on the radio the message came in on, whatever the conversation's radio. A message heard only on a radio that receives, or one switched off or removed since, is acked on the radio a message to that station would take; a query heard only there is not answered.
- **Email** (`EMAIL-2`) goes the one way chosen in the Email tab, a radio or the internet ([email.md](email.md#which-radio)); the gateway's Path box shows that radio greyed. `ANSRVR` and `OTA` go the same way when the internet is chosen there.
- **Length.** On a Mercury radio a message of 67 characters always fits (NeoAPRS packs it into the frame); where the way back through a gateway is too long, it takes a shorter one: the gateway and `WIDE2-1`. Only a long path you set yourself can leave too little room. A message that does not fit the frame of its radio fails at once with the state "too long for the radio" in place of the attempts; **Retry** says by how many characters to shorten it.

## Encrypted messages

**For exceptional circumstances only.** The NeoAPRS you download does not include encrypted messages. They exist only in a build made from the source with `NEOAPRS_ENCRYPTION=1` ([development.md](../development.md#encrypted-messages-are-a-build-switch)), and then only when the daemon is started with `--encryption` ([commands.md](commands.md#the-daemon)). Without both there is no **Key** menu, no padlock and no **Encrypted messages** group in Settings, nothing locked is sent, and a locked message that arrives shows as the text it came as.

In such a build a message can be locked so that only one station can read it:

1. Each station has a key of its own, made when first needed and kept in the data folder as `message.key` (private to your user). **Key** in the header of a conversation opens a box where **Send my key** sends yours to the station as an ordinary message. Nothing is sent by itself; the station must send its key the same way.
2. A key a station sends is kept at once and shown in that box with its fingerprint (16 characters in four groups) and when it was heard. Your own fingerprint is in Settings, Encrypted messages.
3. Compare fingerprints with the other operator by voice or another way than the air. Same on both sides means the key is the station's. A key announcement is only a message from a call; anyone can send one in another station's name.
4. When both keys are here a padlock stands before Send. Pressed, the message is locked: at most 34 bytes (the counter counts bytes), letters such as ä and ö allowed, one station at a time. A locked message has a padlock beside its time.

What it does not protect:

- **The first key heard is trusted.** If someone sends a key in a station's name before the real one arrives, your locked messages to that call are for them until you press **Forget key** (twice, in the **Key** menu); the next key the station sends is then taken. A different key sent while one is kept is not taken; the thread shows "A different key: not taken".
- **A locked message recorded and sent again** is shown as new, and acked, when it comes with another message number or more than half an hour later. Nothing in it says when it was written.
- **A locked message that arrives before the sender's key stays shut:** "Encrypted; no key to read it here". It is not opened when the key comes later; ask the sender to send it again.
- **The lock covers the text only.** Calls, time and length of every message are open on the air.
- **A new key of yours** (Settings, Encrypted messages) is unknown to stations holding the old one: each must forget your key and be sent the new one.

## How a packet reached us

The path of a received packet lists up to 8 digipeaters, each with a has-been-repeated bit, written as a star (`OH2RCH-2*`). A digipeater that repeats a packet usually puts its own call in place of the alias it used (`WIDE1-1` becomes `OH2RCH-2*`). The starred addresses, in order, are the **route**; the last of them is the station whose transmission you heard.

- A starred alias (`WIDE1*`, `WIDE2-1*`, `TRACE2-1*`; `WIDE`, `TRACE`, `RELAY`, `ECHO`, `GATE`, `TEMP`, `TRACK`, `SAR`, `ARISS`, `APRSAT` with a digit and an SSID; a regional alias of two or three letters and a digit such as `SS3-3`, `FI2-2`, `HOP7-7`) is a hop whose call is not known: anonymous, written `?`.
- An address without a star was not used and is not part of the route. A packet with no starred address came straight from its sender.
- Examples: `OH2RCH-2*` is "via OH2RCH-2"; `OH2RCH-3*,TRACE2-1` is also "via OH2RCH-3"; `WIDE1*,OH2RCH-2*,WIDE2-2` is "via ? → OH2RCH-2"; `OH2RCH-1*,OH2RCH-3*` is "via OH2RCH-1 → OH2RCH-3".

The route is worked out when the packet is heard, and shown in the Packets tab and with every message that came in or was overheard. Of two copies of a message that arrive by different routes the first heard is kept; both stay in the packet log with their own paths.

For each station NeoAPRS counts how many packets came direct and by each route, from the packets heard since the start and the latest 2000 the database kept. It keeps the 8 most frequent routes of a station; when a ninth comes, the one with the fewest packets goes, the one heard longest ago first.

- The **best route** is the one most packets came by, direct included. Equal counts: fewer hops wins, then the one heard last.
- The **suggested path** (the Stations card says "send by ...") is the best route turned round, because the station that repeated the packet last, nearest to you, is the first digipeater of a packet you send back. Direct suggests an empty path; "via OH2RCH-2" suggests `OH2RCH-2`; "via OH2RCH-1 → OH2RCH-3" suggests `OH2RCH-3,OH2RCH-1`.
- With an anonymous hop in the best route the suggestion is the Default path of the radio that heard the station last (`WIDE2-2` on Packet, `WIDE1-1` on LoRa and Packet on HF); the card says "unknown digipeater".
- No route is known for an object or item, for your own station, and for a station none of whose packets are left.

**Heard direct.** NeoAPRS keeps when each station last came direct: its latest packet with no repeated address in its path (not a third-party packet). A station heard direct in the last hour has a green ring on the map; a check mark follows its call in the Stations table and on its card. The share of a station's packets that came direct is counted over the packets counted for it (direct, by a digipeater, from the internet).

### Packets from the internet

An iGate that hears a station on the internet (the ack of a message you sent, a reply) puts it on the air wrapped in a frame with its own call as source. The information field starts with `}` and holds a whole packet in text form. NeoAPRS opens the wrapper, one level only. The sender is then the station inside:

- an ack or reject from it settles your message;
- a message from it is received and acked to it;
- a position or object report updates its station, not the iGate's;
- a packet with your own call inside is ignored, as an echo is;
- a message heard both direct and from a gate is one message.

A station on the internet may have a name that is no radio call: a D-STAR gateway's `OH2XYZ-L`, an SSID above 15 (`OH2XYZ-20`), more than six characters (`WINLINK`). Its messages are shown and acked like any other and you can answer them; your answers go out on the radio for an iGate to pass on. Your own call and the stations you hear on the radio are always radio calls.

The route of such a packet starts at the gate: "via OH7JHF-1 (internet)", or "via OH7JHF-1 (internet) → OH2RCH-3" when the gate's frame was repeated. It counts as "from the internet" and **never for the suggested path** (nothing says the sender can be reached by radio through that gate).

## What is kept

Every message is stored while the daemon runs: each message to you, each you send with every change of state and attempts, and the ack or reject you receive.

| Kept as | What |
|---|---|
| Overheard | A message to another station that you only hear. Kept once for a repeat or a digipeater's copy within 30 minutes (30 seconds for one without id); never acked. Listed only when **Show overheard** is on, one conversation for each pair. |
| CQ chat | A line to `ALL`, `CQ` or `QST`, in the chat of the radio that heard it. |
| Not here | A message to a bulletin, announcement, group bulletin or the weather service belongs to the board. A query and a telemetry definition are in the packet log only. Acks and rejects of other stations are not messages. |

Your own conversations, and every line to or from any SSID of your call, are never dropped; they go only when you delete them ([Deleting](#deleting)). Overheard messages between other stations older than 7 days are removed by the clean-up (at start and every 6 hours); lines to `CQ`, `ALL` and `QST` stay. The one other bound: with more than 10000 messages in the database a start takes the latest 10000 and says so in the log as a warning; the older ones stay in the database.
