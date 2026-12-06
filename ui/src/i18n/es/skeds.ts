// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frecuencia",
  "skeds.frequency_other": "Otra",
  "skeds.dial": "Frecuencia del dial",
  "skeds.chat_title": "Sked",
  "skeds.chat_what": "Chat de los operadores de NeoAPRS por Internet, para acordar pruebas",
  "skeds.chat_label": "Una línea para Sked",
  "skeds.chat_send": "Enviar",
  "skeds.chat_empty": "Todavía no se ha dicho nada.",
  "skeds.chat_closed": "Sked está cerrado.",
  "skeds.chat_connected": "Conectado",
  "skeds.chat_offline": "Sin conexión",
  "skeds.chat_mentions": "Indicativos en Sked",
  "skeds.chat_popup": "Sked: {call}",
  "skeds.chat_popup_more": {
    one: "Sked: {n} línea nueva, de {call}",
    other: "Sked: {n} líneas nuevas, la última de {call}",
  },
  "skeds.cq_popup": "CQ: {call}",
  "skeds.cq_popup_more": { one: "CQ: {n} línea nueva, de {call}", other: "CQ: {n} líneas nuevas, la última de {call}" },
} as const;
