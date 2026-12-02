// The Radio group of the Settings tab and the Repeating tab's Digipeater group with any number of radios: a box
// per radio with its Enable, Name and Remove (while the station has several), status and, behind
// the arrow, its type and fields, each sent by its radio's id; Add radio right after the last
// box; one Digipeater Enable per radio that may repeat. A station of six radios with the page
// set for a phone (375 px), and a station with radio 1 alone.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import DigipeaterPane from "@/components/DigipeaterPane.vue";
import SettingsForm from "@/components/SettingsForm.vue";
import type { Scope } from "@/lib/settings";
import { refusedAtField } from "@/lib/settinglinks";
import { useFindRadio } from "@/composables/useFindRadio";
import { setLocale } from "@/i18n";
import type { PortsMessage, RadioRow, RadioSearchMessage } from "@/protocol/protocol";
import { shallowRef } from "vue";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import { configValues, lineStats, portRow, radioRow, radiosTopic, soundCard, status, toastOf } from "@/test/fixtures";
import { t } from "@/i18n";

const STYLES = join(dirname(fileURLToPath(import.meta.url)), "..", "styles", "settings.css");

const ports: PortsMessage = {
  type: "ports",
  sound_cards: [],
  keying: "",
  search: true,
  find: true,
  ports: [portRow("/dev/ttyUSB0", "FT232R USB UART")],
  radio: null,
};

/** The six radios: FM (1), HF (2), a KISS TNC called Mobile (3), a Dummy HF radio called 20 m (4),
 * a KISS TNC over TCP (5) and a Mercury modem whose name is eight wide letters (6). */
function sixRadios(extra: Partial<Record<number, Partial<RadioRow>>> = {}): Map<string, RadioRow> {
  return radiosTopic(
    radioRow(1, "kenwood-tnc2", extra[1]),
    radioRow(2, "mercury", { number: 1, ...extra[2] }),
    radioRow(3, "kiss", { name: "Mobile", number: 2, ...extra[3] }),
    radioRow(4, "dummy-hf", { name: "20 m", number: 2, ...extra[4] }),
    radioRow(5, "kiss-tcp", { number: 3, ...extra[5] }),
    radioRow(6, "mercury", { name: "WWWWWWWW", number: 3, ...extra[6] }),
  );
}

/** The settings of a station of six radios, each radio's own in `radio_values`. */
function sixSettings(values: Record<string, string> = {}, more: Record<string, string> = {}) {
  const config = configValues(values);
  const own = {
    "radio/2/beacon": "true",
    "radio/2/sound_card": "plughw:1,0",
    "radio/2/keying": "vox",
    "radio/2/tx_gain_db": "0",
    "radio/3/port": "/dev/ttyACM0",
    "radio/3/baud": "",
    "radio/3/beacon": "true",
    "radio/3/path": "",
    "radio/3/digipeat": "off",
    "radio/4/beacon": "true",
    "radio/5/port": "",
    "radio/5/tcp_host": "192.168.1.5",
    "radio/5/tcp_port": "8001",
    "radio/5/beacon": "true",
    "radio/5/path": "",
    "radio/5/digipeat": "fillin",
    "radio/6/sound_card": "plughw:2,0",
    "radio/6/keying": "vox",
    "radio/6/tx_gain_db": "-3",
    "radio/6/beacon": "true",
    ...more,
  };
  return {
    ...config,
    radio_values: { ...config.radio_values, ...own },
    radio_defaults: { ...config.radio_defaults, ...own, "radio/3/baud": "9600" },
  };
}

