// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frequentie",
  "skeds.frequency_other": "Anders",
  "skeds.dial": "Afstemfrequentie",
  "skeds.chat_title": "Sked",
  "skeds.chat_what": "Chat van NeoAPRS-gebruikers via internet, om tests af te spreken",
  "skeds.chat_label": "Een regel voor Sked",
  "skeds.chat_send": "Verzenden",
  "skeds.chat_empty": "Nog niets gezegd.",
  "skeds.chat_closed": "Sked is gesloten.",
  "skeds.chat_connected": "Verbonden",
  "skeds.chat_offline": "Niet verbonden",
  "skeds.chat_mentions": "Roepnamen in Sked",
  "skeds.chat_popup": "Sked: {call}",
  "skeds.chat_popup_more": {
    one: "Sked: {n} nieuwe regel, van {call}",
    other: "Sked: {n} nieuwe regels, de laatste van {call}",
  },
  "skeds.cq_popup": "CQ: {call}",
  "skeds.cq_popup_more": {
    one: "CQ: {n} nieuwe regel, van {call}",
    other: "CQ: {n} nieuwe regels, de laatste van {call}",
  },
} as const;
