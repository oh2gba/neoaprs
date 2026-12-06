// The packets of the log: newest first, filtered by text, with the decoded part as JSON for the
// detail.
import { t } from "@/i18n";
import { typeWord } from "@/lib/packetparts";
import { summaryText } from "@/lib/packetview";
import type { PacketRow } from "@/protocol/protocol";

export function newestFirst(rows: Iterable<PacketRow>): PacketRow[] {
  return [...rows].sort((a, b) => b.id - a.id);
}

/**
 * The rows that contain the text (any case) in their line, summary and type (in the page's words),
 * source, destination and what it names, kind or route (the word of their Via tag, components/PacketsLog.vue, which needs the
 * radios); all rows for empty text.
 */
export function filterPackets(rows: readonly PacketRow[], filter: string): PacketRow[] {
  const needle = filter.trim().toLowerCase();
  if (needle === "") return [...rows];
  return rows.filter((r) =>
    `${r.tnc2} ${summaryText(r)} ${t(typeWord(r))} ${r.source} ${r.destination} ${r.device} ${r.kind} ${r.direction} ${r.route}`
      .toLowerCase()
      .includes(needle),
  );
}

export function decodedJson(row: PacketRow): string {
  return JSON.stringify(row.decoded, null, 2);
}

/** A further copy of a packet within this many seconds of the line's first makes no line of its own. */
const SAME_PACKET_SEC = 30;

/** What makes two rows one packet on one radio: sender, destination and content (the path is no part of it). */
const packetKey = (row: PacketRow): string => {
  const colon = row.tnc2.indexOf(":");
  return `${row.radio_id ?? "-"}\u0000${row.source}\u0000${row.destination}\u0000${colon < 0 ? "" : row.tnc2.slice(colon)}`;
};

/**
 * One line per packet and radio, newest first: a further copy within 30 seconds of the line's first
 * (a digipeater's, or our own packet heard back) makes no new line; the line keeps its place and time
 * and takes the path, text and route of the newest copy. Another radio is another line.
 */
export function lineEach(rows: Iterable<PacketRow>): PacketRow[] {
  const lines = new Map<string, { first: number; row: PacketRow }[]>();
  const all: { first: number; row: PacketRow }[] = [];
  for (const row of [...rows].sort((a, b) => a.id - b.id)) {
    const at = Date.parse(row.heard_at);
    const key = packetKey(row);
    const kept = lines.get(key) ?? [];
    const line = kept.at(-1);
    if (line !== undefined && at - line.first <= SAME_PACKET_SEC * 1000) {
      line.row = { ...line.row, path: row.path, tnc2: row.tnc2, route: row.route };
      continue;
    }
    const made = { first: at, row };
    kept.push(made);
    lines.set(key, kept);
    all.push(made);
  }
  return all.map((line) => line.row).reverse();
}
