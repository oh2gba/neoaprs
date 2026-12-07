import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import AppHeader from "@/components/AppHeader.vue";
import { headerPills, type Link } from "@/lib/pills";
import { pageRadios } from "@/lib/radios";
import type { RadioRow } from "@/protocol/protocol";
import { cssRule } from "@/test/css";
import { NOW, fmRow, hfRow, radioRow, radiosTopic, rigRow } from "@/test/fixtures";

const link = (...rows: RadioRow[]): Link => ({
  connection: "open",
  radios: pageRadios(radiosTopic(...rows), null),
  now: NOW,
  inApp: true,
  told: true,
});
const mercury = (rig: Parameters<typeof rigRow>[0] = {}) => hfRow({ rig: rigRow(rig) });
const header = (...rows: RadioRow[]) =>
  mount(AppHeader, {
    props: { call: "OH2GBA", unread: 0, pills: headerPills({}, null, null, null, link(...rows)) },
    attachTo: document.body,
  });
const menu = () => document.querySelector<HTMLElement>(".dialmenu");
const byItem = (name: string) => document.querySelector<HTMLElement>(`.dialmenu [data-item='${name}']`);
const items = () => [...document.querySelectorAll<HTMLElement>(".dialmenu [role^='menuitem']")];

afterEach(() => {
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});

describe("the mark of a radio with a dial", () => {
  it("is a menu button with the radio's name and its frequency part, named whole for a reader", () => {
    const wrapper = header(mercury({ hz: 14_107_030, mode: "PKTUSB" }));
    const mark = wrapper.find(".headpills .dialmark");
    expect(mark.element.tagName).toBe("BUTTON");
    expect([mark.attributes("aria-haspopup"), mark.attributes("aria-expanded")]).toEqual(["menu", "false"]);
    expect(mark.attributes("aria-label")).toBe("Mercury 14.107 PKTUSB");
    expect([mark.find(".dialname").text(), mark.find(".dialfreq").text()]).toEqual(["Mercury", "14.107"]);
    wrapper.unmount();
  });

  it("keeps the room of 000.000 in tabular figures for its frequency, so that a change moves nothing", () => {
    const rule = cssRule(".dialfreq");
    expect(rule).toMatch(/min-width:\s*7ch/);
    expect(rule).toMatch(/font-variant-numeric:\s*tabular-nums/);
    expect(rule).toMatch(/display:\s*inline-block/);
    const none = header(mercury({ hz: null }));
    expect(none.find(".dialfreq").exists()).toBe(true);
    none.unmount();
  });

  it("opens its menu on a click: the suggested frequencies, the rig's line checked, Other, and Radio settings", async () => {
    const wrapper = header(mercury({ hz: 14_107_030 }));
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    expect(wrapper.find(".dialmark").attributes("aria-expanded")).toBe("true");
    expect(items().map((item) => item.textContent?.trim())).toEqual([
      "✓3.5850 (80 m)",
      "✓7.0541 (40 m)",
      "✓14.1070 (20 m)",
      "✓28.1800 (10 m)",
      "✓50.6200 (6 m)",
      "Radio settings",
      "Beacon now",
      "Send status now",
    ]);
    expect(
      items()
        .filter((item) => item.getAttribute("aria-checked") === "true")
        .map((item) => item.dataset["hz"]),
    ).toEqual(["14107000"]);
    expect(menu()?.querySelector("input")?.getAttribute("inputmode")).toBe("decimal");
    expect(menu()?.querySelector(".dialother .unit")?.textContent).toBe("MHz");
    wrapper.unmount();
  });

  it("sends a line chosen as the radio's frequency in Hz and closes; choosing the checked line sends it again", async () => {
    const wrapper = header(mercury({ hz: 14_107_030 }));
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    items()[1]?.click();
    await nextTick();
    expect(wrapper.emitted("dial")).toEqual([[2, 7_054_100]]);
    expect(menu()).toBeNull();
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    items()[2]?.click();
    expect(wrapper.emitted("dial")?.at(-1)).toEqual([2, 14_107_000]);
    wrapper.unmount();
  });

  it("takes a number typed as Other on Enter, and marks one that is no number", async () => {
    const wrapper = header(mercury());
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    const field = menu()?.querySelector("input") as HTMLInputElement;
    field.value = "14,1";
    field.dispatchEvent(new Event("input"));
    field.value = "14,1x";
    field.dispatchEvent(new Event("input"));
    field.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await nextTick();
    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(wrapper.emitted("dial")).toBeUndefined();
    field.value = "10.1473";
    field.dispatchEvent(new Event("input"));
    field.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await nextTick();
    expect(wrapper.emitted("dial")).toEqual([[2, 10_147_300]]);
    wrapper.unmount();
  });

  it("leads to the radio's settings from its Radio settings line, as the mark's click did", async () => {
    const wrapper = header(mercury());
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    byItem("settings")?.click();
    expect(wrapper.emitted("open")).toEqual([["settings", "set-radio-2-enabled"]]);
    wrapper.unmount();
  });

  it("opens by Arrow Down and gives the focus back to the mark on Escape", async () => {
    const wrapper = header(mercury());
    const mark = wrapper.find(".dialmark");
    await mark.trigger("keydown", { key: "ArrowDown" });
    await nextTick();
    await nextTick();
    expect(menu()).not.toBeNull();
    expect(document.activeElement).toBe(items()[0]);
    menu()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await nextTick();
    expect(menu()).toBeNull();
    expect(document.activeElement).toBe(mark.element);
    wrapper.unmount();
  });

  it("says a mode that warns on the rig's line, as the radio reports it", async () => {
    const wrapper = header(mercury({ hz: 14_109_500, mode: "USB", mode_warns: true }));
    expect(wrapper.find(".dialmark").classes()).toContain("tag-warn");
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    expect(menu()?.querySelectorAll(".dialmode").length).toBe(1);
    expect(
      items()
        .find((item) => item.dataset["hz"] === "14109500")
        ?.querySelector(".dialmode")?.textContent,
    ).toBe("USB");
    wrapper.unmount();
  });

  it("in the Radios mark of three radios lists the radios with a dial first, and a choice shows that radio's lines", async () => {
    const second = radioRow(4, "mercury", { name: "40 m", number: 2, rig: rigRow({ hz: 7_054_100 }) });
    const wrapper = header(fmRow(), mercury({ hz: 14_107_000 }), second);
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    expect(items().map((item) => item.textContent?.trim())).toEqual([
      "Packet",
      "Mercury: 14.107",
      "40 m: 7.054",
      "Radio settings",
    ]);
    items()[2]?.click();
    await nextTick();
    expect(items().length).toBe(8);
    items()[3]?.click();
    expect(wrapper.emitted("dial")).toEqual([[4, 28_180_000]]);
    wrapper.unmount();
  });

  it("with three radios the Radios mark's menu lists every radio, one with no dial by its name alone", async () => {
    const wrapper = header(fmRow(), mercury({ hz: 14_107_000 }), radioRow(3, "dummy"));
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    expect(items().map((item) => item.textContent?.trim())).toEqual([
      "Packet",
      "Mercury: 14.107",
      "Packet",
      "Radio settings",
    ]);
    wrapper.unmount();
  });
});

