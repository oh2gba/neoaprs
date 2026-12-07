// The test board of Sked (topic `skeds`) as the box Tests shows it and its form posts it. The daemon decides
// what a sked is and moves ended ones to the past tests (neoaprs/skeds.py); this module arranges and words the
// rows (skeds with the same times and dial are one test listing their calls) and holds the form to the server's
// rules: the day is one of the next 30 days, From and To are half hours (a To not after From is the next day, a
// sked is at most 24 hours long), the dial is written `7.0541 MHz USB` (typed as the number alone, always USB),
// and the note is one line of at most 80 characters. The form's day and times, and every time a row shows, are on
// the page's clock, UTC or local by the setting (lib/format.ts); what is posted is UTC.
import { t } from "@/i18n";
import { joinCall, splitCall } from "@/lib/calls";
import { DIAL, dialAtLeast, numberOfDial } from "@/lib/dials";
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
import { LIMITS } from "@/protocol/lists";
import type { FrequencyRow, SkedPast, SkedPostCommand, SkedRow } from "@/protocol/protocol";

/** The longest note, in characters, as on the board. */
export const NOTE_MAX = 80;
/** The days the Day choice offers, today first: a sked may start at most 30 days ahead. */
export const DAYS = 30;
const MINUTE = 60_000;
const HALF_HOUR = 30 * MINUTE;
const DAY_MS = 24 * 60 * MINUTE;

/** The half hours of a day, `00:00` to `23:30`: the choices of From and To. */
export const TIMES: readonly string[] = Array.from(
  { length: 48 },
  (_, i) => `${String(Math.floor(i / 2)).padStart(2, "0")}:${i % 2 === 0 ? "00" : "30"}`,
);

/** An instant as the wire writes it: UTC, whole seconds, `2026-11-14T18:00:00Z`. */
function wire(ms: number): string {
  return `${new Date(ms).toISOString().slice(0, 19)}Z`;
}

/** The next `DAYS` days of the page's clock from `nowMs`, today first: the value (`2026-11-14`) and a label. */
export function dayChoices(nowMs: number): { value: string; label: string }[] {
  const today = dayOf(nowMs);
  return Array.from({ length: DAYS }, (_, i) => {
    const value = addDays(today, i);
    return { value, label: calendarDayText(value) };
  });
}

/** What the form holds: the day and two half hours on the page's clock, the dial (suggested, or typed when
 * `typed`) and the note. */
export interface SkedDraft {
  day: string;
  from: string;
  to: string;
  dial: string;
  typed: boolean;
  note: string;
}

/** The form as it opens: from the next half hour for an hour, on `own` (a Mercury radio's dial) else the first
 * suggested dial. */
export function startDraft(nowMs: number, frequencies: readonly FrequencyRow[], own: string | null = null): SkedDraft {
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

function startDial(frequencies: readonly FrequencyRow[], own: string | null): Pick<SkedDraft, "dial" | "typed"> {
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

const CLOCK = /^([01]\d|2[0-3]):[0-5]\d$/;

/** The draft's two instants in ms, its day and times read on the clock of `zone` (the page's unless said); To at
 * or before From is the next day. Null if the day or a time is not one. */
export function instants(draft: SkedDraft, zone: string = clockZone()): { from: number; to: number } | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(draft.day) || !CLOCK.test(draft.from) || !CLOCK.test(draft.to)) return null;
  const from = momentOf(draft.day, draft.from, zone);
  const sameDay = momentOf(draft.day, draft.to, zone);
  const to = sameDay <= from ? momentOf(addDays(draft.day, 1), draft.to, zone) : sameDay;
  return Number.isNaN(from) || Number.isNaN(to) ? null : { from, to };
}

/** The draft read on the clock of zone `was`, written on the page's clock: the same instants. */
export function draftOn(draft: SkedDraft, was: string): SkedDraft {
  const at = instants(draft, was);
  return at === null
    ? draft
    : { ...draft, day: dayOf(at.from), from: hourMinuteText(at.from), to: hourMinuteText(at.to) };
}

/** The choices of From and To: the half hours, and a time of the draft between them (one moved to the other
 * clock). */
export function timeChoices(draft: SkedDraft): string[] {
  const extra = [draft.from, draft.to].filter((time) => CLOCK.test(time) && !TIMES.includes(time));
  return [...new Set([...TIMES, ...extra])].sort();
}

function draftDial(draft: SkedDraft): string | null {
  if (draft.typed) return dialAtLeast(draft.dial, 0);
  return DIAL.test(draft.dial) ? draft.dial : null;
}

/** Whether the sked has already ended (or the draft is not one). */
export function ended(draft: SkedDraft, nowMs: number): boolean {
  const at = instants(draft);
  return at === null || at.to <= nowMs;
}

/** Whether the sked would last more than 24 hours, which only a night the clock goes back can make. */
export function tooLong(draft: SkedDraft): boolean {
  const at = instants(draft);
  return at !== null && at.to - at.from > DAY_MS;
}

