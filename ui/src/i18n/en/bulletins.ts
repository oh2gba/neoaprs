// The Bulletins tab: the message board in its sections, and the box to post to it.
export const bulletins = {
  "bulletins.section.announcement": "Announcements",
  "bulletins.section.bulletin": "Bulletins",
  "bulletins.section.group": "Group messages",
  "bulletins.section.nws": "Weather service",

  "bulletins.empty": "Nothing on the board.",
  "bulletins.delete_title": "Delete (stop sending)",
  "bulletins.delete_own": "Delete our bulletin {slot}",
  "bulletins.delete": "Delete the bulletin {slot} from {sender}",
  "bulletins.to": "to",
  "bulletins.ours": "ours",
  "bulletins.posted": "posted {time}",
  "bulletins.heard_title": "first heard {first}, last heard {last}",
  "bulletins.heard": { "=1": "heard once, {span} ago", other: "heard {n} times, {span} ago" },

  "bulletins.post_label": "Post a bulletin",
  "bulletins.kind": "Kind",
  "bulletins.kind_name.bulletin": "Bulletin",
  "bulletins.kind_name.announcement": "Announcement",
  "bulletins.kind_name.group": "Group bulletin",
  "bulletins.sent_for": "Sent for",
  "bulletins.group": "Group",
  "bulletins.group_placeholder": "Name",
  "bulletins.text": "Text",
  "bulletins.tip.hours": { one: "{n} hour", other: "{n} hours" },
  "bulletins.tip.days": { one: "{n} day", other: "{n} days" },
  "bulletins.tip.sent_for": "How long the post is repeated, counted from its first packet.",
  "bulletins.tip.group1":
    "The name is part of the address, as in BLN3HAMS, so every station hears the bulletin and shows it, unless its operator picked other groups to show.",
  "bulletins.tip.group2": "NeoAPRS shows the bulletins of every group it hears, under Group messages.",
  "bulletins.tip.text1": "Up to {max} characters, printable, none of {forbidden}.",
  "bulletins.tip.text_repeat": "It goes out in one radio packet, repeated for the time chosen under Sent for.",
  "bulletins.explain.board.title": "A message for everyone",
  "bulletins.explain.board.example": "Net at 19:00",
  "bulletins.explain.board.line1":
    "A bulletin is one message to everyone. It shows on the board of every station that hears it.",
  "bulletins.explain.board.line2": "Use it for net times, events and warnings.",
  "bulletins.explain.board.picture":
    "Your station {call} sends the bulletin BLN1, and it shows on the board of every station that hears it.",
  "bulletins.explain.kind.title": "Bulletin, announcement, group",
  "bulletins.explain.kind.line1":
    "A bulletin is for what matters now, an announcement for what stays true for days. Both reach everyone.",
  "bulletins.explain.kind.line2":
    "A group bulletin carries a group's name. Stations show it unless their operator chose other groups.",
  "bulletins.explain.kind.picture":
    "Your station {call} sends BLN1 for a bulletin, BLNA for an announcement and BLN3HAMS for a bulletin of the group HAMS.",
  "bulletins.post": "Post",
} as const;
