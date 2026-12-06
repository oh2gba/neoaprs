// A packet in its parts for the Packets tab: the type in one word, the data after the type, and the
// path as hops (used, the one that sent it last, not used yet), or Direct, or the internet.
import type { MessageId } from "@/i18n/catalogue";
import type { DecodedOther, PacketRow } from "@/protocol/protocol";

type HopState = "used" | "now" | "left";
interface Hop {
  call: string;
  state: HopState;
}
/** `internet`: the hops are those before the packet reached the internet, which follows them; `cut`:
 * calls before the first hop were dropped on the Mercury radio to make the frame fit. */
export type PathParts =
  { kind: "direct" } | { kind: "internet" } | { kind: "hops"; hops: Hop[]; internet: boolean; cut?: true };

// TCPIP and TCPXX, and the q constructs of APRS-IS (qAR, qAC, and the lower-case qAr, qAo)
const INTERNET = /^(TCPIP|TCPXX)\*?$|^q[A-Z][A-Za-z]$/;

/** The path as hops: the `*` marks the last used one; for an empty path Direct; the hops a packet
 * took on the air before an iGate put it on the internet, then the internet. */
export function pathParts(row: PacketRow): PathParts {
  const gate = row.path.findIndex((element) => INTERNET.test(element));
  const air = gate < 0 ? row.path : row.path.slice(0, gate);
  const internet = gate >= 0 || row.via === "is";
  if (air.length === 0 && !row.path_cut) return internet ? { kind: "internet" } : { kind: "direct" };
  const last = air.reduce((found, element, i) => (element.endsWith("*") ? i : found), -1);
  return {
    kind: "hops",
    hops: air.map((element, i) => ({
      call: element.replace(/\*$/, ""),
      state: i < last ? "used" : i === last ? "now" : "left",
    })),
    internet,
    ...(row.path_cut ? { cut: true as const } : {}),
  };
}

/** The information field as sent: what follows the first colon of the line (a call has none). */
export function infoField(row: PacketRow): string {
  const colon = row.tnc2.indexOf(":");
  return colon < 0 ? "" : row.tnc2.slice(colon + 1);
}

const UTF8 = new TextDecoder("utf-8", { fatal: true });

/** The length of the UTF-8 sequence a lead byte starts; 0 for a byte that starts none. */
const sequenceLength = (lead: number): number =>
  lead >= 0xc2 && lead <= 0xdf ? 2 : lead >= 0xe0 && lead <= 0xef ? 3 : lead >= 0xf0 && lead <= 0xf4 ? 4 : 0;

/** The letter of the UTF-8 sequence at `at`, or null where none is valid there. */
function letterAt(bytes: Uint8Array, at: number): string | null {
  const length = sequenceLength(bytes[at] ?? 0);
  if (length === 0 || at + length > bytes.length) return null;
  try {
    return UTF8.decode(bytes.subarray(at, at + length));
  } catch {
    return null;
  }
}

/** The data type identifiers of a Mic-E packet: its information field is bytes, not text. */
const MIC_E = new Set(["`", "'", "\u001c", "\u001d"]);

/**
 * The information field after its type character; for a Mic-E packet its comment (the status it names
 * stands in front of it). The line carries each byte as a Latin-1 letter: each
 * run of bytes that is UTF-8 (accented letters of a comment) is read as such, any other byte is left as
 * it came, so that one stray byte or a letter cut by a length limit spoils nothing else.
 */
export function dataField(row: PacketRow): string {
  if (MIC_E.has(infoField(row).charAt(0)) && row.decoded.type === "position") return row.decoded.comment;
  const data = infoField(row).slice(1);
  if (!/[\u0080-\u00ff]/.test(data) || [...data].some((c) => c.charCodeAt(0) > 0xff)) return data;
  const bytes = Uint8Array.from(data, (c) => c.charCodeAt(0));
  let text = "";
  for (let at = 0; at < bytes.length;) {
    const letter = (bytes[at] ?? 0) < 0x80 ? null : letterAt(bytes, at);
    text += letter ?? data[at];
    at += letter === null ? 1 : new TextEncoder().encode(letter).length;
  }
  return text;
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
