// A radio's Timetable in its box of the Radio group (TimetableFold.vue): a fold after Terminal and above Set-up, only
// for a radio whose frequency its control sets; rows of a time on the page's clock and a frequency, Add time, a
// remove per row and the day bar with its line at now and its (i); stored in UTC.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { flushPromises as flush, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import { setViewerZone, takeClock } from "@/lib/format";
import type { RadioRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon } from "@/test/context";
import { configValues, fmRow, hfRow, radiosTopic, rigRow } from "@/test/fixtures";

const mounted: { unmount: () => void }[] = [];
afterEach(() => {
  for (const wrapper of mounted.splice(0)) wrapper.unmount();
  takeClock(undefined);
  setViewerZone(undefined);
  localStorage.clear();
});

const CONTROLLED = hfRow({ rig: rigRow({ hz: 7_041_000 }) });
const values = (extra: Record<string, string> = {}) => ({
  "radio/2/beacon": "true",
  "radio/2/sound_card": "plughw:1,0",
  "radio/2/keying": "vox",
  "radio/2/tx_gain_db": "0",
  "radio/2/rig": "hamlib:1051",
  ...extra,
});

function make(radio: RadioRow = CONTROLLED, own: Record<string, string> = values(), utc = true) {
  setViewerZone("Europe/Helsinki");
  takeClock({ "units/utc": String(utc) });
  const daemon = fakeDaemon({ config: configValues({}, own), radios: radiosTopic(fmRow(), radio) });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  mounted.push(wrapper);
  const box = wrapper.findAll("fieldset.subbox").find((f) => f.find("legend").text() === "Mercury radio");
  if (!box) throw new Error("no Mercury radio box");
  const fold = () => box.find<HTMLDetailsElement>("details.timetablefold");
  const sets = () =>
    daemon.send.mock.calls.filter(([c]) => c.cmd === "set_config").map(([c]) => (c as { values: unknown }).values);
  const times = () =>
    fold()
      .findAll<HTMLInputElement>(".timetable-time")
      .map((input) => input.element.value);
  const mhz = () =>
    fold()
      .findAll<HTMLInputElement>(".timetable-mhz")
      .map((input) => input.element.value);
  return { wrapper, daemon, box, fold, sets, times, mhz };
}

