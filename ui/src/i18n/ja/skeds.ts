// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "周波数",
  "skeds.frequency_other": "その他",
  "skeds.dial": "ダイヤル",
  "skeds.chat_title": "Sked",
  "skeds.chat_what": "NeoAPRS運用者のインターネット経由のチャット（テストの打ち合わせ用）",
  "skeds.chat_label": "Skedへの一行",
  "skeds.chat_send": "送信",
  "skeds.chat_empty": "まだ書き込みはありません。",
  "skeds.chat_closed": "Skedは閉じられています。",
  "skeds.chat_connected": "接続済み",
  "skeds.chat_offline": "未接続",
  "skeds.chat_mentions": "Sked内のコールサイン",
  "skeds.chat_popup": "Sked: {call}",
  "skeds.chat_popup_more": { other: "Sked: 新しい行{n}件、最後は{call}" },
  "skeds.cq_popup": "CQ: {call}",
  "skeds.cq_popup_more": { other: "CQ: 新しい行{n}件、最後は{call}" },
} as const;
