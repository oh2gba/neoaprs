import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// The page's style sheets as one, in the order main.ts imports them, with comments taken out
// (a comment above a rule is not part of its selector).
const SHEETS = [
  ...readFileSync(resolve(__dirname, "../main.ts"), "utf8").matchAll(/^import "\.\/(styles\/[^"]+\.css)";$/gm),
].map((match) => match[1] ?? "");
const SHEET = SHEETS.map((file) => readFileSync(resolve(__dirname, "..", file), "utf8"))
  .join("\n")
  .replace(/\/\*[\s\S]*?\*\//g, "");

/**
 * The declarations, as written, of the rules whose selector is exactly `selector` (outside a media
 * query); "" if none.
 */
export function cssRule(selector: string): string {
  let found = "";
  for (const match of SHEET.matchAll(/^([^{}@]+)\{([^{}]*)\}/gm)) {
    if ((match[1] ?? "").split(",").some((part) => part.trim() === selector)) found += match[2] ?? "";
  }
  return found;
}

/** The selectors, one by one and anywhere in the sheets (in a query too), of the rules that set `property`. */
export function selectorsSetting(property: string): string[] {
  return [...SHEET.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
    .filter((match) => new RegExp(`(^|[;\\s])${property}\\s*:`).test(match[2] ?? ""))
    .flatMap((match) => (match[1] ?? "").split(","))
    .map((part) => part.replace(/\s+/g, " ").trim());
}

/**
 * The declarations of the rules in the `@media` blocks with condition `query` whose selector is
 * exactly `selector`; "" if none.
 */
export function mediaRule(query: string, selector: string): string {
  let found = "";
  for (
    let start = SHEET.indexOf(`@media ${query} {`);
    start >= 0;
    start = SHEET.indexOf(`@media ${query} {`, start + 1)
  ) {
    let depth = 0;
    let end = start;
    for (let i = SHEET.indexOf("{", start); i < SHEET.length; i++) {
      if (SHEET[i] === "{") depth++;
      if (SHEET[i] === "}" && --depth === 0) {
        end = i;
        break;
      }
    }
    for (const match of SHEET.slice(start, end).matchAll(/([^{}@]+)\{([^{}]*)\}/g)) {
      if ((match[1] ?? "").split(",").some((part) => part.trim() === selector)) found += match[2] ?? "";
    }
  }
  return found;
}
