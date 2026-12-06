// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { skeds as source } from "@/i18n/en/skeds";
import type { Message } from "@/i18n/message";

export const skeds: Record<keyof typeof source, Message> = {
  "skeds.frequency": "Frecuencia",
  "skeds.frequency_other": "Otra",
  "skeds.dial": "Frecuencia del dial",
  "skeds.chat_title": "Chat",
  "skeds.chat_label": "Una línea para el chat",
  "skeds.chat_send": "Enviar",
  "skeds.chat_empty": "Todavía no se ha dicho nada.",
  "skeds.chat_closed": "El chat está cerrado.",
  "skeds.chat_connected": "Conectado",
  "skeds.chat_offline": "Sin conexión",
  "skeds.chat_mentions": "Indicativos en el chat",
  "skeds.chat_popup": "Chat de pruebas HF: {call}",
  "skeds.chat_popup_more": {
    one: "Chat de pruebas HF: {n} línea nueva, de {call}",
    other: "Chat de pruebas HF: {n} líneas nuevas, la última de {call}",
  },
} as const;
