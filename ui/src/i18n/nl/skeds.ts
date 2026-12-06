// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frequentie",
  "skeds.frequency_other": "Anders",
  "skeds.dial": "Afstemfrequentie",
  "skeds.chat_title": "Chat",
  "skeds.chat_label": "Een regel voor de chat",
  "skeds.chat_send": "Verzenden",
  "skeds.chat_empty": "Nog niets gezegd.",
  "skeds.chat_closed": "De chat is gesloten.",
  "skeds.chat_connected": "Verbonden",
  "skeds.chat_offline": "Niet verbonden",
  "skeds.chat_mentions": "Roepnamen in de chat",
  "skeds.chat_popup": "Chat van de HF-tests: {call}",
  "skeds.chat_popup_more": {
    one: "Chat van de HF-tests: {n} nieuwe regel, van {call}",
    other: "Chat van de HF-tests: {n} nieuwe regels, de laatste van {call}",
  },
} as const;
