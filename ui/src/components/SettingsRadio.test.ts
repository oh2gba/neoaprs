import { flushPromises as flush, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { shallowRef } from "vue";
import FindRadioToast from "@/components/FindRadioToast.vue";
import SettingsForm from "@/components/SettingsForm.vue";
import { useFindRadio } from "@/composables/useFindRadio";
import { REVEAL_EVENT } from "@/lib/attention";
import type { ModemState, PortsMessage, RadioRow, RadioSearchMessage } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import {
  configValues,
  fmRow,
  hfRow,
  portRow,
  radioRow,
  radioSearch,
  radiosTopic,
  rigRow,
  soundCard,
} from "@/test/fixtures";

// The Radio group of the Settings tab for a station with a packet radio (radio 1, a serial TNC) and an
// HF radio (radio 2, the Mercury modem): each worked by its own row of the topic `radios` and its
// own settings (`radio/<id>/<key>`), with Enable and type sent by `radio_change`. Many radios:
// ManyRadiosPage.test.ts.
const ports = (find = true): PortsMessage => ({
  type: "ports",
  sound_cards: [],
  keying: "",
  search: find,
  find,
  ports: [portRow("/dev/ttyUSB0", "FT232R USB UART")],
  radio: null,
});

const FM_OFF = fmRow({ enabled: false, state: "stopped" });
const HF_OFF = hfRow({ enabled: false, state: "stopped" });
/** Radio 1 on, radio 2 off: the default. */
const ONE = [fmRow(), HF_OFF];
const BOTH = [fmRow(), hfRow()];
const HF_ONLY = [FM_OFF, hfRow()];
/** Radio 2's own settings. */
const hfValues = (extra: Record<string, string> = {}) => ({
  "radio/2/beacon": "true",
  "radio/2/sound_card": "plughw:1,0",
  "radio/2/keying": "vox",
  "radio/2/tx_gain_db": "0",
  ...extra,
});

function make(
  more: Given = {},
  rows: RadioRow[] = ONE,
  values: Record<string, string> = hfValues(),
  station: Record<string, string> = {},
) {
  const daemon = fakeDaemon({
    config: configValues(station, values),
    radios: radiosTopic(...rows),
    ports: ports(),
    ...more,
  });
  const wrapper = mount(SettingsForm, { props: { scope: "settings" }, global: withDaemon(daemon) });
  const group = wrapper.findAll("fieldset").find((f) => f.find("legend").text() === "Radio");
  if (!group) throw new Error("no Radio group");
  return { wrapper, group, daemon, send: daemon.send };
}

/** One of the two boxes of the Radio group, by its legend. */
const boxOf = (group: ReturnType<typeof make>["group"], legend: string) => {
  const found = group.findAll("fieldset.subbox").find((f) => f.find("legend").text() === legend);
  if (!found) throw new Error(`no ${legend} box`);
  return found;
};
const fm = (group: ReturnType<typeof make>["group"]) => boxOf(group, "Packet radio");
const hf = (group: ReturnType<typeof make>["group"]) => boxOf(group, "Mercury radio");
/** The Set-up of a box, last in it, that opens. */
const fold = (group: ReturnType<typeof make>["group"]) => fm(group).find<HTMLDetailsElement>("details.radiosetup");
const hfFold = (group: ReturnType<typeof make>["group"]) => hf(group).find<HTMLDetailsElement>("details.radiosetup");
/** The status line of a box. */
const fmStatus = (group: ReturnType<typeof make>["group"]) => fm(group).find(".radiostatus");
const hfStatus = (group: ReturnType<typeof make>["group"]) => hf(group).find(".radiostatus");
/** The ids of the controls of a box that are not inside its Set-up. */
const outside = (box: ReturnType<typeof boxOf>, folded: HTMLDetailsElement) =>
  box
    .findAll("select, input, .tnclines")
    .filter((e) => !folded.contains(e.element))
    .map((e) => e.attributes("id"));

const ONLY = "The station's only radio that is on";

describe("the Radio group of the Settings tab", () => {
  it("has the Packet radio and the Mercury radio in a box each, each beginning with its Enable tickbox, and no RX only row", () => {
    const { group } = make({}, BOTH);
    expect(group.find("#set-station-transmit").exists()).toBe(false);
    expect(group.findAll("fieldset.subbox > legend").map((l) => l.text())).toEqual(["Packet radio", "Mercury radio"]);
    for (const [box, id] of [
      [fm(group), "set-radio-1-enabled"],
      [hf(group), "set-radio-2-enabled"],
    ] as const) {
      const first = box.find(".field");
      expect(first.find("label").text()).toBe("Enable");
      expect(first.find("input").attributes("type")).toBe("checkbox");
      expect(first.find("input").attributes("id")).toBe(id);
      // with both radios on, each box has its Name and Remove between its Enable and its type, then its Path and its status
      const name = first.element.nextElementSibling;
      expect(name?.querySelector("label")?.textContent).toBe("Name");
      const type = name?.nextElementSibling;
      expect(type?.querySelector("label")?.textContent).toBe("Radio type");
      expect(type?.nextElementSibling?.querySelector("label")?.textContent).toBe("Path");
      expect(type?.nextElementSibling?.nextElementSibling).toBe(box.find(".radiostatus").element);
    }
    expect(group.find<HTMLInputElement>("#set-radio-1-enabled").element.checked).toBe(true);
    expect(group.find<HTMLInputElement>("#set-radio-2-enabled").element.checked).toBe(true);
    // the first box is the first row
    expect(group.find(".group-body").element.firstElementChild).toBe(fm(group).element);
  });

  it("has an (i) on each Enable, with the picture of the two radios", async () => {
    const { group } = make({}, BOTH);
    for (const box of [fm(group), hf(group)]) {
      expect(box.find(".field .info-toggle").exists()).toBe(true);
      await box.find(".field .info-toggle").trigger("click");
      expect(box.find(".info-text svg").attributes("data-picture")).toBe("tworadios");
    }
  });

  it("is, while the Mercury radio is not ticked, the Packet radio as it was and the Mercury box as its Enable row and its Name alone, and the Enable of the only radio is greyed with a title that says why", () => {
    const { group } = make();
    expect(hf(group).find("details").exists()).toBe(false);
    // Name and Remove are outside Set-up so that a radio that is off can be renamed and
    // removed: the HF radio that is off has them and its Remove works; the Packet radio, the only one
    // on, has Remove off
    expect(
      hf(group)
        .findAll("select, input")
        .map((e) => e.attributes("id")),
    ).toEqual(["set-radio-2-enabled", "set-radio-2-name"]);
    expect(hf(group).find<HTMLButtonElement>("#set-radio-2-remove").element.disabled).toBe(false);
    expect(fm(group).find<HTMLButtonElement>("#set-radio-1-remove").element.disabled).toBe(true);
    expect(hf(group).find<HTMLInputElement>("#set-radio-2-enabled").element.disabled).toBe(false);
    expect(fold(group).element.open).toBe(false);
    expect(fm(group).find<HTMLInputElement>("#set-radio-1-enabled").element.disabled).toBe(true);
    expect(fm(group).find("#set-radio-1-enabled").element.closest(".field")?.getAttribute("title")).toBe(ONLY);
    expect(fm(group).find("#set-radio-1-enabled").element.closest(".field")?.classList.contains("disabled")).toBe(true);
    // the (i) still opens
    expect(
      fm(group).find("#set-radio-1-enabled").element.closest(".field")?.querySelector(".info-toggle"),
    ).not.toBeNull();
  });

  it("is, while only the Mercury radio is ticked, the Packet box as its Enable row and its Name alone and the Mercury Enable greyed", () => {
    const { group } = make({}, HF_ONLY);
    expect(fm(group).find("details").exists()).toBe(false);
    expect(
      fm(group)
        .findAll("select, input")
        .map((e) => e.attributes("id")),
    ).toEqual(["set-radio-1-enabled", "set-radio-1-name"]); // the Name of a radio that is off, outside the fold
    expect(fm(group).find<HTMLInputElement>("#set-radio-1-enabled").element.disabled).toBe(false);
    expect(hf(group).find<HTMLInputElement>("#set-radio-2-enabled").element.disabled).toBe(true);
    expect(hf(group).find("#set-radio-2-enabled").element.closest(".field")?.getAttribute("title")).toBe(ONLY);
    for (const id of ["#set-radio-2-sound_card", "#set-radio-2-keying"])
      expect(hf(group).find(id).exists(), id).toBe(true);
  });

  it("greys neither Enable while both radios are ticked", () => {
    const { group } = make({}, BOTH);
    expect(
      group.findAll<HTMLInputElement>("#set-radio-1-enabled, #set-radio-2-enabled").map((e) => e.element.disabled),
    ).toEqual([false, false]);
    expect(group.findAll(".field.disabled #set-radio-1-enabled, .field.disabled #set-radio-2-enabled")).toHaveLength(0);
  });

  it("shows the state and the status line of the Packet radio as a plain line, and keeps its fields in Set-up, last and closed while the radio is connected", () => {
    const { group } = make();
    expect(fold(group).element.open).toBe(false);
    expect(fold(group).find("summary").text()).toBe("Set-up");
    expect(fm(group).find(".group-body, .box-body").element.lastElementChild).toBe(fold(group).element);
    const head = fmStatus(group);
    expect(head.classes()).toContain("statusflat");
    expect(head.find(".statetext").text()).toBe("connected");
    expect(head.find(".tncstatus").text()).toBe("Last packet 30 s ago");
    expect(head.find("button").exists()).toBe(false);
    for (const id of ["#set-radio-1-port", "#set-radio-1-baud", "#set-radio-1-find"])
      expect(fold(group).find(id).exists(), id).toBe(true);
    // Enable, Name and the type are outside Set-up, the Terminal is a row of its own before it
    expect(outside(fm(group), fold(group).element)).toEqual([
      "set-radio-1-enabled",
      "set-radio-1-name",
      "set-radio-1-type",
      "set-radio-1-path",
      undefined,
    ]);
    expect(fm(group).find(".tnclines").element.closest("details")?.querySelector("summary")?.textContent).toBe(
      "Terminal",
    );
  });

  it("is open when the Packet radio is not connected, and opens when it stops being connected", async () => {
    expect(
      fold(make({}, [fmRow({ state: "waiting", problem: { code: "radio.not_connected", params: {} } }), HF_OFF]).group)
        .element.open,
    ).toBe(true);
    const { group, daemon } = make();
    expect(fold(group).element.open).toBe(false);
    await tell(daemon, { radios: radiosTopic(fmRow({ state: "silent", problem: null }), HF_OFF) });
    expect(fold(group).element.open).toBe(true);
  });

  it("has the pattern and skip settings nowhere on the page", () => {
    const { wrapper } = make();
    expect(wrapper.find("#set-serial-pattern").exists()).toBe(false);
    expect(wrapper.find("#set-serial-skip").exists()).toBe(false);
  });

  it("has the state of the Mercury radio from its row when it is ticked, open until it is connected, with the modem's own words", async () => {
    const { group, daemon } = make({}, [fmRow(), hfRow({ state: "connecting" }, { state: "starting" })]);
    expect(hfStatus(group).find(".statetext").text()).toBe("connecting");
    expect(hfFold(group).element.open).toBe(true);
    expect(fmStatus(group).find(".statetext").text()).toBe("connected");
    const lines = [{ at: "2026-10-21T12:00:00Z", text: "NeoAPRS: opened the modem" }];
    await tell(daemon, { radios: radiosTopic(fmRow(), hfRow({ lines })) });
    expect(hfStatus(group).find(".statetext").text()).toBe("connected");
    expect(hfStatus(group).find(".tncstatus").text()).toBe("DATAC3 · Listening · Last packet 30 s ago");
    await tell(daemon, { radios: radiosTopic(fmRow(), hfRow({ lines }, { keyed: true })) });
    expect(hfStatus(group).find(".tncstatus").text()).toBe("DATAC3 · Transmitting… · Last packet 30 s ago");
    await tell(daemon, { radios: radiosTopic(fmRow(), hfRow({ lines }, { busy: true })) });
    expect(hfStatus(group).find(".tncstatus").text()).toBe("DATAC3 · Channel busy, waiting · Last packet 30 s ago");
    expect(hf(group).find(".tnclines").text()).toContain("NeoAPRS: opened");
  });

  it("asks the daemon to switch the Mercury radio on at once, and the Packet radio off once both are on", async () => {
    const { group, send, daemon } = make();
    await group.find("#set-radio-2-enabled").setValue(true);
    expect(send).toHaveBeenCalledWith({ cmd: "radio_change", radio: 2, enabled: true });
    await tell(daemon, { radios: radiosTopic(...BOTH) });
    await group.find("#set-radio-1-enabled").setValue(false);
    expect(send).toHaveBeenCalledWith({ cmd: "radio_change", radio: 1, enabled: false });
  });

  it("asks for the ports and the sound cards of the Mercury radio when it is on, and not when it is off", async () => {
    const { send, daemon } = make();
    expect(send).not.toHaveBeenCalledWith({ cmd: "list_ports", radio: 2 });
    await tell(daemon, { radios: radiosTopic(...BOTH) });
    expect(send).toHaveBeenCalledWith({ cmd: "list_ports", radio: 2 });
    send.mockClear();
    await tell(daemon, { radios: radiosTopic(...ONE) });
    expect(send).not.toHaveBeenCalled();
  });
});

describe("Find my radio", () => {
  it("is a button of Set-up, as big as the buttons beside it, and asks the daemon for the radio of its box", async () => {
    const { group, send } = make();
    const button = group.find<HTMLButtonElement>("#set-radio-1-find");
    expect(button.text()).toBe("Find my radio");
    expect(button.classes()).toEqual(["btn"]);
    expect(fold(group).element.contains(button.element)).toBe(true);
    await button.trigger("click");
    expect(send).toHaveBeenCalledWith({ cmd: "find_radio", radio: 1 });
    expect(button.element.disabled).toBe(true);
  });

  it("is in the box of a radio with a serial line only (plan section 6a): not for KISS over TCP nor the Dummy radio", () => {
    for (const [type, there] of [
      ["kenwood-tnc2", true],
      ["kiss", true],
      ["kiss-tcp", false],
      ["dummy", false],
    ] as const) {
      expect(
        make({}, [radioRow(1, type), HF_OFF])
          .group.find("#set-radio-1-find")
          .exists(),
        type,
      ).toBe(there);
    }
  });

  it("writes nothing beside the button or under the fields", () => {
    const { group } = make();
    const row = group.find(".radiofind");
    expect(row.text()).toBe("Find my radio");
    expect(row.findAll("*")).toHaveLength(1);
  });

  it("is not there where the daemon does not look for the radio among the ports", () => {
    expect(
      make({ ports: ports(false) })
        .group.find("#set-radio-1-find")
        .exists(),
    ).toBe(false);
  });

  it("is waiting while a search runs", async () => {
    const daemon = fakeDaemon({ config: configValues(), radios: radiosTopic(...ONE), ports: ports() });
    const wrapper = mount(SettingsForm, { props: { scope: "settings" }, global: withDaemon(daemon) });
    expect(wrapper.find<HTMLButtonElement>("#set-radio-1-find").element.disabled).toBe(false);
    daemon.findRadio.start();
    await wrapper.vm.$nextTick();
    expect(wrapper.find<HTMLButtonElement>("#set-radio-1-find").element.disabled).toBe(true);
  });
});

describe("the toast of Find my radio", () => {
  function running() {
    const message = shallowRef<RadioSearchMessage | null>(null);
    const send = vi.fn(() => true);
    const find = useFindRadio(
      message,
      shallowRef(null),
      shallowRef("open" as const),
      send,
      { change: vi.fn(), expected: () => "" },
      shallowRef(configValues()),
      () => undefined,
    );
    return { find, message, send };
  }

  it("is not there until a search runs, then says the try and has Cancel", async () => {
    const { find, message, send } = running();
    const wrapper = mount(FindRadioToast, { props: { find } });
    expect(wrapper.find(".toast").exists()).toBe(false);
    find.start();
    await wrapper.vm.$nextTick();
    expect(wrapper.find(".toast").text()).toBe("Looking for the radio…Cancel");
    message.value = radioSearch({ number: 2 });
    await wrapper.vm.$nextTick();
    expect(wrapper.find(".toast span").text()).toBe("Looking for the radio: /dev/ttyUSB0 at 9600 (2 of 14)");
    await wrapper.find("button").trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "find_radio_cancel" });
  });

  it("goes when the search ends", async () => {
    const { find, message } = running();
    const wrapper = mount(FindRadioToast, { props: { find } });
    find.start();
    message.value = radioSearch({ state: "cancelled", port: "", baud: null, number: 0, total: 0 });
    await wrapper.vm.$nextTick();
    expect(wrapper.find(".toast").exists()).toBe(false);
  });
});

