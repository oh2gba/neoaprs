// How the page writes what the daemon tells: ages, bearings, positions, times (measured values are
// lib/units.ts). Times arrive as UTC ISO 8601 and are shown in the station's clock (the setting
// `units/utc`, kept by the daemon): UTC, or the viewer's own time. Every time the page shows or
// reads is written here. Words and the decimal point follow the page language (src/i18n); compass
// letters do not.
import { readonly, ref } from "vue";
import { formatNumber, languageTag, t } from "@/i18n";
import { readStored, removeStored, writeStored } from "@/lib/storage";

const SECOND = 1000;
const MINUTE = 60 * SECOND;
export const HOUR_MS = 60 * MINUTE;
const DAY = 24 * HOUR_MS;

export const NONE = "-";

type Unit = "s" | "min" | "h" | "d";
const span = (unit: Unit, n: number): string => t(`time.span.${unit}`, { n });

/** The instant of a wire time in ms since 1970; NaN if it does not parse. */
function parseTime(iso: string | null): number {
  return iso === null ? NaN : Date.parse(iso);
}

/** A length of time in its largest whole unit: "12 s", "3 min", "5 h", "2 d". */
function spanText(ms: number): string {
  if (ms < MINUTE) return span("s", Math.floor(ms / SECOND));
  if (ms < HOUR_MS) return span("min", Math.floor(ms / MINUTE));
  if (ms < DAY) return span("h", Math.floor(ms / HOUR_MS));
  return span("d", Math.floor(ms / DAY));
}

/** How long ago ("12 s", "3 min"); a time in the future counts as "0 s". */
export function ageText(iso: string | null, nowMs: number): string {
  const then = parseTime(iso);
  return Number.isNaN(then) ? NONE : spanText(Math.max(0, nowMs - then));
}

/**
 * What the daemon costs the machine, as a tooltip sentence; the memory part is left out if unknown.
 */
export function processText(cpuPercent: number, rssMb: number | null, uptimeSec: number): string {
  const values = { cpu: formatNumber(cpuPercent, 1), span: spanText(Math.max(0, uptimeSec) * SECOND) };
  return rssMb === null
    ? t("footer.cost_no_memory", values)
    : t("footer.cost", { ...values, mb: formatNumber(Math.round(rssMb), 0) });
}

/** How long until ("in 12 s"); "now" once the time has come. */
export function untilText(iso: string | null, nowMs: number): string {
  const then = parseTime(iso);
  if (Number.isNaN(then)) return NONE;
  const left = then - nowMs;
  if (left <= 0) return t("time.now");
  if (left < MINUTE) return t("time.in", { span: span("s", Math.ceil(left / SECOND)) });
  if (left < HOUR_MS) return t("time.in", { span: span("min", Math.ceil(left / MINUTE)) });
  if (left < DAY) return t("time.in", { span: span("h", Math.ceil(left / HOUR_MS)) });
  return t("time.in", { span: span("d", Math.ceil(left / DAY)) });
}

/** The age in seconds of a wire time; Infinity for none. */
export function ageSeconds(iso: string | null, nowMs: number): number {
  const then = parseTime(iso);
  return Number.isNaN(then) ? Infinity : Math.max(0, (nowMs - then) / SECOND);
}

/** A number of at least two digits, with a leading zero: 7 is "07". */
export const pad2 = (n: number): string => String(n).padStart(2, "0");

export const UTC_KEY = "units/utc";

// The last value the daemon told is kept in the browser, so a page that loads writes its times in
// the station's clock before the config arrives; the daemon's value always wins.
const utcOn = ref(readStored(UTC_KEY) === "true");
export const useUtc = readonly(utcOn);

/** Takes the clock from the config's values; `undefined` (no config) is the viewer's time. */
export function takeClock(values: Readonly<Record<string, string>> | undefined): void {
  utcOn.value = values?.[UTC_KEY] === "true";
  if (values === undefined) removeStored(UTC_KEY);
  else writeStored(UTC_KEY, String(utcOn.value));
}

