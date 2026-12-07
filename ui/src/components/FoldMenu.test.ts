// A right-click on the Settings tab offers Collapse all and Expand all for its boxes; a text field keeps its usual
// menu and no other tab has the menu.
import "@/test/mockmap";
import { flushPromises } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { keepEngineMenuToText } from "@/lib/appmenu";
import { open, tabButton, useAppHarness } from "@/test/app";

useAppHarness();

const rightClick = (target: Element) => {
  const event = new MouseEvent("contextmenu", { clientX: 100, clientY: 120, bubbles: true, cancelable: true });
  target.dispatchEvent(event);
  return event;
};
const folds = (root: ParentNode) => [...root.querySelectorAll<HTMLElement>("button.groupfold")];
const expanded = (root: ParentNode) => folds(root).map((button) => button.getAttribute("aria-expanded"));
const item = (name: string) => document.querySelector<HTMLElement>(`.foldmenu [data-item="${name}"]`);

describe("the menu of a tab with folding boxes", () => {
  it("has Collapse all and Expand all, which fold and open every box of the tab", async () => {
    const { wrapper } = await open();
    await tabButton(wrapper, "Settings")?.trigger("click");
    const pane = document.querySelector<HTMLElement>("#pane-settings");
    expect(pane).not.toBeNull();
    expect(folds(pane as HTMLElement).length).toBeGreaterThan(2);
    const heading = (pane as HTMLElement).querySelector("legend");
    expect(rightClick(heading as Element).defaultPrevented).toBe(true);
    await flushPromises();
    expect([...document.querySelectorAll(".foldmenu [role=menuitem]")].map((b) => b.textContent?.trim())).toEqual([
      "Collapse all",
      "Expand all",
    ]);
    item("collapse")?.click();
    await flushPromises();
    expect(new Set(expanded(pane as HTMLElement))).toEqual(new Set(["false"]));
    expect(document.querySelector(".foldmenu")).toBeNull();
    rightClick(heading as Element);
    await flushPromises();
    item("expand")?.click();
    await flushPromises();
    expect(new Set(expanded(pane as HTMLElement))).toEqual(new Set(["true"]));
  });

  it("is the Settings tab's only: Repeating, with folding boxes too, keeps the usual menu", async () => {
    const { wrapper } = await open();
    await tabButton(wrapper, "Repeating")?.trigger("click");
    const pane = document.querySelector<HTMLElement>("#pane-digipeater");
    expect(folds(pane as HTMLElement).length).toBeGreaterThan(0);
    expect(rightClick((pane as HTMLElement).querySelector("legend") as Element).defaultPrevented).toBe(false);
    await flushPromises();
    expect(document.querySelector(".foldmenu")).toBeNull();
  });

  it("opens in the app's window too, where the engine's own menu is kept to text", async () => {
    const off = keepEngineMenuToText(window, true);
    try {
      const { wrapper } = await open();
      await tabButton(wrapper, "Settings")?.trigger("click");
      const heading = document.querySelector("#pane-settings legend");
      expect(rightClick(heading as Element).defaultPrevented).toBe(true);
      await flushPromises();
      expect(item("collapse")).not.toBeNull();
    } finally {
      off();
    }
  });

  it("leaves the usual menu to a text field", async () => {
    const { wrapper } = await open();
    await tabButton(wrapper, "Settings")?.trigger("click");
    const field = document.querySelector<HTMLInputElement>("#pane-settings input[type=text]");
    expect(field).not.toBeNull();
    expect(rightClick(field as Element).defaultPrevented).toBe(false);
    await flushPromises();
    expect(document.querySelector(".foldmenu")).toBeNull();
  });

  it("is not on a tab without a folding box", async () => {
    const { wrapper } = await open();
    await tabButton(wrapper, "Stations")?.trigger("click");
    const pane = document.querySelector<HTMLElement>("#pane-stations");
    expect(folds(pane as HTMLElement)).toEqual([]);
    expect(rightClick(pane as Element).defaultPrevented).toBe(false);
    await flushPromises();
    expect(document.querySelector(".foldmenu")).toBeNull();
  });
});
