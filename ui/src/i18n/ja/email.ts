// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { email as source } from "@/i18n/en/email";
import type { Message } from "@/i18n/message";

export const email: Record<keyof typeof source, Message> = {
  "email.compose": "メールを書く",
  "email.to": "宛先 {address}",
  "email.from": "差出人 {address}",
  "email.checked": "メールを確認しました",

  "email.none": "メールはまだありません。",
  "email.list": "メール",
  "email.delete": "削除: {title}",

  "email.check": "メールを確認",
  "email.checking": "確認中です",

  "email.field.to": "宛先",
  "email.field.address": "メールアドレス",
  "email.field.text": "本文",
  "email.to_tip": "メールの宛先です。以前使ったアドレスは入力中に候補に出ます。",
  "email.text_tip": "メールの本文です。カウンターにメッセージの残りの文字数が出ます。",
  "email.used_before": "過去に使用",
  "email.forget": "{address}を削除",
  "email.send": "送信",

  "email.state.waiting": "無線機を待っています",
  "email.state.sending": "送信中({attempt}/{max})",
  "email.state.delivered": "配信済み",
  "email.state.rejected": "拒否",
  "email.state.cancelled": "キャンセル",
  "email.state.unconfirmed": "送信済み、応答なし",
  "email.state.too_long_for_radio": "無線機には長すぎる",
  "email.not_confirmed": "送信済み、応答なし",
  "email.internet": "インターネット",
  "email.internet_down": "インターネットに接続されていません",
  "email.people": "メールを送れる人",
  "email.people.name": "名前",
  "email.people.add": "追加",
  "email.people.waiting": "ゲートウェイを待っています",
  "email.people.copy": "その人向けの文面をコピー",
  "email.people.copied": "コピーしました",
  "email.explain.write.title": "メールはゲートウェイを通ります",
  "email.explain.write.line1":
    "自局はメールをゲートウェイ EMAIL-2 に送り、EMAIL-2 がそれを普通のメールとして届けます。",
  "email.explain.write.line2":
    "ゲートウェイは必ず応答するとは限らないため、届いていても「{unconfirmed}」と表示されることがあります。",
  "email.explain.write.picture":
    "自局 {call} が anna@example.org Hello をゲートウェイ EMAIL-2 に送り、EMAIL-2 が Hello を anna@example.org にメールします。",
  "email.explain.mail.title": "ゲートウェイが預かるメール",
  "email.explain.mail.line1":
    "あなた宛てのメールが自局に届かないと、ゲートウェイが預かります。「{check}」を押すと受け取れます。",
  "email.explain.mail.line2": "ゲートウェイが預かるのは24時間なので、1日に1回は確認してください。",
  "email.explain.mail.picture":
    "自局 {call} が EMAIL-2 に get を送り、ゲートウェイが最大24時間預かっていたメールを返します。",
  "email.explain.people.title": "メールを送れる人",
  "email.explain.people.line1":
    "自局にメールを送れるのは、このリストの人だけです。ほかの人からのメールはゲートウェイが通しません。",
  "email.explain.people.line2": "人を追加して「{copy}」を押すと、その人へ送り方を正確に伝える文面ができます。",
  "email.explain.people.picture":
    "userid:anna: を含む anna@example.org からのメールが、EMAIL-2 を通って自局 {call} に届きます。",
  "email.people.remove": "{name}を外す",
  "email.people.instructions":
    "私の無線局 {call} にメールを送るには、次のようにメールを送ってください(私のメールへの単なる返信は届きません):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:本文の内容\n\nメールの本文には次のように書いてください: userid:{name}:",

  "email.date_time": "{month}{day}日 {time}",
};