describe("the Timetable of a radio", () => {
  it("is a closed fold after Terminal and above Set-up, only for a radio whose frequency its control sets", () => {
    const { box, fold } = make();
    expect(fold().element.open).toBe(false);
    expect(fold().find("summary").text()).toBe("Timetable");
    const rows = [...box.find(".box-body").element.children];
    const at = (selector: string) => rows.findIndex((row) => row.matches(selector));
    expect(at("details.timetablefold")).toBeGreaterThan(at("details.pskfold"));
    expect(at("details.timetablefold")).toBe(at("details.radiosetup") - 1);
    expect(
      make(hfRow(), values({ "radio/2/rig": "" }))
        .fold()
        .exists(),
      "no control",
    ).toBe(false);
  });

  it("shows each row's time on the UTC clock and its frequency in MHz, with nothing under them but the day bar", () => {
    const { fold, times, mhz } = make(CONTROLLED, values({ "radio/2/timetable": "06:00=7041000,18:00=3585000" }));
    expect(times()).toEqual(["06:00", "18:00"]);
    expect(mhz()).toEqual(["7.041", "3.585"]);
    expect(
      fold()
        .findAll(".timetable-row .unit")
        .map((u) => u.text()),
    ).toEqual(["UTC", "MHz", "UTC", "MHz"]);
    expect(fold().find(".hint, .field-hint").exists()).toBe(false);
  });

  it("shows and takes the times on the viewer's own clock without the UTC setting, and stores them in UTC", async () => {
    const { fold, times, sets } = make(CONTROLLED, values({ "radio/2/timetable": "06:00=7041000" }), false);
    expect(times()).toEqual(["09:00"]);
    expect(fold().find(".timetable-row .unit").text()).toBe("UTC+3");
    const time = fold().find<HTMLInputElement>(".timetable-time");
    await time.setValue("21:30");
    await time.trigger("blur");
    expect(sets()).toEqual([{ "radio/2/timetable": "18:30=7041000" }]);
  });

  it("keeps the rows' UTC times when summer time ends with the fold open, and stores only a row typed anew", async () => {
    const own = values({ "radio/2/timetable": "06:00=7041000,18:00=3585000" });
    const { fold, times, sets, daemon } = make(CONTROLLED, own, false);
    expect(times()).toEqual(["09:00", "21:00"]);
    await tell(daemon, { now: Date.parse("2026-10-26T12:00:00Z") });
    expect(times(), "shown at UTC+2").toEqual(["08:00", "20:00"]);
    const frequency = fold().findAll<HTMLInputElement>(".timetable-mhz")[0];
    await frequency?.trigger("blur");
    expect(sets()).toEqual([]);
    const time = fold().findAll<HTMLInputElement>(".timetable-time")[1];
    await time?.setValue("21:30");
    await time?.trigger("blur");
    expect(sets()).toEqual([{ "radio/2/timetable": "06:00=7041000,19:30=3585000" }]);
  });

  it("adds a time at the next free hour on the frequency the radio is on, and stores it at once", async () => {
    const { fold, sets, times, mhz } = make(CONTROLLED, values({ "radio/2/timetable": "06:00=3585000" }));
    await fold().find("button.btn").trigger("click");
    expect(times()).toEqual(["06:00", "07:00"]);
    expect(mhz()).toEqual(["3.585", "7.041"]);
    expect(sets()).toEqual([{ "radio/2/timetable": "06:00=3585000,07:00=7041000" }]);
  });

  it("removes a row by its own button and stores what is left; the last one leaves no timetable", async () => {
    const own = values({ "radio/2/timetable": "06:00=7041000,18:00=3585000" });
    const { fold, sets, daemon } = make(CONTROLLED, own);
    const remove = () => fold().findAll(".timetable-row button.xbtn");
    expect(remove()[1]?.attributes("aria-label")).toBe("Remove 18:00");
    await remove()[1]?.trigger("click");
    expect(sets()).toEqual([{ "radio/2/timetable": "06:00=7041000" }]);
    await tell(daemon, { config: configValues({}, { ...own, "radio/2/timetable": "06:00=7041000" }) });
    await flush();
    await remove()[0]?.trigger("click");
    expect(sets()[1]).toEqual({ "radio/2/timetable": "" });
  });

  it("marks a wrong field once it is left and stores nothing, a time twice too", async () => {
    const { fold, sets } = make(CONTROLLED, values({ "radio/2/timetable": "06:00=7041000,18:00=3585000" }));
    const [first, second] = fold().findAll<HTMLInputElement>(".timetable-time");
    await second?.setValue("06:00");
    expect(second?.classes()).not.toContain("invalid");
    await second?.trigger("blur");
    expect(second?.classes()).toContain("invalid");
    expect(first?.classes()).not.toContain("invalid");
    const frequency = fold().findAll<HTMLInputElement>(".timetable-mhz")[0];
    await frequency?.setValue("abc");
    await frequency?.trigger("keydown", { key: "Enter" });
    expect(frequency?.attributes("aria-invalid")).toBe("true");
    expect(sets()).toEqual([]);
  });

  it("draws the day bar on the page's clock with the line at now, and its (i) beside it", () => {
    const { fold } = make(CONTROLLED, values({ "radio/2/timetable": "06:00=7041000,18:00=3585000" }));
    const parts = fold().findAll(".daybar-part");
    expect(parts.map((p) => [p.attributes("style"), p.text()])).toEqual([
      ["left: 0%; width: 25%;", "3.585"],
      ["left: 25%; width: 50%;", "7.041"],
      ["left: 75%; width: 25%;", "3.585"],
    ]);
    expect(fold().find(".daybar-now").attributes("style")).toBe("left: 50%;");
    const info = fold().find(".timetable-day button.info-toggle");
    expect(info.attributes("aria-label")).toBe("About Timetable");
    expect(info.attributes("title")).toBeUndefined();
  });

  it("lets the field of MHz give way on a narrow box, so that opening the fold never widens the radio's box", () => {
    const vue = readFileSync(resolve(__dirname, "TimetableFold.vue"), "utf8");
    const row = /\.timetable-row \{([^}]*)\}/.exec(vue)?.[1] ?? "";
    expect(row).toMatch(/grid-template-columns: 7ch auto minmax\(0, 11ch\) auto auto;/);
    expect(vue).toMatch(/\.timetable-row \.input \{\s*width: 100%;\s*min-width: 0;\s*\}/);
  });

  it("writes a frequency on the day bar as its field does, never rounded to another one", () => {
    const { fold, mhz } = make(CONTROLLED, values({ "radio/2/timetable": "06:00=14105000,18:00=7047500" }));
    expect(mhz()).toEqual(["14.105", "7.0475"]);
    expect(
      fold()
        .findAll(".daybar-part")
        .map((p) => p.text()),
    ).toEqual(["7.0475", "14.105", "7.0475"]);
  });
});
