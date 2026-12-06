// Neo's conversation as the page says it: the examples of its first line, the states a line of the
// user shows, and a line's text, a fixed line of Neo in the page's own words.
import { hasMessage, t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import type { NeoLineRow } from "@/protocol/protocol";

export const NEO_EXAMPLES: readonly MessageId[] = [
  "messages.neo_example.radio",
  "messages.neo_example.hears",
  "messages.neo_example.idea",
];

/** The states a line of the user shows until it is answered, each in the same cell. */
export const NEO_STATES = ["sent", "queued", "working"] as const;

/** The line's text; a fixed line in the page's words, one of a code this page does not know as it came. */
export function neoLineText(line: NeoLineRow): string {
  const key = `messages.neo_code.${line.code}`;
  return line.code !== "" && hasMessage(key) ? t(key) : line.text;
}
