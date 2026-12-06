import { describe, expect, it } from "vitest";
import { cssRule, selectorsSetting } from "@/test/css";

const px = (value: string): number[] => value.trim().split(/\s+/).map(parseFloat);
/** The value a rule's declarations give a property last ("" if none). */
const declared = (rule: string, property: string): string =>
  [...rule.matchAll(new RegExp(`(?:^|[;\\s])${property}:\\s*([^;]+);`, "g"))].at(-1)?.[1] ?? "";
/** Top, right, bottom and left of a shorthand of one to four values. */
const sides = (value: string): number[] => {
  const [a = 0, b = a, c = a, d = b] = px(value);
  return [a, b, c, d];
};

describe("the lines of the group boxes", () => {
  it("are 2 px on every box of the page, set in one rule for every fieldset", () => {
    expect(declared(cssRule("fieldset"), "border")).toBe("2px solid var(--border)");
    expect(sides(declared(cssRule("fieldset"), "padding"))).toEqual([4, 9, 7, 9]);
    expect(sides(declared(cssRule("fieldset"), "margin"))[2]).toBe(8);
    expect(declared(cssRule("legend"), "font-weight")).toBe("600");
  });

  it("are set nowhere else: no tab, card or box has a line of its own, only the group of tickboxes has none", () => {
    const lines = [...selectorsSetting("border"), ...selectorsSetting("border-width")].filter((selector) =>
      /fieldset|legend/.test(selector),
    );
    expect(lines).toEqual(["fieldset"]);
    expect(declared(cssRule(".alertbox-group"), "border")).toBe("0");
  });

  it("have their titles in one size, the boxes inside a Settings group a little smaller, and one empty text", () => {
    const sized = selectorsSetting("font-size").filter((selector) => /legend|board-title|boxhead/.test(selector));
    expect(sized.sort()).toEqual([".settings .subbox legend", ".setup .subbox legend"]);
    expect(selectorsSetting("text-align").filter((selector) => selector.includes("empty"))).toEqual([
      ".empty",
      ".convo-empty p",
    ]);
  });

  it("give a folded box's room back below it", () => {
    expect(declared(cssRule(".settings fieldset.folded"), "margin-bottom")).toBe("7px");
    expect(declared(cssRule(".settings fieldset.subbox.folded"), "margin-bottom")).toBe("3px");
    expect(sides(declared(cssRule(".settings fieldset.subbox"), "margin"))[2]).toBe(4);
  });
});
