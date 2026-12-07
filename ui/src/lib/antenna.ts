// Each radio's antenna, which its beacon sends as the PHG extension (the daemon's ANTENNA in
// neoaprs/radiotypes/common.py, every type's, a receive-only iGate's position has it too): the radios with a
// line, the keys of a radio's line in the order of
// its columns, and which of them are greyed (Height, Gain and Direction while the radio has no
// power, so sends no PHG).
import { radioFieldOf } from "@/lib/settingsradio";
import type { PageRadio, RadioId } from "@/lib/radios";

export const ANTENNA_FIELDS = ["power_w", "antenna_height_m", "antenna_gain_db", "antenna_direction"] as const;
export type AntennaField = (typeof ANTENNA_FIELDS)[number];

export const antennaKey = (id: RadioId, field: AntennaField): string => `radio/${id}/${field}`;

/** Whether a key is one of a radio's antenna (`radio/3/power_w`). */
export const isAntennaKey = (key: string): boolean =>
  (ANTENNA_FIELDS as readonly string[]).includes(radioFieldOf(key)?.field ?? "");

/** The radios with an antenna line: every one that is there, on or off, of any type, in box order. */
export const antennaRadios = (radios: readonly PageRadio[]): PageRadio[] => radios.filter((radio) => !radio.removed);

/** Whether an antenna cell is greyed for these values: Height, Gain and Direction of a radio without a power. */
export function antennaGreyed(key: string, values: Readonly<Record<string, string>>): boolean {
  const own = radioFieldOf(key);
  if (own === null || own.field === "power_w" || !isAntennaKey(key)) return false;
  return (values[antennaKey(own.id, "power_w")] ?? "").trim() === "";
}
