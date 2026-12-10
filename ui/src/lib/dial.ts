// A radio's dial on the page: the frequency part of its mark in the top bar and the lines of the mark's menu
// (DialMenu.vue, also for a row of the timetable), from the radio's control on its row (`rig`) and its timetable, and what the menu sends now. The rig is the truth: the page shows what the
// control reads, sends a choice (`radio_dial`) and never judges a frequency or names a mode it would want.
import type { PageRadio, RadioId } from "@/lib/radios";
import { numberOfDial } from "@/lib/dials";
import type { FrequencyRow } from "@/protocol/protocol";

/** What a radio's menu in the top bar sends now: its beacon or its status. */
export type SendWhat = "beacon" | "status";

/** The most a dial holds (neoaprs/rigsetting.py MAX_DIAL_HZ): the number's bound, not a judgement. */
const MAX_HZ = 999_999_999_999;
/** The type whose suggested frequencies are not its own (the list is Mercury's). */
const WITHOUT_SUGGESTED = "direwolf-300";

/** The dial in MHz, rounded half up to `decimals` places, as the daemon writes it (radiodial.py mhz_text). */
export function mhzText(hz: number, decimals = 3): string {
  const step = 10 ** (6 - decimals);
  const units = Math.floor((hz + Math.floor(step / 2)) / step);
  const scale = 10 ** decimals;
  const whole = Math.floor(units / scale);
  return decimals === 0 ? String(whole) : `${whole}.${String(units % scale).padStart(decimals, "0")}`;
}

/** The dial in MHz to the Hz, never rounded to another frequency: three places at least, more only where the Hz
 * need them (`14.105`, `7.0475`, `3.5851`). */
export function exactMhzText(hz: number): string {
  return mhzText(hz, 6).replace(/0{1,3}$/, "");
}

/** A number of MHz typed as Other (a point or a comma, at most six decimals) in Hz; null if it is none. */
export function hzOfMhz(text: string): number | null {
  const found = /^(\d{1,6})(?:[.,](\d{0,6}))?$/.exec(text.trim());
  if (found === null) return null;
  const hz = Number(found[1]) * 1_000_000 + Number((found[2] ?? "").padEnd(6, "0"));
  return hz > 0 && hz <= MAX_HZ ? hz : null;
}

/** A dial as the suggested frequencies write it (`7.0541 MHz USB`) in Hz. */
const hzOfDial = (dial: string): number => Math.round(parseFloat(numberOfDial(dial)) * 1_000_000);

/** A dial to the 100 Hz, which a line of the menu is chosen by. */
const toLine = (hz: number): number => Math.round(hz / 100) * 100;

/** A line of the menu: a frequency to choose, and whether it is the one the rig is on and no other line has. */
interface DialLine {
  hz: number;
  text: string;
  rig: boolean;
}

/** A radio of a mark's menu: what its control reads and what the menu offers. */
export interface RadioDial {
  radio: RadioId;
  name: string;
  /** Its frequency is set here (a control that reads and sets the dial); the menu then lists the frequencies. */
  tunes: boolean;
  /** The frequency the mark shows: the one chosen while it waits for the radio, else the reading. */
  hz: number | null;
  /** Not a reading of a control that answers now, or a choice not yet confirmed: the mark shows it muted. */
  muted: boolean;
  /** A chosen frequency waits for the radio. */
  pending: boolean;
  /** The mode as the radio reports it; empty while unread. */
  mode: string;
  /** The mode is not one in which the radio sends what it is given (a warning only). */
  warns: boolean;
  lines: readonly DialLine[];
  /** The frequency of the line that is chosen; null when none is, or while the timetable is followed. */
  chosen: number | null;
  /** The radio follows its timetable (`radio/<id>/timetable_on`); null when the timetable has no rows. */
  timetable: boolean | null;
  /** The radio can send now (a type that transmits, its line up, RX only off): Beacon now and Send status now are on. */
  sends: boolean;
}