describe("the menu of every radio's mark", () => {
  it("is the same for a radio whose frequency is not set here: Radio settings, Beacon now, Send status now", async () => {
    const wrapper = header(fmRow());
    expect(wrapper.find(".headpills .dialmark .dialfreq").exists()).toBe(false);
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    expect(items().map((item) => item.textContent?.trim())).toEqual([
      "Radio settings",
      "Beacon now",
      "Send status now",
    ]);
    expect(menu()?.querySelector("input")).toBeNull();
    byItem("settings")?.click();
    expect(wrapper.emitted("open")).toEqual([["settings", "set-radio-1-enabled"]]);
    wrapper.unmount();
  });

  it("sends the beacon and the status on this radio only, each at one press, and closes", async () => {
    const wrapper = header(fmRow(), mercury());
    const mark = wrapper.findAll(".dialmark")[1];
    await mark?.trigger("click");
    await nextTick();
    byItem("status")?.click();
    await nextTick();
    expect(wrapper.emitted("send")).toEqual([[2, "status"]]);
    expect(menu()).toBeNull();
    await mark?.trigger("click");
    await nextTick();
    byItem("beacon")?.click();
    await nextTick();
    expect(wrapper.emitted("send")).toEqual([
      [2, "status"],
      [2, "beacon"],
    ]);
    expect(menu()).toBeNull();
    wrapper.unmount();
  });

  it("has Beacon now and Send status now off while the radio cannot send: receive only, not connected, RX only", async () => {
    const cases: [string, Link][] = [
      ["receive only", link(radioRow(1, "tnc-text"))],
      ["not connected", link(fmRow({ state: "waiting" }))],
      ["RX only", { ...link(fmRow()), receiveOnly: true }],
    ];
    for (const [why, given] of cases) {
      const wrapper = mount(AppHeader, {
        props: { call: "OH2GBA", unread: 0, pills: headerPills({}, null, null, null, given) },
        attachTo: document.body,
      });
      await wrapper.find(".dialmark").trigger("click");
      await nextTick();
      expect(
        [byItem("beacon")?.getAttribute("aria-disabled"), byItem("status")?.getAttribute("aria-disabled")],
        why,
      ).toEqual(["true", "true"]);
      byItem("beacon")?.click();
      byItem("beacon")?.click();
      expect(wrapper.emitted("send"), why).toBeUndefined();
      wrapper.unmount();
      document.body.innerHTML = "";
    }
    const up = header(fmRow());
    await up.find(".dialmark").trigger("click");
    await nextTick();
    expect(byItem("beacon")?.getAttribute("aria-disabled")).toBe("false");
    up.unmount();
  });

  it("is not there while the page is not connected: the mark leads straight to the radio's settings", () => {
    const closed = { ...link(fmRow()), connection: "closed" } as const;
    const wrapper = mount(AppHeader, {
      props: { call: "OH2GBA", unread: 0, pills: headerPills({}, null, null, null, closed) },
      attachTo: document.body,
    });
    expect(wrapper.find(".dialmark").exists()).toBe(false);
    wrapper.unmount();
  });
});

