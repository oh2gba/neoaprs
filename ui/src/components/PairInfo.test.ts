import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import PairInfo from "@/components/PairInfo.vue";

const mounted: { unmount(): void }[] = [];
function info(first = "Packet", second = "HF 40 m") {
  const wrapper = mount(PairInfo, { props: { first, second, call: "OH2GBA-15" }, attachTo: document.body });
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
    expect(button.attributes("aria-label")).toBe("How the gateway works");
    expect(button.attributes("title")).toBeUndefined();
    expect(dialog()).toBeNull();
  });

  it("opens a dialog with the one scene between the two radios: the path that names the call crosses", async () => {
    await info().find("button").trigger("click");
    const shown = dialog() as HTMLElement;
    expect(document.getElementById(shown.getAttribute("aria-labelledby") ?? "")?.textContent).toBe("The gateway");
    const scenes = [...shown.querySelectorAll("svg.pairpic")] as SVGElement[];
    expect(scenes.length).toBe(1);
    const crosses = scenes[0];
    expect(crosses?.getAttribute("role")).toBe("img");
    expect(crosses?.getAttribute("aria-label")).toBe(
      "A station on Packet sends with OH2GBA-15 in its path: your station OH2GBA-15 sends the packet on once on HF 40 m, with OH2GBA-15 marked used.",
    );
    // the path as the sender types it, the radio, the gateway's call, the other radio, and the path as sent
    expect([...(crosses?.querySelectorAll("text") ?? [])].map((t) => t.textContent)).toEqual([
      "OH2GBA-15,WIDE2-1",
      "Packet",
      "OH2GBA-15",
      "HF 40 m",
      "OH2GBA-15*,WIDE2-1",
    ]);
    expect([crosses?.querySelector(".hp-ok"), crosses?.querySelector(".hp-bad")].map(Boolean)).toEqual([true, false]);
  });

  it("says under the scene how a packet crosses, in two lines and nothing more", async () => {
    await info().find("button").trigger("click");
    const parts = [...(dialog() as HTMLElement).querySelectorAll("svg.pairpic, p")].map((e) =>
      e.tagName === "P" ? e.textContent : e.getAttribute("class"),
    );
    expect(parts).toEqual([
      "hp pairpic pairpic-crosses",
      "A packet with your call OH2GBA-15 in its path crosses to the other radio, once. It works both ways.",
      "A position, a status, a message or an ack crosses.",
    ]);
  });

  it("cuts a long radio name in the picture", async () => {
    await info("Packet", "Kenwood TM-D710").find("button").trigger("click");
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