describe("the Mercury radio's box in the Radio group", () => {
  const cards = (): PortsMessage => ({
    ...ports(),
    radio: 2,
    keying: "rts:/dev/ttyUSB0",
    sound_cards: [
      soundCard("plughw:1,0", "USB AUDIO  CODEC USB Audio", { default: true, pick: true }),
      soundCard("plughw:0,0", "HDA Intel PCH", { default: false, pick: false }),
    ],
  });
  const on = hfValues();
  const empty = hfValues({ "radio/2/sound_card": "", "radio/2/keying": "" });
  const sets = (send: ReturnType<typeof make>["send"]) =>
    send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);

  it("has the sound card and the keying as its two fields, and no port, speed, host or TCP port", () => {
    const { group } = make({ ports: cards() }, BOTH, on);
    for (const id of ["#set-radio-2-sound_card", "#set-radio-2-keying"])
      expect(hfFold(group).find(id).exists(), id).toBe(true);
    for (const id of ["#set-radio-2-port", "#set-radio-2-baud", "#set-radio-2-tcp_host", "#set-radio-2-tcp_port"])
      expect(hf(group).find(id).exists(), id).toBe(false);
    for (const id of ["#set-radio-1-sound_card", "#set-radio-1-keying"])
      expect(fm(group).find(id).exists(), id).toBe(false);
    const keying = group.find<HTMLSelectElement>("#set-radio-2-keying");
    expect([...keying.element.options].map((o) => o.value)).toEqual([
      "vox",
      "cm108",
      "rts:/dev/ttyUSB0",
      "dtr:/dev/ttyUSB0",
    ]);
    expect(keying.element.value).toBe("vox");
  });

  it("offers the sound cards by the system's name with no hover title, and no find automatically and no Other", () => {
    const { group } = make({ ports: cards() }, BOTH, on);
    const card = group.find<HTMLSelectElement>("#set-radio-2-sound_card");
    expect([...card.element.options].map((o) => o.text)).toEqual(["USB AUDIO  CODEC USB Audio", "HDA Intel PCH"]);
    expect([...card.element.options].map((o) => o.title)).toEqual(["", ""]);
    expect([...card.element.options].map((o) => o.value)).not.toContain("");
    expect(card.element.value).toBe("plughw:1,0");
    const keying = group.find<HTMLSelectElement>("#set-radio-2-keying");
    expect([...card.element.options, ...keying.element.options].map((o) => o.text)).not.toContain("find automatically");
    expect(
      hf(group)
        .findAll("button")
        .some((b) => b.text() === "Refresh"),
    ).toBe(true);
  });

  it("preselects the daemon's proposal for both while the settings are empty, and stores the card and then the keying as the settings", async () => {
    const { group, send, daemon } = make({ ports: cards() }, BOTH, empty);
    const card = group.find<HTMLSelectElement>("#set-radio-2-sound_card");
    const keying = group.find<HTMLSelectElement>("#set-radio-2-keying");
    expect(card.element.value).toBe("plughw:1,0");
    expect(keying.element.value).toBe("rts:/dev/ttyUSB0");
    expect([...keying.element.options].map((o) => o.value)).not.toContain("");
    expect(sets(send)).toEqual([{ "radio/2/sound_card": "plughw:1,0" }]);
    await tell(daemon, { config: configValues({}, { ...empty, "radio/2/sound_card": "plughw:1,0" }) });
    await flush();
    expect(sets(send)).toEqual([{ "radio/2/sound_card": "plughw:1,0" }, { "radio/2/keying": "rts:/dev/ttyUSB0" }]);
  });

  it("stores nothing where the settings name a card and a keying, or the daemon proposes none", async () => {
    const chosen = make({ ports: cards() }, BOTH, on);
    await flush();
    expect(sets(chosen.send)).toEqual([]);
    const none = make({ ports: ports() }, BOTH, empty);
    await flush();
    expect(sets(none.send)).toEqual([]);
  });

  it("is there whatever the Packet radio's type is, and the Packet radio's box has no sound card", () => {
    for (const type of ["kenwood-tnc2", "kiss", "kiss-tcp", "dummy"]) {
      const { group } = make({}, [radioRow(1, type), hfRow()], on);
      expect(hf(group).find("#set-radio-2-sound_card").exists(), type).toBe(true);
      expect(hf(group).find("#set-radio-2-keying").exists(), type).toBe(true);
      expect(fm(group).find("[id$='-sound_card']").exists(), type).toBe(false);
    }
  });

  it("sends the chosen card and keying as any choice", async () => {
    const { group, send, daemon } = make({ ports: cards() }, BOTH, on);
    await group.find<HTMLSelectElement>("#set-radio-2-sound_card").setValue("plughw:0,0");
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/2/sound_card": "plughw:0,0" } });
    // the daemon's answer: the form sends one change at a time
    await tell(daemon, { config: configValues({}, { ...on, "radio/2/sound_card": "plughw:0,0" }) });
    await group.find<HTMLSelectElement>("#set-radio-2-keying").setValue("rts:/dev/ttyUSB0");
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { "radio/2/keying": "rts:/dev/ttyUSB0" } });
  });

  it("has the suggested frequencies as one row whose button opens them, in the Mercury box of the Mercury modem only", async () => {
    const { group } = make({ ports: cards() }, BOTH, on);
    const button = hfFold(group).find("#hf-frequencies-2");
    expect(button.element.tagName).toBe("BUTTON");
    expect(button.text()).toBe("Show");
    expect(button.element.closest(".field")?.querySelector("label")?.textContent).toBe("Suggested frequencies");
    await button.trigger("click");
    const shown = document.querySelector("[role='dialog']");
    expect([...(shown?.querySelectorAll(".freq") ?? [])].map((line) => line.textContent?.trim())).toEqual([
      "80 m 3.5850 MHz USB",
      "40 m 7.0541 MHz USB",
      "20 m 14.1070 MHz USB",
      "10 m 28.1800 MHz USB",
      "6 m 50.6200 MHz USB",
    ]);
    shown?.querySelector<HTMLButtonElement>(".xbtn")?.click();
    expect(fm(group).find("[id^='hf-frequencies']").exists()).toBe(false);
    expect(
      make({ ports: cards() }, [fmRow(), radioRow(2, "dummy-hf")], on)
        .group.find("[id^='hf-frequencies']")
        .exists(),
    ).toBe(false);
  });

  it("keeps a stored card that the daemon does not list as one more choice", () => {
    const { group } = make({ ports: cards() }, BOTH, hfValues({ "radio/2/sound_card": "plughw:7,0" }));
    const card = group.find<HTMLSelectElement>("#set-radio-2-sound_card");
    expect(card.element.value).toBe("plughw:7,0");
    expect([...card.element.options].map((o) => o.value)).toEqual(["plughw:1,0", "plughw:0,0", "plughw:7,0"]);
  });
});