function make(more: Given = {}, values: Record<string, string> = {}, scope: Scope = "settings") {
  const daemon = fakeDaemon({
    config: sixSettings(values),
    radios: sixRadios(),
    ports,
    status: status({ unheard_radio: 1 }),
    ...more,
  });
  const wrapper = mount(SettingsForm, {
    props: { scope },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  const group = () => {
    const found = wrapper.findAll("form > fieldset").find((f) => f.find("legend").text() === "Radio");
    if (!found) throw new Error("no Radio group");
    return found;
  };
  const box = (legend: string) => {
    const found = group()
      .findAll("fieldset.subbox")
      .find((f) => f.find("legend").text() === legend);
    if (!found) throw new Error(`no box ${legend}`);
    return found;
  };
  return { wrapper, daemon, send: daemon.send, group, box };
}

const LEGENDS = ["Packet radio", "Mercury radio", "Mobile", "20 m", "Packet radio 3", "WWWWWWWW"];

beforeEach(() => {
  Object.defineProperty(window, "innerWidth", { configurable: true, value: 375 });
  document.documentElement.classList.add("size-phone");
});
afterEach(() => {
  document.body.innerHTML = "";
  document.documentElement.classList.remove("size-phone");
  localStorage.clear();
});

describe("the Radio group of a station of six radios", () => {
  it("has a box for each radio in the daemon's order, then Add radio, and no radio of the station chosen above the others", () => {
    const { group } = make();
    const rows = [...group().element.querySelector(".group-body")!.children];
    expect(rows[0]?.matches("fieldset.subbox")).toBe(true);
    expect(
      rows
        .slice(0, -1)
        .map((row) => (row.matches("fieldset.subbox") ? row.querySelector("legend")?.textContent : "")?.trim()),
    ).toEqual(LEGENDS);
    expect(rows.at(-1)?.querySelector("label")?.textContent).toBe("Add radio");
    expect(rows.at(-2)?.matches("fieldset.subbox")).toBe(true);
  });

  it("has in each box its Enable first, then its Name with Remove, then its type, its Path and its status, and the Name's placeholder is what the radio is called without one", () => {
    const { box } = make();
    for (const [legend, id, placeholder] of [
      ["Packet radio", 1, "Packet"],
      ["Mobile", 3, "Packet 2"],
      ["20 m", 4, "Mercury 2"],
      ["Packet radio 3", 5, "Packet 3"],
      ["WWWWWWWW", 6, "Mercury 3"],
    ] as const) {
      const fields = box(legend).findAll(".box-body > .field");
      expect(fields[0]?.find("label").text(), legend).toBe("Enable");
      expect(fields[0]?.find("input").attributes("type"), legend).toBe("checkbox");
      expect(fields[1]?.find("label").text(), legend).toBe("Name");
      const name = box(legend).find<HTMLInputElement>(`#set-radio-${id}-name`);
      expect(name.attributes("placeholder"), legend).toBe(placeholder);
      expect(box(legend).find(`#set-radio-${id}-remove`).text(), legend).toContain("Remove");
      expect(fields[2]?.find("label").text(), legend).toBe("Radio type");
      expect(fields[3]?.find("label").text(), legend).toBe("Path");
      expect(fields[3]?.find(`#set-radio-${id}-path`).exists(), legend).toBe(true);
      expect(fields[3]?.element.nextElementSibling?.matches(".radiostatus"), legend).toBe(true);
    }
    expect(box("WWWWWWWW").find<HTMLInputElement>("#set-radio-6-name").element.value).toBe("WWWWWWWW");
  });

  it("folds each box by its own arrow, kept in this browser by the radio's id, radio 1's as every other", async () => {
    const { box } = make();
    await box("Mobile").find("legend button.groupfold").trigger("click");
    expect(localStorage.getItem("NeoAPRS.settings.fold.radio-3")).toBe("folded");
    expect(box("Mobile").find(".box-body").attributes("style")).toContain("display: none");
    expect(box("Packet radio 3").find(".box-body").attributes("style") ?? "").not.toContain("display: none");
    await box("Packet radio").find("legend button.groupfold").trigger("click");
    expect(localStorage.getItem("NeoAPRS.settings.fold.radio-1")).toBe("folded");
  });

  it("gives every element of every box an id of its own, the radios' own carrying the radio's id", () => {
    const { group } = make();
    const ids = group()
      .findAll("[id]")
      .map((e) => e.attributes("id") ?? "");
    expect(ids.filter((id, i) => ids.indexOf(id) !== i)).toEqual([]);
    for (const id of [
      "set-radio-3-enabled",
      "set-radio-3-type",
      "set-radio-3-port",
      "set-radio-3-baud",
      "set-radio-3-find",
      "settings-box-radio-3",
    ])
      expect(ids, id).toContain(id);
    for (const id of [
      "set-radio-5-tcp_host",
      "set-radio-5-tcp_port",
      "set-radio-6-sound_card",
      "set-radio-6-keying",
      "set-radio-6-tune",
      "set-radio-6-txlevel-up",
    ])
      expect(ids, id).toContain(id);
    expect(ids).not.toContain("set-radio-5-port"); // (a TNC over TCP has its host and port, not a serial port)
    expect(ids).not.toContain("set-radio-4-tune"); // (the Dummy HF radio has no modem to tune)
  });

  it("has the rules of settings.css that give Remove and Add the one slot after their field, and never cut a legend", () => {
    const css = readFileSync(STYLES, "utf-8");
    expect(css).toMatch(/\.field-control > \.input ~ \.btn \{\s*flex: 0 0 var\(--slot-w\);/);
    expect(css).not.toMatch(/\.subbox legend[^{]*\{[^}]*(text-overflow|white-space: nowrap|overflow: hidden)/);
    const { box } = make();
    expect(box("WWWWWWWW").find("legend").text()).toBe("WWWWWWWW");
    expect(box("WWWWWWWW").find(".radioname").exists()).toBe(true);
  });
});

describe("a radio other than those of before, in its box", () => {
  it("sends its Enable, its type and its name by radio_change with its id, and its fields by set_config under its own keys", async () => {
    const { box, send } = make();
    const type = box("Mobile").find<HTMLSelectElement>("#set-radio-3-type");
    expect([...type.element.options].map((o) => o.value)).toEqual([
      "direwolf",
      "direwolf-300",
      "kiss",
      "kenwood-d710",
      "kenwood-tnc2",
      "kantronics",
      "kiss-tcp",
      "tnc-text",
      "dummy",
    ]);
    expect(type.element.value).toBe("kiss");
    await type.setValue("kantronics");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, type: "kantronics" });
    const speed = box("Mobile").find<HTMLInputElement>("#set-radio-3-baud");
    expect(speed.attributes("placeholder")).toBe("9600");
    await speed.setValue("19200");
    await speed.trigger("keydown", { key: "Enter" });
    expect(send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/3/baud": "19200" } });
    const name = box("Mobile").find<HTMLInputElement>("#set-radio-3-name");
    await name.setValue("Car");
    await name.trigger("keydown", { key: "Enter" });
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, name: "Car" });
    await box("Mobile").find("#set-radio-3-enabled").setValue(false);
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, enabled: false });
    expect(box("Mobile").find(".radiostatus").exists()).toBe(false);
    expect(box("Mobile").find("details.radiosetup").exists()).toBe(false);
  });

  it("checks a radio's own number as the same field of before is checked, and sends the host and the port of a TNC over TCP together", async () => {
    const { box, send } = make();
    const speed = box("Mobile").find<HTMLInputElement>("#set-radio-3-baud");
    await speed.setValue("12");
    await speed.trigger("keydown", { key: "Enter" });
    expect(box("Mobile").find("#set-radio-3-baud-error").text()).toBe("300 to 921600");
    send.mockClear();
    const host = box("Packet radio 3").find<HTMLInputElement>("#set-radio-5-tcp_host");
    await host.setValue("192.168.1.6");
    await host.trigger("blur", { relatedTarget: box("Packet radio 3").find("#set-radio-5-tcp_port").element });
    expect(send).not.toHaveBeenCalled(); // (focus went to the other of the pair)
    await host.trigger("keydown", { key: "Enter" });
    expect(send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/5/tcp_host": "192.168.1.6" } });
  });

  it("says the daemon's refusal of a change of the radio under the field it was about, and in no toast", async () => {
    const { box, daemon } = make();
    const name = box("Mobile").find<HTMLInputElement>("#set-radio-3-name");
    await name.setValue("Car");
    await name.trigger("keydown", { key: "Enter" });
    await tell(daemon, {
      lastError: toastOf("radio_change: the name 'Car' is another radio's already", "radio.name_taken", {
        name: "Car",
        radio: 3,
      }),
    });
    expect(box("Mobile").find("#set-radio-3-name-error").text()).toBe(
      "the name 'Car' is another radio's already: give this one another",
    );
    expect(refusedAtField(daemon.lastError.value)).toBe(true);
  });

  it("puts a refusal under the box that asked last, not under every box with a change on its way", async () => {
    const { box, daemon } = make();
    for (const [legend, id, text] of [
      ["Mobile", 3, "Car"],
      ["Packet radio 3", 5, "Bike"],
    ] as const) {
      const name = box(legend).find<HTMLInputElement>(`#set-radio-${id}-name`);
      await name.setValue(text);
      await name.trigger("keydown", { key: "Enter" });
    }
    await tell(daemon, {
      lastError: toastOf("radio_change: the name 'Bike' is another radio's already", "radio.name_taken", {
        name: "Bike",
        radio: 4,
      }),
    });
    expect(box("Packet radio 3").find("#set-radio-5-name-error").text()).toBe(
      "the name 'Bike' is another radio's already: give this one another",
    );
    expect(box("Mobile").find("#set-radio-3-name-error").exists()).toBe(false);
  });

  it("refuses itself a name another radio is called by, its name or its label, in the daemon's words, and sends nothing", async () => {
    const { box, send } = make();
    const name = box("Mobile").find<HTMLInputElement>("#set-radio-3-name");
    for (const text of ["Packet", "packet 3", "20 M", "mercury"]) {
      await name.setValue(text);
      await name.trigger("keydown", { key: "Enter" });
      expect(box("Mobile").find("#set-radio-3-name-error").text(), text).toBe(
        `the name '${text}' is another radio's already: give this one another`,
      );
    }
    for (const text of ["Packet 2", "LoRa 2", "LoRa"]) {
      await name.setValue(text);
      await name.trigger("keydown", { key: "Enter" });
      expect(box("Mobile").find("#set-radio-3-name-error").text(), text).toBe(
        `the name '${text}' is how a radio without a name of its own is called: give this one another`,
      );
    }
    expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "radio_change" }));
    await name.setValue("Shack");
    await name.trigger("keydown", { key: "Enter" });
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, name: "Shack" });
  });

  it("refuses a name in the form of a label in every language of the page by the same words, the kinds' (Packet, Mercury, LoRa), and takes the name of a band, which is no kind's word", async () => {
    const { wrapper, send } = make();
    setLocale("de");
    try {
      const name = wrapper.find<HTMLInputElement>("#set-radio-3-name");
      for (const text of ["Mercury", "LoRa 4"]) {
        await name.setValue(text);
        await name.trigger("keydown", { key: "Enter" });
        expect(wrapper.find("#set-radio-3-name-error").text(), text).toContain(text);
      }
      expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "radio_change" }));
      for (const text of ["KW", "HF 2"]) {
        await name.setValue(text);
        await name.trigger("keydown", { key: "Enter" });
        expect(wrapper.find("#set-radio-3-name-error").exists(), text).toBe(false);
        expect(send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, name: text });
      }
    } finally {
      setLocale("en");
    }
  });

  it("keeps the type chosen while its row changes for anything else, and says the refusal that comes after under the type", async () => {
    const { box, daemon } = make();
    const type = () => box("Mobile").find<HTMLSelectElement>("#set-radio-3-type");
    await type().setValue("kiss-tcp");
    expect(box("Mobile").find("#set-radio-3-tcp_host").exists()).toBe(true);
    await tell(daemon, { radios: sixRadios({ 3: { state: "connecting" } }) });
    expect(type().element.value).toBe("kiss-tcp");
    expect(box("Mobile").find("#set-radio-3-tcp_host").exists()).toBe(true);
    await tell(daemon, {
      lastError: toastOf("radio_change: that device is in use by Mercury", "radio.resource_held", {
        resource: "serial",
        holder: "Mercury",
      }),
    });
    expect(box("Mobile").find("#set-radio-3-type-error").text()).not.toBe("");
    expect(refusedAtField(daemon.lastError.value)).toBe(true);
    expect(type().element.value).toBe("kiss"); // (refused: the daemon's again)
  });

  it("shows the daemon's type again once its row says the type asked", async () => {
    const { box, daemon } = make();
    await box("Mobile").find<HTMLSelectElement>("#set-radio-3-type").setValue("kantronics");
    await tell(daemon, { radios: sixRadios({ 3: { type: "kantronics" } }) });
    await tell(daemon, { radios: sixRadios({ 3: { type: "kiss" } }) });
    expect(box("Mobile").find<HTMLSelectElement>("#set-radio-3-type").element.value).toBe("kiss");
  });

  it("opens its box for a refusal of a change of it", async () => {
    localStorage.setItem("NeoAPRS.settings.fold.radio-3", "folded");
    const { box, daemon } = make();
    expect(box("Mobile").find(".box-body").attributes("style")).toContain("display: none");
    await box("Mobile").find<HTMLSelectElement>("#set-radio-3-type").setValue("kantronics");
    await tell(daemon, {
      lastError: toastOf("radio_change: the radio could not be stored; nothing changed", "setting.not_stored"),
    });
    expect(box("Mobile").find(".box-body").attributes("style") ?? "").not.toContain("display: none");
  });

  it("checks a name of more than eight letters itself, with the daemon's words, and puts the name back with Esc", async () => {
    const { box, send } = make();
    const name = box("Mobile").find<HTMLInputElement>("#set-radio-3-name");
    await name.setValue("Mobile123");
    await name.trigger("keydown", { key: "Enter" });
    expect(box("Mobile").find("#set-radio-3-name-error").text()).toBe(
      "the name 'Mobile123' cannot be a radio's: a name is at most 8 printable ASCII characters (letters, digits and the signs of the keyboard)",
    );
    expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "radio_change" }));
    await name.trigger("keydown", { key: "Escape" });
    expect(name.element.value).toBe("Mobile");
    expect(box("Mobile").find("#set-radio-3-name-error").exists()).toBe(false);
  });

  it("is removed by Remove pressed twice, in the room of the longer word", async () => {
    const { box, send } = make();
    const remove = box("Mobile").find("#set-radio-3-remove");
    expect(remove.findAll(".twowords > span").map((s) => s.text())).toEqual(["Remove", "Really remove?"]);
    await remove.trigger("click");
    expect(send).not.toHaveBeenCalledWith({ cmd: "radio_remove", radio: 3 });
    expect(remove.find(".twowords > span:not(.twowords-off)").text()).toBe("Really remove?");
    await remove.trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_remove", radio: 3 });
  });

  it("asks for its own ports, finds itself, and tunes and keys its own modem", async () => {
    const searches = shallowRef<RadioSearchMessage | null>(null);
    const daemon = fakeDaemon({
      config: sixSettings(),
      radios: sixRadios(),
      ports,
      status: status({ unheard_radio: 1 }),
    });
    const find = useFindRadio(
      searches,
      daemon.lastError,
      shallowRef("open"),
      daemon.send,
      daemon.settings,
      daemon.config,
      daemon.say,
    );
    const wrapper = mount(SettingsForm, {
      props: { scope: "settings" },
      global: withDaemon({ ...daemon, findRadio: find }),
      attachTo: document.body,
    });
    await wrapper.find("#set-radio-6-txlevel-up").trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/6/tx_gain_db": "-2" } });
    await tell(daemon, { config: sixSettings({}, { "radio/6/tx_gain_db": "-2" }) });
    const refresh = wrapper
      .findAll("button")
      .find((b) => b.text() === "Refresh" && b.element.closest(".field")?.querySelector("#set-radio-3-port"));
    await refresh?.trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "list_ports", radio: 3 });
    await wrapper.find("#set-radio-3-find").trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "find_radio", radio: 3 });
    expect(find.text.value).toBe("Mobile: Looking for the radio…");
    expect(wrapper.find<HTMLButtonElement>("#set-radio-1-find").element.disabled).toBe(true);
    searches.value = {
      type: "radio_search",
      state: "found",
      port: "/dev/ttyUSB0",
      baud: 9600,
      profile: "kiss",
      number: 0,
      total: 0,
      radio: 3,
      radio_type: "kiss",
    };
    await flushPromises();
    expect(daemon.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "radio/3/port": "/dev/ttyUSB0", "radio/3/baud": "9600" },
    });
    await wrapper.find("#set-radio-6-tune").trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "radio_tune", radio: 6, on: true });
    await wrapper.find("#set-radio-6-keying-test").trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "radio_key_test", radio: 6 });
  });

  it("shows its line from its row: connected with its last packet, not connected in the coded problem's words, the Dummy's muted line", () => {
    const { box } = make({
      radios: sixRadios({
        5: { state: "waiting", problem: { code: "radio.not_connected", params: { name: "Packet 3" } } },
        4: { state: "connected", dummy: true },
      }),
    });
    expect(box("Mobile").find(".tncstatus").text()).toBe("Last packet 30 s ago");
    expect(box("Mobile").find<HTMLDetailsElement>("details.radiosetup").element.open).toBe(false);
    expect(box("Packet radio 3").find(".tncstatus").text()).toBe("Not connected");
    expect(box("Packet radio 3").find<HTMLDetailsElement>("details.radiosetup").element.open).toBe(true);
    expect(box("20 m").find(".statetext").text()).toBe("Dummy");
    expect(box("20 m").find(".tncstatus").text()).toBe(
      "Dummy Mercury radio: made-up distant stations, your frames on the speakers, nothing goes on the air",
    );
  });
});

