// The Packets list as a text file: two head lines (what, when, the filter), then a line per packet,
// oldest first, with what the list shows of it.
import { t } from "@/i18n";
import { packetTag } from "@/lib/channels";
import { clockText, dateTimeText, pad2 } from "@/lib/format";
import { summaryText } from "@/lib/packetview";
import type { PageRadio } from "@/lib/radios";
import { routeWords } from "@/lib/routes";
import type { PacketRow } from "@/protocol/protocol";

/** "UTC+02:00": the offset of the viewer's time at `now`. */
export function zoneText(now: Date): string {
  const east = -now.getTimezoneOffset();
  const sign = east < 0 ? "-" : "+";
  return `UTC${sign}${pad2(Math.floor(Math.abs(east) / 60))}:${pad2(Math.abs(east) % 60)}`;
}

const oneLine = (text: string): string => text.replace(/[\r\n]+/g, " ");

/** One packet as the list shows it: time, direction, Via, the TNC2 line, "route - summary". */
function packetLine(row: PacketRow, radios: readonly PageRadio[]): string {
  const tail = [routeWords(row.route), summaryText(row)].filter((part) => part !== "").join(" - ");
  return [
    clockText(row.heard_at),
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
    t("packets.file.head", { version, at: `${dateTimeText(now.toISOString())} ${zoneText(now)}` }),
    t("packets.file.filter", { filter: shown === "" ? t("packets.file.no_filter") : oneLine(shown) }),
  ];
  return [...head, ...[...rows].reverse().map((row) => packetLine(row, radios))].map((line) => `${line}\n`).join("");
}

/** "neoaprs-packets-20261129-1405.txt", in the viewer's time. */
export function packetsFileName(now: Date): string {
  const day = `${now.getFullYear()}${pad2(now.getMonth() + 1)}${pad2(now.getDate())}`;
  return `neoaprs-packets-${day}-${pad2(now.getHours())}${pad2(now.getMinutes())}.txt`;
}
