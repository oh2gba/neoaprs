// The Packet radio's box and the HF radio's box of the Radio group fold by the arrow in their legends,
// like the groups of the Settings tab (SettingsBox with a foldId, useFold): the state is kept in
// this browser per box and they start open. They open by themselves for a daemon complaint about
// one of their settings, when the page leads to a control inside them, and for a radio that is
// ticked and not connected. The fold under the status line inside each box is unchanged.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import SettingsForm from "@/components/SettingsForm.vue";
import { attend } from "@/lib/attention";
import type { RadioRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import { configValues, fmRow, hfRow, radiosTopic, toastOf } from "@/test/fixtures";

const mounted: { unmount: () => void }[] = [];
afterEach(() => {
  for (const wrapper of mounted.splice(0)) wrapper.unmount();
  localStorage.clear();
  vi.restoreAllMocks();
});

const KEY = (id: string) => `NeoAPRS.settings.fold.${id}`;
const HF_VALUES = {
  "radio/2/beacon": "true",
  "radio/2/sound_card": "plughw:1,0",
  "radio/2/keying": "vox",
  "radio/2/tx_gain_db": "0",
};
/**
 * The topic `radios` of the Packet radio (radio 1) and the HF radio (radio 2), both on unless a row
 * says otherwise.
 */
const two = (fm: Partial<RadioRow> = {}, hf: Partial<RadioRow> = {}) => radiosTopic(fmRow(fm), hfRow(hf));

function make(more: Given = {}) {
  const daemon = fakeDaemon({ config: configValues({}, HF_VALUES), radios: two(), ...more });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  mounted.push(wrapper);
  const group = wrapper.findAll("fieldset").find((f) => f.find("legend").text() === "Radio");
  if (!group) throw new Error("no Radio group");
  const box = (legend: string) => {
    const found = group.findAll("fieldset.subbox").find((f) => f.find("legend").text() === legend);
    if (!found) throw new Error(`no ${legend} box`);
    return found;
  };
  return { wrapper, daemon, group, fm: () => box("Packet radio"), hf: () => box("Mercury radio") };
}
type Box = ReturnType<ReturnType<typeof make>["fm"]>;
const arrow = (box: Box) => box.get("legend button.groupfold");
const body = (box: Box) => box.get(".box-body");
const shown = (box: Box) => (body(box).element as HTMLElement).style.display !== "none";

describe("the boxes of the two radios", () => {
  it("are open at first, with their names as the buttons of arrows in their legends, which say what they open", () => {
    const { fm, hf } = make();
    for (const [box, name] of [
      [fm(), "Packet radio"],
      [hf(), "Mercury radio"],
    ] as const) {
      expect(box.get("legend").text()).toBe(name);
      expect(arrow(box).attributes("type")).toBe("button");
      expect(arrow(box).attributes("aria-expanded")).toBe("true");
      expect(arrow(box).attributes("aria-controls")).toBe(body(box).attributes("id"));
      expect(shown(box)).toBe(true);
      expect(box.classes()).not.toContain("folded");
    }
    expect(arrow(fm()).attributes("aria-controls")).not.toBe(arrow(hf()).attributes("aria-controls"));
  });

  it("fold and open by their arrows, each by itself, and keep the legend as it is", async () => {
    const { fm, hf } = make();
    const legend = fm().get("legend").text();
    await arrow(fm()).trigger("click");
    expect(arrow(fm()).attributes("aria-expanded")).toBe("false");
    expect(shown(fm())).toBe(false);
    expect(fm().classes()).toContain("folded");
    expect(fm().get("legend").text()).toBe(legend);
    expect(shown(hf())).toBe(true);
    await arrow(hf()).trigger("click");
    expect(shown(hf())).toBe(false);
    await arrow(fm()).trigger("click");
    expect(shown(fm())).toBe(true);
    expect(shown(hf())).toBe(false);
  });

  it("have the Enable tickbox and the rest inside what folds, which stays on the page while it is folded", async () => {
    const { fm, hf } = make();
    for (const [box, id] of [
      [fm(), "set-radio-1-enabled"],
      [hf(), "set-radio-2-enabled"],
    ] as const) {
      expect(body(box).find(`#${id}`).exists()).toBe(true);
      await arrow(box).trigger("click");
      expect(box.find(`#${id}`).exists()).toBe(true);
      expect(box.find("legend input").exists()).toBe(false);
    }
  });

  it("are remembered in this browser for each box, the keys being settings.fold.radio-1 and settings.fold.radio-2, and are still folded in a new page", async () => {
    const first = make();
    await arrow(first.fm()).trigger("click");
    expect(localStorage.getItem(KEY("radio-1"))).toBe("folded");
    expect(localStorage.getItem(KEY("radio-2"))).toBeNull();
    await arrow(first.hf()).trigger("click");
    expect(localStorage.getItem(KEY("radio-2"))).toBe("folded");
    first.wrapper.unmount();
    const again = make();
    expect(shown(again.fm())).toBe(false);
    expect(shown(again.hf())).toBe(false);
    await arrow(again.hf()).trigger("click");
    expect(localStorage.getItem(KEY("radio-2"))).toBe("open");
    again.wrapper.unmount();
    const third = make();
    expect(shown(third.fm())).toBe(false);
    expect(shown(third.hf())).toBe(true);
  });

  it("are open when what was kept is nothing they know, and work when the browser keeps nothing", async () => {
    localStorage.setItem(KEY("radio-1"), "perhaps");
    expect(shown(make().fm())).toBe(true);
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    const { fm } = make();
    expect(shown(fm())).toBe(true);
    await arrow(fm()).trigger("click");
    expect(shown(fm())).toBe(false);
  });

  it("do not make a fold of the other boxes of the Settings tab, and Set-up inside each box folds by itself", () => {
    const { wrapper, fm, hf } = make();
    expect(wrapper.findAll("fieldset.subbox button.groupfold")).toHaveLength(2);
    for (const box of [fm(), hf()]) expect(box.find("details.radiosetup").exists()).toBe(true);
    expect(fm().get<HTMLDetailsElement>("details.radiosetup").element.open).toBe(false);
  });
});

describe("a box that is folded opens by itself", () => {
  it("for a complaint of the daemon about one of its settings, and a person can fold it again", async () => {
    localStorage.setItem(KEY("radio-2"), "folded");
    localStorage.setItem(KEY("radio-1"), "folded");
    const { wrapper, daemon, fm, hf } = make();
    expect(shown(hf())).toBe(false);
    await wrapper.find("#set-radio-2-keying").setValue("rts:/dev/ttyUSB0");
    await tell(daemon, { lastError: toastOf("set_config: radio/2/keying: that port is not there") });
    expect(shown(hf())).toBe(true);
    expect(shown(fm())).toBe(false);
    expect(localStorage.getItem(KEY("radio-2"))).toBe("open");
    await arrow(hf()).trigger("click");
    expect(shown(hf())).toBe(false);
  });

  it("with its Set-up, for a complaint of the daemon about a field in it while the radio is connected", async () => {
    const { wrapper, daemon, fm, hf } = make();
    const setUp = (box: Box) => box.get<HTMLDetailsElement>("details.radiosetup").element;
    expect([setUp(fm()).open, setUp(hf()).open]).toEqual([false, false]);
    await wrapper.find("#set-radio-1-baud").setValue("4800");
    await wrapper.find("#set-radio-1-baud").trigger("keydown", { key: "Enter" });
    await tell(daemon, { lastError: toastOf("set_config: radio/1/baud: 4800 is too slow for this TNC") });
    expect([setUp(fm()).open, setUp(hf()).open]).toEqual([true, false]);
  });

  it("with its Set-up for a complaint about its radio control, and its PSK Reporter row for one about the tick", async () => {
    const { wrapper, daemon, hf } = make();
    const setUp = () => hf().get<HTMLDetailsElement>("details.radiosetup").element;
    const psk = () => hf().get<HTMLDetailsElement>("details.pskfold").element;
    expect([setUp().open, psk().open]).toEqual([false, false]);
    const rig = wrapper.get<HTMLSelectElement>("#set-radio-2-rig");
    await rig.setValue(rig.findAll("option")[2]?.element.value ?? "");
    await tell(daemon, { lastError: toastOf("set_config: radio/2/rig: that radio is not there") });
    expect(setUp().open).toBe(true);
    await wrapper.get("#set-radio-2-psk_report").setValue(true);
    await tell(daemon, { lastError: toastOf("set_config: radio/2/psk_report: no") });
    expect(psk().open).toBe(true);
  });

  it("for a complaint about a setting of the Packet radio", async () => {
    localStorage.setItem(KEY("radio-1"), "folded");
    localStorage.setItem(KEY("radio-2"), "folded");
    const { wrapper, daemon, fm, hf } = make();
    await wrapper.find("#set-radio-1-baud").setValue("4800");
    await wrapper.find("#set-radio-1-baud").trigger("keydown", { key: "Enter" });
    await tell(daemon, { lastError: toastOf("set_config: radio/1/baud: 4800 is too slow for this TNC") });
    expect(shown(fm())).toBe(true);
    expect(shown(hf())).toBe(false);
  });

  it("when the page leads to a control inside it", async () => {
    localStorage.setItem(KEY("radio-1"), "folded");
    localStorage.setItem(KEY("radio-2"), "folded");
    const { fm, hf } = make();
    expect(await attend("set-radio-2-enabled")).toBe(true);
    await nextTick();
    expect(shown(hf())).toBe(true);
    expect(shown(fm())).toBe(false);
    expect(document.activeElement?.id).toBe("set-radio-2-enabled");
    expect(await attend("set-radio-1-enabled")).toBe(true);
    await nextTick();
    expect(shown(fm())).toBe(true);
  });

  it("and the group it is in opens with it, when that is folded too", async () => {
    localStorage.setItem(KEY("serial"), "folded");
    localStorage.setItem(KEY("radio-2"), "folded");
    const { group, hf } = make();
    expect((group.get(".group-body").element as HTMLElement).style.display).toBe("none");
    expect(await attend("set-radio-2-enabled")).toBe(true);
    await nextTick();
    expect((group.get(".group-body").element as HTMLElement).style.display).not.toBe("none");
    expect(shown(hf())).toBe(true);
  });

  it("when its radio is ticked and not connected, and not when it is connected, nor when it is not ticked", () => {
    localStorage.setItem(KEY("radio-1"), "folded");
    localStorage.setItem(KEY("radio-2"), "folded");
    const waiting = make({ radios: two({ state: "waiting" }) });
    expect(shown(waiting.fm())).toBe(true);
    expect(shown(waiting.hf())).toBe(false);
    waiting.wrapper.unmount();
    localStorage.setItem(KEY("radio-1"), "folded");
    localStorage.setItem(KEY("radio-2"), "folded");
    const hfDown = make({ radios: two({}, { state: "connecting" }) });
    expect(shown(hfDown.hf())).toBe(true);
    expect(shown(hfDown.fm())).toBe(false);
    hfDown.wrapper.unmount();
    localStorage.setItem(KEY("radio-2"), "folded");
    const off = make({ radios: two({}, { enabled: false, state: "stopped" }) });
    expect(shown(off.fm())).toBe(false);
    off.wrapper.unmount();
  });

  it("when the radio turns unconnected after the page is up, and stays open when it connects again", async () => {
    localStorage.setItem(KEY("radio-1"), "folded");
    const { daemon, fm } = make();
    expect(shown(fm())).toBe(false);
    await tell(daemon, { radios: two({ state: "waiting" }) });
    expect(shown(fm())).toBe(true);
    await tell(daemon, { radios: two() });
    expect(shown(fm())).toBe(true);
  });
});
