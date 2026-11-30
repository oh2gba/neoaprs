import "@/test/mockmap";
import { describe, expect, it } from "vitest";
import { flushPromises } from "@vue/test-utils";
import { FakeMap } from "@/test/fakemap";
import { open, useAppHarness } from "@/test/app";

const harness = useAppHarness();

const card = () => document.querySelector<HTMLElement>(".digilogcard");
const packetsCard = () => document.querySelector<HTMLElement>(".packetscard");
const menuItem = (name: string) =>
  document.querySelector<HTMLElement>(`.mapmenu [role='menuitem'][data-item='${name}']`);

async function choose(name: string): Promise<void> {
  FakeMap.last().fire("contextmenu", {
    lngLat: { lat: 60.1, lng: 24.9 },
    point: { x: 10, y: 10 },
    originalEvent: new MouseEvent("contextmenu", { clientX: 300, clientY: 200 }),
  });
  await flushPromises();
  menuItem(name)?.click();
  await flushPromises();
}
const escape = async (): Promise<void> => {
  document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
  await flushPromises();
};
const row = (n: number) => ({
  at: "2026-11-29T10:00:00Z",
  kind: "repeated",
  heard_on: 1,
  sent_on: 1,
  source: `OH2X${n}`,
  path_in: "WIDE1-1",
  path_out: "OH2TST*",
  what: "position",
  gateway: "",
  reason: null,
  params: {},
});

describe("App: the card of what was repeated and passed", () => {
  it("opens from the map's menu with the list's name and the tab's own list, follows the log as the tab does, closes with Esc and is remembered", async () => {
    const { wrapper, socket } = await open();
    socket.say({ type: "state", topic: "digi_log", rev: 1, value: { "1": row(1), "2": row(2) } });
    await flushPromises();
    await choose("repeating");
    expect(card()?.querySelector(".card-head strong")?.textContent).toBe("Repeated and passed");
    expect(card()?.getAttribute("aria-label")).toBe("Repeated and passed card");
    expect(card()?.querySelectorAll("tr.digilog-row")).toHaveLength(2);
    // the very list of the tab: one component for both
    const tab = document.querySelector("#pane-digipeater table.digilog");
    expect(card()?.querySelector("table.digilog")?.outerHTML).toBe(tab?.outerHTML);
    socket.say({ type: "state", topic: "digi_log", rev: 2, value: { "1": row(1), "2": row(2), "3": row(3) } });
    await flushPromises();
    expect(card()?.querySelectorAll("tr.digilog-row")).toHaveLength(3);
    expect(localStorage.getItem("NeoAPRS.repeating")).toBe("open");
    await escape();
    expect(card()).toBeNull();
    expect(localStorage.getItem("NeoAPRS.repeating")).toBe("closed");
    wrapper.unmount();
  });

  it("comes back with the page when it was left open, and its cross closes it", async () => {
    localStorage.setItem("NeoAPRS.repeating", "open");
    await open();
    expect(card()).not.toBeNull();
    card()?.querySelector<HTMLElement>(".card-close")?.click();
    await flushPromises();
    expect(card()).toBeNull();
  });

  it("stands beside the Packets card where the map has room for both, and takes its place where it has not", async () => {
    harness.setPanelWidth(1400);
    await open();
    await choose("packets");
    await choose("repeating");
    expect([packetsCard() !== null, card() !== null]).toEqual([true, true]);
    await escape();
    harness.setPanelWidth(800);
    await flushPromises();
    await choose("packets");
    await choose("repeating");
    expect([packetsCard() !== null, card() !== null]).toEqual([false, true]);
    expect(localStorage.getItem("NeoAPRS.packets")).toBe("closed");
  });
});
