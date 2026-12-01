// What a PATH means for the path builder (lib/pathreach.ts): each element read, the line that
// judges the PATH case by case, the stations of the picture, and what each button makes of it.
import { describe, expect, it } from "vitest";
import {
  direct,
  elementOf,
  fillInOpen,
  hopTotal,
  judge,
  namedLead,
  pathElements,
  radioOnly,
  stationsOf,
  wideOpen,
  withCall,
  withFillIn,
  withoutHop,
  withRadioOnly,
  withWide,
} from "@/lib/pathreach";

const p = (text: string): string[] => pathElements(text);
const line = (text: string, most?: number, own?: string): string => {
  const found = judge(p(text), most, own);
  return found.level === "" ? "" : `${found.level}: ${found.text}`;
};

describe("an element of the PATH", () => {
  it("is read as what it is", () => {
    expect(
      ["RFONLY", "NOGATE", "TCPIP", "QAR", "RELAY", "TRACE3-3", "ARISS", "WIDE2-2", "XX3-3", "TEMP1-1", "HOP7-7"].map(
        (text) => elementOf(text).kind,
      ),
    ).toEqual([
      "flag",
      "flag",
      "never",
      "never",
      "old",
      "old",
      "satellite",
      "generic",
      "generic",
      "generic",
      "generic",
    ]);
    expect([elementOf("OH2RDK-7").kind, elementOf("GATE").kind, elementOf("ECHO").kind]).toEqual([
      "name",
      "name",
      "name",
    ]);
    expect([elementOf("OH2 RDK").kind, elementOf("OH2RDK-16").kind, elementOf("DIRECT").kind]).toEqual([
      "bad",
      "bad",
      "bad",
    ]);
  });

  it("counts its hops: N of a generic alias, one for a name or an old alias, none for a flag", () => {
    expect(hopTotal(p("WIDE1-1,WIDE2-2,RFONLY"))).toBe(3);
    expect(hopTotal(p("OH2RDK-7,XX3-3"))).toBe(4);
    expect(hopTotal(p("WIDE2-0,WIDE8-8"))).toBe(0);
    expect(hopTotal(p("RELAY,ARISS"))).toBe(2);
  });

  it("is typed in capitals with or without blanks, and DIRECT alone is none", () => {
    expect(p(" wide1-1 , wide2-1 ")).toEqual(["WIDE1-1", "WIDE2-1"]);
    expect(p("DIRECT")).toEqual([]);
    expect(p("")).toEqual([]);
  });
});

