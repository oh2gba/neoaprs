// Classic APRS on HF in the Radio group: a TNC's band is chosen with its type, under the headings
// Packet, VHF/UHF and Packet, HF of Radio type, and sent as the radio's own `on_hf` (a radio stored
// with the tick On HF of before is on HF); the box has no tick of it. A radio of the type "Sound
// card, 300" has the Sound card box with no speed row and its type named clear alone with its band.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { configValues, radioRow, radiosTopic, soundCardModem, status } from "@/test/fixtures";

const OWN = {
  "radio/3/port": "/dev/ttyUSB0",
  "radio/3/baud": "",
  "radio/3/on_hf": "false",
  "radio/4/sound_card": "plughw:1,0",
  "radio/4/keying": "vox",
  "radio/4/tx_gain_db": "0",
  "radio/5/tcp_host": "127.0.0.1",
  "radio/5/tcp_port": "8001",
  "radio/5/on_hf": "true",
};

function make() {
  const config = configValues({});
  const daemon = fakeDaemon({
    config: {
      ...config,
      radio_values: { ...config.radio_values, ...OWN },
      radio_defaults: { ...config.radio_defaults, ...OWN },
    },
    radios: radiosTopic(
      radioRow(1, "kenwood-tnc2"),
      radioRow(3, "kiss", { name: "Attic", number: 2 }),
      radioRow(4, "direwolf-300", { name: "30 m", number: 3, modem: soundCardModem() }),
      radioRow(5, "kiss-tcp", { name: "40 m", number: 4 }),
    ),
    status: status({ unheard_radio: 1 }),
  });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  const box = (legend: string) => {
    const found = wrapper.findAll("fieldset.subbox").find((f) => f.find("legend").text() === legend);
    if (!found) throw new Error(`no box ${legend}`);
    return found;
  };
  const changes = () => daemon.send.mock.calls.filter(([c]) => c.cmd === "radio_change").map(([c]) => c);
  return { daemon, wrapper, box, changes };
}

let mounted: ReturnType<typeof make>["wrapper"] | null = null;
afterEach(() => {
  mounted?.unmount();
  mounted = null;
});

describe("classic APRS on HF in the Radio group", () => {
  it("names a TNC's band in its Radio type, a radio stored with the tick On HF on HF, and has no tick", async () => {
    const { wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    const shown = (legend: string, id: number) =>
      box(legend).find<HTMLSelectElement>(`#set-radio-${id}-type`).element.selectedOptions[0]?.textContent?.trim();
    expect([shown("Attic", 3), shown("40 m", 5)]).toEqual(["Packet, KISS TNC (VHF/UHF)", "Packet, Direwolf (HF)"]);
    expect(wrapper.find("#set-radio-3-on_hf").exists() || wrapper.find("#set-radio-5-on_hf").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("On HF");
  });

  it("lists a Packet radio's types under Packet, VHF/UHF, Packet, HF and Without a radio, a TNC under both bands", async () => {
    const { wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    const groups = box("Attic").findAll("#set-radio-3-type optgroup");
    expect(groups.map((group) => group.attributes("label"))).toEqual([
      "Packet, VHF/UHF",
      "Packet, HF",
      "Without a radio",
    ]);
    expect(groups[1]?.findAll("option").map((option) => option.text())).toEqual([
      "Packet, sound card, 300 (HF)",
      "Packet, KISS TNC (HF)",
      "Packet, TM-D710, TH-D72 (HF)",
      "Packet, TH-D7, TM-D700, TNC-2 (HF)",
      "Packet, Kantronics KPC-3+ (HF)",
      "Packet, Direwolf (HF)",
    ]);
  });

  it("moves a TNC between the bands by radio_change with on_hf, with the type when it changes too, and keeps the band where it stays", async () => {
    const { wrapper, box, changes } = make();
    mounted = wrapper;
    await flushPromises();
    const select = box("Attic").find<HTMLSelectElement>("#set-radio-3-type");
    const option = (words: string) => select.findAll("option").find((found) => found.text() === words);
    await select.setValue(option("Packet, KISS TNC (HF)")?.attributes("value"));
    expect(select.element.selectedOptions[0]?.textContent?.trim()).toBe("Packet, KISS TNC (HF)");
    await select.setValue(option("Packet, Kantronics KPC-3+ (VHF/UHF)")?.attributes("value"));
    await select.setValue(option("Packet, sound card, 300 (HF)")?.attributes("value"));
    await select.setValue(option("Packet, Direwolf (VHF/UHF)")?.attributes("value"));
    expect(changes()).toEqual([
      { cmd: "radio_change", radio: 3, on_hf: true },
      { cmd: "radio_change", radio: 3, type: "kantronics" },
      { cmd: "radio_change", radio: 3, type: "direwolf-300" },
      { cmd: "radio_change", radio: 3, type: "kiss-tcp" },
    ]);
    const hf = box("40 m").find<HTMLSelectElement>("#set-radio-5-type");
    await hf.setValue(
      hf
        .findAll("option")
        .find((found) => found.text() === "Packet, KISS TNC (VHF/UHF)")
        ?.attributes("value"),
    );
    expect(changes().at(-1)).toEqual({ cmd: "radio_change", radio: 5, type: "kiss", on_hf: false });
  });

  it("gives the 300 type the Sound card box with no speed, and names it clear alone in Radio type", async () => {
    const { wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    const hf = box("30 m");
    expect(hf.find("#set-radio-4-sound_card").exists() && hf.find("#set-radio-4-keying").exists()).toBe(true);
    expect(hf.find("#set-radio-4-baud").exists()).toBe(false);
    const type = hf.find<HTMLSelectElement>("#set-radio-4-type");
    expect(type.element.selectedOptions[0]?.textContent?.trim()).toBe("Packet, sound card, 300 (HF)");
  });

  it("has no (i) on the Enable of the 300 radio or of a KISS TNC", async () => {
    const { wrapper, box } = make();
    mounted = wrapper;
    await flushPromises();
    for (const id of ["set-radio-4-enabled", "set-radio-3-enabled"])
      expect(wrapper.find(`#${id}`).element.closest(".field")?.querySelector(".info-toggle"), id).toBeNull();
    expect(box("30 m").exists()).toBe(true);
  });
});