describe("the fold of each box follows its own radio", () => {
  it("opens the Mercury fold alone when the Mercury radio is not connected, and the Packet fold alone when the Packet radio is not", async () => {
    const { group, daemon } = make({}, BOTH);
    expect([fold(group).element.open, hfFold(group).element.open]).toEqual([false, false]);
    await tell(daemon, { radios: radiosTopic(fmRow(), hfRow({ state: "connecting" }, { state: "starting" })) });
    expect([fold(group).element.open, hfFold(group).element.open]).toEqual([false, true]);
    const other = make({}, BOTH);
    await tell(other.daemon, { radios: radiosTopic(fmRow({ state: "silent" }), hfRow()) });
    expect([fold(other.group).element.open, hfFold(other.group).element.open]).toEqual([true, false]);
  });

  it("leaves the Packet fold as it was when the Mercury radio's type is changed and the Mercury radio goes through connecting, in both directions", async () => {
    const { group, send, daemon } = make({}, BOTH);
    expect(fold(group).element.open).toBe(false);
    await hf(group).find("#set-radio-2-type").setValue("dummy-hf");
    expect(send).toHaveBeenCalledWith({ cmd: "radio_change", radio: 2, type: "dummy-hf" });
    await tell(daemon, { radios: radiosTopic(fmRow(), radioRow(2, "dummy-hf", { state: "connecting" })) });
    expect(hfFold(group).exists()).toBe(false); // (the Dummy has nothing to set up)
    expect(fold(group).element.open).toBe(false);
    await tell(daemon, { radios: radiosTopic(fmRow(), radioRow(2, "dummy-hf")) });
    await hf(group).find("#set-radio-2-type").setValue("mercury");
    expect(send).toHaveBeenCalledWith({ cmd: "radio_change", radio: 2, type: "mercury" });
    await tell(daemon, { radios: radiosTopic(fmRow(), hfRow({ state: "connecting" }, { state: "starting" })) });
    expect(hfFold(group).element.open).toBe(true);
    expect(fold(group).element.open).toBe(false);
    expect(fmStatus(group).find(".statetext").text()).toBe("connected");
  });
});

