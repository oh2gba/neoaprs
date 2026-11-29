import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "Ruta para un remitente",
  "digipeater.log.title": "Repetidos y pasados",
  "digipeater.log.empty": "Aún no se ha repetido ni pasado nada.",
  "digipeater.log.time": "Hora",
  "digipeater.log.source": "Estación",
  "digipeater.log.radios": "Radios",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "Ruta recibida",
  "digipeater.log.path_out": "Ruta enviada",
};
