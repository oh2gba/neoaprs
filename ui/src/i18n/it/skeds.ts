// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frequenza",
  "skeds.frequency_other": "Altra",
  "skeds.dial": "Frequenza di sintonia",
  "skeds.chat_title": "Chat",
  "skeds.chat_label": "Una riga per la chat",
  "skeds.chat_send": "Invia",
  "skeds.chat_empty": "Non è stato ancora detto niente.",
  "skeds.chat_closed": "La chat è chiusa.",
  "skeds.chat_connected": "Connesso",
  "skeds.chat_offline": "Non connesso",
  "skeds.chat_mentions": "Nominativi nella chat",
  "skeds.chat_popup": "Chat dei test HF: {call}",
  "skeds.chat_popup_more": {
    one: "Chat dei test HF: {n} nuova riga, da {call}",
    other: "Chat dei test HF: {n} nuove righe, l’ultima da {call}",
  },
} as const;
