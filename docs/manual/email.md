# Email

The Email tab sends e-mail from the station and receives mail from people you allow, through the APRS email gateway, the APRS-IS station `EMAIL-2` ([aprs-is.net/Email.aspx](http://aprs-is.net/Email.aspx)).

## How it works

- The gateway is on the internet. A mail sent by radio reaches it only through an iGate that hears your radio. Its acks and answers return only through an iGate within reach of your radio that puts them on the air. With no iGate in reach nothing gets through by radio.
- A mail sent over your own internet connection goes straight to the gateway.
- A mail is an ordinary numbered message to `EMAIL-2`: the address, a space and the text, one line of at most 67 bytes in all. The address and the space count in the 67. `jane@example.com Hello Pekka` is a mail. The characters a message cannot carry are in [messages.md](messages.md#sending).
- The gateway serves interactive stations only and blocks a station that sends in the blind. NeoAPRS is interactive: a person types each message.
- The gateway gets 2 attempts, not 4, because its acks rarely reach you by radio ([messages.md](messages.md#attempts)). Two attempts with no answer heard is not a failure ([below](#sent-no-answer-heard)).

## The Email tab

The tab is a list like the Messages tab: one row for each message to or from the gateway, newest first, the newest next to the box to write in, no bubbles. The list takes the height the tab leaves. It has three group boxes.

| Box | Content |
|---|---|
| **Write an email** | **To**, **Text**, and the row **Send on**, **Send**, characters left |
| **Mail** | the row **Send on** with **Check email**, then the list |
| the fold **Who may email you** | closed until opened; remembered; see [below](#who-may-email-you) |

The (i) of the first box says that mail goes through the gateway, so it may show **Sent, no answer heard** although it arrived. The (i) of **Mail** says that **Check email** asks the gateway for the mail it kept for you (24 hours). The list says **No mail yet.** when empty.

The three **Send on** lists are one choice ([Which radio](#which-radio)). Each shows only while there is more than one way for a mail to leave.

**Check email**:

- Asks the gateway to send again the mail it kept for you (sends `get`). The list shows a row **Checked email** with its state.
- Off while the way email goes cannot be used ([Which radio](#which-radio)).
- Off while an earlier question is still being sent (pointed at, it says **Already checking**), so the gateway is not asked twice.

Fields of **Write an email**, each with an (i):

- **To**: an e-mail address, or the name of a person on your list. While it has the focus, the names and the addresses used before that match what you typed are listed under it, opening downward over the list; names first, then addresses newest first. A click picks one. The trash can beside an address (not a name) forgets it. Twelve addresses are kept, in your browser. **Esc** closes that list; the address and the text stay.
- **Text** and "N left": the characters left of the 67 after the address and the space.
- **Send** at the lower right. Off while: the way email goes cannot be used, RX only is on, the page has no connection to the station, the address or text is empty, the address has a space in it, or the line is over 67 bytes or holds a character a message cannot carry. After **Send** the text is empty again and the address stays.

## Which radio

A mail goes out once, on one way, and on no other: a mail sent on a radio never also goes over your internet connection.

**Send on** lists every radio that is on and can send, by its name, whatever its kind (Packet, Mercury or LoRa), and **Internet** while your internet connection can carry mail: **Send what I hear** is on and the server took your login ([igate.md](igate.md#send-what-i-hear)). **Internet** stays listed while it is the choice. With one way only, the list is not there and that way is used.

- A way picked in any of the three lists carries every mail, **Check email** and the messages of **Who may email you** from then on. A mail still being sent takes it from its next attempt. It is kept across a restart (`email/radio`, [settings.md](settings.md)).
- Until you pick one: the first radio that can send, by the order of the boxes in Settings → Radio ([radio.md](radio.md#what-goes-on-which-radio)). A radio you add or switch on does not move it: the radio email went on is kept as your pick. Exception: where email went on a Mercury radio and the radio that comes on is Packet or LoRa, which iGates hear, that one is kept.
- While the radio you picked is off, the list shows the radio email goes on meanwhile, chosen as if you had picked none. Your choice is back when that radio is on again, unless another radio was added or switched on meanwhile: the radio email went on is then kept as your pick.
- With no radio that can send, the internet is the way, while it can carry mail.
- **Send** and **Check email** follow that one way and are off while it cannot be used, though another would work. Their reason: "Packet: not connected" (the radio's name) or **The Internet connection is not up**.
- The messages to the services `ANSRVR` and `OTA` of the Messages tab go over the internet too while **Internet** is picked here.

Each mail of yours carries a tag with the way it went: the radio's name or **Internet**. In the Stations tab, the Path box of `EMAIL-2` shows the radio greyed. The way is chosen here and nowhere else.

## The rows

A mail of yours shows "To jane@example.com" over its text. A click opens the row: the whole text, date and time, the route, and the chain of digipeaters of the latest attempt. Under the row: the state with its mark, the tag of the way, the time (clock today, "21 Oct 12:41" on other days).

| State | Mark | Meaning |
|---|---|---|
| **Waiting for the radio** | clock | before the first attempt |
| **Sending (1 of 2)** | clock | attempt out of the 2 the gateway gets |
| **Delivered** | check | the gateway acked it |
| **Sent, no answer heard** | hollow check | sent twice, no answer came back; the mail has usually arrived ([below](#sent-no-answer-heard)). A late ack still settles it |
| **Rejected** | cross | the gateway rejected it |
| **Cancelled** | dash | you stopped it |
| **Too long for the radio** | cross, words in orange | the mail does not fit the frame of the radio it goes on; not sent |

- **Retry** and **Cancel**, both small buttons: **Retry** for a mail with no answer, rejected or cancelled, **Cancel** while it is being sent. **Retry** is off while the way email goes cannot be used.
- The trash can in the row's corner deletes the row after a second press (**sure?**); it goes from every page.
- The gateway's acks are no rows; they settle the state of the mail they belong to.
- A row that came in while the Email tab was not on show is bold with a bar at its left, until the tab has been left and is opened again.
- Right-click copies the text or the address.

What came from the gateway shows who it is from:

- A mail that a person on your list sent you starts with their name: "neo Mail test one." from Jane is "From jane@example.com" over "Mail test one.".
- A text that starts with an e-mail address and a blank (`jane@example.com Hello`, also `<jane@example.com> Hello` or `jane@example.com: Hello`) is mail from that address.
- Anything else is the gateway's own answer: "From EMAIL-2" over its text.

The tab's badge counts the messages from `EMAIL-2` not seen, under the same rules as the Messages tab's (tab on show, panel open, page visible). The title of the browser tab counts both tabs. `EMAIL-2` is not among the conversations of the Messages tab and its messages are not in that tab's count. The Message button on the gateway's station card opens the Email tab.

### Sent, no answer heard

By radio the gateway's answer often does not come back: it needs an iGate near you that puts it on the air, and many do not. The way in, from your radio to an iGate, is the easy one, so the mail has usually arrived. A mail sent twice with no answer is therefore **Sent, no answer heard** with a hollow check, not a failure.

- **Retry** on it asks first: the button turns to **sure?** and a second press sends it, since the mail may arrive twice.
- To see whether someone wrote back, press **Check email**.

## Who may email you

Nobody can e-mail your station until you have told the gateway a short name for their address. The fold **Who may email you** keeps that list. Its (i) says that only the people on the list can email your station.

- Type the **Name** (one word) and the **Email address** (one word, one `@`) and press **Add**. The name may not be `get`. The line `name address` must fit a message. NeoAPRS sends `name address` to the gateway as a message; the row says **Waiting for the gateway** until the gateway answers "name added.".
- The trash can of a row, pressed twice, sends `name R`, which takes the name off at the gateway, and removes the row.
- The row of **Add** has the **Send on** list too, and **Add** is off while the way cannot be used.
- The list is kept by your station, so every browser, the app and a phone show the same names, and a mail that comes in by a name shows the address everywhere. A list kept in a browser before the station kept it is handed to the station the first time that browser opens the page.
- The name also works in **To**: a mail to `jane` goes to Jane's address.

The gateway passes on only a mail written in one exact way; a plain reply to your mail is dropped without a word to anyone. **Copy the text for them** on a row (then **Copied**) puts on the clipboard a text to send that person:

- **From:** the address you added for them;
- **To:** the gateway's mailbox, `aprsemail2@ae5pl.net`;
- **Subject:** your call in capitals, a colon, then the text: `OH2GBA:Hello from home`;
- in the body: `userid:jane:`, with the name you gave them.

Such a mail arrives as a message from `EMAIL-2`, and the row shows it is from them. When your radio does not ack it, the gateway keeps it for 24 hours, and **Check email** fetches it.

## Shortcuts at the gateway

The page shows each gateway command in the history as the plain mail it is on the wire.

- A shortcut is a name for an address, made by sending the address once with the name in front, `jane jane@example.com`, and used from then on as the addressee, `jane Hello`. A name is letters and digits and belongs to the call that made it. **Who may email you** makes and removes them.
- `name R` removes a shortcut. `name L` makes the gateway email the list of the call's shortcuts to that shortcut's address; the page does not send it.
- `get` fetches the mail the gateway holds for you. Mail from a shortcut that your radio did not acknowledge (4 tries, a minute apart) is held for 24 hours, and `get` makes the gateway send all of it, 10 seconds apart. **Check email** sends `get`.
- The gateway's acks and answers come back as ordinary messages from `EMAIL-2`: by radio through an iGate that puts them on the air as third-party frames, or over the internet connection.
