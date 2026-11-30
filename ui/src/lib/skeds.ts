// The sked board as the Skeds tab shows it and the form posts it. The daemon decides what a sked is
// and moves ended ones to the past tests (neoaprs/skeds.py); this module arranges and words the rows
// (skeds with the same times and dial are one row listing their calls), counts unseen ones, and holds the form to
// the server's rules: the day is one of the next 30 days, From and To are half hours (or a joined test's own times), a To not
// after From means the next day (a sked is at most 24 hours long), the dial is written
// `7.0541 MHz USB` (typed as the number alone, always USB), and the note is one line of at most 80
// characters. The form's day and times, and every time a row shows, are on the station's clock
// (lib/format.ts); what is posted is UTC.
import { t } from "@/i18n";
import {
  addDays,
  calendarDayText,
  clockZone,
  dayOf,
  dayText,
  hourMinuteText,
  momentOf,
  untilText,
  wallOf,
  zoneText,
} from "@/lib/format";
import { joinCall, mayTransmitAs, splitCall } from "@/lib/calls";
import { LIMITS } from "@/protocol/lists";
import type { Command, SkedFrequency, SkedPast, SkedRow } from "@/protocol/protocol";

/** The longest note, in characters, as on the board. */
export const NOTE_MAX = 80;
/** The days the Day choice offers, today first. A sked may start at most 30 days ahead; the last
 * day's latest half hour is less than that after any moment of today. */
export const DAYS = 30;
const MINUTE = 60_000;
const HALF_HOUR = 30 * MINUTE;
const DAY_MS = 24 * 60 * MINUTE;

/** The half hours of a day, `00:00` to `23:30`: the choices of From and To. */
export const TIMES: readonly string[] = Array.from(
  { length: 48 },
  (_, i) => `${String(Math.floor(i / 2)).padStart(2, "0")}:${i % 2 === 0 ? "00" : "30"}`,
);

/** A dial as the board writes it: `7.0541 MHz USB` (the wire's form, neoaprs/versions.py `is_dial`). */
export const DIAL = /^\d{1,2}\.\d{3,4} MHz (USB|LSB)$/;
/** A typed dial: the number of MHz, a point or a comma and at most four decimals. */
const TYPED_DIAL = /^(\d{1,2})(?:[.,](\d{1,4}))?$/;

/** The board's dial for a typed number (`28,14` is `28.1400 MHz USB`); null if it is none. */
export function dialOfNumber(text: string): string | null {
  const found = TYPED_DIAL.exec(text.trim());
  return found === null ? null : `${found[1] ?? ""}.${(found[2] ?? "").padEnd(4, "0")} MHz USB`;
}

/** The number of a dial, as the Other field shows it: `28.1800` for `28.1800 MHz USB`. */
export function numberOfDial(dial: string): string {
  return dial.split(" ")[0] ?? "";
}

/** The dial of a typed number that is at least `least` MHz; null if it is none. */
export function dialAtLeast(text: string, least: number): string | null {
  const dial = dialOfNumber(text);
  return dial !== null && Number(numberOfDial(dial)) >= least ? dial : null;
}

/** The Frequency choice that brings the field for a typed number (components/DialChoice.vue). */
export const OTHER_DIAL = "other";

/** An instant as the wire writes it: UTC, whole seconds, `2026-11-14T18:00:00Z`. */
function wire(ms: number): string {
  return `${new Date(ms).toISOString().slice(0, 19)}Z`;
}

/** The next `DAYS` days of the station's clock from `nowMs`, today first: the value (`2026-11-14`)
 * and a label ("Sat 14 Nov"). */
export function dayChoices(nowMs: number): { value: string; label: string }[] {
  const today = dayOf(nowMs);
  return Array.from({ length: DAYS }, (_, i) => {
    const value = addDays(today, i);
    return { value, label: calendarDayText(value) };
  });
}

/** What the form holds: the day and two half hours on the station's clock, the dial (suggested, or
 * typed when `typed`) and the note. */
export interface SkedDraft {
  day: string;
  from: string;
  to: string;
  dial: string;
  typed: boolean;
  note: string;
}

/** The form as it opens: from the next half hour of the clock for an hour, on `own` (the dial of the
 * station's first Mercury radio, as the board writes it) else the first suggested dial. */
export function startDraft(nowMs: number, frequencies: readonly SkedFrequency[], own: string | null = null): SkedDraft {
  const wall = wallOf(nowMs);
  const into = ((wall.minute % 30) * 60 + wall.second) * 1000 + (nowMs % 1000);
  const start = into === 0 ? nowMs : nowMs - into + HALF_HOUR;
  return {
    day: dayOf(start),
    from: hourMinuteText(start),
    to: hourMinuteText(start + 2 * HALF_HOUR),
    ...startDial(frequencies, own),
    note: "",
  };
}

