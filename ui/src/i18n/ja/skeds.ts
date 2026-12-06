// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "周波数",
  "skeds.frequency_other": "その他",
  "skeds.dial": "ダイヤル",
  "skeds.chat_title": "チャット",
  "skeds.chat_label": "チャットに書く一行",
  "skeds.chat_send": "送信",
  "skeds.chat_empty": "まだ書き込みはありません。",
  "skeds.chat_closed": "チャットは閉じられています。",
  "skeds.chat_connected": "接続済み",
  "skeds.chat_offline": "未接続",
  "skeds.chat_mentions": "チャット内のコールサイン",
  "skeds.chat_popup": "HFテストのチャット: {call}",
  "skeds.chat_popup_more": { other: "HFテストのチャット: 新しい行{n}件、最後は{call}" },
} as const;
