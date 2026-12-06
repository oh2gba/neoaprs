// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frequência",
  "skeds.frequency_other": "Outra",
  "skeds.dial": "Frequência do dial",
  "skeds.chat_title": "Sked",
  "skeds.chat_what": "Chat dos operadores do NeoAPRS pela Internet, para combinar testes",
  "skeds.chat_label": "Uma linha para o Sked",
  "skeds.chat_send": "Enviar",
  "skeds.chat_empty": "Nada foi dito ainda.",
  "skeds.chat_closed": "O Sked está fechado.",
  "skeds.chat_connected": "Conectado",
  "skeds.chat_offline": "Não conectado",
  "skeds.chat_mentions": "Indicativos no Sked",
  "skeds.chat_popup": "Sked: {call}",
  "skeds.chat_popup_more": {
    one: "Sked: {n} linha nova, de {call}",
    other: "Sked: {n} linhas novas, a última de {call}",
  },
  "skeds.cq_popup": "CQ: {call}",
  "skeds.cq_popup_more": { one: "CQ: {n} linha nova, de {call}", other: "CQ: {n} linhas novas, a última de {call}" },
} as const;
