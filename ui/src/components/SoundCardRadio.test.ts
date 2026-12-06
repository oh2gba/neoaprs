// A radio of the Sound card type in the Radio group, from the daemon's description of the type
// alone (RADIO_TYPES): its sound card and keying chosen from what the daemon lists, Tune, the
// transmit level within the type's range, and the receive level, whose row is there before the
// first packet so that nothing moves, dimmed while the radio is keyed. The type is not offered
// where the installation does not carry its program.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import { setLocale, t } from "@/i18n";
import { LOCALES } from "@/i18n/locales";
import { portsAsks } from "@/lib/radios";
import { typeChoices, typeText } from "@/lib/settingsradio";
import { rowStatus } from "@/lib/tncstatus";
import type { ModemState, PortsMessage, RadioRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon } from "@/test/context";
import {
  configValues,
  portRow,
  radioRow,
  radiosTopic,
  rigModelRow,
  rigRow,
  soundCard,
  soundCardModem,
  status,
  toastOf,
} from "@/test/fixtures";

const ports: PortsMessage = {
  type: "ports",
  sound_cards: [
    {
      id: "plughw:CARD=AIOC,DEV=0",
      name: "All-In-One-Cable",
      numbered: "plughw:2,0",
      default: false,
      capture: true,
      playback: true,
      pick: true,
      held_by: null,
    },
  ],
  keying: "cm108",
  search: true,
  find: true,
  ports: [portRow("/dev/ttyUSB0", "CP2102 USB to UART")],
  radio: 3, // (the answer for the Sound card radio: its own sound cards and keying)
};
const OWN = {
  "radio/3/sound_card": "plughw:CARD=AIOC,DEV=0",
  "radio/3/keying": "cm108",
  "radio/3/tx_gain_db": "0",
  "radio/3/beacon": "true",
  "radio/3/path": "",
  "radio/3/digipeat": "off",
};

function radios(
  modem: Partial<RadioRow["modem"]> = {},
  card: RadioRow["card"] = { tx: null, rx: null, read: true },
): Map<string, RadioRow> {
  return radiosTopic(
    radioRow(1, "kenwood-tnc2"),
    radioRow(2, "mercury", { enabled: false }),
    radioRow(3, "direwolf", { name: "Attic", number: 2, modem: soundCardModem(modem ?? {}), card }),
  );
}

function make(unavailable: string[] = [], values: Record<string, string> = {}, listed: PortsMessage | null = ports) {
  const config = configValues({});
  const daemon = fakeDaemon({
    config: {
      ...config,
      radio_values: { ...config.radio_values, ...OWN, ...values },
      radio_defaults: { ...config.radio_defaults, ...OWN },
    },
    radios: radios(),
    ports: listed,
    status: status({ unheard_radio: 1, unavailable_types: unavailable }),
  });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  const box = () => {
    const found = wrapper.findAll("fieldset.subbox").find((f) => f.find("legend").text() === "Attic");
    if (!found) throw new Error("no box of the Sound card radio");
    return found;
  };
  return { daemon, wrapper, box };
}

let mounted: ReturnType<typeof make>["wrapper"] | null = null;
afterEach(() => {
  mounted?.unmount();
  mounted = null;
});

