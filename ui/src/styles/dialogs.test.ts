// A dialog's frame has its style: a component whose frame names a class no style sheet has is drawn as bare
// text at the end of the page.
import { readdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const COMPONENTS = resolve(__dirname, "../components");
const SHEETS = readdirSync(__dirname)
  .filter((file) => file.endsWith(".css"))
  .map((file) => readFileSync(resolve(__dirname, file), "utf8"))
  .join("\n");

/** Of each element of a template that is a dialog's frame or the dimmed page behind it: the classes that say so. */
function frames(source: string): string[][] {
  const found: string[][] = [];
  for (const [, classes] of source.matchAll(/\bclass="([^"]*)"/g)) {
    const names = (classes as string).split(/\s+/).filter((name) => /(-backdrop|dialog)$/.test(name));
    if (names.length > 0) found.push(names);
  }
  return found;
}
const styled = (name: string): boolean => new RegExp(`\\.${name}(?![\\w-])`).test(SHEETS);

describe("the frames of the dialogs", () => {
  const files = readdirSync(COMPONENTS).filter((file) => file.endsWith(".vue"));
  const used = files.flatMap((file) =>
    frames(readFileSync(resolve(COMPONENTS, file), "utf8")).map((names) => [file, names.join(" ")] as const),
  );

  it("finds the dialogs of the page", () => {
    expect(used.length).toBeGreaterThan(10);
    expect(used.filter(([file]) => file === "NewMessageDialog.vue").map(([, names]) => names)).toEqual([
      "logsdialog-backdrop",
      "logsdialog",
    ]);
  });

  it.each(used)('%s: one of the classes of "%s" has a rule in the style sheets', (_file, names) => {
    expect(names.split(" ").some(styled)).toBe(true);
  });

  it("knows a class without a rule", () => {
    expect(styled("skeddialog")).toBe(false);
    expect(styled("logsdialog")).toBe(true);
  });
});
