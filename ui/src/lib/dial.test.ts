import { describe, expect, it } from "vitest";
import { hzOfMhz, mhzText, radioDial } from "@/lib/dial";
import { pageRadio } from "@/lib/radios";
import type { RadioRow, RigRow } from "@/protocol/protocol";
import { NOW, hfRow, radioRow, rigRow, sked, skedsState } from "@/test/fixtures";

const at = (minutes: number): string => new Date(NOW + minutes * 60_000).toISOString().slice(0, 19) + "Z";
const dial = (rig: Partial<RigRow> | null, row: Partial<RadioRow> = {}, skeds = skedsState()) =>
  radioDial(pageRadio(hfRow({ rig: rig === null ? null : rigRow(rig), ...row })), skeds, NOW);

describe("a radio's dial in MHz", () => {
  it("is rounded half up as the daemon writes it, to the kHz or to the places asked", () => {
    expect([mhzText(14_107_030), mhzText(14_107_500), mhzText(7_054_499), mhzText(144_800_000)]).toEqual([
      "14.107",
      "14.108",
      "7.054",
      "144.800",
    ]);
    expect([mhzText(14_107_030, 4), mhzText(14_107_060, 4), mhzText(14_106_000, 2), mhzText(14_600_000, 0)]).toEqual([
      "14.1070",
      "14.1071",
      "14.11",
      "15",
    ]);
  });

  it("is read from a typed number with a point or a comma and up to six decimals, and judged by nothing but its form", () => {
    expect([hzOfMhz("14.1071"), hzOfMhz(" 7,0541 "), hzOfMhz("144.8"), hzOfMhz("10"), hzOfMhz("0.475")]).toEqual([
      14_107_100, 7_054_100, 144_800_000, 10_000_000, 475_000,
    ]);
    expect([hzOfMhz(""), hzOfMhz("0"), hzOfMhz("14.1a"), hzOfMhz("14.1234567"), hzOfMhz("-7")]).toEqual([
      null,
      null,
      null,
      null,
      null,
    ]);
  });
});

describe("the menu of a radio's mark", () => {
  it("is there only for a radio that is on and whose control chooses its frequency", () => {
    expect(dial(null)).toBeNull();
    expect(dial({ dial: false })).toBeNull();
    expect(dial({}, { enabled: false })).toBeNull();
    expect(dial({})?.radio).toBe(2);
  });

  it("lists the suggested frequencies by band, checks the line the rig is on to the 100 Hz, and adds no line of its own then", () => {
    const shown = dial({ hz: 14_107_030 });
    expect(shown?.lines.map((line) => line.text)).toEqual([
      "3.5850 (80 m)",
      "7.0541 (40 m)",
      "14.1070 (20 m)",
      "28.1800 (10 m)",
      "50.6200 (6 m)",
    ]);
    expect(shown?.chosen).toBe(14_107_000);
    expect(shown?.hz).toBe(14_107_030);
  });

  it("adds the frequency the rig is on when no line has it, as one line that follows the rig", () => {
    const turned = dial({ hz: 14_109_500 });
    expect(turned?.lines.at(-1)).toEqual({ hz: 14_109_500, text: "14.1095", rig: true });
    expect(turned?.chosen).toBe(14_109_500);
    const again = dial({ hz: 14_110_200 });
    expect(again?.lines.filter((line) => line.rig)).toEqual([{ hz: 14_110_200, text: "14.1102", rig: true }]);
  });

  it("offers the skeds on now or starting within half an hour that are not listed already, by their call", () => {
    const board = skedsState([
      sked("a", { call: "OH2AAA", from: at(-60), to: at(60), dial: "10.1470 MHz USB" }),
      sked("b", { call: "OH2BBB", from: at(20), to: at(80), dial: "21.0950 MHz USB" }),
      sked("c", { call: "OH2CCC", from: at(40), to: at(90), dial: "18.1050 MHz USB" }),
      sked("d", { call: "OH2DDD", from: at(-60), to: at(60), dial: "7.0541 MHz USB" }),
      sked("e", { call: "OH2EEE", from: at(-90), to: at(-30), dial: "24.9250 MHz USB" }),
    ]);
    const texts = dial({ hz: 7_054_100 }, {}, board)?.lines.map((line) => line.text);
    expect(texts?.slice(5)).toEqual(["10.1470 (OH2AAA)", "21.0950 (OH2BBB)"]);
  });

  it("takes the suggested frequencies of the board for a radio without a modem's list, as the Dummy Mercury", () => {
    const row = radioRow(5, "dummy-hf", { rig: rigRow({ kind: "dummy", hz: 7_054_100 }) });
    const lines = radioDial(pageRadio(row), skedsState(), NOW)?.lines;
    expect(lines?.map((line) => line.text)).toEqual([
      "3.5850 (80 m)",
      "7.0541 (40 m)",
      "14.1070 (20 m)",
      "28.1800 (10 m)",
      "50.6200 (6 m)",
    ]);
  });

  it("leaves out the suggested frequencies for a Sound card radio on HF, whose list they are not", () => {
    const row = radioRow(3, "direwolf-300", { rig: rigRow({ hz: 10_147_300 }) });
    expect(radioDial(pageRadio(row), skedsState(), NOW)?.lines).toEqual([
      { hz: 10_147_300, text: "10.1473", rig: true },
    ]);
  });

  it("shows a chosen frequency that waits as the one chosen, muted, and a stale reading muted", () => {
    const waiting = dial({ hz: 14_107_000, pending_hz: 7_054_100 });
    expect([waiting?.hz, waiting?.chosen, waiting?.muted, waiting?.pending]).toEqual([
      7_054_100,
      7_054_100,
      true,
      true,
    ]);
    expect(dial({ stale: true })?.muted).toBe(true);
    expect(dial({})?.muted).toBe(false);
    expect(dial({ hz: null })?.chosen).toBeNull();
  });
});