describe("the line under the PATH", () => {
  it("says nothing of a sound PATH, the ones the aprs.org table recommends among them", () => {
    for (const text of [
      "",
      "WIDE1-1",
      "WIDE2-1",
      "WIDE2-2",
      "WIDE1-1,WIDE2-1",
      "WIDE1-1,XX3-3",
      "XX3-3",
      "OH2RDK-7,WIDE2-1",
      "WIDE1-1,OH2RDK-7",
      "OH2RDK-7,OH2RCH-2",
      "WIDE2-2,RFONLY",
      "WIDE2-1,NOGATE",
      "TEMP1-1",
      "ARISS",
      "GATE",
    ])
      expect(line(text), text).toBe("");
  });

  it("refuses what cannot be sent: no call or alias, too many elements, an Internet word", () => {
    expect(line("OH2 RDK")).toBe("bad: OH2 RDK is no call or alias");
    expect(line("OH2RDK-16")).toBe("bad: OH2RDK-16 is no call or alias");
    for (const alias of ["WIDE2-16", "XX2-20", "TRACE3-16", "WIDE1-1,WIDE2-99"])
      expect(line(alias), "an SSID above 15 is no address").toMatch(/^bad: .* is no call or alias$/);
    expect(line("WIDE1-1,WIDE2-15")).not.toMatch(/^bad/);
    expect(line("OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H,OH2I")).toBe("bad: A PATH has 8 elements at most");
    expect(line("OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H")).not.toMatch(/^bad/);
    expect(line("OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H", 7)).toBe("bad: A PATH has 7 elements at most");
    for (const word of ["TCPIP", "TCPXX", "NOTCP", "QAR"])
      expect(line(`WIDE2-1,${word}`)).toBe(`bad: ${word} never goes on the air`);
  });

  it("warns, never refuses, the rest: the first that applies", () => {
    expect(line("WIDE1-2")).toBe("warn: WIDE1-2 is not recommended");
    expect(line("WIDE2-3")).toBe("warn: WIDE2-3 is not recommended");
    expect(line("WIDE2-0")).toBe("warn: WIDE2-0 is not recommended");
    expect(line("WIDE2")).toBe("warn: WIDE2 is not recommended");
    expect(line("WIDE8-1")).toBe("warn: WIDE8-1 is not recommended");
    expect(line("WIDE2-1,WIDE1-1")).toBe("warn: WIDE1-1 goes first, and once");
    expect(line("WIDE1-1,WIDE1-1")).toBe("warn: WIDE1-1 goes first, and once");
    expect(line("WIDE2-1,OH2RDK-7")).toBe("warn: OH2RDK-7: a named digipeater goes before WIDE2-1");
    expect(line("RFONLY,WIDE2-1")).toBe("warn: RFONLY goes last");
    expect(line("NOGATE,WIDE2-1")).toBe("warn: NOGATE goes last");
    expect(line("RELAY")).toBe("warn: RELAY is not recommended");
    expect(line("TRACE2-2")).toBe("warn: TRACE2-2 is not recommended");
    expect(line("WIDE3-3")).toBe("warn: WIDE3-3 is not recommended");
    expect(line("WIDE1-1,WIDE2-2")).toBe("warn: 3 hops are not recommended");
    expect(line("OH2A,OH2B,OH2C")).toBe("warn: 3 hops are not recommended");
    expect(line("OH2RDK-7,OH2RDK-7")).toBe("warn: OH2RDK-7 is named twice");
    expect(line("OH2GBA,WIDE2-1", undefined, "OH2GBA")).toBe("warn: OH2GBA is your own call");
  });

  it("does not count the hops of a regional alias", () => {
    expect(line("WIDE1-1,XX7-7")).toBe("");
  });
});

describe("the picture", () => {
  const drawn = (text: string): string[] => stationsOf(p(text)).map((s) => `${s.kind} ${s.label}`);

  it("has one station per hop, each labelled as the element reads when the packet reaches it", () => {
    expect(drawn("WIDE1-1,WIDE2-1")).toEqual(["fill WIDE1-1", "wide WIDE2-1"]);
    expect(drawn("WIDE2-2")).toEqual(["wide WIDE2-2", "wide WIDE2-1"]);
    expect(drawn("WIDE2-3")).toEqual(["wide WIDE2-3", "wide WIDE2-2", "wide WIDE2-1"]);
    expect(drawn("OH2RDK-7,WIDE2-1")).toEqual(["named OH2RDK-7", "wide WIDE2-1"]);
    expect(drawn("XX2-2")).toEqual(["wide XX2-2", "wide XX2-1"]);
    expect(drawn("")).toEqual([]);
    expect(drawn("WIDE2-1,RFONLY")).toEqual(["wide WIDE2-1"]);
    expect(drawn("RELAY,WIDE1-2")).toEqual(["wide RELAY", "fill WIDE1-2", "fill WIDE1-1"]);
  });
});