describe("a radio that is off, removed or the only one on", () => {
  it("is, while it is off, its Enable and its Name with Remove, and no status; ticking it sends its Enable", async () => {
    const { box, send } = make({ radios: sixRadios({ 3: { enabled: false, state: "stopped" } }) });
    expect(box("Mobile").find(".radiostatus").exists()).toBe(false);
    expect(box("Mobile").find("details.radiosetup").exists()).toBe(false);
    expect(box("Mobile").find("#set-radio-3-name").exists()).toBe(true);
    expect(box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.checked).toBe(false);
    await box("Mobile").find("#set-radio-3-enabled").setValue(true);
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, enabled: true });
  });

  it("turns the Remove of the last radio on off as soon as the other is unticked, before the daemon tells it", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { box } = make({ radios: sixRadios({ 2: off, 4: off, 5: off, 6: off }) });
    expect(box("Mobile").find<HTMLButtonElement>("#set-radio-3-remove").element.disabled).toBe(false);
    await box("Packet radio").find("#set-radio-1-enabled").setValue(false);
    expect(box("Mobile").find<HTMLButtonElement>("#set-radio-3-remove").element.disabled).toBe(true);
    expect(box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.disabled).toBe(true);
  });

  it("has no box once it is removed, and the others keep theirs", () => {
    const { group } = make({ radios: sixRadios({ 6: { removed: true, enabled: false, state: "stopped" } }) });
    expect(
      group()
        .findAll("fieldset.subbox:not(.pskbox) > legend")
        .map((l) => l.text()),
    ).toEqual(LEGENDS.slice(0, 5));
  });

  it("greys the Enable of the only radio on and turns its Remove off, and every box keeps its Name", () => {
    // Name and Remove stay outside the status fold, so that a radio that is off can be renamed and
    // removed
    const off = { enabled: false, state: "stopped" } as const;
    const { group, box } = make({ radios: sixRadios({ 2: off, 3: off, 4: off, 5: off, 6: off }) });
    expect(group().find<HTMLInputElement>("#set-radio-3-name").exists()).toBe(true);
    expect(group().find<HTMLButtonElement>("#set-radio-3-remove").element.disabled).toBe(false);
    expect(group().find<HTMLButtonElement>("#set-radio-1-remove").element.disabled).toBe(true);
    expect(box("Packet radio").find<HTMLInputElement>("#set-radio-1-enabled").element.disabled).toBe(true);
    expect(box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.disabled).toBe(false);
  });

  it("turns the other's Enable and Remove off at once when one of two radios other than those of before is unticked", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { box } = make({ radios: sixRadios({ 1: off, 2: off, 4: off, 6: off }) });
    expect(box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.disabled).toBe(false);
    await box("Packet radio 3").find("#set-radio-5-enabled").setValue(false);
    expect(box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.disabled).toBe(true);
    expect(box("Mobile").find<HTMLButtonElement>("#set-radio-3-remove").element.disabled).toBe(true);
  });

  it("asks for the sound cards of a Mercury radio other than radio 2 when it is ticked", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { daemon } = make({ radios: sixRadios({ 6: off }) });
    expect(daemon.send).not.toHaveBeenCalledWith({ cmd: "list_ports", radio: 6 });
    await tell(daemon, { radios: sixRadios() });
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "list_ports", radio: 6 });
    expect(daemon.send).not.toHaveBeenCalledWith({ cmd: "list_ports", radio: 4 });
  });

  it("stores no sound card from another radio's answer, never the same refused proposal again, and keeps its cards when a packet radio's ports come", async () => {
    const CODEC = "plughw:CARD=CODEC,DEV=0";
    const forRadio = (radio: number, cards: ReturnType<typeof soundCard>[], keying = "vox"): PortsMessage => ({
      ...ports,
      radio,
      keying,
      sound_cards: cards,
    });
    const sets = (send: ReturnType<typeof make>["send"]) =>
      send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);
    // radio 2 holds the one card; radio 6 has none: radio 2's answer proposes radio 2's own card,
    // which is no proposal for radio 6
    const second = forRadio(2, [soundCard(CODEC, "USB Audio CODEC", { pick: true, held_by: 2 })]);
    const a = make({ ports: second }, {});
    await tell(a.daemon, { config: sixSettings({}, { "radio/6/sound_card": "", "radio/6/keying": "" }) });
    await flushPromises();
    expect(sets(a.send)).toEqual([]);
    expect(
      [...a.box("WWWWWWWW").find<HTMLSelectElement>("#set-radio-6-sound_card").element.options].map((o) => o.value),
    ).toEqual([]);
    a.wrapper.unmount();
    // radio 6's own answer proposes a card the daemon then refuses (another radio took it
    // meanwhile): stored once, not again on every refusal
    const sixth = forRadio(6, [soundCard(CODEC, "USB Audio CODEC", { pick: true })]);
    const byRadio = new Map([[6, sixth]]);
    const b = make({
      ports: sixth,
      portsByRadio: byRadio,
      config: sixSettings({}, { "radio/6/sound_card": "", "radio/6/keying": "" }),
    });
    await flushPromises();
    expect(sets(b.send)).toEqual([{ "radio/6/sound_card": CODEC }]);
    for (let i = 0; i < 3; i++) {
      await tell(b.daemon, {
        lastError: toastOf(
          `set_config: radio/6/sound_card: the device is in use by radio Mobile: choose another`,
          "radio.resource_held",
          { resource: "sound_card", holder: "Mobile", held_by: 3 },
          i + 1,
        ),
      });
      await flushPromises();
    }
    expect(sets(b.send)).toEqual([{ "radio/6/sound_card": CODEC }]);
    expect(b.box("WWWWWWWW").find("#set-radio-6-sound_card-error").text()).toContain("in use by radio Mobile");
    // a new answer for radio 6 (Refresh) may propose again
    await tell(b.daemon, {
      portsByRadio: new Map([[6, forRadio(6, [soundCard("plughw:CARD=B,DEV=0", "B", { pick: true })])]]),
    });
    await flushPromises();
    expect(sets(b.send)).toEqual([{ "radio/6/sound_card": CODEC }, { "radio/6/sound_card": "plughw:CARD=B,DEV=0" }]);
    b.wrapper.unmount();
    // the ports of a packet radio (Refresh in its box) have no sound card: the HF box keeps its own
    const c = make({ ports: second, portsByRadio: new Map([[2, second]]) });
    await tell(c.daemon, {
      ports: forRadio(1, [], ""),
      portsByRadio: new Map([
        [2, second],
        [1, forRadio(1, [], "")],
      ]),
    });
    expect(
      [...c.box("Mercury radio").find<HTMLSelectElement>("#set-radio-2-sound_card").element.options].map(
        (o) => o.value,
      ),
    ).toContain(CODEC);
  });

  it("stores a refused proposal once while the setup guide's copy of the box is mounted beside the Settings tab's", async () => {
    const CODEC = "plughw:CARD=CODEC,DEV=0";
    const sixth: PortsMessage = {
      ...ports,
      radio: 6,
      keying: "vox",
      sound_cards: [soundCard(CODEC, "USB Audio CODEC", { pick: true })],
    };
    const sets = (send: ReturnType<typeof make>["send"]) =>
      send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);
    const b = make({
      ports: sixth,
      portsByRadio: new Map([[6, sixth]]),
      config: sixSettings({}, { "radio/6/sound_card": "", "radio/6/keying": "" }),
    });
    const other = mount(SettingsForm, {
      props: { scope: "settings" },
      global: withDaemon(b.daemon),
      attachTo: document.body,
    });
    await flushPromises();
    expect(sets(b.send)).toEqual([{ "radio/6/sound_card": CODEC }]);
    for (let i = 0; i < 3; i++) {
      await tell(b.daemon, {
        lastError: toastOf(
          `set_config: radio/6/sound_card: the device is in use by radio Mobile: choose another`,
          "radio.resource_held",
          { resource: "sound_card", holder: "Mobile", held_by: 3 },
          i + 1,
        ),
      });
      await flushPromises();
    }
    expect(sets(b.send)).toEqual([{ "radio/6/sound_card": CODEC }]);
    other.unmount();
  });

  it("shows the daemon's tick again when the tick could not be sent, or the connection was lost before its answer", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const alone = sixRadios({ 2: off, 3: off, 4: off, 5: off, 6: off });
    const ticked = (w: ReturnType<typeof make>) =>
      w.box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.checked;
    const onlyOne = (w: ReturnType<typeof make>) =>
      w.box("Packet radio").find<HTMLInputElement>("#set-radio-1-enabled").element.disabled;
    const unsent = make({ radios: alone, send: vi.fn(() => false) });
    await unsent.box("Mobile").find("#set-radio-3-enabled").setValue(true);
    expect(unsent.send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, enabled: true });
    expect([ticked(unsent), onlyOne(unsent)]).toEqual([false, true]);
    unsent.wrapper.unmount();
    const lost = make({ radios: alone });
    await lost.box("Mobile").find("#set-radio-3-enabled").setValue(true);
    expect([ticked(lost), onlyOne(lost)]).toEqual([true, false]);
    await tell(lost.daemon, { connection: "closed" });
    expect([ticked(lost), onlyOne(lost)]).toEqual([false, true]);
  });

  it("opens the folded Radio group for a complaint about a radio's field, not for one about a radio removed meanwhile", async () => {
    const { group, daemon } = make({ radios: sixRadios({ 6: { removed: true, enabled: false, state: "stopped" } }) });
    await group().find("button.groupfold").trigger("click");
    expect(group().classes()).toContain("folded");
    daemon.settings.errors["radio/6/sound_card"] = "radio 6 is removed";
    await flushPromises();
    expect(group().classes()).toContain("folded");
    daemon.settings.errors["radio/3/port"] = "that device is in use by Packet: choose another";
    await flushPromises();
    expect(group().classes()).not.toContain("folded");
  });

  it("greys the only radio on when it is not one of before", () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { box } = make({ radios: sixRadios({ 1: off, 2: off, 4: off, 5: off, 6: off }) });
    expect(box("Mobile").find<HTMLInputElement>("#set-radio-3-enabled").element.disabled).toBe(true);
    expect(box("Mobile").find(".field").attributes("title")).toBe("The station's only radio that is on");
  });
});