/** The browser's own zone by its name ("Europe/Helsinki"). */
const browserZone = (): string => Intl.DateTimeFormat().resolvedOptions().timeZone ?? "UTC";
/** The viewer's own zone, always a name; undefined hands in the browser's. The tests hand theirs in. */
let viewerZone: string = browserZone();
export function setViewerZone(zone: string | undefined): void {
  viewerZone = zone ?? browserZone();
}

/** The zone times are written in: "UTC" with the tick, else the viewer's. */
export function clockZone(utc: boolean = utcOn.value): string {
  return utc ? "UTC" : viewerZone;
}

/** A moment as a clock on the wall shows it; month 1 to 12. */
export interface Wall {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
}

const wallFormats = new Map<string, Intl.DateTimeFormat>();
function wallFormat(zone: string): Intl.DateTimeFormat {
  let found = wallFormats.get(zone);
  if (found === undefined) {
    found = new Intl.DateTimeFormat("en-US", {
      timeZone: zone,
      hourCycle: "h23",
      year: "numeric",
      month: "numeric",
      day: "numeric",
      hour: "numeric",
      minute: "numeric",
      second: "numeric",
    });
    wallFormats.set(zone, found);
  }
  return found;
}

/** The wall clock of `ms` in `zone` (the station's clock unless said). */
export function wallOf(ms: number, zone: string = clockZone()): Wall {
  if (zone === "UTC") {
    const d = new Date(ms);
    return {
      year: d.getUTCFullYear(),
      month: d.getUTCMonth() + 1,
      day: d.getUTCDate(),
      hour: d.getUTCHours(),
      minute: d.getUTCMinutes(),
      second: d.getUTCSeconds(),
    };
  }
  const wall: Wall = { year: 0, month: 0, day: 0, hour: 0, minute: 0, second: 0 };
  for (const part of wallFormat(zone).formatToParts(ms))
    if (part.type in wall) wall[part.type as keyof Wall] = Number(part.value);
  return wall;
}

/** How many minutes `zone` is ahead of UTC at `ms`. */
function offsetMinutes(ms: number, zone: string): number {
  const w = wallOf(ms, zone);
  const asUtc = Date.UTC(w.year, w.month - 1, w.day, w.hour, w.minute, w.second);
  return Math.round((asUtc - Math.floor(ms / SECOND) * SECOND) / MINUTE);
}

/** The zone of the station's clock at `ms` as a reader anywhere can take it: "UTC", "UTC+2",
 * "UTC+5:30", "UTC-3". */
export function zoneText(ms: number, zone: string = clockZone()): string {
  const east = offsetMinutes(ms, zone);
  if (east === 0) return "UTC";
  const minutes = Math.abs(east) % 60;
  return `UTC${east < 0 ? "-" : "+"}${Math.floor(Math.abs(east) / 60)}${minutes === 0 ? "" : `:${pad2(minutes)}`}`;
}

/** The day of `ms` on the station's clock, `2026-11-14`. */
export function dayOf(ms: number, zone: string = clockZone()): string {
  const w = wallOf(ms, zone);
  return `${w.year}-${pad2(w.month)}-${pad2(w.day)}`;
}

/** Whether two moments fall on the same day of the station's clock. */
export function sameDay(a: number, b: number): boolean {
  return dayOf(a) === dayOf(b);
}

/** The calendar day `n` days after `day` (`2026-11-14`). */
export function addDays(day: string, n: number): string {
  return new Date(Date.parse(`${day}T00:00:00Z`) + n * DAY).toISOString().slice(0, 10);
}

/** The moment a wall clock in `zone` shows `clock` (`18:30`) on `day` (`2026-11-14`): a time the clock
 * skips is the moment it jumps to, a time it shows twice the first. NaN if the day or the time is not one. */
