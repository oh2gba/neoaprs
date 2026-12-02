import { describe, expect, it } from "vitest";
import {
  digiOffered,
  gatewayChanges,
  gatewayInForce,
  gatewayOf,
  gatewayView,
  gateways,
  radioChoices,
  repeaters,
} from "@/lib/gateways";
import { pageRadio } from "@/lib/radios";
import type { RadioRow } from "@/protocol/protocol";
import { radioRow } from "@/test/fixtures";

const radioOf = (id: number, type: string, extra: Partial<RadioRow> = {}) => pageRadio(radioRow(id, type, extra));
/** The daemon's values of the gateways of these radio ids, every one off. */
const told = (...pairs: [number, number][]) =>
  Object.fromEntries(pairs.map(([low, high]) => [`pair/${low}/${high}/enabled`, "false"]));
const FM = radioOf(1, "kiss");
const HF = radioOf(2, "mercury");
const LORA = radioOf(3, "lora-tcp");

describe("the radios that may repeat", () => {
  it("are the radios that may repeat and are on, in box order, each with its key and its name, also when it is the only one", () => {
    const radios = [FM, HF, radioOf(3, "kiss", { name: "Mobile" }), radioOf(4, "dummy", { enabled: false })];
    expect(repeaters(radios).map((row) => [row.key, row.name])).toEqual([
      ["radio/1/digipeat", "Packet radio"],
      ["radio/2/digipeat", "Mercury radio"],
      ["radio/3/digipeat", "Mobile"],
    ]);
    expect(repeaters([radioOf(1, "kiss", { enabled: false }), radios[2]]).map((row) => row.name)).toEqual(["Mobile"]);
    expect(repeaters([LORA]).map((row) => row.key)).toEqual(["radio/3/digipeat"]);
    expect(repeaters([radioOf(5, "lora-console")])).toEqual([]);
  });
});

describe("the gateways offered", () => {
  it("are the two radios that can send of each pair the daemon tells, in the order of the radios' boxes", () => {
    expect(gateways([FM, HF, LORA], told([1, 2], [1, 3], [2, 3])).map((g) => g.enabled)).toEqual([
      "pair/1/2/enabled",
      "pair/1/3/enabled",
      "pair/2/3/enabled",
    ]);
    const four = [radioOf(4, "kiss", { position: 0, number: 2 }), FM, HF, LORA];
    const all = told([1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]);
    expect(gateways(four, all).map((g) => [g.enabled, g.first.id, g.second.id])).toEqual([
      ["pair/1/4/enabled", 4, 1],
      ["pair/2/4/enabled", 4, 2],
      ["pair/3/4/enabled", 4, 3],
      ["pair/1/2/enabled", 1, 2],
      ["pair/1/3/enabled", 1, 3],
      ["pair/2/3/enabled", 2, 3],
    ]);
  });

  it("keep the gateway in force when one of its radios is switched off, and offer no new one with it", () => {
    const off = radioOf(2, "mercury", { enabled: false });
    const values = { ...told([1, 2], [1, 3], [2, 3]), "pair/1/2/enabled": "true" };
    const offered = gateways([FM, off, LORA], values);
    expect(offered.map((g) => g.enabled)).toEqual(["pair/1/2/enabled", "pair/1/3/enabled"]);
    expect(gatewayInForce(offered, values)?.enabled).toBe("pair/1/2/enabled");
    expect(gateways([FM, off, LORA], told([1, 2], [1, 3], [2, 3])).map((g) => g.enabled)).toEqual(["pair/1/3/enabled"]);
  });

  it("are none for a radio that only receives, a Dummy beside a real one, a radio that is off or removed, and a pair the daemon did not tell", () => {
    const values = told([1, 2], [1, 3], [1, 4], [1, 5], [2, 3]);
    expect(gateways([FM, radioOf(2, "tnc-text")], values)).toEqual([]);
    expect(gateways([FM, radioOf(3, "dummy-hf")], values)).toEqual([]);
    expect(gateways([FM, radioOf(4, "mercury", { enabled: false })], values)).toEqual([]);
    expect(gateways([FM, radioOf(5, "mercury", { removed: true })], values)).toEqual([]);
    expect(gateways([FM, radioOf(6, "mercury")], values)).toEqual([]);
    expect(gateways([radioOf(2, "dummy"), radioOf(3, "dummy-hf")], values).map((g) => g.enabled)).toEqual([
      "pair/2/3/enabled",
    ]);
  });

  it("are found by their two radios either way round", () => {
    const offered = gateways([FM, HF, LORA], told([1, 2], [2, 3]));
    expect(gatewayOf(offered, 2, 1)?.enabled).toBe("pair/1/2/enabled");
    expect(gatewayOf(offered, 3, 2)?.enabled).toBe("pair/2/3/enabled");
    expect(gatewayOf(offered, 1, 3)).toBeUndefined();
    expect(gatewayOf(offered, 1, null)).toBeUndefined();
  });

  it("say their radios' names, the slow radios and the counts of both", () => {
    const [gateway] = gateways([FM, HF], { "pair/1/2/enabled": "true" });
    const view = gateway === undefined ? null : gatewayView(gateway);
    expect([view?.first, view?.second, view?.slow]).toEqual(["Packet radio", "Mercury radio", ["Mercury radio"]]);
    expect([view?.link.first.id, view?.link.second.id, view?.link.second.stats]).toEqual([1, 2, HF.row.stats]);
  });

  it("have one in force, the first that is on, as the daemon takes it", () => {
    const offered = gateways([FM, HF, LORA], { ...told([1, 2], [1, 3], [2, 3]), "pair/2/3/enabled": "true" });
    expect(gatewayInForce(offered, { "pair/2/3/enabled": "true" })?.enabled).toBe("pair/2/3/enabled");
    expect(gatewayInForce(offered, { "pair/1/3/enabled": "true", "pair/2/3/enabled": "true" })?.enabled).toBe(
      "pair/1/3/enabled",
    );
    expect(gatewayInForce(offered, told([1, 2]))).toBeUndefined();
  });
});

