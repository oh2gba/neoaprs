// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Taajuus",
  "skeds.frequency_other": "Muu",
  "skeds.dial": "Viritystaajuus",
  "skeds.chat_title": "Sked",
  "skeds.chat_what": "NeoAPRS-käyttäjien chat internetin kautta testien sopimiseen",
  "skeds.chat_label": "Rivi Sked-chattiin",
  "skeds.chat_send": "Lähetä",
  "skeds.chat_empty": "Mitään ei ole vielä sanottu.",
  "skeds.chat_closed": "Sked-chat on suljettu.",
  "skeds.chat_connected": "Yhdistetty",
  "skeds.chat_offline": "Ei yhteyttä",
  "skeds.chat_mentions": "Kutsut Sked-chatissa",
  "skeds.chat_popup": "Sked: {call}",
  "skeds.chat_popup_more": {
    one: "Sked: {n} uusi rivi, lähettäjä {call}",
    other: "Sked: {n} uutta riviä, viimeinen lähettäjältä {call}",
  },
  "skeds.cq_popup": "CQ: {call}",
  "skeds.cq_popup_more": {
    one: "CQ: {n} uusi rivi, lähettäjä {call}",
    other: "CQ: {n} uutta riviä, viimeinen lähettäjältä {call}",
  },
} as const;