export function momentOf(day: string, clock: string, zone: string = clockZone()): number {
  const asUtc = Date.parse(`${day}T${clock}:00Z`);
  if (Number.isNaN(asUtc)) return NaN;
  const before = asUtc - offsetMinutes(asUtc - DAY, zone) * MINUTE;
  const after = asUtc - offsetMinutes(asUtc + DAY, zone) * MINUTE;
  const shown = [before, after].filter((ms) => ms + offsetMinutes(ms, zone) * MINUTE === asUtc);
  if (shown.length > 0) return Math.min(...shown);
  // Skipped: the first minute between the two readings on the later offset.
  let low = Math.min(before, after);
  let high = Math.max(before, after);
  const late = offsetMinutes(high, zone);
  while (high - low > MINUTE) {
    const mid = low + Math.floor((high - low) / 2 / MINUTE) * MINUTE;
    if (offsetMinutes(mid, zone) === late) high = mid;
    else low = mid;
  }
  return high;
}

const moment = (at: string | number): number => (typeof at === "number" ? at : Date.parse(at));

/** HH:MM:SS of a moment on the station's clock. */
export function timeOfDay(d: Date): string {
  const w = wallOf(d.getTime());
  return `${pad2(w.hour)}:${pad2(w.minute)}:${pad2(w.second)}`;
}

/** HH:MM:SS on the station's clock. */
export function clockText(at: string | number): string {
  const ms = moment(at);
  return Number.isNaN(ms) ? NONE : timeOfDay(new Date(ms));
}

/** HH:MM on the station's clock. */
export function hourMinuteText(at: string | number): string {
  return clockText(at).slice(0, 5);
}

/** "nothing heard since 02:43 (5 h)": the time of the latest byte and how long ago. */
export function silentText(since: string | null, nowMs: number): string {
  return since === null
    ? t("time.nothing_heard")
    : t("time.nothing_heard_since", { time: hourMinuteText(since), span: ageText(since, nowMs) });
}

/** YYYY-MM-DD HH:MM:SS on the station's clock. */
export function dateTimeText(at: string | number | null): string {
  if (at === null) return NONE;
  const ms = moment(at);
  return Number.isNaN(ms) ? NONE : `${dayOf(ms)} ${clockText(ms)}`;
}

/** MM-DD on the station's clock. */
export function monthDayText(ms: number): string {
  return dayOf(ms).slice(5);
}

/** "20261129-1405" on the station's clock, for a file's name. */
export function fileStamp(ms: number): string {
  return `${dayOf(ms).replaceAll("-", "")}-${hourMinuteText(ms).replace(":", "")}`;
}

/** "09 23:45": the day and time a packet carries in its sender's own time, written as it came. */
export function carriedText(iso: string): string {
  const w = wallOf(Date.parse(iso), "UTC");
  return `${pad2(w.day)} ${pad2(w.hour)}:${pad2(w.minute)}`;
}

const nameFormats = new Map<string, Intl.DateTimeFormat>();
function nameFormat(options: Intl.DateTimeFormatOptions, tag: string, zone: string): Intl.DateTimeFormat {
  const key = `${tag}|${zone}|${Object.keys(options).join(",")}`;
  let found = nameFormats.get(key);
  if (found === undefined) {
    found = new Intl.DateTimeFormat(tag, { ...options, timeZone: zone });
    nameFormats.set(key, found);
  }
  return found;
}

/** The short name of the weekday of a moment on the station's clock: "Mon". */
export function weekdayShort(date: Date): string {
  return nameFormat({ weekday: "short" }, languageTag(), clockZone()).format(date);
}

/** The short name of the month of a moment on the station's clock: "Oct". */
export function monthShort(date: Date): string {
  return nameFormat({ month: "short" }, languageTag(), clockZone()).format(date);
}

/** The day of the month of a moment on the station's clock. */
export function dayOfMonth(date: Date): number {
  return wallOf(date.getTime()).day;
}

/** "Mon 19": the weekday and the day of the month, for a day's tick. */
export function weekdayDayText(ms: number): string {
  return `${weekdayShort(new Date(ms))} ${dayOfMonth(new Date(ms))}`;
}