describe("the Mercury radio's type, Tune and the keying test", () => {
  const running = (test: ModemState["test"] = "", extra: Partial<RadioRow> = {}, modem: Partial<ModemState> = {}) => [
    fmRow(),
    hfRow(extra, { test, ...modem }),
  ];
  const tune = (group: ReturnType<typeof make>["group"]) => hf(group).find<HTMLButtonElement>("#set-radio-2-tune");
  const keyTest = (group: ReturnType<typeof make>["group"]) =>
    hf(group).find<HTMLButtonElement>("#set-radio-2-keying-test");

  it("has the Radio type as the first field of the Mercury box after its Enable and Name, the Mercury modem first and the Dummy Mercury radio last, with the dummy picture on its (i)", async () => {
    const { group } = make({}, running());
    const type = hf(group).find<HTMLSelectElement>("#set-radio-2-type");
    expect(
      hf(group)
        .findAll("select, input")
        .map((e) => e.attributes("id"))
        .slice(0, 3),
    ).toEqual(["set-radio-2-enabled", "set-radio-2-name", "set-radio-2-type"]);
    expect(hfFold(group).element.contains(type.element)).toBe(false);
    expect([...type.element.options].map((o) => o.value)).toEqual(["mercury", "mercury-own", "dummy-hf"]);
    expect(type.element.value).toBe("mercury");
    const field = type.element.closest(".field");
    expect(field?.querySelector("label")?.textContent).toBe("Radio type");
    hf(group).find("#set-radio-2-type").element.closest(".field")!.querySelector<HTMLElement>(".info-toggle")!.click();
    await flush();
    expect(field?.querySelector(".info-text svg")?.getAttribute("data-picture")).toBe("dummy");
  });

  it("has Tune in an action row of its own under the fields, as big as Find my radio, and Test beside the Keying field; a press asks the daemon for this radio", async () => {
    const { group, send } = make({}, running());
    expect(tune(group).element.closest(".field.action-row")?.querySelector("label")?.textContent).toBe("Tuning tone");
    expect(tune(group).text()).toBe("TuneStop");
    expect(tune(group).find(".twowords").exists()).toBe(true);
    expect(keyTest(group).element.closest(".field")?.querySelector("#set-radio-2-keying")).not.toBeNull();
    expect(keyTest(group).text()).toBe("Test");
    expect(hf(group).find("p:not(.radiodamaged)").exists()).toBe(false);
    await tune(group).trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_tune", radio: 2, on: true });
    await keyTest(group).trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_key_test", radio: 2 });
  });

  it("reads Stop while the tone is on, stops it at a second press, and the status line says Tuning… or Keyed; Test waits meanwhile", async () => {
    const { group, send, daemon } = make({}, running("tune"));
    expect(tune(group).find(".twowords-off").text()).toBe("Tune");
    expect(hfStatus(group).find(".tncstatus").text()).toBe("DATAC3 · Tuning… · Last packet 30 s ago");
    expect(keyTest(group).element.disabled).toBe(true);
    await tune(group).trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_tune", radio: 2, on: false });
    await tell(daemon, { radios: radiosTopic(...running("key")) });
    expect(hfStatus(group).find(".tncstatus").text()).toBe("DATAC3 · Keyed · Last packet 30 s ago");
    expect(tune(group).element.disabled).toBe(true);
    expect(keyTest(group).element.disabled).toBe(true);
  });

  it("takes a double-click on Stop as one press: a press before the modem tells its change, or a second has gone, is ignored", async () => {
    vi.useFakeTimers();
    try {
      const { group, send, daemon } = make({}, running("tune"));
      await tune(group).trigger("click");
      await tune(group).trigger("click");
      const tunes = () => send.mock.calls.filter(([c]) => c.cmd === "radio_tune").map(([c]) => c);
      expect(tunes()).toEqual([{ cmd: "radio_tune", radio: 2, on: false }]);
      await tell(daemon, { radios: radiosTopic(...running("")) });
      await tune(group).trigger("click");
      expect(tunes()).toHaveLength(2);
      await tune(group).trigger("click");
      expect(tunes()).toHaveLength(2);
      vi.advanceTimersByTime(1000);
      await tune(group).trigger("click");
      expect(tunes()).toHaveLength(3);
    } finally {
      vi.useRealTimers();
    }
  });

  it("has no aria-pressed on Tune: the label that swaps to Stop says it", () => {
    for (const test of ["", "tune"] as const)
      expect(tune(make({}, running(test)).group).attributes("aria-pressed"), test).toBeUndefined();
  });

  it("has both off while a frame keys the radio or the channel is heard busy, as the daemon would refuse them; Stop of a tone on stays", () => {
    for (const held of [{ keyed: true }, { busy: true }]) {
      const { group } = make({}, running("", {}, held));
      expect(tune(group).element.disabled, JSON.stringify(held)).toBe(true);
      expect(keyTest(group).element.disabled, JSON.stringify(held)).toBe(true);
    }
    const tone = make({}, running("tune", {}, { keyed: true }));
    expect(tune(tone.group).element.disabled).toBe(false);
    expect(tune(tone.group).find(".twowords-off").text()).toBe("Tune");
  });

  it("has both off while RX only is on, with the title that says so, and while the modem is not running", () => {
    const rx = make({}, running(), hfValues(), { "station/transmit": "false" });
    expect(tune(rx.group).element.disabled).toBe(true);
    expect(keyTest(rx.group).element.disabled).toBe(true);
    expect(tune(rx.group).attributes("title")).toBe("RX only: nothing is sent");
    expect(keyTest(rx.group).attributes("title")).toBe("RX only: nothing is sent");
    const waiting = make({}, running("", { state: "waiting" }, { state: "waiting", reason: "stopped" }));
    expect(tune(waiting.group).element.disabled).toBe(true);
    expect(keyTest(waiting.group).element.disabled).toBe(true);
    expect(tune(waiting.group).attributes("title")).toBeUndefined();
  });

  it("is, with the Dummy Mercury radio chosen, the type alone: no sound card, no keying, no Tune, and the muted Dummy pill with its line", () => {
    const { group } = make({}, [fmRow(), radioRow(2, "dummy-hf")], { "radio/2/beacon": "true" });
    expect(
      hf(group)
        .findAll("select, input")
        .map((e) => e.attributes("id")),
    ).toEqual(["set-radio-2-enabled", "set-radio-2-name", "set-radio-2-type", "set-radio-2-path"]);
    expect(hfFold(group).exists()).toBe(false);
    expect(tune(group).exists()).toBe(false);
    expect(keyTest(group).exists()).toBe(false);
    expect(hfStatus(group).find(".statetext").text()).toBe("Dummy");
    expect(hfStatus(group).find(".statetext").classes()).toContain("tnc-dummy");
    expect(hfStatus(group).find(".tncstatus").text()).toBe(
      "Dummy Mercury radio: made-up distant stations, your frames on the speakers, nothing goes on the air",
    );
  });

  it("has nothing of the Mercury radio's socket in the status line: Connecting… while it connects, the modem's words while it runs", () => {
    const connecting = make({}, running("", { state: "connecting" }));
    expect(hfStatus(connecting.group).find(".tncstatus").text()).toBe("Connecting…");
    const heard = make({}, running("", {}, { snr: 3.4 }));
    expect(hfStatus(heard.group).find(".tncstatus").text()).toBe(
      "DATAC3 · Listening · Last packet 30 s ago · SNR 3 dB",
    );
    expect(hf(heard.group).text()).not.toContain("127.0.0.1");
  });
});

