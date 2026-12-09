// Every fold of the page has one arrow: the drawn triangle of the Settings groups, before the title, turned down
// while open; no browser marker anywhere (DisclosureBox's folds, the cards' sections, the update dialog, the
// status rows).
import { describe, expect, it } from "vitest";
import { cssRule, selectorsSetting } from "@/test/css";

describe("the arrow of a fold", () => {
  it("is drawn the same before every summary and the Settings groups' button, and turns the same when open", () => {
    const closed = cssRule("summary::before");
    expect(closed).toBe(cssRule(".groupfold::before"));
    expect(closed).toMatch(/border-width:\s*5px 0 5px 8px/);
    expect(closed).toMatch(/margin-right:\s*2px/);
    const open = cssRule("details[open] > summary::before");
    expect(open).toBe(cssRule('.groupfold[aria-expanded="true"]::before'));
    expect(open).toMatch(/border-width:\s*8px 5px 0/);
    expect(open).toMatch(/margin-right:\s*0/);
  });

  it("is never the browser's marker", () => {
    expect(cssRule("summary")).toMatch(/list-style:\s*none/);
    expect(cssRule("summary::-webkit-details-marker")).toMatch(/display:\s*none/);
    expect(selectorsSetting("list-style").filter((selector) => /summary/.test(selector))).toEqual(["summary"]);
  });

  it("has no second drawing of its own anywhere: one rule draws it", () => {
    const drawn = selectorsSetting("border-width").filter(
      (selector) => /::before/.test(selector) && /fold|summary|statushead/.test(selector),
    );
    expect(drawn.sort()).toEqual(
      [
        ".groupfold::before",
        '.groupfold[aria-expanded="true"]::before',
        ".statushead::before",
        "details[open] > summary::before",
        "details.upfold[open] > summary::before",
        "summary::before",
      ].sort(),
    );
  });

  it("points up while a fold that opens above its heading is open", () => {
    expect(cssRule("details.upfold[open] > summary::before")).toMatch(/border-width:\s*0 5px 8px/);
    expect(cssRule(".upfold > .disclosure-body")).toMatch(/display:\s*none/);
  });
});
