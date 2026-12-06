// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frequenza",
  "skeds.frequency_other": "Altra",
  "skeds.dial": "Frequenza di sintonia",
  "skeds.chat_title": "Sked",
  "skeds.chat_what": "Chat degli operatori NeoAPRS via Internet, per concordare le prove",
  "skeds.chat_label": "Una riga per Sked",
  "skeds.chat_send": "Invia",
  "skeds.chat_empty": "Non è stato ancora detto niente.",
  "skeds.chat_closed": "Sked è chiuso.",
  "skeds.chat_connected": "Connesso",
  "skeds.chat_offline": "Non connesso",
  "skeds.chat_mentions": "Nominativi in Sked",
  "skeds.chat_popup": "Sked: {call}",
  "skeds.chat_popup_more": {
    one: "Sked: {n} nuova riga, da {call}",
    other: "Sked: {n} nuove righe, l’ultima da {call}",
  },
  "skeds.cq_popup": "CQ: {call}",
  "skeds.cq_popup_more": { one: "CQ: {n} nuova riga, da {call}", other: "CQ: {n} nuove righe, l’ultima da {call}" },
} as const;
