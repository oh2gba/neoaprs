// The Packets list as a text file: two head lines (what, when, the filter), then a line per packet,
// oldest first, with what the list shows of it; its time has the date too when the list spans more than one day.
import { t } from "@/i18n";
import { packetTag } from "@/lib/channels";
import { clockText, dateTimeText, dayOf, fileStamp, zoneText } from "@/lib/format";
import { summaryText } from "@/lib/packetview";
import type { PageRadio } from "@/lib/radios";
import { routeWords } from "@/lib/routes";
import type { PacketRow } from "@/protocol/protocol";

const oneLine = (text: string): string => text.replace(/[\r\n]+/g, " ");

/** One packet as the list shows it: time, direction, Via, the TNC2 line, "route - summary". */
function packetLine(row: PacketRow, radios: readonly PageRadio[], dated: boolean): string {
  const tail = [routeWords(row.route), summaryText(row)].filter((part) => part !== "").join(" - ");
  return [
    dated ? dateTimeText(row.heard_at) : clockText(row.heard_at),
    t(`packets.dir.${row.direction}`),
    packetTag(row, radios)?.label ?? "",
    row.tnc2,
    tail,
  ]
    .filter((part) => part !== "")
    .map(oneLine)
    .join("  ");
}

/** The file's text: `rows` as the list has them (newest first) written oldest first, UTF-8 lines ending in \n. */
export function packetsText(
  rows: readonly PacketRow[],
  radios: readonly PageRadio[],
  filter: string,
  now: Date,
  version: string,
): string {
  const shown = filter.trim();
  const head = [
    t("packets.file.head", { version, at: `${dateTimeText(now.getTime())} ${zoneText(now.getTime())}` }),
    t("packets.file.filter", { filter: shown === "" ? t("packets.file.no_filter") : oneLine(shown) }),
  ];
  const dated = new Set(rows.map((row) => dayOf(Date.parse(row.heard_at)))).size > 1;
  const lines = [...rows].reverse().map((row) => packetLine(row, radios, dated));
  return [...head, ...lines].map((line) => `${line}\n`).join("");
}

/** "neoaprs-packets-20261129-1405.txt", on the station's clock. */
export function packetsFileName(now: Date): string {
  return `neoaprs-packets-${fileStamp(now.getTime())}.txt`;
}
