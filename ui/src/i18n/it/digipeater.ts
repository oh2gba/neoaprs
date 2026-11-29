import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "Percorso per un mittente",
  "digipeater.log.title": "Ripetuti e passati",
  "digipeater.log.empty": "Ancora nulla ripetuto o passato.",
  "digipeater.log.time": "Ora",
  "digipeater.log.source": "Stazione",
  "digipeater.log.radios": "Radio",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "Percorso ricevuto",
  "digipeater.log.path_out": "Percorso inviato",
};
