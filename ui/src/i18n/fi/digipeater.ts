// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "Reitti lähettäjälle",
  "digipeater.log.title": "Toistetut ja välitetyt",
  "digipeater.log.empty": "Ei vielä toistettuja eikä välitettyjä.",
  "digipeater.log.time": "Aika",
  "digipeater.log.source": "Asema",
  "digipeater.log.radios": "Radiot",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "Kuultu reitti",
  "digipeater.log.path_out": "Lähetetty reitti",
};
