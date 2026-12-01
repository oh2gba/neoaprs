// What a PATH means for the path builder (components/PathBuilderDialog.vue): each element read as
// what it is, the stations of the picture one per hop, the one line that judges the PATH, and what
// the builder's buttons make of it.
//   WIDEn-N: n is the role (1 fill-in, 2 and more wide-area), N the remaining hop count; each
//   digipeater that repeats it takes one off N. Other generic aliases count down the same way:
//   a region's SSn-N, TEMPn-N, HOPn-N. ARISS and APRSAT are one hop by a satellite.
//   RELAY, WIDE, TRACE and TRACEn-N are old aliases, one hop each and not recommended.
//   RFONLY and NOGATE are no hop and go last; TCPIP, TCPXX, NOTCP and q constructs never go on the
//   air. Anything else that is a call names one digipeater: one hop by that one.
import { t } from "@/i18n";
import { validCall } from "@/lib/calls";
import { LIMITS } from "@/protocol/lists";

export const FILL_IN = "WIDE1-1";
/** The wide-area alias, as the builder's button names it. */
export const WIDE = "WIDE2";
const WIDE_ONE = "WIDE2-1";
const WIDE_TWO = "WIDE2-2";
/** The most hops the buttons make, and the most that is recommended. */
const MOST_HOPS = 2;
const FLAGS = new Set(["RFONLY", "NOGATE"]);
const NEVER = /^(TCPIP|TCPXX|NOTCP|Q[A-Z]{2})$/;
const OLD = /^(RELAY|WIDE|TRACE|TRACE\d(-\d{1,2})?)$/;
const SATELLITE = /^(ARISS|APRSAT)$/;
const GENERIC = /^(WIDE|TEMP|HOP|[A-Z]{2,3})(\d)(?:-(\d{1,2}))?$/;

type ElementKind = "flag" | "never" | "old" | "satellite" | "generic" | "name" | "bad";

export interface PathElement {
  kind: ElementKind;
  text: string;
  /** How many digipeaters repeat it. */
  hops: number;
  /** For a generic alias: its word, n and N. */
  word?: string;
  n?: number;
  left?: number;
}

/** What one element of a PATH is; an SSID above 15 makes it none (AX.25 has four bits for it). */
export function elementOf(text: string): PathElement {
  if (FLAGS.has(text)) return { kind: "flag", text, hops: 0 };
  if (Number(/-(\d+)$/.exec(text)?.[1] ?? 0) > LIMITS.call.maxSsid) return { kind: "bad", text, hops: 0 };
  if (NEVER.test(text)) return { kind: "never", text, hops: 0 };
  if (OLD.test(text)) return { kind: "old", text, hops: 1 };
  if (SATELLITE.test(text)) return { kind: "satellite", text, hops: 1 };
  const found = GENERIC.exec(text);
  if (found !== null) {
    const n = Number(found[2]);
    const left = Number(found[3] ?? "0");
    const hops = n >= 1 && n <= 7 && left <= 7 ? left : 0;
    return { kind: "generic", text, hops, word: found[1], n, left };
  }
  return text !== LIMITS.path.direct && validCall(text)
    ? { kind: "name", text, hops: 1 }
    : { kind: "bad", text, hops: 0 };
}

const isWide = (element: PathElement): boolean => element.kind === "generic" && element.word === "WIDE";
const isFlag = (text: string): boolean => FLAGS.has(text);
/** Whether an element is repeated by whoever answers it, not by one named digipeater. */
const isGeneric = (text: string): boolean => ["generic", "old", "satellite"].includes(elementOf(text).kind);

/** The PATH as the field holds it: elements in capitals, separated by commas; DIRECT alone is none. */
export function pathElements(text: string): string[] {
  const elements = text
    .toUpperCase()
    .split(",")
    .map((piece) => piece.trim())
    .filter((piece) => piece !== "");
  return elements.length === 1 && elements[0] === LIMITS.path.direct ? [] : elements;
}