const DAY_OPTIONS: Intl.DateTimeFormatOptions = { weekday: "short", day: "numeric", month: "short" };
/** English is written day first, "14 Nov", as en-GB does. */
const dayTag = (): string => (languageTag() === "en" ? "en-GB" : languageTag());

/** A day as the language writes it with its weekday, "Sat 14 Nov", on the station's clock. */
export function dayText(date: Date): string {
  return nameFormat(DAY_OPTIONS, dayTag(), clockZone()).format(date).replaceAll(",", "");
}

/**
 * The id of each item that opens a day, oldest first, with that day as the language writes it: the
 * line a list of times of day puts before its first item of each day.
 */
export function dayStarts(items: Iterable<{ id: number; at: string }>): Map<number, string> {
  const found = new Map<number, string>();
  let before: number | null = null;
  for (const item of items) {
    const at = Date.parse(item.at);
    if (Number.isNaN(at)) continue;
    if (before === null || !sameDay(before, at)) found.set(item.id, dayText(new Date(at)));
    before = at;
  }
  return found;
}

/** The same for a calendar day (`2026-11-14`), whatever the clock. */
export function calendarDayText(day: string): string {
  return nameFormat(DAY_OPTIONS, dayTag(), "UTC")
    .format(new Date(`${day}T12:00:00Z`))
    .replaceAll(",", "");
}

/** "2 min ago"; a dash for none. The full time belongs in a hover title (`dateTimeText`). */
export function agoWords(iso: string | null, nowMs: number): string {
  return iso === null ? NONE : t("time.ago", { span: ageText(iso, nowMs) });
}

const POINTS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];

/** The compass point of a bearing in degrees: 0 is N, 90 E. */
export function compassPoint(deg: number): string {
  return POINTS[Math.round((((deg % 360) + 360) % 360) / 22.5) % 16] ?? "N";
}

/** "123° ESE", or a dash for none. */
export function bearingText(deg: number | null): string {
  if (deg === null) return NONE;
  const whole = ((Math.round(deg) % 360) + 360) % 360;
  return `${whole}° ${compassPoint(whole)}`;
}

/** The bearing for a hover title: "NE, 47°"; a dash for none. */
export function bearingTitle(deg: number | null): string {
  if (deg === null) return NONE;
  const whole = ((Math.round(deg) % 360) + 360) % 360;
  return `${compassPoint(whole)}, ${whole}°`;
}

/**
 * "60.17000 N 24.94000 E": degrees with N or S, E or W, to `decimals` decimals (5, about a metre,
 * unless said).
 */
export function positionText(lat: number | null, lon: number | null, decimals = 5): string {
  if (lat === null || lon === null) return NONE;
  const negative = (x: number): boolean => x < 0 && Math.round(Math.abs(x) * 10 ** decimals) > 0;
  return `${formatNumber(Math.abs(lat), decimals)} ${negative(lat) ? "S" : "N"} ${formatNumber(Math.abs(lon), decimals)} ${negative(lon) ? "W" : "E"}`;
}

/** The digipeaters of a path, as the packet would carry them. */
export function pathText(path: readonly string[]): string {
  return path.length === 0 ? NONE : path.join(",");
}

const BYTE_UNITS = ["B", "kB", "MB", "GB", "TB"];

/**
 * Bytes in powers of 1000 (`15 kB`, `1.5 MB`); the unit is chosen after rounding, never `1000 kB`.
 */
export function bytesText(bytes: number): string {
  let value = Math.max(0, bytes);
  let unit = 0;
  const digitsOf = (v: number): number => (unit === 0 || Math.round(v * 10) / 10 >= 10 ? 0 : 1);
  const shown = (v: number): number => Number(v.toFixed(digitsOf(v)));
  while (unit < BYTE_UNITS.length - 1 && shown(value) >= 1000) {
    value /= 1000;
    unit += 1;
  }
  return `${formatNumber(value, digitsOf(value))} ${BYTE_UNITS[unit]}`;
}
