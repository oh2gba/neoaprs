// What a Mercury radio's box of PSK Reporter says of its reports (components/PskReportStatus.vue), in
// the words and colours of the Internet group's status (lib/igatestatus.ts): the state as a word, one
// quiet line, and behind the arrow the latest round and the reports sent. Times are the station's clock.
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import { hourMinuteText } from "@/lib/format";
import type { PskRadioState } from "@/protocol/protocol";

export interface PskLook {
  state: string;
  tone: string;
  line: string;
  /** Behind the arrow, empty before the first report: the latest round, and the reports sent. */
  last: string;
  sent: string;
}

const HELD: Partial<Record<PskRadioState["state"], MessageId>> = {
  no_call: "settings.psk.line.no_call",
  no_position: "settings.psk.line.no_position",
  no_dial: "settings.psk.line.no_dial",
};

/** The latest round and the reports sent, empty before the first. */
function behindOf(row: PskRadioState | undefined): Pick<PskLook, "last" | "sent"> {
  if (row?.last_at == null) return { last: "", sent: "" };
  return {
    last: t("settings.psk.fold.last", { time: hourMinuteText(row.last_at), n: row.last_count }),
    sent: t("settings.psk.fold.sent", { n: row.sent }),
  };
}

/** The word, its colour and the line of each state. */
function headOf(row: PskRadioState): Pick<PskLook, "state" | "tone" | "line"> {
  const waiting = { state: t("settings.tnc.state.waiting"), tone: "tnc-waiting" };
  switch (row.state) {
    case "reporting":
      return {
        state: t("settings.psk.state.reporting"),
        tone: "tnc-connected",
        line: t("settings.psk.line.reporting", { time: hourMinuteText(row.last_at ?? ""), n: row.last_count }),
      };
    case "failed":
      return { ...waiting, line: t("settings.psk.line.failed", { time: hourMinuteText(row.failed_at ?? "") }) };
    case "off":
      return { state: t("settings.tnc.state.stopped"), tone: "tnc-stopped", line: t("settings.psk.line.off") };
    default:
      return { ...waiting, line: t(HELD[row.state] ?? "settings.psk.line.waiting") };
  }
}

/** The look of a radio's reports as the daemon told them; a radio it has not told of is off. */
export function pskLook(row: PskRadioState | undefined): PskLook {
  const told = row ?? { state: "off", last_at: null, last_count: 0, sent: 0, failed_at: null, reported: [] };
  return { ...headOf(told), ...behindOf(row) };
}
