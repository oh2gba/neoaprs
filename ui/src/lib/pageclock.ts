// The page's clock: the station's, as its status tells it, so that an age, a timeout or a wait held
// against a daemon time does not depend on the device's clock agreeing with the station's. Before
// the first status, and while the two agree to within a few seconds, it is the device's.
import type { StatusMessage } from "@/protocol/protocol";

/**
 * A difference smaller than this from the one kept is not taken: the status tells whole seconds
 * only, and the page's ages should not step back and forth with each one.
 */
const CLOSE_MS = 3000;

let deviceAhead = 0;

/** Now on the station's clock, in ms since the epoch: the one "now" to hold daemon times against. */
export function stationNow(): number {
  return Date.now() - deviceAhead;
}

/** Keeps how far the device's clock is from the station's whose time at `deviceMs` was `stationMs`. */
export function setStationTime(stationMs: number, deviceMs: number = Date.now()): void {
  const ahead = deviceMs - stationMs;
  if (Number.isFinite(ahead) && Math.abs(ahead - deviceAhead) >= CLOSE_MS) deviceAhead = ahead;
}

/** Takes the station's time from its status (when it started, and how long it has run); the status back. */
export function keepStationTime<T extends Pick<StatusMessage, "started_at" | "uptime_sec">>(status: T): T {
  setStationTime(Date.parse(status.started_at) + status.uptime_sec * 1000);
  return status;
}

/** How far the page's clock at `nowMs` is ahead of a message sent at `at`; null when `at` is no time. */
export function clockShift(at: string, nowMs: number): number | null {
  const shift = nowMs - Date.parse(at);
  return Number.isFinite(shift) ? shift : null;
}

/** A time moved by `shiftMs`; one that is no time is left as it is. */
export function shiftedTime(iso: string, shiftMs: number): string {
  const ms = Date.parse(iso);
  return Number.isNaN(ms) ? iso : new Date(ms + shiftMs).toISOString();
}
