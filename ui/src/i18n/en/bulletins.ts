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
  "bulletins.explain.board.title": "A message for everyone",
  "bulletins.explain.board.example": "Net at 19:00",
  "bulletins.explain.board.line1": "Every station that hears a bulletin shows it on its board.",
  "bulletins.explain.board.line2": "Use it for net times, events and warnings.",
  "bulletins.explain.board.picture":
    "Your station {call} sends the bulletin BLN1, and it shows on the board of every station that hears it.",
  "bulletins.explain.kind.title": "Bulletin, announcement, group",
  "bulletins.explain.kind.line1": "A bulletin is for now, an announcement stays for days.",
  "bulletins.explain.kind.line2": "A group bulletin carries a group's name.",
  "bulletins.explain.kind.picture":
    "Your station {call} sends BLN1 for a bulletin, BLNA for an announcement and BLN3HAMS for a bulletin of the group HAMS.",
  "bulletins.explain.sent_for.title": "How long it is sent",
  "bulletins.explain.sent_for.line1":
    "Your station sends the bulletin again now and then, so late listeners get it too.",
  "bulletins.explain.sent_for.line2": "When the time chosen here is over, it stops.",
  "bulletins.explain.sent_for.picture":
    "Your station {call} sends BLN1 again and again, often at first and then less often, until the 4 hours are over.",
  "bulletins.explain.group.title": "A bulletin for a group",
  "bulletins.explain.group.line1": "The group's name goes with the bulletin, as in BLN3HAMS.",
  "bulletins.explain.group.line2": "Stations show it unless their operator chose other groups.",
  "bulletins.explain.group.picture":
    "Your station {call} sends BLN3HAMS, and it shows on the board of the stations that follow the group HAMS.",
  "bulletins.post": "Post",
} as const;
