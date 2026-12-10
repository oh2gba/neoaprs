// A radio's timetable of frequencies (`radio/<id>/timetable`, neoaprs/timetable.py): rows of a UTC time of day and a
// frequency in Hz, stored as `06:00=7041000,18:00=3585000`. A row holds from its time until the next row's time,
// around midnight. The page shows and takes the times on its clock, UTC or local by the setting (lib/format.ts),
// at today's offset from UTC; a row's UTC minute is kept beside its fields, so that only a time typed anew is read at
// the offset of its day.
import { clockZone, dayOf, momentOf, pad2, wallOf } from "@/lib/format";
import { exactMhzText, hzOfMhz } from "@/lib/dial";
import { LIMITS } from "@/protocol/lists";

export const DAY_MIN = 24 * 60;
const MINUTE = 60_000;

/** A stored row: the minute of the UTC day and the frequency in Hz. */
export interface TimetableRow {
  minute: number;
  hz: number;
}

/** A row as its fields hold it: the time on the page's clock and the number of MHz, and the minute of the UTC day
 * the time stands for while it is not typed anew. */
export interface TimetableDraft {
  time: string;
  mhz: string;
  minute?: number;
}

const STORED = /^(\d{2}):(\d{2})=(\d+)$/;
const TYPED_TIME = /^(\d{1,2})[:.]?(\d{2})$/;

/** The rows of a stored timetable in time order; none for an empty or broken one. */
export function rowsOf(text: string): TimetableRow[] {
  if (text.trim() === "") return [];
  const rows: TimetableRow[] = [];
  for (const part of text.split(",")) {
    const found = STORED.exec(part.trim());
    if (found === null) return [];
    rows.push({ minute: Number(found[1]) * 60 + Number(found[2]), hz: Number(found[3]) });
  }
  return rows.sort((a, b) => a.minute - b.minute);
}

/** The stored text of rows, in time order. */
export const textOf = (rows: readonly TimetableRow[]): string =>
  [...rows]
    .sort((a, b) => a.minute - b.minute)
    .map((row) => `${pad2(Math.floor(row.minute / 60))}:${pad2(row.minute % 60)}=${row.hz}`)
    .join(",");

/** `HH:MM` of a minute of the day. */
const clockOf = (minute: number): string => `${pad2(Math.floor(minute / 60))}:${pad2(minute % 60)}`;

/** The minute of the page's day of a minute of the UTC day, at today's offset. */
export function shownMinute(utcMinute: number, nowMs: number, zone: string = clockZone()): number {
  const today = Date.parse(`${dayOf(nowMs, "UTC")}T00:00:00Z`);
  const wall = wallOf(today + utcMinute * MINUTE, zone);
  return wall.hour * 60 + wall.minute;
}

/** The minute of the day of a typed time (`6:30`, `0630`, `06.30`); null if it is none. */
function typedMinute(time: string): number | null {
  const found = TYPED_TIME.exec(time.trim());
  if (found === null) return null;
  const [hour, minute] = [Number(found[1]), Number(found[2])];
  return hour > 23 || minute > 59 ? null : hour * 60 + minute;
}

/** The minute of the UTC day of a typed time on the page's clock; null if it is none. */
export function utcMinuteOf(time: string, nowMs: number, zone: string = clockZone()): number | null {
  const typed = typedMinute(time);
  if (typed === null) return null;
  const at = momentOf(dayOf(nowMs, zone), clockOf(typed), zone);
  if (Number.isNaN(at)) return null;
  const wall = wallOf(at, "UTC");
  return wall.hour * 60 + wall.minute;
}

/** The fields of the stored rows, the times on the page's clock. */
export const draftsOf = (rows: readonly TimetableRow[], nowMs: number, zone: string = clockZone()): TimetableDraft[] =>
  rows.map((row) => ({
    time: clockOf(shownMinute(row.minute, nowMs, zone)),
    mhz: exactMhzText(row.hz),
    minute: row.minute,
  }));