describe("a Sound card radio's box", () => {
  it("has the sound card, the keying, Tune, the transmit level within its type's range and the receive level, from the type's description", async () => {
    const { wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    const fields = box().text();
    expect(box().find("#set-radio-3-sound_card").exists()).toBe(true);
    expect(box().find("#set-radio-3-keying").exists()).toBe(true);
    expect(box().find("#set-radio-3-tune").exists()).toBe(true);
    // 0 dB is the most Direwolf sends: the type's range is -20 to 0
    expect(box().find("#set-radio-3-txlevel-up").attributes("disabled")).toBeDefined();
    expect(fields).toContain("Receive level");
    expect(box().find(".levelvalue").text()).toBe("–");
    expect(box().find(".scope").exists()).toBe(false); // (no scope: the type cannot)
    expect(fields).not.toContain("Peak"); // (Direwolf says no peak of what it sends: no reading that never comes)
    // the receive level has its (i), as the HF box's has
    expect(box().find(".scope-level .infotip").exists()).toBe(true);
  });

  it("shows a stored card that is no longer listed as not found, and no device id as a hover title", async () => {
    const { wrapper, box } = make([], { "radio/3/sound_card": "plughw:CARD=Gone,DEV=0" });
    mounted = wrapper;
    await flushPromises();
    const card = box().find<HTMLSelectElement>("#set-radio-3-sound_card").element;
    expect(card.value).toBe("plughw:CARD=Gone,DEV=0");
    expect(card.options[card.selectedIndex]?.text).toBe(t("settings.sound_card.gone"));
    expect([...card.options].map((o) => o.title)).toEqual(["", ""]);
  });

  it("before its list of sound devices has come, shows the stored card neither as not found nor by its id, and keeps the room of a second sound field hidden", async () => {
    const { daemon, wrapper, box } = make([], {}, null);
    mounted = wrapper;
    await flushPromises();
    const card = box().find<HTMLSelectElement>("#set-radio-3-sound_card").element;
    expect(card.value).toBe("plughw:CARD=AIOC,DEV=0");
    expect(card.options[card.selectedIndex]?.text).toBe("");
    const room = box().find(".field.soundroom");
    expect(room.classes()).toContain("field-room");
    expect(room.attributes("aria-hidden")).toBe("true");
    expect(room.find("select").exists()).toBe(true);
    await tell(daemon, { ports });
    await flushPromises();
    expect(box().find(".field.soundroom").exists()).toBe(false); // (no sound server: one field, the room gone)
  });

  it("for a card without levels of its own (a device the user made) has no empty slider room in the Receive level, and keeps the modem's own steps of the Transmit level", async () => {
    const { wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    const receive = box().find(".scope-level");
    expect(receive.find(".cardslider").exists()).toBe(false);
    expect(receive.find(".levelbar").exists()).toBe(true);
    expect(box().find(".txlevel").classes()).not.toContain("field-room");
    expect(box().findAll(".txlevel .stepbtn")).toHaveLength(2);
  });

  it("keeps the room of both level rows hidden while the card is not read yet: no label stands alone, and nothing moves when it is read", async () => {
    const { daemon, wrapper, box } = make();
    mounted = wrapper;
    await tell(daemon, { radios: radios({}, { tx: null, rx: null, read: false }) });
    await flushPromises();
    const tx = box().find(".txlevel");
    expect(tx.classes()).toContain("field-room");
    expect(tx.attributes("aria-hidden")).toBe("true");
    expect(box().find(".scope-level .cardslider").exists()).toBe(true); // (the slider's room, until the card is read)
    await tell(daemon, { radios: radios({}, { tx: 40, rx: 60, read: true }) });
    await flushPromises();
    expect(box().find(".txlevel").classes()).not.toContain("field-room");
    expect(box().find(".scope-level .cardslider-input").exists()).toBe(true);
  });

  it("keeps the room of the receive level, so nothing moves when the first packet comes, and dims it while the radio is keyed", async () => {
    const { daemon, wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    const rows = () =>
      box()
        .findAll(".field")
        .map((row) => row.find("label").text());
    const before = rows();
    await tell(daemon, { radios: radios({ rx_level: 48 }) });
    await flushPromises();
    expect(rows()).toEqual(before);
    expect(box().find(".levelvalue").text()).toBe("48");
    expect(box().find(".levelfill").classes()).toContain("good");
    expect(box().find(".levelbar").classes()).not.toContain("held");
    await tell(daemon, { radios: radios({ rx_level: 48, keyed: true }) });
    await flushPromises();
    expect(box().find(".levelbar").classes()).toContain("held");
    await tell(daemon, { radios: radios({ rx_level: 140 }) });
    await flushPromises();
    expect(box().find(".levelfill").classes()).toContain("clip");
  });

  it("asks for the level ten times a second while its row is in view and follows it, the row's level until it comes, and stops asking when the row goes out of view", async () => {
    const original = globalThis.IntersectionObserver;
    const observers: { target: Element | null; run: (entries: { isIntersecting: boolean }[]) => void }[] = [];
    globalThis.IntersectionObserver = class {
      constructor(run: (entries: { isIntersecting: boolean }[]) => void) {
        observers.push({ target: null, run });
      }
      observe(target: Element): void {
        const made = observers[observers.length - 1];
        if (made) made.target = target;
      }
      disconnect(): void {}
    } as unknown as typeof IntersectionObserver;
    const { daemon, wrapper, box } = make();
    globalThis.IntersectionObserver = original;
    // the Receive level row, not the Transmit level row
    const seen = (entries: { isIntersecting: boolean }[]) =>
      observers.filter((o) => o.target?.querySelector(".levelbar")).forEach((o) => o.run(entries));
    mounted = wrapper;
    await flushPromises();
    const levelAsks = () =>
      daemon.send.mock.calls.map(([command]) => command).filter((command) => command.cmd === "radio_level");
    expect(levelAsks()).toEqual([]);
    seen([{ isIntersecting: true }]);
    expect(levelAsks()).toEqual([{ cmd: "radio_level", radio: 3, on: true }]);
    await tell(daemon, { radios: radios({ rx_level: 30 }) });
    await flushPromises();
    expect(box().find(".levelvalue").text()).toBe("30");
    await tell(daemon, { radioLevels: new Map([[3, 61]]) });
    await flushPromises();
    expect(box().find(".levelvalue").text()).toBe("61");
    await tell(daemon, { radios: radios({ rx_level: 31 }) });
    await flushPromises();
    // the row's level, every two seconds, does not stand over the level now
    expect(box().find(".levelvalue").text()).toBe("61");
    await tell(daemon, { radioLevels: new Map([[3, null]]) });
    await flushPromises();
    expect(box().find(".levelvalue").text()).toBe("31");
    seen([{ isIntersecting: false }]);
    expect(levelAsks()).toEqual([
      { cmd: "radio_level", radio: 3, on: true },
      { cmd: "radio_level", radio: 3, on: false },
    ]);
  });

  it("is not offered by Add radio, nor as a type to change to, where the installation does not carry its program", async () => {
    const offered = make();
    mounted = offered.wrapper;
    await flushPromises();
    expect(
      offered.wrapper
        .find("#set-radio-add")
        .findAll("option")
        .map((o) => o.attributes("value")),
    ).toContain("direwolf");
    offered.wrapper.unmount();
    const mac = make(["direwolf"]);
    mounted = mac.wrapper;
    await flushPromises();
    expect(
      mac.wrapper
        .find("#set-radio-add")
        .findAll("option")
        .map((o) => o.attributes("value")),
    ).not.toContain("direwolf");
    expect(typeChoices("fm").map((c) => c.value)).toContain("direwolf");
    // the list a radio's type is changed in, too
    expect(typeChoices("fm", ["direwolf"]).map((c) => c.value)).not.toContain("direwolf");
    expect(typeText("direwolf")).toBe("Packet, sound card, 1200");
  });

  it("is asked for and takes its own sound cards and proposal, never those of the Mercury radio's answer, as every radio with a sound card does", async () => {
    expect(portsAsks([radioRow(1, "kenwood-tnc2"), radioRow(3, "direwolf")])).toEqual([
      { cmd: "list_ports", radio: 3 },
    ]);
    const CODEC = "plughw:CARD=CODEC,DEV=0";
    // the HF radio has its own already
    const empty = {
      ...OWN,
      "radio/2/sound_card": CODEC,
      "radio/2/keying": "rts:/dev/ttyUSB0",
      "radio/3/sound_card": "",
      "radio/3/keying": "",
    };
    const config = configValues({});
    const hfAnswer: PortsMessage = {
      ...ports,
      radio: 2,
      keying: "rts:/dev/ttyUSB0",
      sound_cards: [soundCard(CODEC, "USB Audio CODEC", { pick: true })],
    };
    const daemon = fakeDaemon({
      config: {
        ...config,
        radio_values: { ...config.radio_values, ...empty },
        radio_defaults: { ...config.radio_defaults, ...OWN },
      },
      radios: radiosTopic(
        radioRow(1, "kenwood-tnc2"),
        radioRow(2, "mercury"),
        radioRow(3, "direwolf", { name: "Attic", number: 2, modem: soundCardModem() }),
      ),
      ports: hfAnswer,
      portsByRadio: new Map([[2, hfAnswer]]),
      status: status({ unheard_radio: 1 }),
    });
    const sets = () =>
      daemon.send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);
    const wrapper = mount(SettingsForm, {
      props: { scope: "settings" },
      global: withDaemon(daemon),
      attachTo: document.body,
    });
    mounted = wrapper;
    await flushPromises();
    const cards = () =>
      [...wrapper.find<HTMLSelectElement>("#set-radio-3-sound_card").element.options].map((o) => o.value);
    expect(sets()).toEqual([]);
    expect(cards()).not.toContain(CODEC);
    await tell(daemon, {
      portsByRadio: new Map([
        [2, hfAnswer],
        [3, ports],
      ]),
    });
    await flushPromises();
    expect(sets()).toContainEqual({ "radio/3/sound_card": "plughw:CARD=AIOC,DEV=0" });
    expect(cards()).toContain("plughw:CARD=AIOC,DEV=0");
    expect(cards()).not.toContain(CODEC);
  });

  it.each([
    ["by its id", "plughw:CARD=FTX1,DEV=0"],
    ["by its number, as an old setting has it", "plughw:1,0"],
  ])(
    "offers first the keying lines of the ports that sit on one USB hub with its sound card, by the order alone, the card stored %s",
    async (_how, stored) => {
      const FTX1 = "plughw:CARD=FTX1,DEV=0";
      const own: PortsMessage = {
        ...ports,
        keying: "",
        sound_cards: [
          soundCard(FTX1, "USB Audio Device", { numbered: "plughw:1,0", usb_group: "ftx1" }),
          soundCard("plughw:CARD=CODEC,DEV=0", "USB Audio CODEC", { usb_group: "other" }),
        ],
        ports: [
          portRow("/dev/ttyUSB0", "CP2105", { usb_group: "other" }),
          portRow("/dev/ttyUSB1", "CP2105", { usb_group: "ftx1" }),
        ],
      };
      const config = configValues({});
      const values = { ...OWN, "radio/3/sound_card": stored, "radio/3/keying": "vox" };
      const daemon = fakeDaemon({
        config: {
          ...config,
          radio_values: { ...config.radio_values, ...values },
          radio_defaults: { ...config.radio_defaults, ...OWN },
        },
        radios: radios(),
        ports: own,
        portsByRadio: new Map([[3, own]]),
        status: status({ unheard_radio: 1 }),
      });
      const wrapper = mount(SettingsForm, {
        props: { scope: "settings" },
        global: withDaemon(daemon),
        attachTo: document.body,
      });
      mounted = wrapper;
      await flushPromises();
      const keying = () =>
        [...wrapper.find<HTMLSelectElement>("#set-radio-3-keying").element.options].map((o) => o.value);
      expect(keying()).toEqual([
        "vox",
        "cm108",
        "rts:/dev/ttyUSB1",
        "dtr:/dev/ttyUSB1",
        "rts:/dev/ttyUSB0",
        "dtr:/dev/ttyUSB0",
      ]);
      // no heading: the order alone
      expect(
        wrapper.find("#set-radio-3-keying").element.closest("fieldset")?.querySelectorAll("optgroup"),
      ).toHaveLength(0);
    },
  );

  /** The box of radio 3 with its control set so and the models the daemon told. */
  async function controlled(
    values: Record<string, string>,
    row: Partial<RadioRow> = {},
    type: "direwolf" | "direwolf-300" = "direwolf",
  ) {
    const config = configValues({});
    const daemon = fakeDaemon({
      config: {
        ...config,
        radio_values: { ...config.radio_values, ...OWN, ...values },
        radio_defaults: { ...config.radio_defaults, ...OWN },
      },
      radios: radiosTopic(
        radioRow(1, "kenwood-tnc2"),
        radioRow(3, type, { name: "Attic", number: 2, modem: soundCardModem(), ...row }),
      ),
      ports,
      portsByRadio: new Map([[3, ports]]),
      status: status({ unheard_radio: 1 }),
      rigModels: {
        type: "rig_models",
        hamlib: "4.7.2",
        models: [rigModelRow({ id: 2037, maker: "Kenwood", model: "TS-590SG" })],
      },
    });
    const wrapper = mount(SettingsForm, {
      props: { scope: "settings" },
      global: withDaemon(daemon),
      attachTo: document.body,
    });
    mounted = wrapper;
    await flushPromises();
    return { wrapper, daemon };
  }

  it("has Radio control before the keying: None, the operator's rigctld and flrig, then the models by maker, and Test beside it", async () => {
    const { wrapper, daemon } = await controlled({}, { rig: rigRow({ kind: "hamlib", dial: false }) });
    const select = wrapper.find<HTMLSelectElement>("#set-radio-3-rig");
    const card = wrapper.find("#set-radio-3-sound_card").element;
    const keying = wrapper.find("#set-radio-3-keying").element;
    expect(card.compareDocumentPosition(select.element) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(select.element.compareDocumentPosition(keying) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect([...select.element.options].map((o) => [o.value, o.text])).toEqual([
      ["", "None"],
      ["rigctld", "rigctld"],
      ["flrig", "flrig"],
      ["hamlib:2037", "TS-590SG"],
    ]);
    expect(select.find("optgroup").attributes("label")).toBe("Kenwood");
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "rig_models" });
    await wrapper.find("#set-radio-3-rig-test").trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "radio_rig_test", radio: 3 });
    await tell(daemon, {
      rigTests: new Map([
        [3, { type: "rig_test", radio: 3, code: "radio.rig_answers", hz: 144_800_000, mode: "FM", at: Date.now() }],
      ]),
    });
    expect(wrapper.find(".rigtest").text()).toBe("144.8000 MHz FM");
    await tell(daemon, {
      rigTests: new Map([
        [3, { type: "rig_test", radio: 3, code: "radio.rig_no_answer", hz: null, mode: "", at: Date.now() }],
      ]),
    });
    expect(wrapper.find(".rigtest").text()).toBe("No answer");
    await tell(daemon, {
      rigTests: new Map([
        [3, { type: "rig_test", radio: 3, code: "radio.transmitting", hz: null, mode: "", at: Date.now() }],
      ]),
    });
    expect(wrapper.find(".rigtest").text()).toBe("Transmitting");
  });

  it("keeps the room of the CAT port, the Address and Speed under None, so that a choice moves nothing, and Test waits for a control", async () => {
    const { wrapper } = await controlled({});
    const field = wrapper.find("#set-radio-3-rig").element.closest(".field");
    const slot = field?.nextElementSibling;
    const rooms = [...(slot?.children ?? []), slot?.nextElementSibling];
    expect(slot?.classList.contains("rigslot")).toBe(true);
    expect(rooms.map((room) => room?.querySelector("label")?.textContent)).toEqual(["CAT port", "Address", "Speed"]);
    expect(rooms.map((room) => room?.classList.contains("field-room"))).toEqual([true, true, true]);
    expect(rooms.every((room) => room?.getAttribute("aria-hidden") === "true" && room.hasAttribute("inert"))).toBe(
      true,
    );
    expect(field?.querySelector(".field-control > button + .rigtest")).not.toBeNull();
    expect(wrapper.find<HTMLButtonElement>("#set-radio-3-rig-test").element.disabled).toBe(true);
  });

  it("keeps the room of the Address beside a model's CAT port, and of the CAT port beside an Address", async () => {
    const model = await controlled({ "radio/3/rig": "hamlib:2037" });
    const slot = model.wrapper.find(".rigslot").element;
    expect([...slot.children].map((row) => row.classList.contains("field-room"))).toEqual([false, true]);
    const program = await controlled({ "radio/3/rig": "flrig" });
    const other = program.wrapper.find(".rigslot").element;
    expect([...other.children].map((row) => row.classList.contains("field-room"))).toEqual([true, false]);
  });

  it("for a model has its CAT port and its speeds, and the keyings of its control, never a line of its CAT port", async () => {
    const { wrapper, daemon } = await controlled({ "radio/3/rig": "hamlib:2037", "radio/3/rig_port": "/dev/ttyUSB0" });
    expect(wrapper.find("#set-radio-3-rig_port").exists()).toBe(true);
    const speeds = [...wrapper.find<HTMLSelectElement>("#set-radio-3-rig_speed").element.options].map((o) => o.text);
    expect(speeds).toEqual(["(default)", "4800", "9600", "19200", "38400"]);
    const keyings = [...wrapper.find<HTMLSelectElement>("#set-radio-3-keying").element.options].map((o) => o.value);
    expect(keyings).toEqual(["vox", "cm108", "rig", "rig:rts", "rig:dtr"]);
    await wrapper.find("#set-radio-3-rig_speed").setValue("9600");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/3/rig_speed": "9600" } });
  });

  it("on a radio with a mark has Mode after the control's rows, its room kept under None, and none on one without", async () => {
    const none = await controlled({}, {}, "direwolf-300");
    const room = none.wrapper.find(".rigslot").element.nextElementSibling?.nextElementSibling;
    expect(room?.classList.contains("field-room")).toBe(true);
    expect(room?.querySelector("label")?.textContent).toBe("Mode");
    expect(none.wrapper.find("#set-radio-3-rig_mode").exists()).toBe(false);
    const { wrapper, daemon } = await controlled({ "radio/3/rig": "flrig" }, {}, "direwolf-300");
    const mode = wrapper.find<HTMLSelectElement>("#set-radio-3-rig_mode");
    expect([...mode.element.options].map((o) => [o.value, o.text])).toEqual([
      ["", "Leave as it is"],
      ["USB", "USB"],
      ["PKTUSB", "USB data"],
      ["LSB", "LSB"],
      ["PKTLSB", "LSB data"],
      ["FM", "FM"],
      ["PKTFM", "FM data"],
    ]);
    const row = mode.element.closest(".field");
    expect(row?.previousElementSibling?.previousElementSibling?.classList.contains("rigslot")).toBe(true);
    expect(row?.querySelector(".btn")).toBeNull();
    const info = row?.querySelector(".info-toggle");
    expect(info?.getAttribute("aria-label")).toBe("About Mode");
    expect(info?.hasAttribute("title")).toBe(false);
    const keying = wrapper.find("#set-radio-3-keying").element;
    expect(mode.element.compareDocumentPosition(keying) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    await mode.setValue("PKTUSB");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/3/rig_mode": "PKTUSB" } });
    const plain = await controlled({ "radio/3/rig": "flrig" });
    expect(plain.wrapper.find("#set-radio-3-rig_mode").exists()).toBe(false);
    expect(plain.wrapper.text()).not.toContain("Leave as it is");
  });

  it("for the operator's rigctld has an Address row, empty for the program's own, sent when left or on Enter", async () => {
    const { wrapper, daemon } = await controlled({ "radio/3/rig": "rigctld" });
    const address = wrapper.find<HTMLInputElement>("#set-radio-3-rig-address");
    expect(address.attributes("placeholder")).toBe("localhost:4532");
    expect(address.element.value).toBe("");
    expect(address.element.closest(".field")?.querySelector("label")?.textContent).toBe("Address");
    expect([...wrapper.find<HTMLSelectElement>("#set-radio-3-keying").element.options].map((o) => o.value).at(-1)).toBe(
      "rig",
    );
    await address.setValue("192.168.1.5:4532");
    await address.trigger("keydown.enter");
    expect(daemon.send).toHaveBeenCalledWith({
      cmd: "set_config",
      values: { "radio/3/rig": "rigctld:192.168.1.5:4532" },
    });
  });

  it("shows the usual address of the program chosen, and takes that address typed as the program's own", async () => {
    const { wrapper, daemon } = await controlled({ "radio/3/rig": "flrig" });
    const address = wrapper.find<HTMLInputElement>("#set-radio-3-rig-address");
    expect(address.attributes("placeholder")).toBe("localhost:12345");
    await wrapper.find("#set-radio-3-rig").setValue("rigctld");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/3/rig": "rigctld" } });
    expect(wrapper.find("#set-radio-3-rig-address").attributes("placeholder")).toBe("localhost:4532");
    const calls = vi.mocked(daemon.send).mock.calls.length;
    await wrapper.find("#set-radio-3-rig-address").setValue("localhost:4532");
    await wrapper.find("#set-radio-3-rig-address").trigger("keydown.enter");
    expect(vi.mocked(daemon.send).mock.calls.length, "the usual address is the program's own").toBe(calls);
  });

  it("puts the daemon's refusal of the address under the Address, not under Radio control", async () => {
    const { wrapper, daemon } = await controlled({ "radio/3/rig": "flrig" });
    const address = wrapper.find<HTMLInputElement>("#set-radio-3-rig-address");
    await address.setValue("no such place");
    await address.trigger("keydown.enter");
    await tell(daemon, {
      lastError: toastOf("set_config: radio/3/rig: 'no such place' is not host:port", "setting.not_hostport", {
        value: "no such place",
      }),
    });
    const field = wrapper.find("#set-radio-3-rig-address").element.closest(".field");
    expect(field?.classList.contains("invalid")).toBe(true);
    expect(field?.querySelector(".field-error"), "a wrong address only marks its field").toBeNull();
    expect(wrapper.find("#set-radio-3-rig").element.closest(".field")?.querySelector(".field-error")).toBeNull();
  });

  it("says why its modem waits, and has the (i) of its keying, Tune and transmit level, in words of any modem: never Mercury's, the ALC or a steady tone", () => {
    const waiting = (reason: ModemState["reason"]) =>
      rowStatus(
        radioRow(3, "direwolf", { state: "waiting", modem: soundCardModem({ state: "waiting", reason }) }),
        Date.now(),
      );
    const lines = (["not_installed", "network", "not_started", "sound_card", "keying"] as const).map(waiting);
    expect(lines).toEqual([
      "This installation does not carry this radio's modem",
      "Not run: the modem would be open to the network",
      "The modem could not be started",
      "Sound card could not be opened: choose another",
      "Keying device could not be opened: choose another way of keying",
    ]);
    const tips = [t("settings.keying.tip1"), t("settings.tune.tip1"), t("settings.txlevel.tip1")];
    for (const words of [...lines, ...tips]) expect(words).not.toMatch(/Mercury|ALC|steady/);
  });

  it("says the same in every language of the page: no Mercury, no ALC, no steady tone in any of them", () => {
    // The steady tone as written in each language.
    const STEADY: Record<string, RegExp> = {
      en: /steady/i,
      de: /Dauerton/i,
      es: /continuo/i,
      fi: /tasainen/i,
      fr: /continue/i,
      it: /continuo/i,
      ja: /連続/,
      nl: /vaste toon/i,
      "pt-BR": /contínuo/i,
    };
    const said = (code: string) => {
      setLocale(code);
      const lines = (["not_installed", "network", "not_started", "sound_card", "keying"] as const).map((reason) =>
        rowStatus(
          radioRow(3, "direwolf", { state: "waiting", modem: soundCardModem({ state: "waiting", reason }) }),
          Date.now(),
        ),
      );
      return [...lines, t("settings.keying.tip1"), t("settings.tune.tip1"), t("settings.txlevel.tip1")];
    };
    try {
      const wrong = LOCALES.flatMap(({ code }) =>
        said(code)
          .filter((words) => /Mercury|ALC/.test(words) || (STEADY[code]?.test(words) ?? true))
          .map((words) => `${code}: ${words}`),
      );
      expect(wrong).toEqual([]);
    } finally {
      setLocale("en");
    }
  });
});

describe("a Sound card radio's sound on a computer with a sound server", () => {
  const AIOC = "plughw:CARD=AIOC,DEV=0";
  const server: PortsMessage = {
    ...ports,
    sound_cards: [
      ...ports.sound_cards,
      soundCard("pulse:DEVICE=Radio_remap", "Radio", { capture: false }),
      soundCard("pulse:DEVICE=quad_in", "Rubix44", { playback: false }),
      soundCard("pulse:DEVICE=quad_in,CHANNEL=front-left", "Rubix44", { playback: false, channel: 1 }),
      soundCard("pulse:DEVICE=codec_in", "Rubix44", { playback: false }),
    ],
  };

  function mounted3(values: Record<string, string>) {
    const config = configValues({});
    const daemon = fakeDaemon({
      config: {
        ...config,
        radio_values: { ...config.radio_values, ...OWN, ...values },
        radio_defaults: { ...config.radio_defaults, ...OWN },
      },
      radios: radios(),
      ports: server,
      portsByRadio: new Map([[3, server]]),
      status: status({ unheard_radio: 1 }),
    });
    const wrapper = mount(SettingsForm, {
      props: { scope: "settings" },
      global: withDaemon(daemon),
      attachTo: document.body,
    });
    const sets = () =>
      daemon.send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);
    return { wrapper, sets };
  }
  const options = (wrapper: ReturnType<typeof mount>, id: string) =>
    [...wrapper.find<HTMLSelectElement>(id).element.options].map((o) => [o.value, o.text]);

  it("chooses what it records from and what it plays to apart, each device by the name the operator gave it", async () => {
    const { wrapper } = mounted3({});
    mounted = wrapper;
    await flushPromises();
    expect(wrapper.find("#set-radio-3-sound_card").exists()).toBe(false);
    expect(options(wrapper, "#set-radio-3-sound_card-capture")).toEqual([
      [AIOC, "All-In-One-Cable"],
      ["pulse:DEVICE=quad_in", "Rubix44"],
      ["pulse:DEVICE=quad_in,CHANNEL=front-left", "Rubix44, channel 1"],
      ["pulse:DEVICE=codec_in", "Rubix44 (2)"],
    ]);
    expect(options(wrapper, "#set-radio-3-sound_card-playback")).toEqual([
      [AIOC, "All-In-One-Cable"],
      ["pulse:DEVICE=Radio_remap", "Radio"],
    ]);
    const labels = wrapper.findAll("label").map((l) => l.text());
    expect(labels).toContain(t("settings.sound_card.capture"));
    expect(labels).toContain(t("settings.sound_card.playback"));
    expect(wrapper.find<HTMLSelectElement>("#set-radio-3-sound_card-capture").element.value).toBe(AIOC);
    expect(wrapper.find<HTMLSelectElement>("#set-radio-3-sound_card-playback").element.value).toBe(AIOC);
    // the row's (i) and Refresh once, not twice
    expect(
      wrapper
        .findAll(".field")
        .filter((f) => f.find("#set-radio-3-sound_card-playback").exists())[0]
        ?.find(".infotip")
        .exists(),
    ).toBe(false);
  });

  it("has Refresh in the first field's row alone, and no room of a second field is left over", async () => {
    const { wrapper } = mounted3({});
    mounted = wrapper;
    await flushPromises();
    const row = (half: string) =>
      wrapper.findAll(".field").find((f) => f.find(`#set-radio-3-sound_card-${half}`).exists());
    expect(row("capture")?.find("button.btn").exists()).toBe(true);
    expect(row("playback")?.find(".btn").exists()).toBe(false);
    expect(wrapper.find(".field.soundroom").exists()).toBe(false);
  });

  it("stores the two as one setting, the device recorded from first", async () => {
    const { wrapper, sets } = mounted3({});
    mounted = wrapper;
    await flushPromises();
    await wrapper.find("#set-radio-3-sound_card-playback").setValue("pulse:DEVICE=Radio_remap");
    await flushPromises();
    expect(sets()).toContainEqual({ "radio/3/sound_card": `${AIOC}|pulse:DEVICE=Radio_remap` });
  });

  it("shows a stored pair in its two fields and a device that is gone as not found, never by its technical name", async () => {
    const { wrapper } = mounted3({
      "radio/3/sound_card": "pulse:DEVICE=quad_in,CHANNEL=front-left|pulse:DEVICE=Radio_gone",
    });
    mounted = wrapper;
    await flushPromises();
    expect(wrapper.find<HTMLSelectElement>("#set-radio-3-sound_card-capture").element.value).toBe(
      "pulse:DEVICE=quad_in,CHANNEL=front-left",
    );
    const playback = wrapper.find<HTMLSelectElement>("#set-radio-3-sound_card-playback").element;
    expect(playback.value).toBe("pulse:DEVICE=Radio_gone");
    expect(playback.options[playback.selectedIndex]?.text).toBe(t("settings.sound_card.gone"));
    expect(t("settings.sound_card.gone")).toBe("Not found");
  });
});