describe("Add radio", () => {
  it("offers every type from the one list in its groups, adds nothing when a type is chosen, adds it with Add, and is ready for the next", async () => {
    const { group, send } = make();
    const select = () => group().find<HTMLSelectElement>("#set-radio-add");
    const add = () => group().find<HTMLButtonElement>("#set-radio-add-button");
    expect([...select().element.options].map((o) => o.text)).toEqual([
      "Radio type",
      "Sound card, 1200 (VHF/UHF)",
      "Sound card, 300 (HF)",
      "KISS TNC",
      "TM-D710, TH-D72",
      "TH-D7, TM-D700, TNC-2",
      "Kantronics KPC-3+",
      "Direwolf",
      "Yaesu FTM, receive only",
      "Sound card",
      "Your own program",
      "Device on Wi-Fi",
      "Device on USB or Bluetooth",
      "iGate on USB (RX only)",
      "Dummy packet radio",
      "Dummy Mercury radio",
      "Dummy LoRa radio",
    ]);
    expect(
      select()
        .findAll("optgroup")
        .map((g) => g.attributes("label")),
    ).toEqual(["Packet (classic APRS)", "Mercury (DATAC3)", "LoRa", "Without a radio"]); // (the groups of the list: RadioAdd.test.ts)
    expect([add().text(), add().element.disabled]).toEqual(["Add", true]);
    for (const type of ["kiss", "kiss-tcp", "dummy-hf"]) await select().setValue(type);
    expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "radio_add" }));
    expect(add().element.disabled).toBe(false);
    await add().trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_add", type: "dummy-hf" });
    expect(send.mock.calls.filter(([command]) => command.cmd === "radio_add")).toHaveLength(1);
    expect([select().element.value, add().element.disabled]).toEqual(["", true]);
  });

  it("has the one (i) of the Radio type, of the one list", async () => {
    const { group } = make();
    const row = group().find("#set-radio-add").element.closest(".field")!;
    expect(row.querySelectorAll(".info-toggle")).toHaveLength(1);
    expect(row.querySelector(".info-toggle")?.getAttribute("aria-label")).toBe(t("settings.profile.tip_label"));
    (row.querySelector(".info-toggle") as HTMLElement).click();
    await flushPromises();
    expect([...row.querySelectorAll(".info-line")].map((l) => l.textContent)).toEqual([
      t("settings.profile.tip1"),
      t("settings.profile.tip2"),
    ]);
  });

  it("gives the Radio type of every box, Packet or Mercury, the same one (i) as Add radio's, of the whole list, with no file of the documents in it (plan section 6: one (i) for the one list)", async () => {
    const { group } = make();
    const tips: string[][] = [];
    for (const id of [
      "set-radio-1-type",
      "set-radio-2-type",
      "set-radio-3-type",
      "set-radio-4-type",
      "set-radio-6-type",
      "set-radio-add",
    ]) {
      const row = group().find(`#${id}`).element.closest(".field")!;
      const toggle = row.querySelector<HTMLElement>(".info-toggle")!;
      toggle.click();
      await flushPromises();
      tips.push([
        id,
        toggle.getAttribute("aria-label") ?? "",
        ...[...row.querySelectorAll(".info-line")].map((l) => l.textContent ?? ""),
      ]);
    }
    const one = [t("settings.profile.tip_label"), t("settings.profile.tip1"), t("settings.profile.tip2")];
    expect(tips.map(([, ...tip]) => tip)).toEqual(tips.map(() => one));
    expect(one.join(" ")).not.toMatch(/docs\/|\.md\b/);
    expect(one.join(" ")).toContain("Mercury");
  });

  it("leads to the box of the radio added once its row has come, once: it opens and its Enable takes the keyboard, and folded it opens again only for what a box opens for", async () => {
    const { daemon, box, wrapper } = make();
    localStorage.setItem("NeoAPRS.settings.fold.radio-7", "folded");
    await wrapper.find("#set-radio-add").setValue("dummy-hf");
    await wrapper.find("#set-radio-add-button").trigger("click");
    await tell(daemon, { radioAdded: { type: "radio_added", id: 7 } });
    const topic = (extra: Partial<RadioRow> = {}) => {
      const made = sixRadios();
      made.set("7", radioRow(7, "dummy-hf", { number: 3, ...extra }));
      return made;
    };
    await tell(daemon, { radios: topic() });
    await flushPromises();
    const body = () => box("Mercury radio 3").find(".box-body").attributes("style") ?? "";
    expect(body()).not.toContain("display: none");
    expect(document.activeElement?.id).toBe("set-radio-7-enabled");
    await box("Mercury radio 3").find("legend button.groupfold").trigger("click");
    await tell(daemon, { radios: topic({ stats: lineStats({ packets: 3 }) }) });
    expect(body()).toContain("display: none"); // (the operator folded it: a new row does not open it again)
    await tell(daemon, {
      radios: topic({ state: "waiting", problem: { code: "radio.not_connected", params: { name: "Mercury 3" } } }),
    });
    expect(body()).not.toContain("display: none");
  });
});