describe("a Mercury radio's reports to PSK Reporter", () => {
  const sets = (send: ReturnType<typeof make>["send"]) =>
    send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);
  const psk = (group: ReturnType<typeof make>["group"]) => hf(group).find<HTMLDetailsElement>("details.pskfold");
  const tick = (group: ReturnType<typeof make>["group"]) =>
    psk(group).find<HTMLInputElement>("#set-radio-2-psk_report");
  const dial = (group: ReturnType<typeof make>["group"]) => psk(group).find<HTMLSelectElement>("#set-radio-2-dial");
  const number = (group: ReturnType<typeof make>["group"]) =>
    psk(group).find<HTMLInputElement>("#set-radio-2-dial-number");
  const reporting = (more: Record<string, string> = {}) =>
    hfValues({ "radio/2/psk_report": "true", "radio/2/dial": "", ...more });

  it("has its Enable's (i), with no hover text", async () => {
    const { group } = make({}, BOTH, hfValues({ "radio/2/psk_report": "false", "radio/2/dial": "" }));
    const row = tick(group).element.closest(".field") as HTMLElement;
    const info = row.querySelector<HTMLButtonElement>("button.info-toggle") as HTMLButtonElement;
    expect(info.getAttribute("aria-label")).toBe("About PSK Reporter");
    expect(info.hasAttribute("title")).toBe(false);
    info.click();
    await flush();
    expect(row.querySelector(".info-text")?.textContent).toBe(
      "The stations this radio hears are reported to pskreporter.info and show on its map under the mode NEOAPRS, heard by your station.",
    );
  });

  it("is a closed row of the radio's box that opens, between Spectrum and Terminal: Enable and the HF tests form's Frequency", () => {
    const { group } = make({}, BOTH, hfValues({ "radio/2/psk_report": "false", "radio/2/dial": "" }));
    expect(psk(group).element.open).toBe(false);
    expect(psk(group).find("summary").text()).toBe("PSK Reporter");
    expect(tick(group).element.closest("fieldset")).toBe(hf(group).element);
    const rows = [...(hf(group).find(".box-body").element.children ?? [])];
    const at = (selector: string) => rows.findIndex((row) => row.matches(selector));
    expect(at("details.hf-scope")).toBeLessThan(at("details.pskfold"));
    expect(at("details.pskfold")).toBeLessThan(at("details.radiosetup"));
    const row = tick(group).element.closest(".field");
    expect(row?.querySelector("label")?.textContent).toBe("Enable");
    expect(dial(group).element.closest(".field")?.querySelector("label")?.textContent).toBe("Frequency");
    expect(
      dial(group)
        .findAll("option")
        .map((o) => o.text()),
    ).toEqual([
      "",
      "3.5850 MHz USB (80 m)",
      "7.0541 MHz USB (40 m)",
      "14.1070 MHz USB (20 m)",
      "28.1800 MHz USB (10 m)",
      "50.6200 MHz USB (6 m)",
      "Other",
    ]);
    expect(hfFold(group).find("#hf-frequencies-2").exists()).toBe(true);
    expect(fm(group).find("[id$='psk_report']").exists()).toBe(false);
    expect(
      make({}, [fmRow(), radioRow(2, "dummy-hf")])
        .group.find("[id$='psk_report']")
        .exists(),
    ).toBe(false);
  });

  it("has no frequency of its own for a radio with a control, whose mark chooses it, and no empty rows; nor the suggested frequencies", () => {
    const rows = [fmRow(), hfRow({ rig: rigRow() })];
    const { group } = make({}, rows, hfValues({ "radio/2/psk_report": "true", "radio/2/rig": "hamlib:1051" }));
    expect(dial(group).exists()).toBe(false);
    expect(number(group).exists()).toBe(false);
    const rooms = [...psk(group).element.querySelectorAll(".field.field-room")];
    expect(rooms).toEqual([]);
    expect(psk(group).find(".pskstatus").exists()).toBe(true);
    expect(hfFold(group).find("#hf-frequencies-2").exists()).toBe(false);
    const plain = make({}, BOTH, hfValues({ "radio/2/psk_report": "true" }));
    expect(hfFold(plain.group).find("#hf-frequencies-2").exists()).toBe(true);
  });

  it("greys the frequency while the tick is off and keeps its place, and stores the tick at once", async () => {
    const { group, send } = make({}, BOTH, hfValues({ "radio/2/psk_report": "false", "radio/2/dial": "" }));
    expect(dial(group).element.disabled).toBe(true);
    expect(dial(group).element.closest(".field")?.classList.contains("disabled")).toBe(true);
    expect(number(group).element.disabled).toBe(true);
    await tick(group).setValue(true);
    expect(sets(send)).toEqual([{ "radio/2/psk_report": "true" }]);
    expect(dial(group).element.disabled).toBe(false);
    expect(number(group).element.disabled, "a dial of the list is no number to type").toBe(true);
  });

  it("shows a suggested dial on the lower sideband as it is in the list once stored, not as Other", () => {
    const lsb = [fmRow(), hfRow({}, { frequencies: [{ band: "80 m", dial: "3.5850 MHz LSB" }] })];
    const { group } = make({}, lsb, reporting({ "radio/2/dial": "3585000" }));
    expect(dial(group).element.value).toBe("3.5850 MHz LSB");
  });

  it("stores a suggested dial when it is chosen", async () => {
    const { group, send } = make({}, BOTH, reporting());
    await dial(group).setValue("28.1800 MHz USB");
    expect(sets(send)).toEqual([{ "radio/2/dial": "28180000" }]);
  });

  it("stores what it shows: Other with no number is an empty dial, a number a dial once finished, a wrong one empty", async () => {
    const ten = reporting({ "radio/2/dial": "28180000" });
    const { group, send, daemon } = make({}, BOTH, ten);
    const answer = (dial: string) => tell(daemon, { config: configValues({}, { ...ten, "radio/2/dial": dial }) });
    const rows = () => psk(group).findAll(".field").length;
    const before = rows();
    expect(number(group).element.disabled).toBe(true);
    expect(number(group).element.value).toBe("28.1800");
    await dial(group).setValue("other");
    expect(rows()).toBe(before);
    expect(number(group).element.disabled).toBe(false);
    expect(sets(send)).toEqual([{ "radio/2/dial": "" }]);
    await answer("");
    expect(dial(group).element.value).toBe("other");
    expect(number(group).element.nextElementSibling?.outerHTML).toBe('<span class="unit muted">MHz</span>');
    await number(group).setValue("28,2");
    await number(group).trigger("keydown", { key: "Enter", isComposing: true });
    await number(group).trigger("keydown", { key: "Enter", keyCode: 229 });
    expect(sets(send), "the Enter that ends an IME composition commits nothing").toEqual([{ "radio/2/dial": "" }]);
    await number(group).trigger("keydown", { key: "Enter" });
    expect(sets(send).at(-1)).toEqual({ "radio/2/dial": "28200000" });
    await answer("28200000");
    expect(number(group).element.value).toBe("28.2000");
    for (const wrong of ["2a8", "0"]) {
      await number(group).setValue(wrong);
      await number(group).trigger("blur");
      expect(number(group).classes(), wrong).toContain("invalid");
      expect(number(group).exists() && dial(group).element.value, "the row stays").toBe("other");
    }
    expect(sets(send).at(-1)).toEqual({ "radio/2/dial": "" });
    expect(rows()).toBe(before);
  });

  it("shows a stored dial the list does not have as Other with its number", () => {
    const { group } = make({}, BOTH, reporting({ "radio/2/dial": "21100000" }));
    expect(dial(group).element.value).toBe("other");
    expect(number(group).element.value).toBe("21.1000");
  });
});