/** The fields again at another offset from UTC: a kept time is shown anew, a time being typed stays. */
export const reshown = (
  drafts: readonly TimetableDraft[],
  nowMs: number,
  zone: string = clockZone(),
): TimetableDraft[] =>
  drafts.map((draft) =>
    draft.minute === undefined ? draft : { ...draft, time: clockOf(shownMinute(draft.minute, nowMs, zone)) },
  );

/** The offset of the page's clock from UTC now, in minutes of the day: it changes with summer time. */
export const offsetNow = (nowMs: number, zone: string = clockZone()): number => shownMinute(0, nowMs, zone);

/** The frequency of a typed number of MHz, at least the lowest dial; null if it is none. */
export function hzOfField(mhz: string): number | null {
  const hz = hzOfMhz(mhz);
  return hz !== null && hz >= LIMITS.radio.dialMinMhz * 1_000_000 ? hz : null;
}

/** What the fields hold: the stored rows, and the places of the fields that are wrong (a time twice is wrong). */
export function readDrafts(
  drafts: readonly TimetableDraft[],
  nowMs: number,
  zone: string = clockZone(),
): { rows: TimetableRow[] | null; wrongTime: boolean[]; wrongMhz: boolean[] } {
  const minutes = drafts.map((draft) => draft.minute ?? utcMinuteOf(draft.time, nowMs, zone));
  const hzs = drafts.map((draft) => hzOfField(draft.mhz));
  const wrongTime = minutes.map((m, i) => m === null || minutes.indexOf(m) !== i);
  const wrongMhz = hzs.map((hz) => hz === null);
  const fine = !wrongTime.some(Boolean) && !wrongMhz.some(Boolean);
  const rows = fine ? drafts.map((_, i) => ({ minute: minutes[i] ?? 0, hz: hzs[i] ?? 0 })) : null;
  return { rows, wrongTime, wrongMhz };
}

/** A stretch of the day bar: from and to in minutes of the page's day, the frequency and its tone. */
export interface Stretch {
  from: number;
  to: number;
  hz: number;
  tone: number;
}

/** The tones the bar parts frequencies by; the same frequency has the same tone. */
const TONES = 4;

/** The day bar on the page's clock: each row from its time to the next one's, the stretch over midnight in two. */
export function dayStretches(rows: readonly TimetableRow[], nowMs: number, zone: string = clockZone()): Stretch[] {
  const distinct = [...new Set(rows.map((row) => row.hz))];
  const shown = rows
    .map((row) => ({ at: shownMinute(row.minute, nowMs, zone), hz: row.hz, tone: distinct.indexOf(row.hz) % TONES }))
    .sort((a, b) => a.at - b.at);
  const stretches: Stretch[] = [];
  shown.forEach((row, i) => {
    const next = shown[i + 1];
    stretches.push({ from: row.at, to: next === undefined ? DAY_MIN : next.at, hz: row.hz, tone: row.tone });
  });
  const last = shown[shown.length - 1];
  const first = shown[0];
  if (last !== undefined && first !== undefined && first.at > 0)
    stretches.unshift({ from: 0, to: first.at, hz: last.hz, tone: last.tone });
  return stretches.filter((stretch) => stretch.to > stretch.from);
}

/** The minute of the page's day now. */
export function nowMinute(nowMs: number, zone: string = clockZone()): number {
  const wall = wallOf(nowMs, zone);
  return wall.hour * 60 + wall.minute;
}

/** The time a new row gets: the first whole hour of the page's clock after the last row's that no row has. */
export function nextTime(drafts: readonly TimetableDraft[], nowMs: number, zone: string = clockZone()): string {
  const taken = new Set(drafts.map((draft) => typedMinute(draft.time)));
  const last = drafts[drafts.length - 1];
  const after = last === undefined ? wallOf(nowMs, zone).hour : Math.floor((typedMinute(last.time) ?? 0) / 60) + 1;
  for (let step = 0; step < 24; step++) {
    const minute = ((after + step) % 24) * 60;
    if (!taken.has(minute)) return clockOf(minute);
  }
  return "";
}
