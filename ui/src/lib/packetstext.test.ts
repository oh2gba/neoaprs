import { describe, expect, it } from "vitest";
import { clockText, dateTimeText } from "@/lib/format";
import { packetsFileName, packetsText, zoneText } from "@/lib/packetstext";
import { pageRadios } from "@/lib/radios";
import { packet, radioRow, radiosTopic } from "@/test/fixtures";

const radios = pageRadios(radiosTopic(radioRow(1, "kenwood-tnc2")), null);
const at = new Date(2026, 10, 29, 14, 5, 9);
const newestFirst = [
  packet(3, { direction: "out", route: "", tnc2: "OH2GBA>APZNEO:>on the air" }),
  packet(2, { via: "is", route: "", source: "OH2ABC", tnc2: "OH2ABC>APRS,TCPIP*,qAC,T2FINLAND:>x" }),
  packet(1),
];

describe("packetsText", () => {
  it("heads the file with the version, the time and its zone, then the filter, or none", () => {
    const lines = packetsText(newestFirst, radios, "  ", at, "0.31.0").split("\n");
    expect(lines[0]).toBe(`NeoAPRS 0.31.0 packets, ${dateTimeText(at.toISOString())} ${zoneText(at)}`);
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

  it("writes only the heads for an empty list", () => {
    expect(packetsText([], radios, "zzz", at, "0.31.0").split("\n")).toHaveLength(3);
  });
});

describe("zoneText", () => {
  it("says the offset of the viewer's time as UTC+HH:MM", () => {
    const east = -at.getTimezoneOffset();
    const sign = east < 0 ? "-" : "+";
    const hh = String(Math.floor(Math.abs(east) / 60)).padStart(2, "0");
    const mm = String(Math.abs(east) % 60).padStart(2, "0");
    expect(zoneText(at)).toBe(`UTC${sign}${hh}:${mm}`);
  });
});

describe("packetsFileName", () => {
  it("is neoaprs-packets-YYYYMMDD-HHMM.txt in the viewer's time", () => {
    expect(packetsFileName(at)).toBe("neoaprs-packets-20261129-1405.txt");
  });
});
