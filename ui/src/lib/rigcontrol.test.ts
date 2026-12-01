import { describe, expect, it } from "vitest";
import { rigAddress, rigChoices, rigKind, rigModel, speedChoices, usualAddress, withAddress } from "@/lib/rigcontrol";
import { rigModelRow } from "@/test/fixtures";

describe("Radio control's list", () => {
  const models = [
    rigModelRow({ id: 3073, maker: "Icom", model: "IC-7300" }),
    rigModelRow({ id: 1051, maker: "Yaesu", model: "FTX-1", untested: true }),
  ];

  it("is None, the operator's rigctld and flrig, then each maker's models under its name", () => {
    const choices = rigChoices(models, "");
    expect(choices.map((c) => [c.value, c.label, c.group])).toEqual([
      ["", "None", undefined],
      ["rigctld", "rigctld", undefined],
      ["flrig", "flrig", undefined],
      ["hamlib:3073", "IC-7300", "Icom"],
      ["hamlib:1051", "FTX-1 (not yet tried)", "Yaesu"],
    ]);
  });

  it("offers the programs alone before the models are told, and where no rigctld is carried", () => {
    for (const none of [null, []]) expect(rigChoices(none, "").map((c) => c.value)).toEqual(["", "rigctld", "flrig"]);
  });

  it("keeps the address of the program in force as its value", () => {
    expect(rigChoices(models, "flrig:10.0.0.2:12345").map((c) => c.value)).toContain("flrig:10.0.0.2:12345");
  });
});

describe("a radio's control setting", () => {
  it("is told by its kind, its model and its address", () => {
    expect(["", "hamlib:1051", "RIGCTLD:host:1", "flrig", "rts:COM3"].map(rigKind)).toEqual([
      "",
      "hamlib",
      "rigctld",
      "flrig",
      "",
    ]);
    expect([rigModel("hamlib:1051"), rigModel("rigctld"), rigModel("hamlib:x")]).toEqual([1051, null, null]);
    expect([rigAddress("flrig"), rigAddress("rigctld:10.0.0.2:4532"), rigAddress("flrig:[::1]:12345")]).toEqual([
      "",
      "10.0.0.2:4532",
      "[::1]:12345",
    ]);
    expect([rigAddress("hamlib:1051"), withAddress("flrig", " 10.0.0.2:12345 "), withAddress("rigctld", "")]).toEqual([
      "",
      "flrig:10.0.0.2:12345",
      "rigctld",
    ]);
  });

  it("names the address a program is reached at with none typed, and takes that address typed as none", () => {
    expect([usualAddress("rigctld"), usualAddress("flrig"), usualAddress("hamlib"), usualAddress("")]).toEqual([
      "localhost:4532",
      "localhost:12345",
      "",
      "",
    ]);
    expect([
      withAddress("rigctld", " localhost:4532 "),
      withAddress("flrig", "LOCALHOST:12345"),
      withAddress("flrig", "localhost:4532"),
    ]).toEqual(["rigctld", "flrig", "flrig:localhost:4532"]);
    expect([
      withAddress("rigctld", "127.0.0.1:4532"),
      withAddress("rigctld", "[::1]:4532"),
      withAddress("flrig", "127.0.0.1:12346"),
    ]).toEqual(["rigctld:127.0.0.1:4532", "rigctld:[::1]:4532", "flrig:127.0.0.1:12346"]);
  });

  it("offers the model's speeds after the default, which is the empty value", () => {
    expect(speedChoices(rigModelRow()).map((c) => c.value)).toEqual(["", "4800", "9600", "19200", "38400"]);
    expect(speedChoices(rigModelRow())[0]?.label).toBe("(default)");
    expect(speedChoices(null).map((c) => c.value)).toEqual([""]);
  });
});