describe("the order of a radio's box", () => {
  /** The rows of a box: a row that opens by its heading, a field by its control's id, else its class. */
  const rows = (box: ReturnType<typeof boxOf>) =>
    [...box.find(".box-body").element.children].map((row) =>
      row instanceof HTMLDetailsElement
        ? (row.querySelector("summary")?.textContent?.trim() ?? "")
        : (row.querySelector("input, select")?.id ?? row.classList[0] ?? row.tagName),
    );
  /** The ids of the controls inside a box's Set-up. */
  const setUp = (box: ReturnType<typeof boxOf>) =>
    box
      .find("details.radiosetup")
      .findAll("input, select, button")
      .map((e) => e.attributes("id"))
      .filter((id) => id !== undefined && !id.endsWith("-test"));

  it("is Enable, Name, Radio type, Path, the status line and its damaged frames, PSK Reporter, Terminal, and Set-up last", () => {
    const { group } = make({}, BOTH);
    expect(rows(hf(group))).toEqual([
      "set-radio-2-enabled",
      "set-radio-2-name",
      "set-radio-2-type",
      "set-radio-2-path",
      "statusfold",
      "igatefold",
      "PSK Reporter",
      "Terminal",
      "Set-up",
    ]);
    expect(rows(fm(group))).toEqual([
      "set-radio-1-enabled",
      "set-radio-1-name",
      "set-radio-1-type",
      "set-radio-1-path",
      "statusfold",
      "igatefold",
      "Terminal",
      "Set-up",
    ]);
  });

  it("has in Set-up everything for the type: the sound card or the port, Find, the radio's control, the keying, Tune and the levels, then the suggested frequencies", () => {
    const { group } = make({}, BOTH);
    expect(setUp(fm(group))).toEqual(["set-radio-1-port", "set-radio-1-baud", "set-radio-1-on_hf", "set-radio-1-find"]);
    const mercury = setUp(hf(group));
    expect(mercury).toEqual([
      "set-radio-2-sound_card",
      "set-radio-2-rig",
      "set-radio-2-keying",
      "set-radio-2-tune",
      "set-radio-2-txlevel-up",
      "hf-frequencies-2",
    ]);
  });

  it("has a Terminal only for a type that has one", () => {
    const row = radioRow(1, "kiss");
    const without = make({}, [{ ...row, can: { ...row.can, terminal: false } }, HF_OFF]);
    expect(rows(fm(without.group))).not.toContain("Terminal");
    expect(rows(fm(make({}, [row, HF_OFF]).group))).toContain("Terminal");
  });

  it("opens Set-up by itself when the page leads to a control in it", () => {
    const { group } = make({}, BOTH);
    expect(hfFold(group).element.open).toBe(false);
    group.find("#set-radio-2-keying").element.dispatchEvent(new CustomEvent(REVEAL_EVENT, { bubbles: true }));
    expect(hfFold(group).element.open).toBe(true);
  });

  it("has no Set-up and no status for a radio that is off: its Enable and its Name alone", () => {
    const { group } = make();
    expect(rows(hf(group))).toEqual(["set-radio-2-enabled", "set-radio-2-name"]);
  });
});

