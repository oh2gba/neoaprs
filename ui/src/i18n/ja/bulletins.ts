// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { bulletins as source } from "@/i18n/en/bulletins";
import type { Message } from "@/i18n/message";

export const bulletins: Record<keyof typeof source, Message> = {
  "bulletins.section.announcement": "アナウンス",
  "bulletins.section.bulletin": "掲示",
  "bulletins.section.group": "グループ宛て",
  "bulletins.section.nws": "気象機関",

  "bulletins.empty": "掲示板は空です。",
  "bulletins.delete_title": "削除(送信を停止)",
  "bulletins.delete_own": "自局の掲示 {slot} を削除",
  "bulletins.delete": "{sender}の掲示 {slot} を削除",
  "bulletins.to": "宛先",
  "bulletins.ours": "自局",
  "bulletins.posted": "{time}に掲示",
  "bulletins.heard_title": "初回受信 {first}、最終受信 {last}",
  "bulletins.heard": { other: "{n}回受信、最終は{span}前" },

  "bulletins.post_label": "掲示を出す",
  "bulletins.kind": "種類",
  "bulletins.kind_name.bulletin": "掲示",
  "bulletins.kind_name.announcement": "アナウンス",
  "bulletins.kind_name.group": "グループ掲示",
  "bulletins.sent_for": "送信期間",
  "bulletins.group": "グループ",
  "bulletins.group_placeholder": "名前",
  "bulletins.text": "本文",
  "bulletins.tip.hours": { other: "{n}時間" },
  "bulletins.tip.days": { other: "{n}日間" },
  "bulletins.explain.board.title": "全員へのメッセージ",
  "bulletins.explain.board.example": "19:00 からネット",
  "bulletins.explain.board.line1": "掲示を受信した局は、どれもそれを掲示板に表示します。",
  "bulletins.explain.board.line2": "ネットの時間、イベント、警告などに使います。",
  "bulletins.explain.board.picture": "自局 {call} が掲示 BLN1 を送ると、受信したすべての局の掲示板に表示されます。",
  "bulletins.explain.kind.title": "掲示、アナウンス、グループ",
  "bulletins.explain.kind.line1": "掲示はいまのことに、アナウンスは何日も続くことに使います。",
  "bulletins.explain.kind.line2": "グループ掲示にはグループ名が付きます。",
  "bulletins.explain.kind.picture":
    "自局 {call} は、掲示を BLN1、アナウンスを BLNA、グループ HAMS 宛ての掲示を BLN3HAMS として送ります。",
  "bulletins.explain.sent_for.title": "送信する期間",
  "bulletins.explain.sent_for.line1": "後から聞き始めた局にも届くよう、自局は掲示を繰り返し送ります。",
  "bulletins.explain.sent_for.line2": "ここで選んだ期間が過ぎると止まります。",
  "bulletins.explain.sent_for.picture":
    "自局 {call} は BLN1 を、初めは頻繁に、その後は間隔をあけて、4時間が過ぎるまで繰り返し送ります。",
  "bulletins.explain.group.title": "グループ宛ての掲示",
  "bulletins.explain.group.line1": "BLN3HAMS のように、グループ名が掲示に付いて送られます。",
  "bulletins.explain.group.line2": "運用者が他のグループを選んでいない限り、各局に表示されます。",
  "bulletins.explain.group.picture":
    "自局 {call} が BLN3HAMS を送ると、グループ HAMS をフォローしている局の掲示板に表示されます。",
  "bulletins.post": "掲示",
};