describe("the buttons", () => {
  const starts = ["", "RFONLY", "WIDE1-1", "WIDE2-1", "WIDE2-2", "WIDE1-1,WIDE2-1", "OH2RDK-7", "OH2RDK-7,RFONLY"];

  it("Fill-in digipeater puts WIDE1-1 first, and only while the PATH has no hop", () => {
    expect(starts.filter((text) => fillInOpen(p(text)))).toEqual(["", "RFONLY"]);
    expect(withFillIn(p("RFONLY"))).toEqual(["WIDE1-1", "RFONLY"]);
  });

  it("Wide-area digipeater adds WIDE2-1, makes WIDE2-1 WIDE2-2, and stops at two hops", () => {
    const table = starts.map((text) => [text, wideOpen(p(text)) ? withWide(p(text)).join(",") : null]);
    expect(table).toEqual([
      ["", "WIDE2-1"],
      ["RFONLY", "WIDE2-1,RFONLY"],
      ["WIDE1-1", "WIDE1-1,WIDE2-1"],
      ["WIDE2-1", "WIDE2-2"],
      ["WIDE2-2", null],
      ["WIDE1-1,WIDE2-1", null],
      ["OH2RDK-7", "OH2RDK-7,WIDE2-1"],
      ["OH2RDK-7,RFONLY", "OH2RDK-7,WIDE2-1,RFONLY"],
    ]);
    expect(wideOpen(p("TCPIP"))).toBe(false);
  });

  it("Direct leaves only RFONLY or NOGATE", () => {
    expect(direct(p("WIDE1-1,WIDE2-1,RFONLY"))).toEqual(["RFONLY"]);
    expect(direct(p("OH2RDK-7"))).toEqual([]);
  });

  it("Radio only puts RFONLY last or takes it and NOGATE away, and shows for either", () => {
    expect(withRadioOnly(p("WIDE2-2"), true)).toEqual(["WIDE2-2", "RFONLY"]);
    expect(withRadioOnly(p("WIDE2-2,NOGATE"), false)).toEqual(["WIDE2-2"]);
    expect([radioOnly(p("WIDE2-2,RFONLY")), radioOnly(p("WIDE2-2,NOGATE")), radioOnly(p("WIDE2-2"))]).toEqual([
      true,
      true,
      false,
    ]);
  });

  it("Wide-area digipeater is off where it would make a PATH that warns", () => {
    for (const text of ["RELAY", "WIDE3-1", "TRACE", "WIDE1-1,WIDE1-1"]) expect(wideOpen(p(text)), text).toBe(false);
  });

  it("never make a PATH that warns, from any start that does not", () => {
    const seen = new Set<string>();
    const walk = (path: string[], depth: number): void => {
      const key = path.join(",");
      if (seen.has(key) || depth > 5) return;
      seen.add(key);
      expect(judge(path).level, key).toBe("");
      const next = [direct(path), withRadioOnly(path, !radioOnly(path))];
      if (fillInOpen(path)) next.push(withFillIn(path));
      if (wideOpen(path)) next.push(withWide(path));
      const lead = namedLead(path);
      if (lead.length < 2)
        for (const call of ["OH2RDK-7", "OH2RCH-2"]) if (!lead.includes(call)) next.push(withCall(path, call));
      for (const one of next) walk(one, depth + 1);
    };
    for (const text of starts) walk(p(text), 0);
    expect(seen.size).toBeGreaterThan(10);
  });
});

describe("a digipeater picked from the list", () => {
  it("goes after the named ones in place of the generic hops, the hops in all kept up to two", () => {
    expect(withCall(p("WIDE1-1,WIDE2-1"), "OH2RCH-2")).toEqual(["OH2RCH-2", "WIDE2-1"]);
    expect(withCall(p("WIDE2-2"), "OH2RCH-2")).toEqual(["OH2RCH-2", "WIDE2-1"]);
    expect(withCall(p(""), "OH2RCH-2")).toEqual(["OH2RCH-2"]);
    expect(withCall(p("OH2RCH-2,WIDE2-1"), "OH2RDU")).toEqual(["OH2RCH-2", "OH2RDU"]);
    expect(withCall(p("WIDE3-3,RFONLY"), "OH2RCH-2")).toEqual(["OH2RCH-2", "WIDE2-1", "RFONLY"]);
  });

  it("follows the named digipeaters at the start of the PATH", () => {
    expect(namedLead(p("OH2RCH-2,OH2RDU,WIDE2-1"))).toEqual(["OH2RCH-2", "OH2RDU"]);
    expect(namedLead(p("WIDE1-1,OH2RDU"))).toEqual([]);
  });
});

describe("the × of a station", () => {
  it("takes one off a generic alias, and removes any other element", () => {
    expect(withoutHop(p("WIDE1-1,WIDE2-2"), 0)).toEqual(["WIDE2-2"]);
    expect(withoutHop(p("WIDE1-1,WIDE2-2"), 2)).toEqual(["WIDE1-1", "WIDE2-1"]);
    expect(withoutHop(p("WIDE1-1,WIDE2-1,RFONLY"), 1)).toEqual(["WIDE1-1", "RFONLY"]);
    expect(withoutHop(p("OH2RDK-7,WIDE2-1"), 0)).toEqual(["WIDE2-1"]);
  });
});