describe("the Path row of a radio's box", () => {
  const select = (group: ReturnType<typeof make>["group"], id: number) =>
    group.find<HTMLSelectElement>(`#set-radio-${id}-path`);
  const typed = (group: ReturnType<typeof make>["group"], id: number) =>
    group.find<HTMLInputElement>(`#set-radio-${id}-path-typed`);
  const sets = (send: ReturnType<typeof make>["send"]) =>
    send.mock.calls.map(([command]) => command).filter((command) => command.cmd === "set_config");

  it("is one row in the box of a radio that is on and carries a path, right after Radio type, labelled Path", () => {
    const { group } = make({}, BOTH);
    for (const [box, id] of [
      [fm(group), 1],
      [hf(group), 2],
    ] as const) {
      const row = box.find(`#set-radio-${id}-path`).element.closest(".field");
      expect(row?.querySelector("label")?.textContent).toBe("Path");
      expect(row?.previousElementSibling?.querySelector("label")?.textContent).toBe("Radio type");
    }
    expect(
      make({}, [fmRow(), radioRow(2, "tnc-text")])
        .group.find("#set-radio-2-path")
        .exists(),
    ).toBe(false);
    expect(make().group.find("#set-radio-2-path").exists()).toBe(false);
  });

  it("says in Default the path that radio takes while its own is empty: WIDE2-2 on Packet, WIDE1-1 on Mercury", () => {
    const { group } = make({}, BOTH);
    expect(select(group, 1).findAll("option")[0]?.text()).toBe("Default (WIDE2-2)");
    expect(select(group, 2).findAll("option")[0]?.text()).toBe("Default (WIDE1-1)");
    expect(
      select(group, 2)
        .findAll("option")
        .map((o) => o.text()),
    ).toEqual(["Default (WIDE1-1)", "Direct only (no digipeaters)", "Custom…"]);
  });

  it("applies Direct only and Default at once, each to its own radio's setting", async () => {
    const { group, send } = make({}, BOTH, hfValues({ "radio/2/path": "WIDE1-1" }));
    expect(select(group, 2).element.value).toBe("custom");
    await select(group, 1).setValue("direct");
    expect(sets(send)).toEqual([{ cmd: "set_config", values: { "radio/1/path": "DIRECT" } }]);
    const other = make({}, BOTH, hfValues({ "radio/2/path": "WIDE1-1" }));
    await select(other.group, 2).setValue("recommended");
    expect(sets(other.send)).toEqual([{ cmd: "set_config", values: { "radio/2/path": "" } }]);
  });

  it("sends a typed path when the field is left, and Esc brings the stored one back", async () => {
    const { group, send } = make({}, BOTH);
    await select(group, 1).setValue("custom");
    await typed(group, 1).setValue("OH2RDK-7");
    expect(sets(send)).toEqual([]);
    await typed(group, 1).trigger("keydown", { key: "Escape" });
    expect(sets(send)).toEqual([]);
    await select(group, 1).setValue("custom");
    await typed(group, 1).setValue("OH2RDK-7,WIDE2-1");
    await typed(group, 1).trigger("blur");
    expect(sets(send)).toEqual([{ cmd: "set_config", values: { "radio/1/path": "OH2RDK-7,WIDE2-1" } }]);
  });

  it("shows a wrong path's complaint under its row, sends nothing and opens the box", async () => {
    localStorage.setItem("NeoAPRS.settings.fold.radio-1", "folded");
    const { group, send } = make({}, BOTH);
    expect(fm(group).classes()).toContain("folded");
    await select(group, 1).setValue("custom");
    await typed(group, 1).setValue("OH2RDK-7,NOT A CALL");
    await typed(group, 1).trigger("blur");
    expect(sets(send)).toEqual([]);
    expect(select(group, 1).element.closest(".field")?.querySelector(".field-error")?.textContent).toBe(
      "Calls separated by commas, 8 at the most",
    );
    expect(fm(group).classes()).not.toContain("folded");
    localStorage.clear();
  });
});