describe("the Digipeater group (the Repeating tab) of a station of several radios that may repeat", () => {
  function repeating(more: Given = {}) {
    const daemon = fakeDaemon({ config: sixSettings(), radios: sixRadios(), status: status(), ...more });
    const wrapper = mount(DigipeaterPane, { global: withDaemon(daemon), attachTo: document.body });
    return { wrapper, send: daemon.send };
  }
  const digi = (wrapper: ReturnType<typeof repeating>["wrapper"]) =>
    wrapper.findAll("form > fieldset").find((f) => f.find("legend").text() === "Digipeater i");
  const labels = (wrapper: ReturnType<typeof repeating>["wrapper"]) =>
    digi(wrapper)
      ?.findAll(".field label")
      .map((l) => l.text());

  it("has one row for each radio that may repeat and is on, labelled with the radio's name, each with its own counts", () => {
    const counted = {
      stats: lineStats({
        digipeated: 4,
        digipeated_at: new Date(Date.parse("2026-10-21T12:00:00Z") - 120_000).toISOString(),
      }),
    };
    const { wrapper } = repeating({
      radios: sixRadios({ 5: counted }),
      config: sixSettings({}, { "radio/5/digipeat": "wide" }),
    });
    expect(labels(wrapper)).toEqual(["Packet radio", "Mercury radio", "Mobile", "20 m", "Packet radio 3", "WWWWWWWW"]);
    expect(digi(wrapper)?.findAll("fieldset.subbox")).toHaveLength(0);
    expect(
      digi(wrapper)
        ?.findAll("select, input[type=checkbox]")
        .map((i) => [i.attributes("id"), i.element.tagName]),
    ).toEqual([
      ["set-radio-1-digipeat", "SELECT"],
      ["set-radio-2-digipeat", "INPUT"],
      ["set-radio-3-digipeat", "SELECT"],
      ["set-radio-4-digipeat", "INPUT"],
      ["set-radio-5-digipeat", "SELECT"],
      ["set-radio-6-digipeat", "INPUT"],
    ]);
    // the one status row is the repeating radio's, under its row
    const rows = digi(wrapper)?.findAll(".field, .statusfold") ?? [];
    const status = rows.findIndex((row) => row.classes("statusfold"));
    expect([rows[status - 1]?.find("label").text(), rows[status]?.find(".tncstatus").text()]).toEqual([
      "Packet radio 3",
      "4 packets repeated · last 2 min ago",
    ]);
    expect(digi(wrapper)?.findAll(".statusfold")).toHaveLength(1);
  });

  it("sends a radio's own choice as its setting", async () => {
    const { wrapper, send } = repeating();
    await wrapper.find("#set-radio-3-digipeat").setValue("fillin");
    expect(send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "radio/3/digipeat": "fillin" } });
  });

  it("names the radio of its one row also while that radio is the only one on", () => {
    const off = { enabled: false, state: "stopped" } as const;
    const several = repeating({ radios: sixRadios({ 1: off, 2: off, 5: off, 6: off }) });
    expect(labels(several.wrapper)).toEqual(["Mobile", "20 m"]);
    several.wrapper.unmount();
    const alone = repeating({ radios: sixRadios({ 1: off, 2: off, 4: off, 5: off, 6: off }) });
    expect(labels(alone.wrapper)).toEqual(["Mobile"]);
    expect(
      digi(alone.wrapper)
        ?.findAll("select")
        .map((i) => i.attributes("id")),
    ).toEqual(["set-radio-3-digipeat"]);
  });
});

