import { flushPromises, mount, type DOMWrapper } from "@vue/test-utils";
import { readExplain } from "@/test/explain";
import { afterEach, describe, expect, it } from "vitest";
import DigipeaterPane from "@/components/DigipeaterPane.vue";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import { configValues, fmRow, lineStats, radioRow, radiosTopic, status, toastOf } from "@/test/fixtures";

const mounted: { unmount(): void }[] = [];
afterEach(() => {
  mounted.splice(0).forEach((w) => w.unmount());
  localStorage.clear();
  document.body.innerHTML = "";
});

function make(extra: Record<string, string> = {}, more: Given = {}) {
  const own = Object.fromEntries(Object.entries(extra).filter(([key]) => /^(radio|pair)\//.test(key)));
  const station = Object.fromEntries(Object.entries(extra).filter(([key]) => !/^(radio|pair)\//.test(key)));
  const daemon = fakeDaemon({ config: configValues(station, own), ...more });
  const wrapper = mount(DigipeaterPane, { global: withDaemon(daemon), attachTo: document.body });
  mounted.push(wrapper);
  const named = (title: string) =>
    wrapper.findAll("form > fieldset").find((f) => f.find("legend").text().startsWith(title));
  return { wrapper, daemon, send: daemon.send, group: () => named("Digipeater"), gateways: () => named("Gateway") };
}
type Made = ReturnType<typeof make>;

const TWO = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"));
const THREE = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"), radioRow(3, "kiss", { name: "Mobile" }));
const PACKETS = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "kiss"));
const OFFERED = { "pair/1/2/enabled": "false", "pair/1/3/enabled": "false", "pair/2/3/enabled": "false" };

describe("the Repeating tab", () => {
  it("has the Digipeater group, the Gateway group and the list of what was repeated and passed, in that order", () => {
    const { wrapper } = make({ "pair/1/2/enabled": "false" }, { radios: TWO });
    expect(wrapper.findAll("form > fieldset > legend").map((l) => l.text())).toEqual([
      "Digipeater i",
      "Gateway i",
      "Repeated and passed",
    ]);
    expect(wrapper.find(".settings-setup").exists()).toBe(false);
  });

  it("says on top, in RX only, that nothing is sent, as the Beacon tab does, and nothing while it sends", () => {
    const rx = make({ "pair/1/2/enabled": "false" }, { radios: TWO, receiveOnly: true }).wrapper;
    expect(rx.find("form > .repeatstatus").text()).toContain("RX only: nothing is sent");
    expect(rx.find("form").element.firstElementChild?.nextElementSibling?.classList.contains("repeatstatus")).toBe(
      true,
    );
    expect(make({}, { radios: TWO }).wrapper.find(".repeatstatus").exists()).toBe(false);
  });

  it("has no Gateway group while the daemon offers no gateway, and no Digipeater group while no radio may repeat", () => {
    expect(make({}, { radios: TWO }).gateways()).toBeUndefined();
    const listening = make({}, { radios: radiosTopic(radioRow(1, "tnc-text"), radioRow(2, "lora-console")) });
    expect([listening.group(), listening.gateways()]).toEqual([undefined, undefined]);
  });
});

describe("the Digipeater group", () => {
  it("has one row a radio that may repeat, labelled with the radio's name, whose control is Disabled, Fill-in or Wide", () => {
    const { wrapper, group } = make({}, { radios: THREE });
    expect(
      group()
        ?.findAll(".field label")
        .map((l) => l.text()),
    ).toEqual(["Packet radio", "Mercury radio", "Mobile"]);
    expect(group()?.findAll("fieldset.subbox")).toHaveLength(0);
    const choice = wrapper.find<HTMLSelectElement>("#set-radio-3-digipeat");
    expect(choice.findAll("option").map((o) => [o.element.value, o.text()])).toEqual([
      ["off", "Disabled"],
      ["fillin", "Fill-in"],
      ["wide", "Wide"],
    ]);
    expect(wrapper.find("#set-radio-2-digipeat").element.tagName).toBe("SELECT");
    // the row has no (i) of its own: the group's is in its legend
    expect(group()?.find(".field .info-toggle").exists()).toBe(false);
  });

  it("has a dropdown for a Mercury, LoRa or HF Packet radio too: Enabled saves Fill-in, Disabled off", async () => {
    const slow = radiosTopic(
      radioRow(2, "mercury"),
      radioRow(3, "lora-tcp"),
      radioRow(4, "direwolf-300"),
      radioRow(5, "kiss", { allowed: { ...radioRow(5, "kiss").allowed, digipeat_wide: false } }),
    );
    const { wrapper, send } = make({ "radio/4/digipeat": "fillin" }, { radios: slow });
    const tick = (id: number) => wrapper.find<HTMLSelectElement>(`#set-radio-${id}-digipeat`);
    expect([2, 3, 4, 5].map((id) => [tick(id).element.tagName, tick(id).element.value])).toEqual([
      ["SELECT", "off"],
      ["SELECT", "off"],
      ["SELECT", "fillin"],
      ["SELECT", "off"],
    ]);
    expect(
      tick(2)
        .findAll("option")
        .map((o) => [o.element.value, o.text()]),
    ).toEqual([
      ["off", "Disabled"],
      ["fillin", "Enabled"],
    ]);
    await tick(3).setValue("fillin");
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/3/digipeat": "fillin" } });
    expect(document.querySelector(".widecaution")).toBeNull();
    const again = make({ "radio/4/digipeat": "fillin" }, { radios: slow });
    await again.wrapper.find<HTMLSelectElement>("#set-radio-4-digipeat").setValue("off");
    expect(again.send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/4/digipeat": "off" } });
  });

  it("shows a Wide stored on a radio without Wide as Enabled", () => {
    const { wrapper } = make({ "radio/2/digipeat": "wide" }, { radios: radiosTopic(radioRow(2, "mercury")) });
    expect(wrapper.find<HTMLSelectElement>("#set-radio-2-digipeat").element.value).toBe("fillin");
  });

  it("has no status row under a radio's digipeater or the gateway", () => {
    const radios = radiosTopic(fmRow({ stats: lineStats() }), radioRow(2, "mercury"));
    const made = make({ "radio/1/digipeat": "fillin", "pair/1/2/enabled": "true" }, { radios, status: status() });
    expect(made.wrapper.find(".statusfold").exists()).toBe(false);
  });

  it("has one (i) in its legend, the pop-up that says what a digipeater does, and none on a radio's row", async () => {
    const { group } = make({}, { radios: TWO });
    const toggle = group()?.find("legend > .explaininfo > .info-toggle");
    expect(toggle?.attributes("aria-label")).toBe("About Digipeater");
    expect(toggle?.attributes("title")).toBeUndefined();
    expect(group()?.findAll(".info-toggle")).toHaveLength(1);
    const shown = await readExplain(toggle as DOMWrapper<Element>);
    expect(shown.title).toBe("The digipeater");
    expect(shown.picture).toContain("WIDE1-1");
    expect(shown.lines).toEqual([
      "A digipeater hears a packet and sends it on, so it reaches stations further away.",
      "It sends a packet on once, and only when the packet's path asks for a digipeater.",
    ]);
  });

  it("saves the radio's own digipeat when one is chosen", async () => {
    const { wrapper, send } = make({}, { radios: PACKETS });
    await wrapper.find("#set-radio-2-digipeat").setValue("fillin");
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/2/digipeat": "fillin" } });
    expect(document.querySelector(".widecaution")).toBeNull();
  });

  describe("the caution of Wide", () => {
    const caution = () => document.querySelector<HTMLElement>(".widecaution");
    const saved = (send: Made["send"]) =>
      send.mock.calls
        .map(([c]) => c)
        .filter((c) => c.cmd === "set_config")
        .map((c) => c.values);
    async function chosen() {
      const made = make({ "radio/2/digipeat": "off" }, { radios: PACKETS });
      await made.wrapper.find("#set-radio-2-digipeat").setValue("wide");
      await flushPromises();
      return made;
    }

    it("opens when Wide is chosen, says what Wide is for, and saves nothing yet", async () => {
      const { send } = await chosen();
      expect(caution()?.getAttribute("role")).toBe("alertdialog");
      expect(caution()?.getAttribute("aria-modal")).toBe("true");
      const text = caution()?.querySelector("p");
      expect(text?.textContent).toBe(
        "Wide is meant for a station with a very good range: a high antenna and a wide view.",
      );
      expect(caution()?.getAttribute("aria-labelledby")).toBe(text?.id);
      expect([...(caution()?.querySelectorAll("button") ?? [])].map((b) => b.textContent?.trim())).toEqual([
        "Keep Wide",
        "Back to Fill-in",
      ]);
      expect(caution()?.contains(document.activeElement)).toBe(true);
      expect(saved(send)).toEqual([]);
    });

    it("saves Wide with Keep Wide, and gives the focus back to the radio's choice", async () => {
      const { send } = await chosen();
      caution()?.querySelector<HTMLElement>(".widecaution-keep")?.click();
      await flushPromises();
      expect(saved(send)).toEqual([{ "radio/2/digipeat": "wide" }]);
      expect(caution()).toBeNull();
      expect(document.activeElement?.id).toBe("set-radio-2-digipeat");
    });

    it("saves Fill-in with Back to Fill-in", async () => {
      const back = await chosen();
      caution()?.querySelector<HTMLElement>(".widecaution-back")?.click();
      await flushPromises();
      expect(saved(back.send)).toEqual([{ "radio/2/digipeat": "fillin" }]);
      expect((back.wrapper.find("#set-radio-2-digipeat").element as HTMLSelectElement).value).toBe("fillin");
    });

    it("leaves the choice in force with Escape or a press beside it, and saves nothing", async () => {
      const escape = await chosen();
      caution()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
      await flushPromises();
      expect(saved(escape.send)).toEqual([]);
      expect(caution()).toBeNull();
      expect((escape.wrapper.find("#set-radio-2-digipeat").element as HTMLSelectElement).value).toBe("off");
      escape.wrapper.unmount();
      const beside = await chosen();
      const backdrop = document.querySelector<HTMLElement>(".explaindialog-backdrop");
      backdrop?.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }));
      await flushPromises();
      expect(saved(beside.send)).toEqual([]);
      expect(caution()).toBeNull();
      expect((beside.wrapper.find("#set-radio-2-digipeat").element as HTMLSelectElement).value).toBe("off");
    });

    it("does not open when the tab is opened with Wide already set", async () => {
      make({ "radio/2/digipeat": "wide" }, { radios: PACKETS });
      await flushPromises();
      expect(caution()).toBeNull();
    });
  });
});

