// A packet in its parts for the Packets tab: the type in one word, the data after the type, and the
// path as hops (used, the one that sent it last, not used yet), or Direct, or the internet.
import type { MessageId } from "@/i18n/catalogue";
import type { DecodedOther, PacketRow } from "@/protocol/protocol";

type HopState = "used" | "now" | "left";
interface Hop {
  call: string;
  state: HopState;
}
export type PathParts = { kind: "direct" } | { kind: "internet" } | { kind: "hops"; hops: Hop[] };

const INTERNET = /^(TCPIP|TCPXX)\*?$|^q[A-Z]{2}$/;

/** The path as hops: the `*` marks the last used one; for an empty path Direct. */
export function pathParts(row: PacketRow): PathParts {
  if (row.via === "is" || row.path.some((element) => INTERNET.test(element))) return { kind: "internet" };
  if (row.path.length === 0) return { kind: "direct" };
  const last = row.path.reduce((found, element, i) => (element.endsWith("*") ? i : found), -1);
  return {
    kind: "hops",
    hops: row.path.map((element, i) => ({
      call: element.replace(/\*$/, ""),
      state: i < last ? "used" : i === last ? "now" : "left",
    })),
  };
}

/** The information field as sent: what follows the first colon of the line (a call has none). */
export function infoField(row: PacketRow): string {
  const colon = row.tnc2.indexOf(":");
  return colon < 0 ? "" : row.tnc2.slice(colon + 1);
}

const UTF8 = new TextDecoder("utf-8", { fatal: true });

/**
 * The information field after its type character. The line carries each byte as a Latin-1 letter: bytes
 * that are UTF-8 (a comment with accented letters) are read as such, any others are left as they came.
 */
export function dataField(row: PacketRow): string {
  const data = infoField(row).slice(1);
  if (!/[\u0080-\u00ff]/.test(data) || [...data].some((c) => c.charCodeAt(0) > 0xff)) return data;
  try {
    return UTF8.decode(Uint8Array.from(data, (c) => c.charCodeAt(0)));
  } catch {
    return data;
  }
}

const OTHER: Record<DecodedOther["kind"], MessageId> = {
  weather: "packets.type.weather",
  nmea: "packets.type.gps",
  query: "packets.type.query",
  test: "packets.type.test",
  capabilities: "packets.type.capabilities",
  "agrelo-df": "packets.type.df",
  shelter: "packets.type.shelter",
  "space-weather": "packets.type.space_weather",
  "third-party": "packets.type.third_party",
  "user-defined": "packets.type.user_defined",
  telemetry: "packets.type.telemetry",
  unknown: "packets.type.other",
};

/** The type of the packet in one word, from what the daemon decoded. */
export function typeWord(row: PacketRow): MessageId {
  if (row.via === "rf-gated") return "packets.type.third_party";
  const d = row.decoded;
  switch (d.type) {
    case "position":
      return d.weather === null ? "packets.type.position" : "packets.type.weather";
    case "message":
      if (d.ack_id !== null) return "packets.type.ack";
      if (d.rej_id !== null) return "packets.type.reject";
      return d.addressee.startsWith("BLN") ? "packets.type.bulletin" : "packets.type.message";
    case "other": {
      // a kind from a newer daemon has no word of its own
      const id = OTHER[d.kind] as MessageId | undefined;
      return id ?? "packets.type.other";
    }
    case "undecoded":
      return "packets.type.unreadable";
    default:
      return `packets.type.${d.type}`;
  }
}
