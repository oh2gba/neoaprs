import { describe, expect, it } from "vitest";
import { clockText, takeClock } from "@/lib/format";
import { packetsFileName, packetsText } from "@/lib/packetstext";
import { pageRadios } from "@/lib/radios";
import { packet, radioRow, radiosTopic } from "@/test/fixtures";

const radios = pageRadios(radiosTopic(radioRow(1, "kenwood-tnc2")), null);
const at = new Date("2026-11-29T12:05:09Z");
const newestFirst = [
  packet(3, { direction: "out", route: "", tnc2: "OH2GBA>APZNEO:>on the air" }),
  packet(2, { via: "is", route: "", source: "OH2ABC", tnc2: "OH2ABC>APRS,TCPIP*,qAC,T2FINLAND:>x" }),
  packet(1),
];

describe("packetsText", () => {
  it("heads the file with the version, the time and its zone on the station's clock, then the filter, or none", () => {
    const lines = packetsText(newestFirst, radios, "  ", at, "0.31.0").split("\n");
    expect(lines[0]).toBe("NeoAPRS 0.31.0 packets, 2026-11-29 14:05:09 UTC+2");
    takeClock({ "units/utc": "true" });
    expect(packetsText(newestFirst, radios, "", at, "0.31.0").split("\n")[0]).toBe(
      "NeoAPRS 0.31.0 packets, 2026-11-29 12:05:09 UTC",
    );
    takeClock(undefined);
    expect(lines[1]).toBe("Filter: none");
    expect(packetsText(newestFirst, radios, " oh2 ", at, "0.31.0").split("\n")[1]).toBe("Filter: oh2");
  });

  it("writes one line per packet, oldest first: time, in or out, Via, the TNC2 line, route - summary", () => {
    const lines = packetsText(newestFirst, radios, "", at, "0.31.0").split("\n").slice(2);
    const [first, second, third] = newestFirst.map((row) => clockText(row.heard_at));
    expect(lines).toEqual([
      `${third}  in  Packet  OH2RDG>APN391,OH2RCH-2*:!6007.47NN02429.82E#  via OH2RCH-2 - Position report · 60.12000 N 24.49000 E`,
      `${second}  in  Internet  OH2ABC>APRS,TCPIP*,qAC,T2FINLAND:>x  Position report · 60.12000 N 24.49000 E`,
      `${first}  out  Packet  OH2GBA>APZNEO:>on the air  Position report · 60.12000 N 24.49000 E`,
      "",
    ]);
  });

  it("ends every line with \\n and keeps a line break inside a packet out of its line", () => {
    const text = packetsText([packet(1, { tnc2: "A>B:one\r\ntwo" })], radios, "", at, "0.31.0");
    expect(text.endsWith("\n")).toBe(true);
    expect(text).not.toContain("\r");
    expect(text.split("\n")).toHaveLength(4);
    expect(text).toContain("A>B:one two");
  });

  it("gives each line its date as well when the list spans more than one day", () => {
    const days = [
      packet(2, { heard_at: "2026-11-29T08:00:00Z", tnc2: "A>B:two" }),
      packet(1, { heard_at: "2026-11-28T20:00:00Z", tnc2: "A>B:one" }),
    ];
    const lines = packetsText(days, radios, "", at, "0.31.0").split("\n").slice(2);
    expect(lines[0]?.startsWith("2026-11-28 22:00:00  in")).toBe(true);
    expect(lines[1]?.startsWith("2026-11-29 10:00:00  in")).toBe(true);
  });

  it("writes only the heads for an empty list", () => {
    expect(packetsText([], radios, "zzz", at, "0.31.0").split("\n")).toHaveLength(3);
  });
});

describe("packetsFileName", () => {
  it("is neoaprs-packets-YYYYMMDD-HHMM.txt on the station's clock", () => {
    expect(packetsFileName(at)).toBe("neoaprs-packets-20261129-1405.txt");
    takeClock({ "units/utc": "true" });
    expect(packetsFileName(at)).toBe("neoaprs-packets-20261129-1205.txt");
  });
});
