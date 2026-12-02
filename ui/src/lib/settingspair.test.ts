import { describe, expect, it } from "vitest";
import { pairField, pairFieldOf } from "@/lib/settingspair";

describe("pairFieldOf", () => {
  it("takes a pair's key apart into its two radios and its field", () => {
    expect([pairFieldOf("pair/1/2/enabled"), pairFieldOf("pair/3/12/enabled")]).toEqual([
      { low: 1, high: 2, field: "enabled" },
      { low: 3, high: 12, field: "enabled" },
    ]);
  });

  it("is null for a key that is no pair's: radios out of order or the same, a field it has not, a radio's own key", () => {
    for (const key of [
      "pair/2/1/enabled",
      "pair/2/2/enabled",
      "pair/0/2/enabled",
      "pair/1/2/ssid",
      "pair/1/2/call",
      "pair/1/2",
      "radio/1/digipeat",
      "station/call",
    ])
      expect(pairFieldOf(key), key).toBeNull();
  });
});

describe("pairField", () => {
  it("makes the key a tickbox with no note of its own: the (i) of the Gateway group explains it", () => {
    expect(pairField("pair/1/2/enabled")).toEqual({ label: "Enable", name: "Gateway", kind: "bool" });
    expect(pairField("pair/1/2/ssid")).toBeUndefined();
  });
});
