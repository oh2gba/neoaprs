// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "Pad voor een afzender",
  "digipeater.log.title": "Herhaald en doorgegeven",
  "digipeater.log.empty": "Nog niets herhaald of doorgegeven.",
  "digipeater.log.time": "Tijd",
  "digipeater.log.source": "Station",
  "digipeater.log.radios": "Radio's",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "Pad gehoord",
  "digipeater.log.path_out": "Pad verzonden",
};
