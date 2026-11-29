import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import PairInfo from "@/components/PairInfo.vue";

const mounted: { unmount(): void }[] = [];
function info(slow: string[] = [], first = "Packet", second = "HF 40 m") {
  const wrapper = mount(PairInfo, { props: { first, second, call: "OH2GBA-15", slow }, attachTo: document.body });
  mounted.push(wrapper);
  return wrapper;
}
const dialog = () => document.querySelector<HTMLElement>("[role='dialog']");
afterEach(() => {
  mounted.splice(0).forEach((w) => w.unmount());
  document.body.innerHTML = "";
});

describe("the (i) of a gateway (PairInfo)", () => {
  it("is the notes' (i): a label for screen readers and no hover text", () => {
    const button = info().find("button.info-toggle");
    expect(button.text()).toBe("i");
    expect(button.attributes("aria-label")).toBe("How the gateway between Packet and HF 40 m works");
    expect(button.attributes("title")).toBeUndefined();
    expect(dialog()).toBeNull();
  });

  it("opens a dialog titled by the gateway's two radios, with two scenes: the path that names its call crosses, the one that does not stays", async () => {
    await info().find("button").trigger("click");
    const shown = dialog() as HTMLElement;
    expect(document.getElementById(shown.getAttribute("aria-labelledby") ?? "")?.textContent).toBe(
      "The gateway between Packet and HF 40 m",
    );
    const [crosses, stays] = [...shown.querySelectorAll("svg.pairpic")] as SVGElement[];
    expect([crosses?.classList.contains("pairpic-crosses"), stays?.classList.contains("pairpic-stays")]).toEqual([
      true,
      true,
    ]);
    expect(crosses?.getAttribute("role")).toBe("img");
    expect(crosses?.getAttribute("aria-label")).toBe(
      "A station on Packet sends with OH2GBA-15 in its path: the gateway OH2GBA-15 sends the packet on once on HF 40 m, with OH2GBA-15 marked used.",
    );
    expect(stays?.getAttribute("aria-label")).toBe(
      "A station on Packet sends without OH2GBA-15 in its path: the packet stays on Packet.",
    );
    const labels = (svg: SVGElement | undefined) =>
      [...(svg?.querySelectorAll("text") ?? [])].map((t) => t.textContent);
    // the path as the sender types it, the radio, the gateway's call, the other radio, and the path as sent
    expect(labels(crosses)).toEqual(["OH2GBA-15,WIDE2-1", "Packet", "OH2GBA-15", "HF 40 m", "OH2GBA-15*,WIDE2-1"]);
    expect(labels(stays)).toEqual(["WIDE2-1", "Packet", "OH2GBA-15", "HF 40 m"]);
    // crossing: a tick and the arrow in the accent; staying: the way to the other radio crossed out
    expect([crosses?.querySelector(".hp-ok"), crosses?.querySelector(".hp-bad")].map(Boolean)).toEqual([true, false]);
    expect([stays?.querySelector(".hp-ok"), stays?.querySelector(".hp-bad")].map(Boolean)).toEqual([false, true]);
    expect(stays?.querySelector(".hp-faded")?.textContent).toBe("HF 40 m");
  });

  it("says under the scene that crosses what crosses, and under the one that stays what stays", async () => {
    await info().find("button").trigger("click");
    const parts = [...(dialog() as HTMLElement).querySelectorAll("svg.pairpic, p")].map((e) =>
      e.tagName === "P" ? e.textContent : e.getAttribute("class"),
    );
    expect(parts).toEqual([
      "hp pairpic pairpic-crosses",
      "A packet whose path names OH2GBA-15 crosses to the other radio, once. It works both ways.",
      "A position, a status, a message or an ack crosses.",
      "hp pairpic pairpic-stays",
      "A packet whose path does not name OH2GBA-15 stays on its radio, and a message addressed to you stays with you.",
    ]);
  });

  it("says the limit of a slow radio only for a pair that has one", async () => {
    await info(["HF 40 m"]).find("button").trigger("click");
    expect(dialog()?.textContent).toContain("Onto HF 40 m, at most 4 packets in 5 minutes.");
    mounted.splice(0).forEach((w) => w.unmount());
    await info([], "Packet", "Packet 2").find("button").trigger("click");
    expect(dialog()?.textContent).not.toContain("at most");
  });

  it("cuts a long radio name in the picture, never in the title", async () => {
    await info([], "Packet", "Kenwood TM-D710").find("button").trigger("click");
    expect(document.getElementById(dialog()?.getAttribute("aria-labelledby") ?? "")?.textContent).toBe(
      "The gateway between Packet and Kenwood TM-D710",
    );
    expect(dialog()?.querySelector("svg.pairpic")?.textContent).toContain("Kenwood TM-D7…");
  });

  it("closes on Esc and on the cross, and gives the focus back to the (i)", async () => {
    const wrapper = info();
    const button = wrapper.find("button");
    await button.trigger("click");
    await flushPromises();
    expect(document.activeElement).toBe(dialog());
    dialog()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await flushPromises();
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(button.element);
    await button.trigger("click");
    await flushPromises();
    document.querySelector<HTMLButtonElement>("[role='dialog'] .xbtn")?.click();
    await flushPromises();
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(button.element);
  });
});