/** The suggested frequencies: the radio's modem's, else the station's (the same list; a Dummy has no modem). */
const suggestedOf = (radio: PageRadio, frequencies: readonly FrequencyRow[]): readonly FrequencyRow[] => {
  const own = radio.row.modem?.frequencies ?? [];
  return own.length > 0 ? own : frequencies;
};

/** The menu's lines: the suggested frequencies, and the rig's own when it is none of them. */
function linesOf(radio: PageRadio, frequencies: readonly FrequencyRow[], reading: number | null): DialLine[] {
  const suggested =
    radio.type === WITHOUT_SUGGESTED
      ? []
      : suggestedOf(radio, frequencies).map((f) => ({
          hz: hzOfDial(f.dial),
          text: `${numberOfDial(f.dial)} (${f.band})`,
          rig: false,
        }));
  const lines: DialLine[] = [];
  for (const line of suggested) if (!lines.some((one) => one.hz === line.hz)) lines.push(line);
  if (reading !== null && !lines.some((one) => one.hz === toLine(reading)))
    lines.push({ hz: reading, text: mhzText(reading, 4), rig: true });
  return lines;
}

/** Whether the radio follows its timetable; null for one without rows. */
const timetableOf = (radio: PageRadio): boolean | null =>
  (radio.settings["timetable"] ?? "") === "" ? null : radio.settings["timetable_on"] !== "false";

const sendsNow = (radio: PageRadio, receiveOnly: boolean): boolean =>
  !receiveOnly && radio.row.can.transmit && radio.connected;

/** The dial of a radio whose mark has a menu of frequencies; null for any other radio. */
export function radioDial(
  radio: PageRadio,
  frequencies: readonly FrequencyRow[],
  receiveOnly = false,
): RadioDial | null {
  const rig = radio.row.rig;
  if (rig === null || !rig.dial || !radio.enabled) return null;
  const lines = linesOf(radio, frequencies, rig.hz);
  const target = rig.pending_hz ?? rig.hz;
  const chosen =
    target === null ? null : (lines.find((line) => line.hz === toLine(target) || line.hz === target) ?? null);
  const timetable = timetableOf(radio);
  return {
    radio: radio.id,
    name: radio.name,
    tunes: true,
    hz: target,
    muted: rig.stale || rig.pending_hz !== null,
    pending: rig.pending_hz !== null,
    mode: rig.mode,
    warns: rig.mode_warns,
    lines,
    chosen: timetable === true ? null : (chosen?.hz ?? null),
    timetable,
    sends: sendsNow(radio, receiveOnly),
  };
}

/** The frequencies of a radio's menu for a row of its timetable: the same lines, the row's frequency checked, nothing
 * waiting and no Timetable line. */
export function rowDial(radio: PageRadio, frequencies: readonly FrequencyRow[], hz: number | null): RadioDial {
  const lines = linesOf(radio, frequencies, radio.row.rig?.hz ?? null);
  const chosen = hz === null ? null : (lines.find((line) => line.hz === toLine(hz) || line.hz === hz) ?? null);
  return {
    radio: radio.id,
    name: radio.name,
    tunes: true,
    hz,
    muted: false,
    pending: false,
    mode: "",
    warns: false,
    lines,
    chosen: chosen?.hz ?? null,
    timetable: null,
    sends: false,
  };
}

/** The menu of any radio that is on: its dial when it has one, else the entries every radio has. */
export function radioMenu(
  radio: PageRadio,
  frequencies: readonly FrequencyRow[],
  receiveOnly = false,
): RadioDial | null {
  if (!radio.enabled) return null;
  return (
    radioDial(radio, frequencies, receiveOnly) ?? {
      radio: radio.id,
      name: radio.name,
      tunes: false,
      hz: null,
      muted: false,
      pending: false,
      mode: "",
      warns: false,
      lines: [],
      chosen: null,
      timetable: null,
      sends: sendsNow(radio, receiveOnly),
    }
  );
}
