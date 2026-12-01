import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import DigipeaterPane from "@/components/DigipeaterPane.vue";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import { ago, configValues, fmRow, lineStats, radioRow, radiosTopic, status, toastOf } from "@/test/fixtures";
import type { PassStats } from "@/protocol/protocol";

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
  return { wrapper, daemon, send: daemon.send, group: () => named("Digipeater"), gateways: () => named("Gateways") };
}
type Made = ReturnType<typeof make>;

const repeated = (n: number, at: string | null, held = 0) =>
  radiosTopic(fmRow({ stats: lineStats({ digipeated: n, digipeated_at: at, digipeat_held: held }) }));
const TWO = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"));
const THREE = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"), radioRow(3, "kiss", { name: "Mobile" }));
const PACKETS = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "kiss"));
const OFFERED = { "pair/1/2/enabled": "false", "pair/1/3/enabled": "false", "pair/2/3/enabled": "false" };

describe("the Repeating tab", () => {
  it("has the Digipeater group, the Gateways group and the list of what was repeated and passed, in that order", () => {
    const { wrapper } = make({ "pair/1/2/enabled": "false" }, { radios: TWO });
    expect(wrapper.findAll("form > fieldset > legend").map((l) => l.text())).toEqual([
      "Digipeater i",
      "Gateways",
      "Repeated and passed",
    ]);
    expect(wrapper.find(".settings-setup").exists()).toBe(false);
  });

  it("has no Gateways group while the daemon offers no gateway, and no Digipeater group while no radio may repeat", () => {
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
    expect(wrapper.find<HTMLInputElement>("#set-radio-2-digipeat").attributes("type")).toBe("checkbox");
    // the row has no (i) of its own: the group's is in its legend
    expect(group()?.find(".field .info-toggle").exists()).toBe(false);
  });

  it("has a tick for a Mercury, LoRa or HF Packet radio: ticked saves Fill-in, unticked Disabled", async () => {
    const slow = radiosTopic(
      radioRow(2, "mercury"),
      radioRow(3, "lora-tcp"),
      radioRow(4, "direwolf-300"),
      radioRow(5, "kiss", { allowed: { ...radioRow(5, "kiss").allowed, digipeat_wide: false } }),
    );
    const { wrapper, send } = make({ "radio/4/digipeat": "fillin" }, { radios: slow });
    const tick = (id: number) => wrapper.find<HTMLInputElement>(`#set-radio-${id}-digipeat`);
    expect([2, 3, 4, 5].map((id) => [tick(id).attributes("type"), tick(id).element.checked])).toEqual([
      ["checkbox", false],
      ["checkbox", false],
      ["checkbox", true],
      ["checkbox", false],
    ]);
    await tick(3).setValue(true);
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/3/digipeat": "fillin" } });
    expect(document.querySelector(".widecaution")).toBeNull();
    const again = make({ "radio/4/digipeat": "fillin" }, { radios: slow });
    await again.wrapper.find<HTMLInputElement>("#set-radio-4-digipeat").setValue(false);
    expect(again.send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/4/digipeat": "off" } });
  });

  it("shows a Wide stored on a radio without Wide as ticked", () => {
    const { wrapper } = make({ "radio/2/digipeat": "wide" }, { radios: radiosTopic(radioRow(2, "mercury")) });
    expect(wrapper.find<HTMLInputElement>("#set-radio-2-digipeat").element.checked).toBe(true);
  });

  it("has one (i) in its legend that says what Fill-in and Wide repeat, with the picture", async () => {
    const { group } = make({}, { radios: TWO });
    const toggle = group()?.find("legend .info-toggle");
    expect(toggle?.attributes("title")).toBeUndefined();
    await toggle?.trigger("click");
    const text = group()?.find(".info-text").text() ?? "";
    expect(text).toContain("Fill-in, or a tick, repeats a packet that asks for WIDE1-1 or for your call");
    expect(text).toContain("Wide repeats WIDE2-1 and the later hops too");
    expect(group()?.find(".info-text svg.hp").attributes("data-picture")).toBe("digipeater");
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

    it("saves Fill-in with Back to Fill-in, and with Escape", async () => {
      const back = await chosen();
      caution()?.querySelector<HTMLElement>(".widecaution-back")?.click();
      await flushPromises();
      expect(saved(back.send)).toEqual([{ "radio/2/digipeat": "fillin" }]);
      expect((back.wrapper.find("#set-radio-2-digipeat").element as HTMLSelectElement).value).toBe("fillin");
      const escape = await chosen();
      caution()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
      await flushPromises();
      expect(saved(escape.send)).toEqual([{ "radio/2/digipeat": "fillin" }]);
      expect(caution()).toBeNull();
    });

    it("does not open when the tab is opened with Wide already set", async () => {
      make({ "radio/2/digipeat": "wide" }, { radios: PACKETS });
      await flushPromises();
      expect(caution()).toBeNull();
    });
  });
});

describe("the status row of a radio's digipeater", () => {
  it("is not there while the radio's digipeater is disabled", () => {
    expect(
      make({ "radio/1/digipeat": "off" }, { radios: repeated(3, ago(60)) })
        .group()
        ?.find(".statusfold")
        .exists(),
    ).toBe(false);
  });

  it("is under the radio's row: on, and how many packets it repeated and when the last went", () => {
    const { group } = make({ "radio/1/digipeat": "fillin" }, { radios: repeated(12, ago(180)), status: status() });
    const fold = group()?.find("details.statusfold");
    expect(
      group()
        ?.element.querySelector(".field")
        ?.compareDocumentPosition(fold?.element as Element),
    ).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(fold?.find(".statetext").text()).toBe("on");
    expect(fold?.find(".statetext").classes()).toContain("tnc-connected");
    expect(fold?.find(".tncstatus").text()).toBe("12 packets repeated · last 3 min ago");
    expect(fold?.findAll(".igatefold").map((p) => p.text())).toEqual([expect.stringMatching(/^Counted since /)]);
  });

  it("says none repeated yet at 0, and says how many frames the burst limit held back", () => {
    const { group } = make({ "radio/1/digipeat": "wide" }, { radios: repeated(0, null, 2), status: status() });
    expect(group()?.find(".tncstatus").text()).toBe("None repeated yet");
    expect(
      group()
        ?.findAll(".igatefold")
        .map((p) => p.text())[1],
    ).toBe("2 frames held back: too many in a burst");
  });

  it("says off in the warn colour while RX only is on", () => {
    const { group } = make(
      { "radio/1/digipeat": "fillin", "station/transmit": "false" },
      { radios: repeated(5, ago(60)) },
    );
    expect(group()?.find(".statetext").text()).toBe("off");
    expect(group()?.find(".statetext").classes()).toContain("tnc-waiting");
    expect(group()?.find(".tncstatus").text()).toBe("RX only: nothing is repeated");
  });
});

describe("the row that makes a gateway", () => {
  const options = (made: Made, id: string) =>
    made.wrapper
      .find<HTMLSelectElement>(id)
      .findAll("option")
      .map((o) => o.text());
  const add = (made: Made) => made.wrapper.find<HTMLButtonElement>("#gateway-add");

  it("is the Gateways group's first row: two choices of a radio and Add, which is off until two radios are chosen", async () => {
    const made = make(OFFERED, { radios: THREE });
    const rows = made.gateways()?.findAll(".field") ?? [];
    expect(rows[0]?.classes()).toContain("gateway-add");
    expect(rows[0]?.find(".field-label").text()).toBe("New gateway");
    expect(options(made, "#gateway-add-first")).toEqual(["Choose", "Packet radio", "Mercury radio", "Mobile"]);
    expect(options(made, "#gateway-add-second")).toEqual(["Choose", "Packet radio", "Mercury radio", "Mobile"]);
    expect(made.wrapper.find("#gateway-add-first").attributes("aria-label")).toBe("First radio");
    expect(made.wrapper.find("#gateway-add-second").attributes("aria-label")).toBe("Second radio");
    expect(add(made).text()).toBe("Add");
    expect(add(made).element.disabled).toBe(true);
    await made.wrapper.find("#gateway-add-first").setValue("1");
    expect(add(made).element.disabled).toBe(true);
    await made.wrapper.find("#gateway-add-second").setValue("3");
    expect(add(made).element.disabled).toBe(false);
  });

  it("leaves out of each choice the radio of the other and each radio that already forms a gateway with it", async () => {
    const made = make({ ...OFFERED, "pair/1/2/enabled": "true", "pair/1/2/ssid": "12" }, { radios: THREE });
    await made.wrapper.find("#gateway-add-first").setValue("1");
    expect(options(made, "#gateway-add-second")).toEqual(["Choose", "Mobile"]);
    await made.wrapper.find("#gateway-add-second").setValue("3");
    expect(options(made, "#gateway-add-first")).toEqual(["Choose", "Packet radio", "Mercury radio"]);
  });

  it("offers only the radios the daemon offers gateways for, and nothing once every gateway is made", () => {
    const one = make({ "pair/1/3/enabled": "false" }, { radios: THREE });
    expect(options(one, "#gateway-add-first")).toEqual(["Choose", "Packet radio", "Mobile"]);
    const all = make({ "pair/1/2/enabled": "true", "pair/1/2/ssid": "12" }, { radios: TWO });
    expect(all.wrapper.find<HTMLSelectElement>("#gateway-add-first").element.disabled).toBe(true);
    expect(add(all).element.disabled).toBe(true);
  });

  it("switches the gateway on with Add, the tick alone (the daemon chooses the call), and stays where it was while its box comes under it", async () => {
    const made = make(OFFERED, { radios: THREE });
    const button = add(made).element;
    const top = () => made.gateways()?.find(".group-body").element.firstElementChild;
    expect(top()).toBe(made.wrapper.find(".gateway-add").element);
    await made.wrapper.find("#gateway-add-first").setValue("3");
    await made.wrapper.find("#gateway-add-second").setValue("2");
    await add(made).trigger("click");
    expect(made.send).toHaveBeenCalledWith({ cmd: "set_config", values: { "pair/2/3/enabled": "true" } });
    expect(made.wrapper.findAll("fieldset.gateway").map((f) => f.attributes("data-gateway"))).toEqual([
      "pair/2/3/enabled",
    ]);
    expect(add(made).element).toBe(button);
    expect(top()).toBe(made.wrapper.find(".gateway-add").element);
    expect(
      made.wrapper.find(".gateway-add").element.compareDocumentPosition(made.wrapper.find("fieldset.gateway").element),
    ).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    // the choices are empty again, and the gateway made is no choice any more
    expect(made.wrapper.find<HTMLSelectElement>("#gateway-add-first").element.value).toBe("");
    expect(add(made).element.disabled).toBe(true);
  });

  it("shows a refusal of a gateway's switch under it", async () => {
    const made = make(OFFERED, { radios: THREE });
    await made.wrapper.find("#gateway-add-first").setValue("1");
    await made.wrapper.find("#gateway-add-second").setValue("2");
    await add(made).trigger("click");
    await tell(made.daemon, {
      lastError: toastOf("set_config: pair/1/2/enabled: every SSID from 1 to 15 is taken", "pair.no_free_call"),
    });
    expect(made.wrapper.find(".gateway-add .field-error").text()).toBe("every SSID from 1 to 15 is taken");
  });
});

describe("a refusal of Add or Remove", () => {
  const refuse = (made: Made, key: string) =>
    tell(made.daemon, {
      lastError: toastOf(`set_config: ${key}: every SSID from 1 to 15 is taken`, "pair.no_free_call"),
    });

  it("goes from the add row when a choice changes, and when another gateway is added", async () => {
    const made = make(OFFERED, { radios: THREE });
    await made.wrapper.find("#gateway-add-first").setValue("1");
    await made.wrapper.find("#gateway-add-second").setValue("2");
    await made.wrapper.find("#gateway-add").trigger("click");
    await refuse(made, "pair/1/2/enabled");
    expect(made.wrapper.find(".gateway-add .field-error").exists()).toBe(true);
    await made.wrapper.find("#gateway-add-first").setValue("3");
    expect(made.wrapper.find(".gateway-add .field-error").exists()).toBe(false);
    await made.wrapper.find("#gateway-add-first").setValue("1");
    await made.wrapper.find("#gateway-add-second").setValue("2");
    await made.wrapper.find("#gateway-add").trigger("click");
    await refuse(made, "pair/1/2/enabled");
    await made.wrapper.find("#gateway-add-first").setValue("1");
    await made.wrapper.find("#gateway-add-second").setValue("3");
    await made.wrapper.find("#gateway-add").trigger("click");
    expect(made.wrapper.find(".gateway-add .field-error").exists()).toBe(false);
  });

  it("of a Remove shows in the gateway's own box", async () => {
    const made = make({ ...OFFERED, "pair/1/2/enabled": "true", "pair/1/2/ssid": "12" }, { radios: THREE });
    await made.wrapper.find("fieldset.gateway legend .xbtn").trigger("click");
    await refuse(made, "pair/1/2/enabled");
    expect(made.wrapper.find(".gateway-add .field-error").exists()).toBe(false);
    expect(made.wrapper.find("fieldset.gateway .field-error").text()).toBe("every SSID from 1 to 15 is taken");
  });
});

describe("the place and the focus around Add and Remove", () => {
  const TWO_ON = { ...OFFERED, "pair/1/2/enabled": "true", "pair/1/2/ssid": "12", "pair/1/3/enabled": "true" };
  const boxes = (made: Made) => made.wrapper.findAll("fieldset.gateway");

  it("puts the focus on the new gateway's Call after Add", async () => {
    const made = make(OFFERED, { radios: THREE });
    await made.wrapper.find("#gateway-add-first").setValue("1");
    await made.wrapper.find("#gateway-add-second").setValue("2");
    await made.wrapper.find("#gateway-add").trigger("click");
    await flushPromises();
    expect(document.activeElement?.id).toBe("set-pair-1-2-ssid");
  });

  it("puts the focus on the add row's first choice after Remove", async () => {
    const made = make(TWO_ON, { radios: THREE });
    await boxes(made)[0]?.find("legend .xbtn").trigger("click");
    await flushPromises();
    expect(document.activeElement?.id).toBe("gateway-add-first");
  });

  it("keeps the room of a gateway removed under the pointer, empty, until the pointer leaves the group", async () => {
    const made = make(TWO_ON, { radios: THREE });
    const group = made.gateways();
    await group?.trigger("pointerenter");
    await boxes(made)[0]?.find("legend .xbtn").trigger("click");
    await flushPromises();
    expect(boxes(made).map((b) => [b.attributes("data-gateway"), b.classes().includes("held")])).toEqual([
      ["pair/1/2/enabled", true],
      ["pair/1/3/enabled", false],
    ]);
    expect(boxes(made)[0]?.attributes("inert")).toBeDefined();
    await group?.trigger("pointerleave");
    expect(boxes(made).map((b) => b.attributes("data-gateway"))).toEqual(["pair/1/3/enabled"]);
  });
});

describe("a gateway", () => {
  const ON = { "pair/1/2/enabled": "true", "pair/1/2/ssid": "12" };
  const box = (made: Made) => made.wrapper.find("fieldset.gateway");

  it("is shown only while it is on: a box named by its two radios, with its (i) and a delete button without a title", () => {
    const off = make({ ...OFFERED }, { radios: THREE });
    expect(off.wrapper.findAll("fieldset.gateway")).toHaveLength(0);
    expect(off.gateways()?.findAll(".field")).toHaveLength(1);
    const made = make({ ...OFFERED, ...ON }, { radios: THREE });
    const words = (legend: Element) => {
      const copy = legend.cloneNode(true) as Element;
      copy.querySelectorAll(".infotip, .info-toggle, .xbtn").forEach((part) => part.remove());
      return copy.textContent?.trim();
    };
    expect(made.wrapper.findAll("fieldset.gateway legend").map((l) => words(l.element))).toEqual([
      "Packet radio and Mercury radio",
    ]);
    const remove = box(made).find("legend .xbtn");
    expect(remove.attributes("aria-label")).toBe("Remove the gateway between Packet radio and Mercury radio");
    expect(remove.attributes("title")).toBeUndefined();
    expect(box(made).find("legend .info-toggle").attributes("aria-label")).toBe(
      "How the gateway between Packet radio and Mercury radio works",
    );
  });

  it("is switched off by its delete button at once, without a question, and its box goes", async () => {
    const made = make({ ...OFFERED, ...ON }, { radios: THREE });
    await box(made).find("legend .xbtn").trigger("click");
    expect(made.send).toHaveBeenCalledWith({ cmd: "set_config", values: { "pair/1/2/enabled": "false" } });
    expect(made.wrapper.findAll("fieldset.gateway")).toHaveLength(0);
    expect(made.wrapper.text()).not.toContain("sure?");
  });

  it("has the Call, the path for a sender and the status row, the Call a choice without the station's own call", () => {
    const made = make({ ...ON, "station/call": "OH2GBA-15" }, { radios: TWO });
    const select = made.wrapper.find<HTMLSelectElement>("#set-pair-1-2-ssid");
    expect(made.wrapper.find("label[for='set-pair-1-2-ssid']").text()).toBe("Call");
    expect(select.element.value).toBe("12");
    expect([...select.element.options].map((o) => o.text).slice(0, 3)).toEqual(["OH2GBA-14", "OH2GBA-13", "OH2GBA-12"]);
    const fields = box(made).findAll(".field");
    expect(fields).toHaveLength(2);
    expect([fields[1]?.find(".field-label").text(), fields[1]?.find(".mono").text()]).toEqual([
      "Path for a sender",
      "OH2GBA-12",
    ]);
    expect(fields[1]?.find("input, select, button").exists()).toBe(false);
    const fold = box(made).find(".statusfold");
    expect(fields[1]?.element.compareDocumentPosition(fold.element)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(fold.find(".tncstatus").text()).toBe("None passed yet");
  });

  it("sends the call chosen, and shows the daemon's refusal under the Call", async () => {
    const made = make(ON, { radios: TWO });
    await made.wrapper.find("#set-pair-1-2-ssid").setValue("11");
    expect(made.send).toHaveBeenCalledWith({ cmd: "set_config", values: { "pair/1/2/ssid": "11" } });
    await tell(made.daemon, {
      lastError: toastOf("set_config: pair/1/2/ssid: OH2GBA-11 is the call of another gateway", "pair.call_taken", {
        call: "OH2GBA-11",
      }),
    });
    expect(
      made.wrapper.find("#set-pair-1-2-ssid").element.closest(".field")?.querySelector(".field-error")?.textContent,
    ).toBe("OH2GBA-11 is the call of another gateway");
  });

  it("has an (i) that opens the two scenes with its call and its radios, outside the box", async () => {
    const made = make({ ...ON, "station/call": "OH2GBA" }, { radios: TWO });
    await box(made).find("legend .info-toggle").trigger("click");
    const shown = document.querySelector("[role='dialog']");
    expect(shown?.textContent).toContain("The gateway between Packet radio and Mercury radio");
    expect(shown?.querySelector("svg.pairpic-crosses")?.textContent).toContain("OH2GBA-12,WIDE2-1");
    expect(shown?.textContent).toContain("Onto Mercury radio, at most 4 packets in 5 minutes.");
    expect(box(made).element.contains(shown)).toBe(false);
    shown?.querySelector<HTMLButtonElement>(".xbtn")?.click();
  });

  it("is not there for a radio that is off", () => {
    const radios = radiosTopic(
      radioRow(1, "kenwood-tnc2"),
      radioRow(2, "mercury", { enabled: false, state: "stopped" }),
    );
    const made = make(ON, { radios });
    expect([made.gateways(), made.wrapper.find("#set-pair-1-2-ssid").exists()]).toEqual([undefined, false]);
  });
});

describe("the status row of a gateway", () => {
  const ON = { "pair/1/2/enabled": "true", "pair/1/2/ssid": "12" };
  const onto = (heard_on: number, extra: Partial<PassStats> = {}): PassStats[] => [
    { heard_on, sent: 0, sent_at: null, held: 0, too_long: 0, ...extra },
  ];
  /** Radio 1 (Packet) and radio 2 (Mercury), with what the gateway passed onto each. */
  const pairOf = (ontoFm: PassStats[], ontoHf: PassStats[]) =>
    radiosTopic(
      fmRow({ stats: lineStats({ passed: ontoFm }) }),
      radioRow(2, "mercury", { stats: lineStats({ passed: ontoHf }) }),
    );
  const row = (made: Made) => made.wrapper.find("fieldset.gateway").element.querySelector(".statusfold");

  it("says on and how many went both ways, and behind the arrow each way and what each radio held back or found too long", () => {
    const radios = pairOf(
      onto(2, { sent: 1, sent_at: ago(600) }),
      onto(1, { sent: 2, sent_at: ago(120), held: 3, too_long: 1 }),
    );
    const made = make(ON, { radios, status: status() });
    expect(row(made)?.querySelector(".statetext")?.textContent).toBe("on");
    expect(row(made)?.querySelector(".tncstatus")?.textContent).toBe("3 packets passed · last 2 min ago");
    expect([...(row(made)?.querySelectorAll(".igatefold") ?? [])].map((p) => p.textContent)).toEqual([
      expect.stringMatching(/^Counted since /),
      "1 to Packet radio · 2 to Mercury radio",
      "3 frames held back: too many for Mercury radio",
      "1 frame too long for Mercury radio",
    ]);
  });

  it("says none passed yet, and off while RX only is on", () => {
    expect(row(make(ON, { radios: pairOf([], []) }))?.querySelector(".tncstatus")?.textContent).toBe("None passed yet");
    const made = make({ ...ON, "station/transmit": "false" }, { radios: pairOf([], []) });
    expect(row(made)?.querySelector(".statetext")?.textContent).toBe("off");
    expect(row(made)?.querySelector(".tncstatus")?.textContent).toBe("RX only: nothing is passed");
  });

  it("keeps its one line when a count changes, and follows the topic radios after the page is drawn", async () => {
    const made = make(ON, { radios: pairOf([], onto(1, { sent: 1, sent_at: ago(60) })), status: status() });
    const shape = () =>
      [...(row(made)?.querySelectorAll("summary *, .statushead *") ?? [])].map((e) => e.tagName).join(" ");
    const before = shape();
    expect(row(made)?.querySelector(".tncstatus")?.textContent).toMatch(/^1 packet passed/);
    await tell(made.daemon, { radios: pairOf([], onto(1, { sent: 1234, sent_at: ago(5) })) });
    expect(row(made)?.querySelector(".tncstatus")?.textContent).toMatch(/^1234 packets passed/);
    expect(shape()).toBe(before);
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
