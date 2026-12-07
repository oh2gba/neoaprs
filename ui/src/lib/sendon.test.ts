import { afterEach, describe, expect, it } from "vitest";
import { setLocale } from "@/i18n";
import {
  ALL_RADIOS,
  SOME_RADIOS,
  ableToSend,
  inForce,
  pickedSet,
  radioChoices,
  radiosBlockedReason,
  radiosNamed,
  setChoices,
} from "@/lib/sendon";
import { pageRadios, type PageRadio, type RadioId } from "@/lib/radios";
import { radioRow, radiosTopic } from "@/test/fixtures";

const radios = (...rows: Parameters<typeof radiosTopic>): PageRadio[] => pageRadios(radiosTopic(...rows), null);
const [fm, hf, away] = radios(
  radioRow(1, "kenwood-tnc2"),
  radioRow(2, "mercury"),
  radioRow(3, "kiss", { name: "Mobile", state: "waiting" }),
);
const several = (): boolean => true;
const alone = (): boolean => false;

describe("what the panes that ask on the radios of a Send on share", () => {
  afterEach(() => setLocale("en"));

  it("says why nothing may go: none of the radios is connected, a line for each of several, or there is none", () => {
    if (fm === undefined || hf === undefined || away === undefined) throw new Error("no radios");
    const waiting = { ...hf, connected: false };
    expect(radiosBlockedReason([fm, away], several, true)).toBeUndefined();
    expect(radiosBlockedReason([waiting, away], several, true)).toBe("Mercury: not connected\nMobile: not connected");
    expect(radiosBlockedReason([away], several, true)).toBe("Mobile: not connected");
    expect(radiosBlockedReason([away], alone, true)).toBe("The radio is not connected");
    expect(radiosBlockedReason([], alone, true)).toBe("there is no radio: add one, or turn one on");
    expect(radiosBlockedReason([], alone, false)).toBeUndefined(); // Before the daemon has told its radios
  });

  it("names the radios something went on, those that are named and that the page has", () => {
    const all = [fm, hf, away].filter((radio) => radio !== undefined);
    const byId = (id: RadioId) => all.find((radio) => radio.id === id);
    expect(radiosNamed([1, 2], byId, several)).toBe("Packet and Mercury");
    expect(radiosNamed([1, 9], byId, several)).toBe("Packet");
    expect(radiosNamed([1, 2], byId, alone)).toBe("");
    expect(radiosNamed([], byId, several)).toBe("");
    setLocale("ja");
    expect(radiosNamed([1, 2], byId, several)).toBe("Packet、Mercury");
  });
});

describe("Send on bound to a draft (an object's, a bulletin's)", () => {
  it("has in force the radios of the set that are on, in the order of the boxes; the one radio that can send whatever the set says; none while none of the set is on", () => {
    expect(inForce([3, 1], [1, 2, 3])).toEqual([1, 3]);
    expect(inForce([1, 3], [1, 2])).toEqual([1]); // Radio 3 is off: kept, not in force
    expect(inForce([3], [1, 2])).toEqual([]); // Ticked nowhere: no other radio stands for it
    expect(inForce([3], [2])).toEqual([2]);
    expect(inForce([], [1, 2])).toEqual([]);
    expect(inForce([3], [])).toEqual([]);
  });

  it("lists each radio that can send and last All radios, the set in force chosen; nothing while one radio can send", () => {
    if (fm === undefined || hf === undefined || away === undefined) throw new Error("no radios");
    const three = [fm, hf, away];
    const names = (own: RadioId[]) => setChoices(three, three, own).choices.map((one) => [one.value, one.name]);
    expect(names([2])).toEqual([
      ["1", "Packet"],
      ["2", "Mercury"],
      ["3", "Mobile"],
      [ALL_RADIOS, "All radios"],
    ]);
    expect(setChoices(three, three, [2]).value).toBe("2");
    expect(setChoices(three, three, [1, 2, 3]).value).toBe(ALL_RADIOS);
    expect(setChoices(three, three, [9]).value).toBe(""); // None of the set is on
    expect(setChoices([fm], [fm], [1])).toEqual({ choices: [], value: "" });
    expect(radioChoices([fm, hf])).toEqual([
      { value: "1", name: "Packet" },
      { value: "2", name: "Mercury" },
    ]);
  });

  it("keeps a set of some radios but not all (ticked before the list) as an entry of its own, named by its radios", () => {
    if (fm === undefined || hf === undefined || away === undefined) throw new Error("no radios");
    const list = setChoices([fm, hf, away], [fm, hf, away], [1, 3]);
    expect(list.value).toBe(SOME_RADIOS);
    expect(list.choices.map((one) => one.name)).toEqual([
      "Packet",
      "Mercury",
      "Mobile",
      "Packet and Mobile",
      "All radios",
    ]);
    expect(setChoices([fm, hf, away], [fm, hf, away], [1]).choices.some((one) => one.value === SOME_RADIOS)).toBe(
      false,
    );
  });

  it("is All radios only while the set holds every radio that is there and can send, a switched-off one too", () => {
    if (fm === undefined || hf === undefined || away === undefined) throw new Error("no radios");
    const off = { ...away, enabled: false };
    expect(setChoices([fm, hf], [fm, hf, off], [1, 2, 3]).value).toBe(ALL_RADIOS);
    const two = setChoices([fm, hf], [fm, hf, off], [1, 2]); // (Mobile is off and not in the set)
    expect(two.value).toBe(SOME_RADIOS);
    expect(two.choices.map((one) => one.name)).toEqual(["Packet", "Mercury", "Packet and Mercury", "All radios"]);
    expect(setChoices([fm, hf], [fm, hf], [1, 2, 7]).value).toBe(ALL_RADIOS); // (7 is no radio any more)
  });

  it("turns a pick into the set: its one radio, every radio that is there and can send (off ones too), or the set as it is", () => {
    if (fm === undefined || hf === undefined || away === undefined) throw new Error("no radios");
    expect(pickedSet(ALL_RADIOS, [fm, hf, { ...away, enabled: false }], [1])).toEqual([1, 2, 3]);
    expect(ableToSend([fm, { ...hf, removed: true }, { ...away, enabled: false }]).map((one) => one.id)).toEqual([
      1, 3,
    ]);
    expect(pickedSet("2", [fm, hf, away], [1, 3])).toEqual([2]);
    expect(pickedSet(ALL_RADIOS, [away, fm, hf], [1])).toEqual([1, 2, 3]);
    expect(pickedSet(SOME_RADIOS, [fm, hf, away], [1, 3])).toEqual([1, 3]);
    expect(pickedSet("9", [fm, hf, away], [1, 3])).toEqual([1, 3]);
  });
});
