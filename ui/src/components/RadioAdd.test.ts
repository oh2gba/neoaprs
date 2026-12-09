// Add radio's list of every type, in groups under headings: Packet, VHF/UHF and Packet, HF (a TNC
// under both, a Sound card type under its own band), Mercury (DATAC3), LoRa (types in the daemon's
// order, receive-only last) and Without a radio (the Dummy types, by the type's own fact `dummy`). A
// line is the type's own name with a capital. The placeholder comes first, outside the groups; a type
// this installation does not carry is left out, and an empty group is not drawn. A TNC chosen under
// Packet, HF is added on HF.
import { mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import RadioAdd from "@/components/RadioAdd.vue";
import { setLocale } from "@/i18n";
import { FIELDS } from "@/lib/settings";
import { addTypeChoices } from "@/lib/settingsradio";
import { fakeDaemon, withDaemon } from "@/test/context";
import { status } from "@/test/fixtures";
import { cssRule } from "@/test/css";

afterEach(() => setLocale("en"));

function make(unavailable: string[] = []) {
  const daemon = fakeDaemon({ status: status({ unavailable_types: unavailable }) });
  const wrapper = mount(RadioAdd, { global: withDaemon(daemon) });
  return { wrapper, send: daemon.send };
}

/**
 * The list as drawn: each child of the select, an option by its words, a group by its heading and
 * its options.
 */
const drawn = (wrapper: VueWrapper) =>
  [...wrapper.find<HTMLSelectElement>("select").element.children].map((child) =>
    child instanceof HTMLOptGroupElement
      ? { [child.label]: [...child.children].map((o) => o.textContent?.trim()) }
      : child.textContent?.trim(),
  );

const TNCS = ["KISS TNC", "TM-D710, TH-D72", "TH-D7, TM-D700, TNC-2", "Kantronics KPC-3+", "Direwolf"];
const PACKET = ["Sound card, 1200", ...TNCS, "Yaesu FTM, receive only"];
const PACKET_HF = ["Sound card, 300", ...TNCS];
const MERCURY = ["Sound card", "Your own program"];
const LORA = ["Device on Wi-Fi", "Device on USB or Bluetooth", "iGate on USB (RX only)"];
const WITHOUT = ["Dummy packet radio", "Dummy Mercury radio", "Dummy LoRa radio"];

describe("Add radio's list", () => {
  it("has the placeholder first, then the five groups in order with their types, those that only receive last in their group", () => {
    const { wrapper } = make();
    expect(drawn(wrapper)).toEqual([
      "Radio type",
      { "Packet, VHF/UHF": PACKET },
      { "Packet, HF": PACKET_HF },
      { "Mercury (DATAC3)": MERCURY },
      { LoRa: LORA },
      { "Without a radio": WITHOUT },
    ]);
  });

  it("leaves out the types this installation does not carry (Direwolf's two), their group stays", () => {
    const { wrapper } = make(["direwolf", "direwolf-300"]);
    expect(drawn(wrapper)).toEqual([
      "Radio type",
      { "Packet, VHF/UHF": PACKET.filter((words) => !words.startsWith("Sound card")) },
      { "Packet, HF": TNCS },
      { "Mercury (DATAC3)": MERCURY },
      { LoRa: LORA },
      { "Without a radio": WITHOUT },
    ]);
  });

  it("draws no heading for a group with nothing in it", () => {
    const { wrapper } = make(["mercury", "mercury-own"]);
    expect(drawn(wrapper)).toEqual([
      "Radio type",
      { "Packet, VHF/UHF": PACKET },
      { "Packet, HF": PACKET_HF },
      { LoRa: LORA },
      { "Without a radio": WITHOUT },
    ]);
    expect(addTypeChoices(["mercury", "mercury-own"]).map((choice) => choice.group)).not.toContain("Mercury (DATAC3)");
  });

  it("names its groups and its lines in the page's language", () => {
    setLocale("de");
    const { wrapper } = make();
    expect(wrapper.findAll("optgroup").map((group) => group.attributes("label"))).toEqual([
      "Packet, VHF/UHF",
      "Packet, KW",
      "Mercury (DATAC3)",
      "LoRa",
      "Ohne Funkgerät",
    ]);
    expect(addTypeChoices().find((choice) => choice.value === "direwolf-300")?.label).toBe("Soundkarte, 300");
  });

  it("leaves the (i) of who each kind reaches to Add radio, and none to a box's Radio type", () => {
    expect(FIELDS["tnc/profile"]?.tip).toBeUndefined();
    expect(FIELDS["hf/profile"]?.tip).toBeUndefined();
  });

  it("adds the type chosen in a group, as before", async () => {
    const { wrapper, send } = make();
    await wrapper.find("select").setValue("lora-console");
    expect(send).not.toHaveBeenCalled();
    await wrapper.find("button").trigger("click");
    expect(send.mock.calls).toEqual([[{ cmd: "radio_add", type: "lora-console" }]]);
    expect(wrapper.find<HTMLSelectElement>("select").element.value).toBe("");
    expect(wrapper.emitted("added")).toEqual([["lora-console"]]);
  });

  it("adds a TNC chosen under Packet, HF on HF, and the same TNC under Packet, VHF/UHF as before", async () => {
    const { wrapper, send } = make();
    const kiss = wrapper
      .findAll("optgroup")
      .map((group) => group.findAll("option").find((o) => o.text() === "KISS TNC"));
    expect(kiss.slice(0, 2).every((option) => option !== undefined)).toBe(true);
    await wrapper.find("select").setValue(kiss[1]?.attributes("value"));
    await wrapper.find("button").trigger("click");
    await wrapper.find("select").setValue(kiss[0]?.attributes("value"));
    await wrapper.find("button").trigger("click");
    await wrapper.find("select").setValue("direwolf-300");
    await wrapper.find("button").trigger("click");
    expect(send.mock.calls).toEqual([
      [{ cmd: "radio_add", type: "kiss", on_hf: true }],
      [{ cmd: "radio_add", type: "kiss" }],
      [{ cmd: "radio_add", type: "direwolf-300" }],
    ]);
    expect(wrapper.emitted("added")).toEqual([["kiss"], ["kiss"], ["direwolf-300"]]);
  });

  it("shows the whole chosen text on a phone: the row wraps and Add goes under the select", () => {
    expect(cssRule(".size-phone .field-control > .input ~ .btn")).toMatch(
      /order:\s*2;[^]*margin-right: calc\(100% - var\(--slot-w\)\)/,
    );
  });
});