/** How many digipeaters repeat the PATH in all. */
export const hopTotal = (path: readonly string[]): number => path.reduce((sum, text) => sum + elementOf(text).hops, 0);

export interface Judgement {
  /** "" for a sound PATH, "warn" for one that is not recommended, "bad" for one that cannot go. */
  level: "" | "warn" | "bad";
  text: string;
}

const warn = (text: string): Judgement => ({ level: "warn", text });
const bad = (text: string): Judgement => ({ level: "bad", text });

type Rule = (path: readonly string[], elements: readonly PathElement[]) => Judgement | null;

const nCount = (e: PathElement): number => e.n ?? 0;

/** The rules of the line under the PATH, in order: the first that finds something says it. */
const RULES: readonly Rule[] = [
  (_, elements) => {
    const found = elements.find((e) => e.kind === "never" || e.kind === "bad");
    if (found === undefined) return null;
    return bad(t(found.kind === "never" ? "pathbuilder.never" : "pathbuilder.no_call", { word: found.text }));
  },
  (_, elements) => {
    const found = elements.find((e) => e.kind === "generic" && (e.hops === 0 || (e.left ?? 0) > nCount(e)));
    return found === undefined ? null : warn(t("pathbuilder.not_recommended", { alias: found.text }));
  },
  (path) => {
    const fills = path.flatMap((text, at) => (text === FILL_IN ? [at] : []));
    return fills.length > 1 || (fills.length === 1 && fills[0] !== 0) ? warn(t("pathbuilder.fill_first")) : null;
  },
  (_, elements) => {
    const wideAt = elements.findIndex((e) => isWide(e) && nCount(e) >= 2);
    const late = wideAt < 0 ? undefined : elements.slice(wideAt).find((e) => e.kind === "name");
    return late === undefined
      ? null
      : warn(t("pathbuilder.name_first", { call: late.text, alias: elements[wideAt]?.text ?? "" }));
  },
  (path) => {
    const flagAt = path.findIndex(isFlag);
    return flagAt >= 0 && path.slice(flagAt).some((text) => !isFlag(text))
      ? warn(t("pathbuilder.goes_last", { word: path[flagAt] ?? "" }))
      : null;
  },
  (_, elements) => {
    const odd = elements.find((e) => e.kind === "old" || (isWide(e) && nCount(e) >= 3));
    return odd === undefined ? null : warn(t("pathbuilder.not_recommended", { alias: odd.text }));
  },
  (_, elements) => {
    const counted = elements.reduce(
      (sum, e) => sum + (e.kind === "name" || e.kind === "old" || isWide(e) ? e.hops : 0),
      0,
    );
    return counted > MOST_HOPS ? warn(t("pathbuilder.many", { n: counted })) : null;
  },
  (_, elements) => {
    const names = elements.filter((e) => e.kind === "name").map((e) => e.text);
    const twice = names.find((name, at) => names.indexOf(name) !== at);
    return twice === undefined ? null : warn(t("pathbuilder.twice", { call: twice }));
  },
];

/** The one line that judges a PATH: the first thing wrong with it. `most` is how many elements it
 * may have; `own` is our call. */
export function judge(path: readonly string[], most: number = LIMITS.path.maxCalls, own = ""): Judgement {
  const elements = path.map(elementOf);
  const refused = RULES[0]?.(path, elements) ?? null;
  if (refused !== null) return refused;
  if (path.length > most) return bad(t("pathbuilder.too_many", { max: most }));
  for (const rule of RULES.slice(1)) {
    const found = rule(path, elements);
    if (found !== null) return found;
  }
  if (own !== "" && path.includes(own)) return warn(t("pathbuilder.own", { call: own }));
  return { level: "", text: "" };
}

export type StationKind = "fill" | "wide" | "named";

/** One hop of the picture: who repeats it, and the element as it reads when the packet reaches it. */
export interface Station {
  kind: StationKind;
  label: string;
}