describe("the two lists of the Gateway group", () => {
  const MOBILE = radioOf(4, "kiss", { name: "Mobile" });
  const radios = [FM, HF, LORA, MOBILE];
  const ids = (list: { id: number }[]) => list.map((radio) => radio.id);

  it("offer every radio of a gateway offered while the other list is None, in box order", () => {
    const values = told([1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]);
    expect(ids(radioChoices(radios, gateways(radios, values), null))).toEqual([1, 2, 3, 4]);
  });

  it("leave out the radio of the other list, and offer only what forms a gateway with it", () => {
    const values = told([1, 2], [1, 3], [2, 3]);
    const offered = gateways(radios, values);
    expect(ids(radioChoices(radios, offered, 1))).toEqual([2, 3]);
    expect(ids(radioChoices(radios, offered, 4))).toEqual([]);
    expect(ids(radioChoices(radios, offered, null))).toEqual([1, 2, 3]);
  });

  it("switch the gateway chosen on and the one in force off, at once, and nothing while one list is None", () => {
    const values = { ...told([1, 2], [1, 3], [2, 3]), "pair/1/2/enabled": "true" };
    const offered = gateways(radios, values);
    expect(gatewayChanges(offered, told([1, 2], [1, 3]), 3, 1)).toEqual({ "pair/1/3/enabled": "true" });
    expect(gatewayChanges(offered, values, 2, 1), "the gateway in force, either way round").toEqual({});
    expect(gatewayChanges(offered, values, 3, 2)).toEqual({ "pair/1/2/enabled": "false", "pair/2/3/enabled": "true" });
    expect(gatewayChanges(offered, values, 1, null)).toEqual({ "pair/1/2/enabled": "false" });
    expect(gatewayChanges(offered, told([1, 2]), null, 2)).toEqual({});
  });
});

describe("the Repeating tab", () => {
  it("is offered while a radio that is on may repeat or a gateway is offered, and not for a radio that is off or only listens alone", () => {
    expect(digiOffered([FM], {})).toBe(true);
    expect(digiOffered([HF], {})).toBe(true);
    expect(digiOffered([LORA], {})).toBe(true);
    expect(digiOffered([], {})).toBe(false);
    expect(digiOffered([radioOf(5, "lora-console")], {})).toBe(false);
    expect(digiOffered([radioOf(1, "kiss", { enabled: false })], {})).toBe(false);
    const fixed = (id: number) => {
      const row = radioRow(id, "lora-tcp", { number: id });
      return pageRadio({ ...row, allowed: { ...row.allowed, digipeat: false } });
    };
    expect(digiOffered([fixed(3), fixed(4)], {})).toBe(false);
    expect(digiOffered([fixed(3), fixed(4)], told([3, 4]))).toBe(true);
  });
});
