// The Email tab: the list of mail with the state of each, Check email and its note, and the box to write a mail in.
export const email = {
  "email.compose": "Write an email",
  "email.to": "To {address}",
  "email.from": "From {address}",
  "email.checked": "Checked email",

  "email.none": "No mail yet.",
  "email.list": "Mail",
  "email.delete": "Delete: {title}",

  "email.check": "Check email",
  "email.checking": "Already checking",

  "email.field.to": "To",
  "email.field.address": "Email address",
  "email.field.text": "Text",
  "email.to_tip": "The address the mail goes to. Addresses used before are listed as you type.",
  "email.text_tip": "What the mail says. The counter shows how many characters are left in the message.",
  "email.used_before": "Used before",
  "email.forget": "Forget {address}",
  "email.send": "Send",

  "email.state.waiting": "Waiting for the radio",
  "email.state.sending": "Sending ({attempt} of {max})",
  "email.state.delivered": "Delivered",
  "email.state.rejected": "Rejected",
  "email.state.cancelled": "Cancelled",
  "email.state.unconfirmed": "Sent, no answer heard",
  "email.state.too_long_for_radio": "Too long for the radio",
  "email.not_confirmed": "Sent, no answer heard",

  "email.internet": "Internet",
  "email.internet_down": "The Internet connection is not up",

  "email.people": "Who may email you",
  "email.people.name": "Name",
  "email.people.add": "Add",
  "email.people.waiting": "Waiting for the gateway",
  "email.people.copy": "Copy the text for them",
  "email.people.copied": "Copied",
  "email.explain.write.title": "Your mail goes through a gateway",
  "email.explain.write.line1":
    "Your station sends the mail to the gateway EMAIL-2, which passes it on as an ordinary email.",
  "email.explain.write.line2":
    'The gateway does not always answer, so a mail can show "{unconfirmed}" although it arrived.',
  "email.explain.write.picture":
    "Your station {call} sends anna@example.org Hello to the gateway EMAIL-2, which mails Hello to anna@example.org.",
  "email.explain.mail.title": "Mail waiting for you",
  "email.explain.mail.line1":
    'When mail for you does not reach your station, the gateway keeps it. Press "{check}" to get it.',
  "email.explain.mail.line2": "The gateway keeps it for 24 hours, so check at least once a day.",
  "email.explain.mail.picture":
    "Your station {call} sends get to EMAIL-2, and the gateway sends back the mail it kept for you, for up to 24 hours.",
  "email.explain.people.title": "People who may write to you",
  "email.explain.people.line1":
    "Only the people on this list can email your station. The gateway passes no mail from anyone else.",
  "email.explain.people.line2": 'Add a person, then press "{copy}": the text tells them exactly how to write to you.',
  "email.explain.people.picture":
    "A mail from anna@example.org with userid:anna: in it goes through EMAIL-2 to your station {call}.",
  "email.people.remove": "Remove {name}",
  "email.people.instructions":
    "To email my radio station {call}, send a mail like this (a plain reply to my mail does not get through):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:your text\n\nIn the body of the mail, write: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
} as const;