/** The rows of the Radio group up to its last box: the very nodes, in
 * their order, which ticking a radio must leave as they are. */
function rowsToLastBox(): Element[] {
  const rows = [...(document.querySelector("#set-radio-add")?.closest(".group-body")?.children ?? [])];
  const last = rows.map((row) => row.matches("fieldset.subbox")).lastIndexOf(true);
  if (last < 0) throw new Error("no box");
  return rows.slice(0, last + 1);
}

/** Whether ticking left the rows up to the last box the very same nodes in the same order. */
const sameNodes = (nodes: Element[]): boolean => {
  const now = rowsToLastBox();
  return now.length === nodes.length && now.every((row, i) => row === nodes[i]);
};

/** Where Add radio stands among the rows of the Radio group: right after the last box, with no
 * row between (no radio of the station is chosen above the others). */
function addRadioPlace(): "after the last box" | "elsewhere" {
  const add = document.getElementById("set-radio-add");
  const rows = [...(add?.closest(".group-body")?.children ?? [])];
  const at = rows.findIndex((row) => add !== null && row.contains(add));
  return rows[at - 1]?.matches("fieldset.subbox") ? "after the last box" : "elsewhere";
}

/** The rows (fields' labels and boxes' legends) of the Settings tab that stand before an
 * element, by their text: what would move the element if it changed. */