/** The dial the form opens on: `own` as a dial of the list or as the number typed, else the first suggested. */
function startDial(frequencies: readonly SkedFrequency[], own: string | null): Pick<SkedDraft, "dial" | "typed"> {
  if (own === null) return { dial: frequencies[0]?.dial ?? "", typed: frequencies.length === 0 };
  return frequencies.some((f) => f.dial === own)
    ? { dial: own, typed: false }
    : { dial: numberOfDial(own), typed: true };
}

/** A dial in Hz as the board writes it (`7.0541 MHz USB`); null for one the board does not take. */
export function boardDial(hz: number): string | null {
  const dial = `${(hz / 1_000_000).toFixed(4)} MHz USB`;
  return DIAL.test(dial) ? dial : null;
}

/** A time of day, `00:00` to `23:59`. */
const CLOCK = /^([01]\d|2[0-3]):[0-5]\d$/;

/** The choices of From and To: the half hours, and a time of the draft between them (a joined test's). */
export function timeChoices(draft: SkedDraft): string[] {
  const extra = [draft.from, draft.to].filter((time) => CLOCK.test(time) && !TIMES.includes(time));
  return [...new Set([...TIMES, ...extra])].sort();
}

/** The draft's two instants in ms since 1970, its day and times read on the clock of `zone` (the
 * station's unless said); To at or before From is the next day. Null if the day or a time is not
 * one. */
export function instants(draft: SkedDraft, zone: string = clockZone()): { from: number; to: number } | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(draft.day) || !CLOCK.test(draft.from) || !CLOCK.test(draft.to)) return null;
  const from = momentOf(draft.day, draft.from, zone);
  const sameDay = momentOf(draft.day, draft.to, zone);
  const to = sameDay <= from ? momentOf(addDays(draft.day, 1), draft.to, zone) : sameDay;
  return Number.isNaN(from) || Number.isNaN(to) ? null : { from, to };
}

/** The draft, read on the clock of zone `was`, moved to the station's clock: the same instants. */
export function draftOn(draft: SkedDraft, was: string): SkedDraft {
  const at = instants(draft, was);
  return at === null
    ? draft
    : { ...draft, day: dayOf(at.from), from: hourMinuteText(at.from), to: hourMinuteText(at.to) };
}

/** The dial the draft names, in the board's form; null when it is not one. */
function draftDial(draft: SkedDraft): string | null {
  if (draft.typed) return dialOfNumber(draft.dial);
  return DIAL.test(draft.dial) ? draft.dial : null;
}

/** Whether the sked has already ended (or the draft is not one): Post is off. */
export function ended(draft: SkedDraft, nowMs: number): boolean {
  const at = instants(draft);
  return at === null || at.to <= nowMs;
}

/** Whether the sked would start more than 30 days ahead, which the board does not take. */
export function tooFar(draft: SkedDraft, nowMs: number): boolean {
  const at = instants(draft);
  return at !== null && at.from - nowMs > DAYS * DAY_MS;
}

/** Whether the sked would last more than 24 hours, which only a night the clock goes back can make. */
export function tooLong(draft: SkedDraft): boolean {
  const at = instants(draft);
  return at !== null && at.to - at.from > DAY_MS;
}

/** Whether the note fits: at most `NOTE_MAX` characters once trimmed. */
function noteOk(note: string): boolean {
  return [...note.trim()].length <= NOTE_MAX;
}

/** Whether the form is valid: day and times from the choices, not ended, not too far or too long, a
 * dial and a note that fits. */
export function draftOk(draft: SkedDraft, nowMs: number): boolean {
  return (
    !ended(draft, nowMs) && !tooFar(draft, nowMs) && !tooLong(draft) && draftDial(draft) !== null && noteOk(draft.note)
  );
}

/** The command that posts the draft (the call is the daemon's setting); null while the form is
 * invalid. */
export function postCommand(draft: SkedDraft, nowMs: number): Extract<Command, { cmd: "sked_post" }> | null {
  const at = instants(draft);
  const dial = draftDial(draft);
  if (at === null || dial === null || !draftOk(draft, nowMs)) return null;
  return { cmd: "sked_post", from: wire(at.from), to: wire(at.to), dial, note: draft.note.trim() };
}

/** Whether the call is one a sked may be posted under: set, of an amateur's shape and no
 * placeholder. */
export function mayPostAs(call: string | null): boolean {
  return call !== null && mayTransmitAs(call);
}

/** A board row: skeds with the same times and dial, listing the calls (ours included) and each id.
 */
export interface SkedGroup {
  key: string;
  from: string;
  to: string;
  dial: string;
  rows: SkedRow[];
  ours: SkedRow[];
}

/** The skeds to come in rows, nearest first. A sked whose end has passed by the page's clock is
 * left
 * out (the daemon drops them too, but not at the second); equal times and dial make one row. */
