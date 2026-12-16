# Bulletins: the message board

A bulletin is a message to everyone, shown on every station's board: net times, events, warnings. The **Bulletins** tab shows the board and has the group box **Post a bulletin** at its bottom. The (i) in the head of the first box opens a picture of how a bulletin works.

## The board

A message addressed to one of these is no conversation: it is never acked, whatever id it carries, it is not in the Messages tab and it is not kept as a message, not even an overheard one. A message with an ack or rej id is not taken for the board.

| addressee | section |
|---|---|
| `BLN0` to `BLN9` | **Bulletins** |
| `BLNA` to `BLNZ` | **Announcements** |
| `BLN`, a digit or letter, then a group name of up to five characters (`BLN3HAMS`) | **Group messages**, for the group `HAMS` |
| `NWS-` and 1 to 5 characters, `SKY` or `CWA` (the last two with up to three more characters) | **Weather service** |

- The lines to everyone, `CQ`, `ALL` and `QST`, are not on the board: they are in the CQ chat of the radio that heard them ([messages.md](messages.md#the-cq-chats)).
- Only what a radio heard goes on the board. A packet from the internet does not.
- A message with no text adds nothing.
- A message that an iGate put on the air is from the sender inside it.
- A copy of your own bulletin that a digipeater repeats (a packet from your own call) is taken for a copy of what you sent, never for a bulletin of another station.

The board holds one entry for each **sender and slot**. The slot is the addressee as written, in capitals: `BLN1`, `BLNA`, `BLN3HAMS`, `NWS-WARN`.

- A sender sending the slot again with another text replaces the text. The entry starts again with one hearing, and "first heard" is when the new text was heard.
- The same text again moves "last heard" and counts one more hearing. A copy heard within 10 seconds of the last hearing (the copies of one transmission that come by different digipeaters) is not counted.
- A restart finds the board as it was.

The tab shows four boxes, each only while it has entries, newest heard first: **Announcements**, **Bulletins**, **Group messages**, **Weather service**. Each box has its number of entries in its head. An empty board is one box **Bulletins** that says **Nothing on the board.**

Every entry shows its sender, **to** and what it is addressed to (the group of a group bulletin, else the slot), the text, and "heard once, 3 min ago" or "heard 3 times, 3 min ago". The hover gives "first heard" and "last heard". Right-click copies the text or the sender's call.

### What leaves the board

- Entries heard are bounded: at most 20 for one sender and 500 in all, the least recently heard going first; an entry not heard for 30 days is let go. The log says "the message board lets go of N entries beyond its bounds, the least recently heard".
- The trash can on a heard entry deletes it after two presses (the second says **sure?**). The same bulletin heard again afterwards is a new entry, heard once.
- Your own posts are not bounded this way ([Yours on the board](#yours-on-the-board)).

### The badge

A badge on the tab counts the entries whose text was first heard since the tab was last on show ("n new bulletins"). The tab is on show when it is the tab in front, the panel is not folded and the page is visible. What was seen is kept in the browser. A browser window with nothing stored counts the first board it gets as seen.

## Posting

Each row of the box has its (i) for **Kind**, **Sent for** and **Group**, each opening a picture. The **Kind** is one of three:

| Kind | **Sent for** | how it is sent | what it is for |
|---|---|---|---|
| **Bulletin** | 1, 2, 4, 8 or 12 hours (4 until you choose) | at once, after 2 minutes, after 6, then every 20 minutes | what matters now: a road closed, a net tonight |
| **Announcement** | 1, 3 or 7 days (3 until you choose) | at once, after 2 minutes, after 6, then every hour | what stays true for days: a meeting next week, a digipeater off the air |
| **Group bulletin** | as a bulletin | as a bulletin | news for one group: a club, a weather net |

- The group's name is part of the address (`BLN3HAMS`), so every station that hears the packet receives it. A station shows it unless its operator picked other groups to show and not `HAMS`. NeoAPRS shows the group bulletins of every group it hears, under **Group messages**.
- Nobody acknowledges any of them, which is why they are sent more than once. To reach particular stations, with an acknowledgement from each, send a message instead (Messages tab, Stations).
- **Sent for** is counted from the first packet. It starts at what you chose for the last post of that kind.
- **Group**, a name of one to five letters and digits, sent in capitals, placeholder **Name**. The row is greyed for the other kinds. A name that is not letters and digits shows the row as invalid.
- **Text**, with the characters left of 67 at the right end of the last row. Printable ASCII without `|`, `~` and `{`; blanks around it are removed.
- The last row: **Send on**, a list of the radios that can send by their names and, last, **All radios**, then **Post** right after it. The list is there only while several radios that can send are on; with one, **Post** stands alone. A new post starts with the radios of the one you posted last; the choice goes with **Post**. A post that went on some radios but not all shows them as one entry, "Packet and LoRa", until you pick another.

A new post takes the next free number or letter of its kind by itself: the lowest that holds no post of yours, an ended one included. A bulletin takes `BLN0` to `BLN9`, an announcement `BLNA` to `BLNZ`, a group bulletin `BLN0` to `BLN9` with its group, counted for each group apart. A post is never replaced or changed: delete one on the board, and post anew. You can have at most 36 posted at once. The weather service's are not posted from here.

**Post** is off while:

- the text is empty or not allowed, or a group bulletin has no valid group;
- every number or letter of the kind is taken, or 36 are posted;
- no radio chosen is connected, with that as its title ("The radio is not connected", or "Packet: not connected" while several radios are on);
- the list shows none chosen (the radios of the last post were switched off);
- transmitting is off, with the title "RX only: nothing is sent".

The text clears when the post is in; a refused post leaves it. No post is made while the call is not set: the refusal reads "nothing is sent" with the reason.

### The packet

A bulletin is a message without an id (chapter 14 of the specification), sent on its radios, each by that radio's path (`radio/<id>/path`): `:BLN3     :Snow expected in Tampa RSN`, an announcement `:BLNQ     :Mt St Helen digi will be QRT this weekend`, a group bulletin `:BLN4WX   :Stand by your snowplows`. The addressee is padded to nine characters.

Packets sent for a bulletin by its **Sent for**: 1 hour 5, 2 hours 8, 4 hours 14, 8 hours 26, 12 hours 38. For an announcement: 1 day 26, 3 days 74, 7 days 170.

- No packet is sent after its **Sent for** is over, also when it ended while NeoAPRS was not running.
- The digipeaters of the path do not change the times.
- On a radio with a minimum beacon interval above 20 minutes (Mercury, LoRa, Packet on HF) a bulletin's repeats come every 30 minutes on each of its radios, not every 20. An announcement's stay hourly.
- A bulletin goes on the radios chosen when it was posted, and so do its repeats, once on each in every round ([radio.md](radio.md#what-goes-on-which-radio)); with one radio that can send, on that one.
- What is due while the radio is away waits, and one packet goes out when it is back; a restart sends no burst.
- At most one packet of yours of this kind (an object or a bulletin) goes out on a radio every 10 seconds ([objects.md](objects.md#when-it-is-sent)).

### Yours on the board

Your posts are on the board in their section, under your call and marked **ours**. Each shows "not sent yet, next 2 min", "sent 3 times, next 18 min", or "sent 3 times, ended" once its schedule is over; the hover says "posted {time}". It stays until you delete it. While several radios that can send are on, each has the tags of the radios it goes out on after **ours**, as My objects has them: two by name, then "+n", whose hover names the rest.

The trash can on a post of yours asks twice, stops it, and takes it off the board and out of the database. Its hover title says **Delete (stop sending)**.