/** The stations of the picture, one per hop: WIDE2-2 is two, labelled WIDE2-2 and WIDE2-1. */
export function stationsOf(path: readonly string[]): Station[] {
  const stations: Station[] = [];
  for (const element of path.map(elementOf)) {
    if (element.kind === "name") stations.push({ kind: "named", label: element.text });
    else if (element.kind === "old" || element.kind === "satellite")
      stations.push({ kind: "wide", label: element.text });
    else if (element.kind === "generic")
      for (let left = element.hops; left >= 1; left--)
        stations.push({
          kind: isWide(element) && element.n === 1 ? "fill" : "wide",
          label: `${element.word}${element.n}-${left}`,
        });
  }
  return stations;
}

const flagsOf = (path: readonly string[]): string[] => path.filter(isFlag);
const bodyOf = (path: readonly string[]): string[] => path.filter((text) => !isFlag(text));

/** The named digipeaters at the start of the PATH, before its first generic alias. */
export function namedLead(path: readonly string[]): string[] {
  const named: string[] = [];
  for (const text of bodyOf(path)) {
    if (isGeneric(text)) break;
    named.push(text);
  }
  return named;
}

/** Whether Fill-in digipeater may be pressed: only while the PATH has no hop. */
export const fillInOpen = (path: readonly string[]): boolean => bodyOf(path).length === 0;

/** Whether Wide-area digipeater may be pressed: while the PATH has fewer than two hops and what it
 * makes is sound (from RELAY or WIDE3-1 it would make a PATH that warns). */
export const wideOpen = (path: readonly string[]): boolean =>
  hopTotal(path) < MOST_HOPS && judge(withWide(path)).level === "";

/** The PATH with WIDE1-1 first. */
export const withFillIn = (path: readonly string[]): string[] => [FILL_IN, ...path];

/** The PATH with one more wide-area hop: WIDE2-1 at the end, or WIDE2-1 made WIDE2-2. */
export function withWide(path: readonly string[]): string[] {
  const body = bodyOf(path);
  if (body[body.length - 1] === WIDE_ONE) body[body.length - 1] = WIDE_TWO;
  else body.push(WIDE_ONE);
  return [...body, ...flagsOf(path)];
}

/** The PATH with no hop: only RFONLY or NOGATE stay. */
export const direct = (path: readonly string[]): string[] => flagsOf(path);

/** The PATH with RFONLY last, or with neither RFONLY nor NOGATE. */
export const withRadioOnly = (path: readonly string[], on: boolean): string[] =>
  on ? [...bodyOf(path), "RFONLY"] : bodyOf(path);

/** Whether the PATH keeps the packet off the internet (RFONLY or NOGATE). */
export const radioOnly = (path: readonly string[]): boolean => path.some(isFlag);

/** The PATH with `call` after its named digipeaters, in place of the generic hops after them: the
 * same hops in all (two at most), or one if it had none to give. */
export function withCall(path: readonly string[], call: string): string[] {
  const lead = [...namedLead(path), call];
  const left = Math.max(0, Math.min(MOST_HOPS, Math.max(hopTotal(path), lead.length)) - lead.length);
  return [...lead, ...(left === 1 ? [WIDE_ONE] : left === 2 ? [WIDE_TWO] : []), ...flagsOf(path)];
}

/** The PATH without its hop number `hop` (from 0, as the stations of the picture): a generic alias
 * loses one from N, any other element goes. */
export function withoutHop(path: readonly string[], hop: number): string[] {
  const out: string[] = [];
  let first = 0;
  for (const text of path) {
    const element = elementOf(text);
    const inside = hop >= first && hop < first + element.hops;
    first += element.hops;
    if (!inside) out.push(text);
    else if (element.kind === "generic" && element.hops > 1)
      out.push(`${element.word}${element.n}-${element.hops - 1}`);
  }
  return out;
}