function tooFar(draft: SkedDraft, nowMs: number): boolean {
  const at = instants(draft);
  return at !== null && at.from - nowMs > DAYS * DAY_MS;
}

/** Whether the form is valid: not ended, not too far or too long, a dial, and a note that fits. */
export function draftOk(draft: SkedDraft, nowMs: number): boolean {
  return (
    !ended(draft, nowMs) &&
    !tooFar(draft, nowMs) &&
    !tooLong(draft) &&
    draftDial(draft) !== null &&
    [...draft.note.trim()].length <= NOTE_MAX
  );
}

/** The command that posts the draft (the call is the daemon's setting); null while the form is not valid. */
export function postCommand(draft: SkedDraft, nowMs: number): SkedPostCommand | null {
  const at = instants(draft);
  const dial = draftDial(draft);
  if (at === null || dial === null || !draftOk(draft, nowMs)) return null;
  return { cmd: "sked_post", from: wire(at.from), to: wire(at.to), dial, note: draft.note.trim() };
}

/** A test: skeds with the same times and dial, its calls (ours included) and each id. */
export interface SkedGroup {
  key: string;
  from: string;
  to: string;
  dial: string;
  rows: SkedRow[];
  ours: SkedRow[];
}

function grouped(rows: Iterable<SkedRow>): Map<string, SkedGroup> {
  const found = new Map<string, SkedGroup>();
  for (const row of rows) {
    const key = `${row.from}|${row.to}|${row.dial}`;
    const group = found.get(key) ?? { key, from: row.from, to: row.to, dial: row.dial, rows: [], ours: [] };
    group.rows.push(row);
    if (row.ours) group.ours.push(row);
    found.set(key, group);
  }
  return found;
}

/** The tests to come, nearest first; one whose end has passed by the page's clock is left out (the daemon drops
 * it too, but not at the second). */
export function groups(rows: Iterable<SkedRow>, nowMs: number): SkedGroup[] {
  const coming = [...rows].filter((row) => Date.parse(row.to) > nowMs);
  return [...grouped(coming).values()].sort(
    (a, b) =>
      Date.parse(a.from) - Date.parse(b.from) || Date.parse(a.to) - Date.parse(b.to) || a.dial.localeCompare(b.dial),
  );
}

/**
 * The past tests, newest first: those the daemon told and the board's that have ended by the page's clock, as
 * neoaprs/skeds.py `past_tests` orders them: by the end, then the start, both latest first, then the dial; each
 * test's calls by id.
 */
export function pastGroups(past: Iterable<SkedPast>, board: Iterable<SkedRow>, nowMs: number): SkedGroup[] {
  const found = new Map<string, SkedRow>();
  for (const row of past) if (!found.has(row.id)) found.set(row.id, { ...row, ours: false });
  for (const row of board)
    if (Date.parse(row.to) <= nowMs && !found.has(row.id)) found.set(row.id, { ...row, ours: false });
  const oldest = nowMs - LIMITS.skedPast.keepDays * DAY_MS;
  const tests = grouped([...found.values()].filter((row) => Date.parse(row.to) > oldest));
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

/** Whether the call is in the test already (a sked of our call posted elsewhere counts: Join would add it
 * twice). */
export function hasCall(group: SkedGroup, call: string | null): boolean {
  if (call === null) return false;
  const { base, ssid } = splitCall(call);
  return group.rows.some((r) => r.call === joinCall(base, ssid));
}

/** The note of a test on one line: the single note, or each note with its call; empty if none. */
export function noteOf(group: SkedGroup): string {
  const written = group.rows.filter((r) => r.note !== "");
  return written.length === 1 && group.rows.length === 1
    ? (written[0]?.note ?? "")
    : written.map((r) => `${r.call}: ${r.note}`).join("; ");
}

/**
 * When a test is, on the page's clock with its zone: "Sat 14 Nov 18:00–20:00 UTC"; the end has its day when it
 * is another, and the start its own zone when the clock changes between them.
 */
export function whenText(from: string, to: string): string {
  const start = Date.parse(from);
  const end = Date.parse(to);
  const day = (ms: number): string => dayText(new Date(ms));
  const zone = zoneText(end);
  const startZone = zoneText(start) === zone ? "" : ` ${zoneText(start)}`;
  return t("skeds.when", {
    from: `${day(start)} ${hourMinuteText(start)}${startZone}`,
    to: day(start) === day(end) ? hourMinuteText(end) : `${day(end)} ${hourMinuteText(end)}`,
    zone,
  });
}

/** The zone of the page's clock at the draft's start (or now), for the labels of From and To. */
export function draftZone(draft: SkedDraft, nowMs: number): string {
  return zoneText(instants(draft)?.from ?? nowMs);
}

/** How long until a test starts, "in 3 h", "now" while it runs. */
export function inText(from: string, nowMs: number): string {
  return untilText(from, nowMs);
}
