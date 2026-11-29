// Every time the page shows or reads goes through lib/format.ts, so that the station's clock (UTC or
// the viewer's time) is the same everywhere. No other file of the page reads a moment's hours, days
// or zone, or has Intl write one. The support file (lib/support.ts) names the machine's zone and
// stamps its name in UTC, whatever the clock.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const SRC = join(dirname(fileURLToPath(import.meta.url)), "..");
const ALLOWED = new Set(["lib/format.ts", "lib/support.ts"]);

const TIME_TEXT = new RegExp(
  [
    String.raw`\.(get|set)(UTC)?(FullYear|Month|Date|Day|Hours|Minutes|Seconds)\(`,
    String.raw`\.getTimezoneOffset\(`,
    String.raw`\.to(Locale|LocaleDate|LocaleTime|Date|Time|UTC)String\(`,
    String.raw`Intl\.DateTimeFormat`,
    String.raw`\btimeZone\s*:`,
    // The wire's own form, `2026-11-14T18:00:00Z`, is the first 19 characters; any other cut is a day or a time.
    String.raw`toISOString\(\)\.slice\((?!0,\s*19\))`,
  ].join("|"),
);

function sources(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    if (e.isDirectory()) return e.name === "test" ? [] : sources(join(dir, e.name));
    return /\.(ts|vue)$/.test(e.name) && !e.name.endsWith(".test.ts") ? [join(dir, e.name)] : [];
  });
}

/** The lines of the page's source that turn a moment into text or read one outside format.ts. */
function timeTextOutside(files: readonly string[]): string[] {
  return files.flatMap((file) => {
    const name = relative(SRC, file).replaceAll("\\", "/");
    if (ALLOWED.has(name)) return [];
    return readFileSync(file, "utf-8")
      .split("\n")
      .flatMap((line, i) => (TIME_TEXT.test(line) ? [`${name}:${i + 1}  ${line.trim()}`] : []));
  });
}

describe("the times of the page", () => {
  it("are written by lib/format.ts alone", () => {
    expect(timeTextOutside(sources(SRC)), "write the time with a function of lib/format.ts").toEqual([]);
  });

  it("are looked for in components, composables and lib alike", () => {
    const files = sources(SRC).map((f) => relative(SRC, f).replaceAll("\\", "/"));
    for (const dir of ["components/", "composables/", "lib/"]) expect(files.some((f) => f.startsWith(dir))).toBe(true);
    expect(TIME_TEXT.test("d.getHours()")).toBe(true);
    expect(TIME_TEXT.test("new Date(ms).toISOString().slice(11, 16)")).toBe(true);
    expect(TIME_TEXT.test("`${new Date(ms).toISOString().slice(0, 19)}Z`")).toBe(false);
    expect(TIME_TEXT.test("new Intl.DateTimeFormat(tag, { weekday: 'short' })")).toBe(true);
    expect(TIME_TEXT.test("d.toLocaleTimeString()")).toBe(true);
  });
});
