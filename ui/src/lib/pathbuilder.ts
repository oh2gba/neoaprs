// What the path builder (components/PathBuilder.vue) offers, worked out from the station rows
// already on the page; it has no command of its own. The aliases and what a path means hop by hop are in
// lib/pathreach.ts; here are the digipeaters to name:
//   The first hop through a digipeater we hear: the digipeaters of the Nearby tab (lib/nearby.ts)
//   heard direct, a call that was the last hop of a route we heard, or a station with a digipeater
//   symbol whose packets came direct; the one that repeated the most packets for us first, then
//   the one heard direct last, then the nearest.
//   A hop after a digipeater: the digipeaters next to it in the routes the daemon counted for the
//   stations (best route, latest route and the two routes the map draws), the one seen next to it
//   for the most stations first.
//   A route heard A -> B says that B hears A; a path sent B,A needs A to hear B, and the daemon's
//   suggested path treats the two as the same (it turns a route round), so a pair counts either
// way.
//   The best route of a station turned round, and the daemon's `suggested_path` (a hop with no call
//   in the route makes it the radio's Default path), are offered as packets come.
// A path is held as its hops; none at all is DIRECT in the field it goes to.
import { DEFAULT_WORD, DIRECT, callList, parseStationPath } from "@/lib/calls";
import { digipeaters, nearer } from "@/lib/nearby";
import { stationNow } from "@/lib/pageclock";
import { routeHops } from "@/lib/routeline";
import { LIMITS } from "@/protocol/lists";
import type { StationRow } from "@/protocol/protocol";

/** One digipeater offered as the next hop: how often it was seen, when last heard direct and how
 * far it is. */
export interface HopChoice {
  call: string;
  count: number;
  at: string | null;
  km: number | null;
}

/** The hops of a path as a field writes it: DIRECT (and an empty field) is none. */
export function hopsOf(text: string): string[] {
  const calls = callList(text);
  return calls.length === 1 && calls[0] === DIRECT ? [] : calls;
}

/** The path as the field takes it: hops separated by commas, DIRECT for none. */
export function pathOf(hops: readonly string[]): string {
  return hops.length === 0 ? DIRECT : hops.join(",");
}

/** A station's Path field read for the builder: its hops (RFONLY last when ticked) and whether it stands at Default. */
export function stationStart(text: string): { hops: string[]; isDefault: boolean } {
  const found = parseStationPath(text);
  if (found === null) return { hops: hopsOf(text), isDefault: false };
  const { setting, rfOnly } = found;
  const hops = setting.kind === "calls" ? setting.calls : [];
  return { hops: rfOnly ? [...hops, LIMITS.path.rfOnly] : hops, isDefault: setting.kind === "auto" };
}

/** What a station's Path field says of the path the builder made: Default (`DEFAULT` with RFONLY), Direct (`DIRECT`
 * with RFONLY), or the hops, RFONLY last. */
export function stationText(hops: readonly string[], isDefault: boolean): string {
  const rfOnly = hops[hops.length - 1] === LIMITS.path.rfOnly;
  const body = rfOnly ? hops.slice(0, -1) : [...hops];
  if (isDefault) return rfOnly ? `${DEFAULT_WORD},${LIMITS.path.rfOnly}` : "";
  return [...(body.length === 0 ? [DIRECT] : body), ...(rfOnly ? [LIMITS.path.rfOnly] : [])].join(",");
}

const time = (iso: string | null): number => (iso === null ? 0 : Date.parse(iso));
const HOUR_MS = 3600_000;

/** When the radio last heard the station; 0 for none (a station the radio never heard is no digipeater of it). */
function heardOn(row: StationRow | null | undefined, radio: number | null): number {
  return radio === null ? 0 : time(row?.heard[String(radio)]?.last_at ?? null);
}

/**
 * The digipeaters the radio heard, the most useful first: those heard within the last hour (the one that repeated the
 * most packets first), then the rest. With no radio named, those heard by a radio that sends.
 */
export function firstHops(rows: Iterable<StationRow>, radio: number | null = null, now = stationNow()): HopChoice[] {
  const heard = (digi: { row: StationRow | null }): boolean => radio === null || heardOn(digi.row, radio) > 0;
  const recent = (call: HopChoice & { heardAt: number }): boolean => radio !== null && now - call.heardAt < HOUR_MS;
  return digipeaters(rows)
    .filter(
      (digi) => heard(digi) && (digi.repeated > 0 || (digi.row?.last_direct_at ?? null) !== null || radio !== null),
    )
    .map((digi) => ({
      call: digi.call,
      count: digi.repeated,
      at: digi.row?.last_direct_at ?? null,
      km: digi.row?.distance_km ?? null,
      heardAt: heardOn(digi.row, radio),
    }))
    .sort(
      (a, b) =>
        Number(recent(b)) - Number(recent(a)) ||
        b.count - a.count ||
        time(b.at) - time(a.at) ||
        nearer(a.km, b.km) ||
        a.call.localeCompare(b.call),
    )
    .map((choice) => ({ call: choice.call, count: choice.count, at: choice.at, km: choice.km }));
}

/** The routes counted for a station, each as its hops in order. */
function routesOf(row: StationRow): string[][] {
  const texts = [row.best_route, row.last_route].map((text) => routeHops(text)?.hops ?? []);
  return [...texts, ...row.route_marks.map((mark) => mark.hops)].filter((hops) => hops.length > 1);
}

/** For each digipeater, the digipeaters seen next to it in the routes and for how many stations. */
function neighbours(rows: Iterable<StationRow>): Map<string, Map<string, number>> {
  const found = new Map<string, Map<string, number>>();
  const count = (a: string, b: string): void => {
    const near = found.get(a) ?? new Map<string, number>();
    near.set(b, (near.get(b) ?? 0) + 1);
    found.set(a, near);
  };
  for (const row of rows) {
    const pairs = new Set<string>();
    for (const hops of routesOf(row))
      for (let i = 1; i < hops.length; i++) {
        const [a, b] = [hops[i - 1] ?? "?", hops[i] ?? "?"];
        if (a !== "?" && b !== "?" && a !== b) pairs.add([a, b].sort().join(","));
      }
    for (const pair of pairs) {
      const [a = "", b = ""] = pair.split(",");
      count(a, b);
      count(b, a);
    }
  }
  return found;
}

/** The digipeaters seen next to `after` in the routes, most often first; calls already in the path
 * and our own are left out. */
export function nextHops(
  source: Iterable<StationRow>,
  after: string,
  used: readonly string[],
  radio: number | null = null,
): HopChoice[] {
  const rows = [...source];
  const byCall = new Map(rows.map((row) => [row.call, row]));
  const skip = new Set([...used, ...rows.filter((row) => row.is_me).map((row) => row.call)]);
  return [...(neighbours(rows).get(after) ?? new Map<string, number>())]
    .filter(([call]) => !skip.has(call) && (radio === null || heardOn(byCall.get(call), radio) > 0))
    .map(([call, count]) => ({
      call,
      count,
      at: byCall.get(call)?.last_direct_at ?? null,
      km: byCall.get(call)?.distance_km ?? null,
    }))
    .sort((a, b) => b.count - a.count || nearer(a.km, b.km) || a.call.localeCompare(b.call));
}

/** The station's best route turned round, as hops (none for a station heard direct); null if no
 * route is known. */
export function reversedRoute(rows: ReadonlyMap<string, StationRow>, call: string): string[] | null {
  const path = rows.get(call)?.suggested_path ?? null;
  return path === null ? null : callList(path);
}
