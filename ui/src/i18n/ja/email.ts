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
  "email.about": "メールについて",
  "email.about_gateway":
    "メールはインターネットのゲートウェイ EMAIL-2 を通るため、届いていても「{unconfirmed}」と表示されることがあります。",
  "email.about_check": "「{check}」は、ゲートウェイが預かっているメール(24時間分)を問い合わせます。",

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
  "email.people.remove": "{name}を外す",
  "email.people.instructions":
    "私の無線局 {call} にメールを送るには、次のようにメールを送ってください(私のメールへの単なる返信は届きません):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:本文の内容\n\nメールの本文には次のように書いてください: userid:{name}:",

  "email.date_time": "{month}{day}日 {time}",
};