function rowsBefore(id: string): string[] {
  const target = document.getElementById(id);
  if (target === null) throw new Error(`no ${id}`);
  return [...document.querySelectorAll(".settings .field > label, .settings fieldset.subbox:not(.pskbox) > legend")]
    .filter((el) => el.compareDocumentPosition(target) & Node.DOCUMENT_POSITION_FOLLOWING)
    .map((el) => el.textContent?.trim() ?? "");
}

describe("ticking a radio moves nothing under the pointer", () => {
  it("keeps every row above the Mercury radio's Enable when it is ticked and the daemon tells it", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const two = (hf: Partial<RadioRow>) => radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury", hf));
    const daemon = fakeDaemon({ radios: two(off), ports, status: status({ unheard_radio: 1 }) });
    mount(SettingsForm, { props: { scope: "settings" }, global: withDaemon(daemon), attachTo: document.body });
    const was = rowsBefore("set-radio-2-enabled");
    const nodes = rowsToLastBox();
    expect(was).toContain("Name");
    expect(addRadioPlace()).toBe("after the last box");
    const input = document.getElementById("set-radio-2-enabled") as HTMLInputElement;
    input.checked = true;
    input.dispatchEvent(new Event("change"));
    await flushPromises();
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "radio_change", radio: 2, enabled: true });
    expect(rowsBefore("set-radio-2-enabled")).toEqual(was);
    expect(sameNodes(nodes)).toBe(true);
    expect(addRadioPlace()).toBe("after the last box");
    await tell(daemon, { radios: two({}) });
    await flushPromises();
    expect(rowsBefore("set-radio-2-enabled")).toEqual(was);
    expect(sameNodes(nodes)).toBe(true);
    expect(addRadioPlace()).toBe("after the last box");
  });

  it("keeps every row above radio 3's Enable when it is ticked beside radio 1 alone", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { daemon } = make({ radios: sixRadios({ 2: off, 3: off, 4: off, 5: off, 6: off }) });
    const was = rowsBefore("set-radio-3-enabled");
    const nodes = rowsToLastBox();
    expect(addRadioPlace()).toBe("after the last box");
    (document.getElementById("set-radio-3-enabled") as HTMLInputElement).click();
    await flushPromises();
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, enabled: true });
    expect(rowsBefore("set-radio-3-enabled")).toEqual(was);
    expect(sameNodes(nodes)).toBe(true);
    expect(addRadioPlace()).toBe("after the last box");
    await tell(daemon, { radios: sixRadios({ 2: off, 4: off, 5: off, 6: off }) });
    await flushPromises();
    expect(rowsBefore("set-radio-3-enabled")).toEqual(was);
    expect(sameNodes(nodes)).toBe(true);
    expect(addRadioPlace()).toBe("after the last box");
  });

  it("moves nothing above the last box when one of two radios on is unticked", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { daemon } = make({ radios: sixRadios({ 2: off, 4: off, 5: off, 6: off }) });
    expect(addRadioPlace()).toBe("after the last box");
    const nodes = rowsToLastBox();
    (document.getElementById("set-radio-3-enabled") as HTMLInputElement).click();
    await flushPromises();
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "radio_change", radio: 3, enabled: false });
    expect(addRadioPlace()).toBe("after the last box");
    expect(sameNodes(nodes)).toBe(true);
    await tell(daemon, { radios: sixRadios({ 2: off, 3: off, 4: off, 5: off, 6: off }) });
    await flushPromises();
    expect(addRadioPlace()).toBe("after the last box");
  });

  it("lets a radio that is off beside the one radio on be renamed and removed without ticking it", async () => {
    const off = { enabled: false, state: "stopped" } as const;
    const { box, send } = make({
      radios: radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(3, "kiss", { name: "Mobile", number: 2, ...off })),
    });
    const remove = box("Mobile").find<HTMLButtonElement>("#set-radio-3-remove");
    expect(remove.element.disabled).toBe(false);
    await remove.trigger("click");
    await remove.trigger("click");
    expect(send).toHaveBeenLastCalledWith({ cmd: "radio_remove", radio: 3 });
    expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "radio_change", enabled: true }));
    expect(box("Mobile").find("#set-radio-3-name").exists()).toBe(true);
  });
});