describe("the Gateway group", () => {
  const options = (made: Made, id: string) =>
    made.wrapper
      .find<HTMLSelectElement>(id)
      .findAll("option")
      .map((o) => o.text());
  const chosen = (made: Made) =>
    ["#gateway-first", "#gateway-second"].map((id) => made.wrapper.find<HTMLSelectElement>(id).element.value);

  it("is one row of two lists, First radio and Second radio, each with None, and no other row while no gateway is on", () => {
    const made = make(OFFERED, { radios: THREE });
    const rows = made.gateways()?.findAll(".field") ?? [];
    expect(rows).toHaveLength(1);
    expect(rows[0]?.find(".field-label").text()).toBe("Radios");
    expect(options(made, "#gateway-first")).toEqual(["None", "Packet radio", "Mercury radio", "Mobile"]);
    expect(options(made, "#gateway-second")).toEqual(["None", "Packet radio", "Mercury radio", "Mobile"]);
    const named = (id: string) =>
      (made.wrapper.find(id).attributes("aria-labelledby") ?? "")
        .split(" ")
        .map((part) => document.getElementById(part)?.textContent)
        .join(" ");
    expect([named("#gateway-first"), named("#gateway-second")]).toEqual(["Radios First radio", "Radios Second radio"]);
    expect(chosen(made)).toEqual(["", ""]);
    expect(made.gateways()?.find(".statusfold").exists()).toBe(false);
    expect(made.wrapper.findAll("button").map((b) => b.text())).not.toContain("Add");
  });

  it("leaves the first radio out of the second list, and offers only the radios the daemon offers a gateway for", async () => {
    const made = make(OFFERED, { radios: THREE });
    await made.wrapper.find("#gateway-first").setValue("1");
    expect(options(made, "#gateway-second")).toEqual(["None", "Mercury radio", "Mobile"]);
    const one = make({ "pair/1/3/enabled": "false" }, { radios: THREE });
    expect(options(one, "#gateway-first")).toEqual(["None", "Packet radio", "Mobile"]);
  });

  it("makes the gateway at once when both radios are chosen, in the order chosen, and switches it off with None", async () => {
    const made = make(OFFERED, { radios: THREE });
    await made.wrapper.find("#gateway-first").setValue("3");
    expect(made.send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "set_config" }));
    await made.wrapper.find("#gateway-second").setValue("2");
    expect(made.send).toHaveBeenCalledWith({ cmd: "set_config", values: { "pair/2/3/enabled": "true" } });
    expect(chosen(made)).toEqual(["3", "2"]);
    await tell(made.daemon, { config: configValues({}, { ...OFFERED, "pair/2/3/enabled": "true" }) });
    expect(chosen(made)).toEqual(["3", "2"]);
    await made.wrapper.find("#gateway-second").setValue("");
    expect(made.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "pair/2/3/enabled": "false" } });
    expect(chosen(made)).toEqual(["3", ""]);
  });

  it("shows the gateway in force, and a change of a radio moves it in one save: the old one off, the new one on", async () => {
    const made = make({ ...OFFERED, "pair/1/2/enabled": "true" }, { radios: THREE });
    expect(chosen(made)).toEqual(["1", "2"]);
    await made.wrapper.find("#gateway-second").setValue("3");
    expect(made.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "pair/1/2/enabled": "false", "pair/1/3/enabled": "true" },
    });
    await tell(made.daemon, { config: configValues({}, { ...OFFERED, "pair/1/3/enabled": "true" }) });
    expect(chosen(made)).toEqual(["1", "3"]);
    await made.wrapper.find("#gateway-first").setValue("3");
    expect(chosen(made)).toEqual(["3", ""]);
    expect(made.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "pair/1/3/enabled": "false" } });
  });

  it("shows a refusal under the row with both lists back at None, and lets it go at the next choice", async () => {
    const made = make(OFFERED, { radios: THREE });
    await made.wrapper.find("#gateway-first").setValue("1");
    await made.wrapper.find("#gateway-second").setValue("2");
    await tell(made.daemon, {
      lastError: toastOf("set_config: pair/1/2/enabled: radio Packet radio only receives", "pair.receive_only", {
        name: "Packet radio",
      }),
    });
    expect(made.wrapper.find(".gateway-row .field-error").text()).toBe("radio Packet radio only receives");
    expect(chosen(made)).toEqual(["", ""]);
    await made.wrapper.find("#gateway-first").setValue("1");
    await made.wrapper.find("#gateway-second").setValue("3");
    expect(made.wrapper.find(".gateway-row .field-error").exists()).toBe(false);
  });

  it("has an (i) in its legend, without a hover text, that opens the two scenes with the station's call", async () => {
    const made = make({ ...OFFERED, "station/call": "OH2GBA", "pair/1/2/enabled": "true" }, { radios: THREE });
    const button = made.gateways()?.find("legend button.info-toggle");
    expect(button?.attributes("aria-label")).toBe("About Gateway");
    expect(button?.attributes("title")).toBeUndefined();
    await button?.trigger("click");
    const shown = document.querySelector("[role='dialog']");
    expect(shown?.querySelector("svg.pairpic-crosses")?.textContent).toContain("OH2GBA,WIDE2-1");
    expect(shown?.textContent).toContain("Mercury radio");
  });

  it("draws its scenes with N0CALL while the station has no call", async () => {
    const made = make({ ...OFFERED, "station/call": "", "pair/1/2/enabled": "true" }, { radios: THREE });
    await made.gateways()?.find("legend button.info-toggle").trigger("click");
    const scene = [...document.querySelectorAll("[role='dialog'] svg.pairpic-crosses")].at(-1);
    expect(scene?.textContent).toContain("N0CALL,WIDE2-1");
    expect(scene?.getAttribute("aria-label")).toContain("N0CALL");
  });

  it("keeps showing the gateway in force while one of its radios is off", () => {
    const radios = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury", { enabled: false }));
    const made = make({ "pair/1/2/enabled": "true" }, { radios });
    const value = (id: string) => (made.wrapper.find(id).element as HTMLSelectElement).value;
    expect([value("#gateway-first"), value("#gateway-second")]).toEqual(["1", "2"]);
  });

  it("is not there for a radio that is off and no gateway", () => {
    const radios = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury", { enabled: false }));
    const made = make({ "pair/1/2/enabled": "false" }, { radios });
    expect([made.gateways(), made.wrapper.find("#gateway-first").exists()]).toEqual([undefined, false]);
  });
});

describe("the list of what was repeated and passed on the tab", () => {
  const list = (made: Made) =>
    made.wrapper.findAll("form > fieldset").find((f) => f.find("legend").text() === "Repeated and passed");

  it("folds with the arrow of its legend, open at first, and is folded again when the tab is drawn again", async () => {
    const first = make({}, { radios: TWO });
    const button = list(first)?.find("legend button.groupfold");
    expect(button?.attributes("aria-expanded")).toBe("true");
    expect(list(first)?.find(".group-body table.digilog").isVisible()).toBe(true);
    await button?.trigger("click");
    expect(button?.attributes("aria-expanded")).toBe("false");
    expect(list(first)?.find(".group-body").isVisible()).toBe(false);
    first.wrapper.unmount();
    mounted.splice(0);
    const again = make({}, { radios: TWO });
    expect(list(again)?.find("legend button.groupfold").attributes("aria-expanded")).toBe("false");
  });
});
