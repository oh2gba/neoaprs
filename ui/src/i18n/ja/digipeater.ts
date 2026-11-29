// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "送信局に伝える経路",
  "digipeater.log.title": "中継と受け渡し",
  "digipeater.log.empty": "まだ中継も受け渡しもありません。",
  "digipeater.log.time": "時刻",
  "digipeater.log.source": "局",
  "digipeater.log.radios": "無線機",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "受信した経路",
  "digipeater.log.path_out": "送信した経路",
};
