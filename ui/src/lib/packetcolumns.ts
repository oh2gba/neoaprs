// The columns of the packets table (components/PacketLines.vue) in each form, and what the Packets tab
// remembers of them on this device: the ones not shown, and the widths set by dragging their edge.
import type { MessageId } from "@/i18n/catalogue";

export type PacketForm = "lines" | "parts" | "raw";
export type PacketColumn =
  "time" | "dir" | "via" | "source" | "destination" | "path" | "type" | "data" | "packet" | "route" | "summary";

export const COLUMNS: Readonly<Record<PacketForm, readonly PacketColumn[]>> = {
  lines: ["time", "dir", "via", "packet", "route", "summary"],
  parts: ["time", "via", "source", "destination", "path", "type", "data"],
  raw: ["time", "dir", "via", "packet"],
};

const ALL: readonly PacketColumn[] = [...new Set(Object.values(COLUMNS).flat())];

/** The head of each column. */
export const COLUMN_HEAD: Readonly<Record<PacketColumn, MessageId>> = {
  time: "packets.col.time",
  dir: "packets.col.dir",
  via: "packets.col.via",
  source: "packets.col.source",
  destination: "packets.col.destination",
  path: "packets.col.path",
  type: "packets.col.type",
  data: "packets.col.data",
  packet: "packets.col.packet",
  route: "packets.col.route",
  summary: "packets.col.summary",
};

/** The narrowest and widest a column may be made, in pixels. */
export const LEAST_WIDTH = 32;
export const MOST_WIDTH = 1200;
/** The width of a column shown again in a table whose other widths are set. */
export const SHOWN_AGAIN_WIDTH = 90;

export type ColumnWidths = Partial<Record<PacketColumn, number>>;

const isColumn = (text: string): text is PacketColumn => (ALL as readonly string[]).includes(text);

export const clampWidth = (px: number): number => Math.round(Math.min(MOST_WIDTH, Math.max(LEAST_WIDTH, px)));

/** The columns of a form that are shown; all of them if every one is hidden. */
export function shownColumns(form: PacketForm, hidden: readonly PacketColumn[]): PacketColumn[] {
  const shown = COLUMNS[form].filter((column) => !hidden.includes(column));
  return shown.length > 0 ? shown : [...COLUMNS[form]];
}

/** The hidden columns as stored ("dir,path"); an unknown word is left out. */
export const parseHidden = (text: string | null): PacketColumn[] => [
  ...new Set((text ?? "").split(",").filter(isColumn)),
];

/** The widths as stored ("time:64,via:80"); an unknown column or a width out of range is left out. */
export function parseWidths(text: string | null): ColumnWidths {
  const widths: ColumnWidths = {};
  for (const part of (text ?? "").split(",")) {
    const [name = "", px = ""] = part.split(":");
    const width = Number(px);
    if (isColumn(name) && /^\d+$/.test(px) && width >= LEAST_WIDTH && width <= MOST_WIDTH) widths[name] = width;
  }
  return widths;
}

export const formatWidths = (widths: ColumnWidths): string =>
  Object.entries(widths)
    .map(([name, px]) => `${name}:${px}`)
    .join(",");
