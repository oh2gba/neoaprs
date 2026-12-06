import type { VueWrapper } from "@vue/test-utils";
import { expect } from "vitest";

/** The first group box of a tab has its title and, right beside it, the tab's (i) (aria-label only); no (i)
 * stands alone in a bar over the tab. Returns the legend. */
export function expectTabInfo(pane: VueWrapper | ReturnType<VueWrapper["find"]>, title: string, label: string) {
  const box = pane.find("fieldset");
  const legend = box.find(":scope > legend");
  expect(legend.classes()).toContain("boxhead");
  const [first, second] = [...legend.element.children];
  expect(first?.textContent?.trim()).toBe(title);
  expect(second?.classList.contains("infotip")).toBe(true);
  const toggle = legend.find(".infotip > .info-toggle");
  expect(toggle.attributes("aria-label")).toBe(label);
  expect(toggle.attributes("title")).toBeUndefined();
  expect(pane.find(".tab-help").exists()).toBe(false);
  return legend;
}
