// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "Caminho para um remetente",
  "digipeater.log.title": "Repetidos e passados",
  "digipeater.log.empty": "Nada repetido ou passado ainda.",
  "digipeater.log.time": "Hora",
  "digipeater.log.source": "Estação",
  "digipeater.log.radios": "Rádios",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "Caminho recebido",
  "digipeater.log.path_out": "Caminho enviado",
};