describe("the mark of a radio with a dial on a narrow row", () => {
  /** The row `room` px; a mark's width by its form: the name and the frequency, the frequency, the narrowest. */
  function measured(room: number): void {
    vi.spyOn(Element.prototype, "getBoundingClientRect").mockImplementation(function (this: Element) {
      const name = this.querySelector?.(":scope > span:not(.dialfreq)") !== null;
      const tiny = this.querySelector?.(".dialfreq.tiny") !== null;
      const width = this.classList.contains("headpills")
        ? room
        : this.classList.contains("tag")
          ? name
            ? 130
            : tiny
              ? 56
              : 70
          : 0;
      return { width, height: 32, top: 0, left: 0, right: width, bottom: 32, x: 0, y: 0, toJSON: () => ({}) };
    });
  }

  it("shows the frequency alone when the name does not fit, the name still in its accessible name", async () => {
    measured(100);
    const wrapper = header(mercury({ hz: 14_107_030 }));
    await nextTick();
    const mark = wrapper.find(".headpills .dialmark");
    expect(mark.find(".dialname").exists()).toBe(false);
    expect(mark.find(".dialfreq").text()).toBe("14.107");
    expect(mark.attributes("aria-label")).toBe("Mercury 14.107 PKTUSB");
    wrapper.unmount();
  });

  it("measures each form of the mark in the hidden copy", () => {
    const wrapper = header(mercury());
    expect(wrapper.findAll(".headpills-copy .tag").map((tag) => tag.text())).toEqual(["Mercury14.107", "14.107"]);
    wrapper.unmount();
  });
});

