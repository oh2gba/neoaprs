// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Taajuus",
  "skeds.frequency_other": "Muu",
  "skeds.dial": "Viritystaajuus",
  "skeds.chat_title": "Chat",
  "skeds.chat_label": "Rivi chattiin",
  "skeds.chat_send": "Lähetä",
  "skeds.chat_empty": "Mitään ei ole vielä sanottu.",
  "skeds.chat_closed": "Chat on suljettu.",
  "skeds.chat_connected": "Yhdistetty",
  "skeds.chat_offline": "Ei yhteyttä",
  "skeds.chat_mentions": "Kutsut chatissa",
  "skeds.chat_popup": "HF-testien chat: {call}",
  "skeds.chat_popup_more": {
    one: "HF-testien chat: {n} uusi rivi, lähettäjä {call}",
    other: "HF-testien chat: {n} uutta riviä, viimeisin: {call}",
  },
} as const;
