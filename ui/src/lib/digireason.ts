// What the repeating log (the topic `digi_log`) says of a row: what its packet is, and its reason,
// why a packet was not sent on or that a repeat used its path up. The daemon sends the codes and
// the reason's values; the words are the catalogue's, one message for each code (and for each kind
// of `kind_soon`); a distance in the operator's units.
import { hasMessage, t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import { heightText } from "@/lib/units";
import type { DigiLogRow } from "@/protocol/protocol";

/** The row's reason in the page's words; empty for none. A reason this page does not know, or one
 * whose values did not all come, is Not sent on without its figures (a repeat's, nothing). */
export function digiReason(row: Pick<DigiLogRow, "reason" | "params">): string {
  if (row.reason === null || row.reason === undefined) return "";
  const id =
    row.reason === "kind_soon"
      ? `digipeater.reason.kind_soon_${String(row.params.kind ?? "")}`
      : `digipeater.reason.${row.reason}`;
  const bare = row.reason === "trapped" ? "" : t("digipeater.reason.not_sent");
  if (!hasMessage(id)) return bare;
  const { m, min } = row.params;
  const text = t(id, {
    ...row.params,
    ...(typeof m === "number" ? { distance: heightText(m) } : {}),
    ...(min === undefined ? {} : { minutes: min }),
  });
  return /\{\w+\}/u.test(text) ? bare : text;
}

/** The words for what a row's packet is, as the Packets tab says the kinds; one key a code. */
const WHAT: Record<DigiLogRow["what"], MessageId> = {
  position: "packets.kind.position",
  weather: "packets.kind.weather",
  status: "packets.kind.status",
  telemetry: "packets.kind.telemetry",
  object: "packets.kind.object",
  item: "packets.kind.item",
  message: "packets.kind.message",
  ack: "digipeater.what.ack",
  reject: "digipeater.what.reject",
  bulletin: "digipeater.what.bulletin",
  query: "packets.kind.query",
  other: "packets.kind.other",
  unreadable: "packets.kind.undecoded",
};

/** What the row's packet is, in the page's words; empty for a code this page does not know. */
export const digiWhat = (what: string): string =>
  Object.hasOwn(WHAT, what) ? t(WHAT[what as DigiLogRow["what"]]) : "";