describe("the menu of a radio's mark while the radio and the board change", () => {
  const texts = () => items().map((item) => item.textContent?.trim());
  const relink = async (wrapper: ReturnType<typeof header>, ...rows: RadioRow[]) => {
    await wrapper.setProps({ pills: headerPills({}, null, null, null, link(...rows)) });
    await nextTick();
  };

  it("keeps its lines as they were when it opened, and the keys walk them as shown", async () => {
    const wrapper = header(mercury({ hz: 14_109_500 }));
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    const taken = texts();
    expect(taken.at(-4)).toBe("✓14.1095");
    await relink(wrapper, mercury({ hz: 7_054_100 }));
    expect(texts()).toEqual(taken);
    items()[0]?.focus();
    menu()?.dispatchEvent(new KeyboardEvent("keydown", { key: "End", bubbles: true }));
    expect(document.activeElement).toBe(items().at(-1));
    for (let i = 0; i < 3; i++) menu()?.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true }));
    expect(document.activeElement).toBe(menu()?.querySelector("input"));
    menu()?.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true }));
    for (let i = 0; i < 3; i++)
      menu()?.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true }));
    expect(document.activeElement).toBe(items()[0]);
    wrapper.unmount();
  });

  it("gives the focus back to the mark after a choice", async () => {
    const wrapper = header(mercury({ hz: 14_107_030 }));
    const mark = wrapper.find(".dialmark");
    await mark.trigger("keydown", { key: "ArrowDown" });
    await nextTick();
    await nextTick();
    items()[1]?.click();
    await nextTick();
    expect(menu()).toBeNull();
    expect(document.activeElement).toBe(mark.element);
    wrapper.unmount();
  });

  it("has its lines and Other off while a choice waits for the radio, in the same room", async () => {
    const wrapper = header(mercury({ hz: 14_107_000, pending_hz: 7_054_100 }));
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    const lines = items().filter((item) => item.dataset["hz"] !== undefined);
    expect(lines.length).toBe(5);
    expect(lines.every((item) => item.getAttribute("aria-disabled") === "true")).toBe(true);
    expect(byItem("settings")?.getAttribute("aria-disabled")).toBeNull();
    lines[0]?.click();
    const field = menu()?.querySelector("input") as HTMLInputElement;
    expect([field.readOnly, field.getAttribute("aria-disabled")]).toEqual([true, "true"]);
    field.value = "3.585";
    field.dispatchEvent(new Event("input"));
    field.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await nextTick();
    expect(wrapper.emitted("dial")).toBeUndefined();
    expect(menu()).not.toBeNull();
    wrapper.unmount();
  });

  it("names a radio without a reading in the Radios mark's list by its name alone", async () => {
    const second = radioRow(4, "mercury", { name: "40 m", number: 2, rig: rigRow({ hz: null }) });
    const wrapper = header(fmRow(), mercury({ hz: 14_107_000 }), second);
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    expect(texts()).toEqual(["Packet", "Mercury: 14.107", "40 m", "Radio settings"]);
    wrapper.unmount();
  });

  it("takes Other by the keyboard: empty and out of range marked, a comma taken, its own keys its own", async () => {
    const wrapper = header(mercury());
    await wrapper.find(".dialmark").trigger("click");
    await nextTick();
    const field = menu()?.querySelector("input") as HTMLInputElement;
    field.focus();
    const enter = () => field.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    enter();
    await nextTick();
    expect(field.getAttribute("aria-invalid")).toBe("true");
    for (const wrong of ["1000000", "0", "7.0541.1"]) {
      field.value = wrong;
      field.dispatchEvent(new Event("input"));
      enter();
      await nextTick();
      expect(field.getAttribute("aria-invalid"), wrong).toBe("true");
    }
    field.dispatchEvent(new KeyboardEvent("keydown", { key: "End", bubbles: true }));
    expect(document.activeElement).toBe(field);
    expect(wrapper.emitted("dial")).toBeUndefined();
    field.value = "7,0541";
    field.dispatchEvent(new Event("input"));
    enter();
    await nextTick();
    expect(wrapper.emitted("dial")).toEqual([[2, 7_054_100]]);
    wrapper.unmount();
  });

  it("keeps the mark's forms whatever the state: muted, waiting or with a mode that warns change only its tone", () => {
    const forms = (rig: Parameters<typeof rigRow>[0]) => {
      const wrapper = header(mercury(rig));
      const found = wrapper.findAll(".headpills-copy .tag").map((tag) => tag.text());
      wrapper.unmount();
      return found;
    };
    const plain = forms({ hz: 14_107_030 });
    expect(forms({ hz: 14_107_030, stale: true })).toEqual(plain);
    expect(forms({ hz: 14_107_030, mode: "USB", mode_warns: true })).toEqual(plain);
    expect(forms({ hz: 14_107_000, pending_hz: 14_107_030 })).toEqual(plain);
  });

  it("is as wide as its longest entry wherever it opens, and Other's word starts where the frequencies do", () => {
    expect(cssRule(".ctxmenu")).toMatch(/width:\s*max-content/);
    const scoped = readFileSync(resolve(__dirname, "DialMenu.vue"), "utf8").split("<style scoped>")[1] ?? "";
    const other = /\.dialother \{([^}]*)\}/.exec(scoped)?.[1] ?? "";
    expect(other).toMatch(/padding:\s*2px 12px/);
    expect(other).not.toMatch(/gap:/);
  });
});
