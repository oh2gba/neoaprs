# Email

From the Email tab you can send an e-mail from your radio, to anyone with an address, and receive e-mail from the people you allow. It goes through the APRS email gateway, the APRS-IS station `EMAIL-2` ([aprs-is.net/Email.aspx](http://aprs-is.net/Email.aspx)).

## How it works

The gateway is on the internet, not on the radio. A mail sent by radio reaches it through an iGate that hears your radio and puts the packet on the internet. Its acks and answers come back through an iGate within reach of your radio that puts them on the air. With no iGate in reach nothing gets through by radio. A mail sent over your own internet connection goes straight to the gateway.

A mail is an ordinary numbered message to `EMAIL-2`. Its text is the address, a space and the text, one line of at most 67 bytes in all. `jane@example.com Hello Pekka` is a mail, so the address and the space take their share of the 67.

The gateway serves interactive stations only and blocks a station that sends in the blind. NeoAPRS is interactive: a person types each message.

The gateway gets two attempts, not four, because its acks rarely reach you by radio ([messages.md](messages.md#attempts)). A mail that was sent twice with no answer heard is not a failure ([below](#sent-no-answer-heard)).

## The Email tab

The tab is a mail list, not a conversation. It has one row for each message to or from the gateway, the oldest first and scrolled to the newest at the bottom, as the Messages tab is, with no bubbles. The list fills the tab between the top and the box to write in.

The tab is three group boxes. The box to write in ends with the row **Send on**, **Send** and the characters left. The box **Mail** starts with the row of **Check email**, then the list; under it the fold **Who may email you** ([below](#who-may-email-you)), closed until you open it; that is remembered. Each of these rows has the list **Send on** before its button while there is more than one way for a mail to leave ([below](#which-radio)): the three lists are the one choice.

The (i) says that mail goes through the gateway, so it may show "Sent, no answer heard" although it arrived, and that Check email asks the gateway for the mail it kept for you (24 hours).

- Check email asks the gateway to send again the mail it kept for you. The list shows a row "Checked email" with its state.
- It is off while the way email goes cannot be used (the radio is not connected, or the internet connection is not up), and it says "Already checking" while an earlier question is still being sent, so the gateway is not asked twice.

The box **Write an email** is under it, always there, a row for each field with an (i) after it:

- **To** is an email address, or the name of a person on your list. While the box has the focus, the names and the addresses used before that match what you typed are listed under it, opening upward over the list, newest first. A click picks one, and the trash can beside an address forgets it. The addresses are kept in your browser. **Esc** closes that list; with none open, it clears the address and the text being written.
- **Text** and "N left", the characters left of the 67 over the address, the space and the text.
- **Send** at the lower right. It is off while the way email goes cannot be used, the address or the text is empty, the address has a space in it, or the line is more than 67 bytes. After Send the text is empty again and the address stays, for the next mail to the same person.

## Which radio

A mail goes out once, on one way, and on no other: a mail sent on a radio never also goes over your internet connection.

**Send on** lists every radio that is on and can send, by its name, whatever its kind (Packet, Mercury or LoRa), and **Internet** while your internet connection can carry mail: **Send what I hear** is on and the server took your login ([igate.md](igate.md#send-what-i-hear)). With one way only, the list is not there and that way is used.

- The way you pick, in any of the three lists, carries every mail, Check email and the messages of Who may email you from then on, and a mail that is still being sent takes it from its next attempt. The choice is kept across a restart (`email/radio`, [settings.md](settings.md)).
- Until you pick one, email goes on the radio that can send whose box is highest in Settings → Radio ([radio.md](radio.md#what-goes-on-which-radio)). A radio you add or switch on does not move it: the radio it went on is then kept as your pick. Only where email went on a Mercury radio and the one that comes on is Packet or LoRa, which iGates hear, is that one kept instead.
- While the radio you picked is off, the list shows the radio email goes on meanwhile, chosen as if you had picked none. Your choice is back when that radio is on again, unless another radio was added or switched on meanwhile: the radio email went on is then kept as your pick.
- With no radio that can send, the internet is the way, while it can carry mail.
- Send and Check email follow that one way: they are off while it cannot be used ("Packet: not connected", or "The Internet connection is not up"), though another would work.
- A mail sent by radio arrives only where an iGate hears that radio.
- The messages to the services `ANSRVR` and `OTA` of the Messages tab go over the internet too while **Internet** is picked here.

Each mail of yours carries the tag of the way it went, the radio by its name or **Internet**. In the Stations tab, the Path box of `EMAIL-2` shows the radio greyed. It is chosen here and nowhere else.

## The rows

A mail of yours is "To jane@example.com" over its text, in one line. A click on the row opens it to show the whole text, the date and time, the route and the chain of digipeaters of its latest attempt. Under it are the time and its state in words, with its mark:

| state | mark | meaning |
|---|---|---|
| Waiting for the radio | clock | before the first attempt |
| Sending (1 of 2) | clock | the attempt out of the 2 the gateway is given |
| Delivered | check | the gateway acked it |
| Sent, no answer heard | hollow check | sent twice and no answer came back; the mail has usually arrived ([below](#sent-no-answer-heard)). A late ack still settles it |
| Rejected | cross | the gateway rejected it |
| Cancelled | dash | you stopped it |
| Too long for the radio | (the words in orange) | the mail does not fit the frame of the radio it goes on; it was not sent |

- **Retry** (for a mail that got no answer, was rejected or cancelled) and **Cancel** (while it is being sent) are small buttons on the row.
- The trash can in the row's corner deletes it after a second press ("sure?"); the row goes from every page.
- The gateway's acks are no rows. They settle the state of the mail they belong to.
- A row that came in while the Email tab was not on show is bold with a bar at its left, until the tab has been left and is opened again.

What came from the gateway shows who it is from:

- a mail that a person on your list sent you starts with their name, and reads "From" and their address over the rest: "neo Mail test one." from Jane is "From jane@example.com" over "Mail test one.";
- a text that starts with an email address and a blank (`jane@example.com Hello`, also `<jane@example.com> Hello` or `jane@example.com: Hello`) is mail from that address;
- anything else is the gateway's own answer, "From EMAIL-2" over its text.

The tab's badge counts the messages from `EMAIL-2` not seen, under the same rules as the Messages tab's: the Email tab on show, the panel open, the page visible. The title of the browser tab counts both tabs.

`EMAIL-2` is not among the conversations of the Messages tab and its messages are not in that tab's count. The Message button on the gateway's station card opens the Email tab.

### Sent, no answer heard

By radio, the gateway's answer often does not come back: it needs an iGate near you that puts it on the air, and many iGates do not. The mail itself has usually arrived, because the way in, from your radio to an iGate, is the easy one. So a mail that was sent twice with no answer is "Sent, no answer heard" with a hollow check, not a failure.

**Retry** on such a mail asks first: the button turns to "sure?" and a second press sends it, since the mail sent again may well arrive twice. To see whether someone wrote back, press **Check email**: the gateway sends again the mail it kept for you.

## Who may email you

Nobody can e-mail your station until you have told the gateway a short name for their address. The fold **Who may email you** keeps that list.

- Type the **Name**, one word of letters and digits, and the person's **Email address**, and press **Add**. NeoAPRS sends `name address` to the gateway as a mail would go, and the row says "Waiting for the gateway" until the gateway answers "name added.".
- The trash can of a row, pressed twice, sends `name R`, which takes the name off at the gateway, and removes the row.
- The list is kept by your station, so every browser, the app and a phone show the same names, and a mail that comes in by a name shows the address everywhere. A list an older version kept in a browser is handed to the station the first time that browser opens the page. The name also works in **To**: a mail to `jane` goes to Jane's address.

The gateway passes on only a mail written in one exact way, and a plain reply to your mail is dropped without a word to anyone. **Copy the text for them** on a row puts on the clipboard a short text to send that person, which says it:

- **From:** the address you added for them;
- **To:** the gateway's mailbox, `aprsemail2@ae5pl.net`;
- **Subject:** your call in capitals and a colon, then the text: `OH2GBA:Hello from home`;
- in the body of the mail: `userid:jane:`, with the name you gave them.

Such a mail arrives as a message from `EMAIL-2`, and the row shows that it is from them. When your radio does not ack it, the gateway keeps it for 24 hours, and **Check email** fetches it.

## Shortcuts at the gateway

The gateway has its own commands besides those the tab sends. The page shows each in the history as the plain mail it is on the wire.

- A shortcut is a name for an address, made by sending the address once with the name in front, `jane jane@example.com`, and used from then on as the addressee, `jane Hello`. A name is letters and digits and belongs to the call that made it. **Who may email you** makes and removes them for you.
- `name L` makes the gateway email the list of the call's shortcuts to that shortcut's address, and `name R` removes it.
- `get` fetches the mail the gateway holds for you. Mail from a shortcut that your radio did not acknowledge (4 tries, a minute apart) is held for 24 hours, and `get` makes the gateway send all of it, 10 seconds apart. Check email sends `get`.
- The gateway's acks and answers come back as ordinary messages from `EMAIL-2`, by radio through an iGate that puts them on the air as third-party frames, or over the internet connection.
