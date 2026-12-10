// Fireworks on the map (the Layers box's tick, off by default): a burst of sparks that fly out and fade
// where a station's packet has just come in (styles/map.css `.firework`). A packet is a rise of the
// station's count of packets from one telling of the stations to the next, or a station new since
// the last telling. A whole telling (the first, and each after a reconnect) only sets the counts: the
// packets heard while the page was away have none. The map leaves out the replay, the stations outside
// the view and a page that asks for less motion. At most FIREWORKS_MAX play at once, the oldest
// giving way, on a pool of markers that are made once.
import type { Map as MapLibreMap, Marker } from "maplibre-gl";
import type { StationRow } from "@/protocol/protocol";

export const FIREWORKS_MAX = 12;
/** How long a burst plays; the animation in styles/map.css is as long. */
export const FIREWORKS_MS = 1000;
/** The sparks of a burst, flying out evenly round the station. */
export const FIREWORKS_SPARKS = 10;

let shape: HTMLElement | null = null;

/** A burst's elements, made once and copied for each burst: the flash at the centre and the sparks. */
function burst(): Node {
  if (shape === null) {
    shape = document.createElement("span");
    shape.className = "firework-burst";
    const flash = document.createElement("span");
    flash.className = "firework-flash";
    shape.append(flash);
    for (let n = 0; n < FIREWORKS_SPARKS; n++) {
      const spark = document.createElement("span");
      spark.className = "firework-spark";
      spark.style.setProperty("--spark-turn", `${(360 / FIREWORKS_SPARKS) * n}deg`);
      shape.append(spark);
    }
  }
  return shape.cloneNode(true);
}

/** Sets `counts` to each call's count of packets in a whole telling of the stations. */
export function seedCounts(counts: Map<string, number>, rows: Iterable<StationRow>): void {
  counts.clear();
  for (const row of rows) counts.set(row.call, row.packets);
}

/** The calls whose packet came since the last telling; `counts` keeps each call's count for the next. */
export function freshCalls(counts: Map<string, number>, rows: Iterable<StationRow>): string[] {
  const fresh: string[] = [];
  const present = new Set<string>();
  for (const row of rows) {
    present.add(row.call);
    const before = counts.get(row.call);
    if (before === undefined || row.packets > before) fresh.push(row.call);
    counts.set(row.call, row.packets);
  }
  for (const call of [...counts.keys()]) if (!present.has(call)) counts.delete(call);
  return fresh;
}

/** What `inView` asks of the map: the edges of what it shows. */
export interface Viewed {
  getBounds(): { getWest(): number; getSouth(): number; getEast(): number; getNorth(): number };
}

/** Whether a place is inside what the map shows, the line of 180 degrees included. */
export function inView(map: Viewed, lat: number, lon: number): boolean {
  const view = map.getBounds();
  if (lat < view.getSouth() || lat > view.getNorth()) return false;
  return [lon, lon - 360, lon + 360].some((x) => x >= view.getWest() && x <= view.getEast());
}

/** Whether the page asks for less motion. */
export const lessMotion = (): boolean =>
  typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

interface Burst {
  readonly marker: Marker;
  readonly element: HTMLElement;
  timer: ReturnType<typeof setTimeout> | null;
}

/** The bursts on a map: `play` puts one at a place, `clear` ends them all. */
export class Fireworks {
  private readonly alive: Burst[] = [];
  private readonly spare: Burst[] = [];

  constructor(private readonly marker: (element: HTMLElement) => Marker) {}

  play(map: MapLibreMap, lat: number, lon: number): void {
    const one = (this.alive.length >= FIREWORKS_MAX ? this.alive.shift() : this.spare.pop()) ?? this.made();
    if (one.timer !== null) clearTimeout(one.timer);
    // new elements start the animation from its beginning
    one.element.replaceChildren(burst());
    one.marker.setLngLat([lon, lat]).addTo(map);
    this.alive.push(one);
    one.timer = setTimeout(() => this.end(one), FIREWORKS_MS);
  }

  /** How many play now. */
  get playing(): number {
    return this.alive.length;
  }

  clear(): void {
    for (const one of [...this.alive]) this.end(one);
  }

  private made(): Burst {
    const element = document.createElement("div");
    element.className = "firework";
    element.setAttribute("aria-hidden", "true");
    return { marker: this.marker(element), element, timer: null };
  }

  private end(one: Burst): void {
    if (one.timer !== null) clearTimeout(one.timer);
    one.timer = null;
    one.marker.remove();
    one.element.replaceChildren();
    const at = this.alive.indexOf(one);
    if (at >= 0) this.alive.splice(at, 1);
    this.spare.push(one);
  }
}
