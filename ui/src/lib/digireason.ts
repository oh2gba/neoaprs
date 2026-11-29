// What the repeating log (the topic `digi_log`) says of a row's reason: why a packet was not sent
// on, or that a repeat used its path up. The daemon sends the code and its values; the words are the
// catalogue's, one message for each code (and for each kind of `kind_soon`); a distance in the
// operator's units.
import { hasMessage, t } from "@/i18n";
import { heightText } from "@/lib/units";
import type { DigiLogRow } from "@/protocol/protocol";

/** The row's reason in the page's words; empty for none and for a code this page does not know. */
export function digiReason(row: Pick<DigiLogRow, "reason" | "params">): string {
  if (row.reason === null || row.reason === undefined) return "";
  const id =
    row.reason === "kind_soon"
      ? `digipeater.reason.kind_soon_${String(row.params.kind ?? "")}`
      : `digipeater.reason.${row.reason}`;
  if (!hasMessage(id)) return "";
  const { m, min } = row.params;
  return t(id, {
    ...row.params,
    ...(typeof m === "number" ? { distance: heightText(m) } : {}),
    ...(min === undefined ? {} : { minutes: min }),
  });
}
