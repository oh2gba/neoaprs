// A radio's dial on the page: the frequency part of its mark in the top bar and the lines of the mark's menu
// (DialMenu.vue), from the radio's control on its row (`rig`). The rig is the truth: the page shows what the
// control reads, sends a choice (`radio_dial`) and never judges a frequency or names a mode it would want.
import { t } from "@/i18n";
import type { PageRadio, RadioId } from "@/lib/radios";
import { numberOfDial } from "@/lib/skeds";
import type { SkedFrequency, SkedsState } from "@/protocol/protocol";

/** The most a dial holds (neoaprs/rigsetting.py MAX_DIAL_HZ): the number's bound, not a judgement. */
export const MAX_HZ = 999_999_999_999;
/** A sked starting within this is offered with those on now. */
const SKED_AHEAD_MS = 30 * 60_000;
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

/** A number of MHz typed as Other (a point or a comma, at most six decimals) in Hz; null if it is none. */
export function hzOfMhz(text: string): number | null {
  const found = /^(\d{1,6})(?:[.,](\d{0,6}))?$/.exec(text.trim());
  if (found === null) return null;
  const hz = Number(found[1]) * 1_000_000 + Number((found[2] ?? "").padEnd(6, "0"));
  return hz > 0 && hz <= MAX_HZ ? hz : null;
}

/** A dial as the board and the suggested frequencies write it (`7.0541 MHz USB`) in Hz. */
export const hzOfDial = (dial: string): number => Math.round(parseFloat(numberOfDial(dial)) * 1_000_000);

/** A dial to the 100 Hz, which a line of the menu is chosen by. */
const toLine = (hz: number): number => Math.round(hz / 100) * 100;

/** A line of the menu: a frequency to choose, and whether it is the one the rig is on and no other line has. */
export interface DialLine {
  hz: number;
  text: string;
  rig: boolean;
}

/** A radio whose mark has a menu of frequencies: what its control reads and what the menu offers. */
export interface RadioDial {
  radio: RadioId;
  name: string;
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
  /** The frequency of the line that is chosen; null when none is. */
  chosen: number | null;
}

/** The skeds on now or starting soon, by their dial, each once. */
function skedLines(skeds: SkedsState | null, now: number): DialLine[] {
  return (skeds?.rows ?? [])
    .filter((row) => Date.parse(row.from) <= now + SKED_AHEAD_MS && Date.parse(row.to) > now)
    .map((row) => ({
      hz: hzOfDial(row.dial),
      text: t("dial.sked", { dial: numberOfDial(row.dial), call: row.call }),
      rig: false,
    }));
}

/** The suggested frequencies: the radio's modem's, else the board's (the same list; a Dummy has no modem). */
const suggestedOf = (radio: PageRadio, skeds: SkedsState | null): readonly SkedFrequency[] => {
  const own = radio.row.modem?.frequencies ?? [];
  return own.length > 0 ? own : (skeds?.frequencies ?? []);
};

/** The menu's lines: the suggested frequencies, the skeds of now not listed, and the rig's own when it is none. */
function linesOf(radio: PageRadio, skeds: SkedsState | null, now: number, reading: number | null): DialLine[] {
  const suggested =
    radio.type === WITHOUT_SUGGESTED
      ? []
      : suggestedOf(radio, skeds).map((f) => ({
          hz: hzOfDial(f.dial),
          text: `${numberOfDial(f.dial)} (${f.band})`,
          rig: false,
        }));
  const lines: DialLine[] = [];
  for (const line of [...suggested, ...skedLines(skeds, now)])
    if (!lines.some((one) => one.hz === line.hz)) lines.push(line);
  if (reading !== null && !lines.some((one) => one.hz === toLine(reading)))
    lines.push({ hz: reading, text: mhzText(reading, 4), rig: true });
  return lines;
}

/** The dial of a radio whose mark has a menu of frequencies; null for any other radio. */
export function radioDial(radio: PageRadio, skeds: SkedsState | null, now: number): RadioDial | null {
  const rig = radio.row.rig;
  if (rig === null || !rig.dial || !radio.enabled) return null;
  const lines = linesOf(radio, skeds, now, rig.hz);
  const target = rig.pending_hz ?? rig.hz;
  const chosen =
    target === null ? null : (lines.find((line) => line.hz === toLine(target) || line.hz === target) ?? null);
  return {
    radio: radio.id,
    name: radio.name,
    hz: target,
    muted: rig.stale || rig.pending_hz !== null,
    pending: rig.pending_hz !== null,
    mode: rig.mode,
    warns: rig.mode_warns,
    lines,
    chosen: chosen?.hz ?? null,
  };
}
