import { describe, expect, it } from "vitest";
import { t } from "@/i18n";
import { dataField, infoField, pathParts, typeWord } from "@/lib/packetparts";
import { filterPackets } from "@/lib/packets";
import type { DecodedPosition, PacketRow } from "@/protocol/protocol";
import { packet } from "@/test/fixtures";

const message = (addressee: string, ids: { ack?: string; rej?: string } = {}): PacketRow =>
  packet(2, {
    kind: "message",
    decoded: {
      type: "message",
      addressee,
      text: ids.ack === undefined && ids.rej === undefined ? "hello" : "",
      msg_id: null,
      ack_id: ids.ack ?? null,
      rej_id: ids.rej ?? null,
    },
  });

describe("the path of a packet in hops", () => {
  it("puts the mark of a path cut on the Mercury radio first, also where no hop is left", () => {
    expect(pathParts(packet(1, { path: ["OH2RCH-2*", "WIDE2-1"], path_cut: true }))).toEqual({
      kind: "hops",
      hops: [
        { call: "OH2RCH-2", state: "now" },
        { call: "WIDE2-1", state: "left" },
      ],
      internet: false,
      cut: true,
    });
    expect(pathParts(packet(1, { path: [], path_cut: true }))).toEqual({
      kind: "hops",
      hops: [],
      internet: false,
      cut: true,
    });
  });

  it("marks the hop with the * as the one that sent it, those before it used, those after it not used yet", () => {
    expect(pathParts(packet(1, { path: ["OH2RDK-7", "OH2RCH-2*", "WIDE2-1"] }))).toEqual({
      kind: "hops",
      hops: [
        { call: "OH2RDK-7", state: "used" },
        { call: "OH2RCH-2", state: "now" },
        { call: "WIDE2-1", state: "left" },
      ],
      internet: false,
    });
  });

  it("has every hop not used yet for a packet with no * (one of ours as it went out)", () => {
    expect(pathParts(packet(1, { direction: "out", path: ["WIDE1-1", "WIDE2-1"] }))).toEqual({
      kind: "hops",
      hops: [
        { call: "WIDE1-1", state: "left" },
        { call: "WIDE2-1", state: "left" },
      ],
      internet: false,
    });
  });

  it("is Direct for an empty path, and the internet for a packet from APRS-IS or a path with TCPIP or a q construct", () => {
    expect(pathParts(packet(1, { path: [] }))).toEqual({ kind: "direct" });
    expect(pathParts(packet(1, { via: "is", path: [] }))).toEqual({ kind: "internet" });
    expect(pathParts(packet(1, { path: ["TCPIP*", "qAC", "T2FINLAND"] }))).toEqual({ kind: "internet" });
    expect(pathParts(packet(1, { path: ["qAR", "OH2Y"] }))).toEqual({ kind: "internet" });
    expect(pathParts(packet(1, { path: ["qAr", "OH2Y"] })), "a lower-case q construct").toEqual({ kind: "internet" });
    expect(pathParts(packet(1, { via: "is", path: ["qAo", "OH2Y"] }))).toEqual({ kind: "internet" });
    expect(pathParts(packet(1, { path: ["QUALITY"] })).kind).toBe("hops");
  });

  it("keeps the hops a packet took on the air before an iGate put it on the internet, then the internet", () => {
    expect(pathParts(packet(1, { via: "is", path: ["OH2RDK-7*", "WIDE2-1", "qAR", "OH2IGT"] }))).toEqual({
      kind: "hops",
      hops: [
        { call: "OH2RDK-7", state: "now" },
        { call: "WIDE2-1", state: "left" },
      ],
      internet: true,
    });
  });
});

