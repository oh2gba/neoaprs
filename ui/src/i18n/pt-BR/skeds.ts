// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frequência",
  "skeds.frequency_other": "Outra",
  "skeds.dial": "Frequência do dial",
  "skeds.chat_title": "Chat",
  "skeds.chat_label": "Uma linha para o chat",
  "skeds.chat_send": "Enviar",
  "skeds.chat_empty": "Nada foi dito ainda.",
  "skeds.chat_closed": "O chat está fechado.",
  "skeds.chat_connected": "Conectado",
  "skeds.chat_offline": "Não conectado",
  "skeds.chat_mentions": "Indicativos no chat",
  "skeds.chat_popup": "Chat dos testes HF: {call}",
  "skeds.chat_popup_more": {
    one: "Chat dos testes HF: {n} linha nova, de {call}",
    other: "Chat dos testes HF: {n} linhas novas, a última de {call}",
  },
} as const;
