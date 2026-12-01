import { describe, expect, it } from "vitest";
import { cssRule } from "@/test/css";

const px = (value: string): number[] => value.trim().split(/\s+/).map(parseFloat);
/** The value a rule's declarations give a property last ("" if none). */
const declared = (rule: string, property: string): string =>
  [...rule.matchAll(new RegExp(`(?:^|[;\\s])${property}:\\s*([^;]+);`, "g"))].at(-1)?.[1] ?? "";
/** Top, right, bottom and left of a shorthand of one to four values. */
const sides = (value: string): number[] => {
  const [a = 0, b = a, c = a, d = b] = px(value);
  return [a, b, c, d];
};

describe("the lines of the Settings boxes", () => {
  it("are 2 px in the Settings tab and around the setup guide's radio boxes, in both themes", () => {
    for (const box of [".settings fieldset", ".setup fieldset.subbox"])
      expect(declared(cssRule(box), "border-width"), box).toBe("2px");
    expect(cssRule(".settings fieldset")).toMatch(/border:\s*1px solid var\(--border\)/);
  });

  it("move nothing inside or around a box: the padding gives the pixel back at the sides and below", () => {
    const thin = sides(declared(cssRule(".nearbypane fieldset"), "padding"));
    const thick = sides(declared(cssRule(".settings fieldset"), "padding"));
    // (the legend, taller than the line, sets the top)
    expect(thick).toEqual([thin[0], thin[1]! - 1, thin[2]! - 1, thin[3]! - 1]);
    expect(declared(cssRule(".settings fieldset.folded"), "margin-bottom")).toBe("7px");
    expect(declared(cssRule(".settings fieldset.subbox.folded"), "margin-bottom")).toBe("3px");
    expect(sides(declared(cssRule(".settings fieldset.subbox"), "margin"))[2]).toBe(4);
    expect(sides(declared(cssRule(".nearbypane fieldset"), "margin"))[2]).toBe(8);
  });
});