describe("the data of a packet", () => {
  it("is the information field after its type character, as sent", () => {
    const row = packet(1, { tnc2: "OH2GBA>APZNEO,WIDE1-1::EA8EE-2  :Ola!{1054" });
    expect(infoField(row)).toBe(":EA8EE-2  :Ola!{1054");
    expect(dataField(row)).toBe("EA8EE-2  :Ola!{1054");
    expect(dataField(packet(1, { tnc2: "OH2XYZ>APDR16:=6010.00N/02450.00E$ On the way: home" }))).toBe(
      "6010.00N/02450.00E$ On the way: home",
    );
    expect(dataField(packet(1, { tnc2: "OH2XYZ>APDR16:" }))).toBe("");
  });

  it("reads the bytes of a comment that are UTF-8 as its letters, and leaves any others as they came", () => {
    const utf8 = String.fromCharCode(...new TextEncoder().encode("!6011.50N/02446.10E[Pyöräilemässä"));
    expect(dataField(packet(1, { tnc2: `OH2LRA-5>APLRT1:${utf8}` }))).toBe("6011.50N/02446.10E[Pyöräilemässä");
  });

  it("is the comment, with the status it names, for a Mic-E packet, whose bytes are no text", () => {
    const mice = (tnc2: string, comment: string): PacketRow => {
      const base = packet(1);
      return packet(1, { tnc2, decoded: { ...(base.decoded as DecodedPosition), comment } });
    };
    const info = "`(_f\u00e9Oj/>=Hello^";
    expect(dataField(mice(`OH2LRA-5>S32UVT:${info}`, "Mic-E: En Route - Hello"))).toBe("Mic-E: En Route - Hello");
    expect(dataField(mice(`OH2LRA-5>S32UVT:'abc`, ""))).toBe("");
    expect(dataField(packet(1, { tnc2: "OH2LRA-5>S32UVT:`(_f\u00e9Oj/" }))).toBe("");
    expect(dataField(mice("OH2LRA-5>APRS:!6007.47NN02429.82E#`x", "other"))).toBe("6007.47NN02429.82E#`x");
  });

  it("reads each run of UTF-8 as letters, so that one stray byte or a cut letter spoils nothing else", () => {
    const bytes = (text: string) => String.fromCharCode(...new TextEncoder().encode(text));
    const cut = bytes(">Pyörä-ajelulla ö").slice(0, -1);
    expect(dataField(packet(1, { tnc2: `OH2LRA-5>APLRT1:${cut}` }))).toBe("Pyörä-ajelulla \u00c3");
    const stray = `${bytes(">Pyörä")}\u00e9${bytes(" ö")}`;
    expect(dataField(packet(1, { tnc2: `OH2LRA-5>APLRT1:${stray}` }))).toBe("Pyörä\u00e9 ö");
  });
});

describe("the type of a packet in one word", () => {
  it("is what the daemon decoded", () => {
    expect(t(typeWord(packet(1)))).toBe("Position");
    expect(t(typeWord(message("OH2GBA")))).toBe("Message");
    expect(t(typeWord(message("BLN1")))).toBe("Bulletin");
    expect(t(typeWord(message("OH2GBA", { ack: "12" })))).toBe("Ack");
    expect(t(typeWord(message("OH2GBA", { rej: "12" })))).toBe("Reject");
    expect(
      t(
        typeWord(
          packet(1, {
            kind: "status",
            decoded: { type: "status", text: "x", timestamp: null, locator: null, frequency: null },
          }),
        ),
      ),
    ).toBe("Status");
    expect(
      t(
        typeWord(
          packet(1, {
            kind: "other",
            decoded: { type: "telemetry", sequence: 1, analog: [1], bits: "", comment: "" },
          }),
        ),
      ),
    ).toBe("Telemetry");
    expect(
      t(
        typeWord(
          packet(1, {
            kind: "other",
            decoded: { type: "other", kind: "weather", text: "_x", weather: null, items: null, timestamp: null },
          }),
        ),
      ),
    ).toBe("Weather");
    expect(
      t(typeWord(packet(1, { kind: "undecoded", decoded: { type: "undecoded", code: "damaged", text: "x" } }))),
    ).toBe("Unreadable");
  });

  it("is Weather for a weather station's position, and Third-party for a packet an iGate put on the air", () => {
    const base = packet(1);
    if (base.decoded.type !== "position") throw new Error("the fixture is a position");
    const weather = {
      wind_dir: null,
      wind_kmh: null,
      gust_kmh: null,
      temp_c: 3,
      humidity: null,
      pressure_hpa: null,
      rain_1h_mm: null,
      rain_24h_mm: null,
      rain_today_mm: null,
      luminosity: null,
      snow_mm: null,
      rain_counter: null,
      raw: "t037",
    };
    expect(t(typeWord(packet(1, { decoded: { ...base.decoded, weather } })))).toBe("Weather");
    expect(t(typeWord(packet(1, { via: "rf-gated", gate: "OH7JHF-1" })))).toBe("Third-party");
  });

  it("is a word of the filter, as the name of the destination is", () => {
    const rows = [packet(1, { device: "APRSdroid" }), message("OH2GBA")];
    expect(filterPackets(rows, "aprsdroid").map((r) => r.id)).toEqual([1]);
    expect(filterPackets(rows, "message")).toHaveLength(1);
  });
});