describe("a station whose database has radio 1 alone", () => {
  const one = (row: Partial<RadioRow> = {}) =>
    make({
      radios: radiosTopic(radioRow(1, "kenwood-tnc2", row)),
      config: configValues(),
      status: status({ unheard_radio: 1 }),
    });

  it("sees today's box of its one radio and Add radio, and no Mercury box, no Name", () => {
    const { group } = one();
    const rows = [...group().element.querySelector(".group-body")!.children];
    expect(rows[0]?.matches("fieldset.subbox")).toBe(true);
    expect(
      group()
        .findAll("fieldset.subbox:not(.pskbox) > legend")
        .map((l) => l.text()),
    ).toEqual(["Packet radio"]);
    expect(rows.at(-1)?.querySelector("label")?.textContent).toBe("Add radio");
    for (const id of ["#set-radio-1-name", "#set-radio-1-remove", "#set-radio-2-enabled"])
      expect(group().find(id).exists(), id).toBe(false);
    expect(group().find<HTMLInputElement>("#set-radio-1-enabled").element.disabled).toBe(true);
    expect(group().find("#set-radio-1-type").exists()).toBe(true);
  });

  it("has today's legend for its one radio even when it was named while it had a second", () => {
    const { group } = one({ name: "Car" });
    expect(
      group()
        .findAll("fieldset.subbox:not(.pskbox) > legend")
        .map((l) => l.text()),
    ).toEqual(["Packet radio"]);
  });
});

describe("a rename on its way", () => {
  it("is sent once for Enter and then the blur", async () => {
    const { box, send } = make();
    const name = box("Mobile").find<HTMLInputElement>("#set-radio-3-name");
    await name.setValue("Car");
    await name.trigger("keydown", { key: "Enter" });
    await name.trigger("blur");
    expect(send.mock.calls.filter(([c]) => c.cmd === "radio_change" && "name" in c)).toHaveLength(1);
  });
});
