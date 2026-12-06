// The shape of an APRS-IS filter, as the filter language of the servers describes it (javAPRSFilter,
// aprs-is.net/javAPRSFilter.aspx): filters separated by spaces, each a letter (a dash before it takes the
// matches out) and its parts after slashes. Only the number and the kind of the parts are held to the language;
// what the language does not say (the symbol parts, the length of a name) is let through.

/** The longest filter the daemon keeps (neoaprs/configvalues.py FILTER_MAX). */
export const FILTER_MAX = 500;

const NUMBER = /^[+-]?\d+(\.\d+)?$/;
const TYPE_LETTERS = /^[poimqstunw]+$/;
/** At most this many of r, a and f in one filter. */
const MANY = 9;

const number = (part: string | undefined, low = -Infinity, high = Infinity): boolean =>
  part !== undefined && NUMBER.test(part) && Number(part) >= low && Number(part) <= high;
const filled = (parts: readonly string[], min = 1): boolean => parts.length >= min && parts.every((p) => p !== "");

type Fit = (parts: readonly string[]) => boolean;

const lat = (part: string | undefined): boolean => number(part, -90, 90);
const lon = (part: string | undefined): boolean => number(part, -180, 180);
const typeFilter: Fit = (parts) =>
  (parts.length === 1 || parts.length === 3) &&
  TYPE_LETTERS.test(parts[0] ?? "") &&
  (parts.length === 1 || (filled(parts) && number(parts[2], 0)));
const listed: Fit = (parts) => filled(parts);

/** What the parts of each filter's letter must be (the symbol parts are not held to more than their number). */
const FITS: Readonly<Record<string, Fit>> = {
  r: (parts) => parts.length === 3 && lat(parts[0]) && lon(parts[1]) && number(parts[2], 0),
  a: (parts) => parts.length === 4 && lat(parts[0]) && lon(parts[1]) && lat(parts[2]) && lon(parts[3]),
  m: (parts) => parts.length === 1 && number(parts[0], 0),
  f: (parts) => parts.length === 2 && filled(parts) && number(parts[1], 0),
  t: typeFilter,
  q: (parts) => (parts.length === 1 || (parts.length === 2 && parts[1] === "I")) && parts.some((p) => p !== ""),
  s: (parts) => parts.length >= 1 && parts.length <= 3,
  p: listed,
  b: listed,
  o: listed,
  os: listed,
  d: listed,
  e: listed,
  g: listed,
  u: listed,
};

/** Whether `text` has the shape of an APRS-IS filter; nothing at all is a filter (ours). */
export function filterIsValid(text: string): boolean {
  if (text.length > FILTER_MAX || !/^[\x20-\x7e]*$/.test(text)) return false;
  const filters = text.split(" ").filter((one) => one !== "");
  const counts = new Map<string, number>();
  for (const [at, filter] of filters.entries()) {
    const [letter = "", ...parts] = (filter.startsWith("-") ? filter.slice(1) : filter).split("/");
    if (!(FITS[letter]?.(parts) ?? false)) return false;
    counts.set(letter, (counts.get(letter) ?? 0) + 1);
    if (letter === "os" && (at !== filters.length - 1 || counts.get("os") !== 1)) return false;
  }
  return ["r", "a", "f"].every((letter) => (counts.get(letter) ?? 0) <= MANY);
}
