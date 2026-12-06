// A dial as the project's files write it (`7.0541 MHz USB`, the wire's form, neoaprs/versions.py
// `is_dial`) and as an operator types it in a radio's box (the number of MHz alone, always USB).

/** A dial as the wire writes it. */
export const DIAL = /^\d{1,2}\.\d{3,4} MHz (USB|LSB)$/;
/** A typed dial: the number of MHz, a point or a comma and at most four decimals. */
const TYPED_DIAL = /^(\d{1,2})(?:[.,](\d{1,4}))?$/;

/** The dial of a typed number (`28,14` is `28.1400 MHz USB`); null if it is none. */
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

/** The Frequency choice that brings the field for a typed number (DialSelect). */
export const OTHER_DIAL = "other";