export function groups(rows: Iterable<SkedRow>, nowMs: number): SkedGroup[] {
  const found = new Map<string, SkedGroup>();
  for (const row of rows) {
    if (!(Date.parse(row.to) > nowMs)) continue;
    const key = `${row.from}|${row.to}|${row.dial}`;
    const group = found.get(key) ?? { key, from: row.from, to: row.to, dial: row.dial, rows: [], ours: [] };
    group.rows.push(row);
    if (row.ours) group.ours.push(row);
    found.set(key, group);
  }
  return [...found.values()].sort(
    (a, b) =>
      Date.parse(a.from) - Date.parse(b.from) || Date.parse(a.to) - Date.parse(b.to) || a.dial.localeCompare(b.dial),
  );
}

/**
 * The past tests in rows, newest first: those the daemon told and the board's that have ended by the
 * page's clock (the daemon moves them too, but not at the second), as neoaprs/skeds.py `past_tests`
 * orders them: by the end, then the start, both latest first, then the dial; each row's calls by id.
 */
export function pastGroups(past: Iterable<SkedPast>, board: Iterable<SkedRow>, nowMs: number): SkedGroup[] {
  const found = new Map<string, SkedPast>();
  for (const row of past) if (!found.has(row.id)) found.set(row.id, row);
  for (const row of board) if (Date.parse(row.to) <= nowMs && !found.has(row.id)) found.set(row.id, row);
  const oldest = nowMs - LIMITS.skedPast.keepDays * DAY_MS;
  const tests = new Map<string, SkedGroup>();
  for (const row of found.values()) {
    if (!(Date.parse(row.to) > oldest)) continue;
    const key = `${row.from}|${row.to}|${row.dial}`;
    const test = tests.get(key) ?? { key, from: row.from, to: row.to, dial: row.dial, rows: [], ours: [] };
    test.rows.push({
      id: row.id,
      call: row.call,
      from: row.from,
      to: row.to,
      dial: row.dial,
      note: row.note,
      ours: false,
    });
    tests.set(key, test);
  }
  const byId = (a: SkedRow, b: SkedRow): number => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  let left = LIMITS.skedPast.maxRows;
  return [...tests.values()]
    .sort(
      (a, b) =>
        Date.parse(b.to) - Date.parse(a.to) ||
        Date.parse(b.from) - Date.parse(a.from) ||
        (a.dial < b.dial ? -1 : a.dial > b.dial ? 1 : 0),
    )
    .slice(0, LIMITS.skedPast.maxTests)
    .map((test) => {
      const rows = test.rows.sort(byId).slice(0, Math.max(0, left));
      left -= rows.length;
      return { ...test, rows };
    })
    .filter((test) => test.rows.length > 0);
}

/** Whether a call is on the row already (a row of our call posted elsewhere counts: Join would
 * duplicate it). */
export function hasCall(group: SkedGroup, call: string | null): boolean {
  if (call === null) return false;
  const { base, ssid } = splitCall(call);
  return group.rows.some((r) => r.call === joinCall(base, ssid));
}

/** The calls on a row, in board order. */
export function callsOf(group: SkedGroup): string[] {
  return group.rows.map((r) => r.call);
}

/** The note of a row on one line: the single note, or each note with its caller; empty if none. */
export function noteOf(group: SkedGroup): string {
  const written = group.rows.filter((r) => r.note !== "");
  return written.length === 1 && group.rows.length === 1
    ? (written[0]?.note ?? "")
    : written.map((r) => `${r.call}: ${r.note}`).join("; ");
}

/**
 * When a sked is, on the station's clock with its zone: "Sat 14 Nov 18:00 to 20:00 UTC", "Sat 14 Nov
 * 20:00 to 22:00 UTC+2"; the end has its day when it is another, and the start its own zone when the
 * clock changes between them.
 */
export function whenText(from: string, to: string): string {
  const start = Date.parse(from);
  const end = Date.parse(to);
  const day = (ms: number): string => dayText(new Date(ms));
  const zone = zoneText(end);
  const startZone = zoneText(start) === zone ? "" : ` ${zoneText(start)}`;
  const text = t("skeds.when", {
    from: `${day(start)} ${hourMinuteText(start)}${startZone}`,
    to: day(start) === day(end) ? hourMinuteText(end) : `${day(end)} ${hourMinuteText(end)}`,
    zone,
  });
  return text.endsWith(` ${zone}`) ? `${text.slice(0, -zone.length - 1)}\u00a0${zone}` : text;
}

/** The label of the form's times, with the zone of the clock at the draft's start: "Time (UTC+2)". */
export function timeLabel(draft: SkedDraft, nowMs: number): string {
  return t("skeds.time", { zone: zoneText(instants(draft)?.from ?? nowMs) });
}

/** How long until a sked starts, "in 3 h", "now" while it runs (one piece on the row: `.sked-in`). */
export function inText(from: string, nowMs: number): string {
  return untilText(from, nowMs);
}

/** How many of the others' skeds are not seen yet (`seen` holds the seen ids); ours are never new.
 */
export function newCount(rows: Iterable<SkedRow>, seen: ReadonlySet<string>): number {
  let count = 0;
  for (const row of rows) if (!row.ours && !seen.has(row.id)) count++;
  return count;
}
