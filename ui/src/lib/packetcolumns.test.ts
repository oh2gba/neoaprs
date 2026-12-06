import { describe, expect, it } from "vitest";
import { clampWidth, formatWidths, parseHidden, parseWidths, shownColumns } from "@/lib/packetcolumns";

describe("the packets table's columns as stored", () => {
  it("reads the hidden columns, leaving out an unknown word and a repeated one", () => {
    expect(parseHidden("dir,nothing,path,dir")).toEqual(["dir", "path"]);
    expect(parseHidden(null)).toEqual([]);
  });

  it("reads the widths back as written, leaving out an unknown column and a width out of range", () => {
    expect(parseWidths(formatWidths({ time: 64, via: 80 }))).toEqual({ time: 64, via: 80 });
    expect(parseWidths("time:5,via:-3,source:9999,type:7.5,data:,nothing:80,path:120")).toEqual({ path: 120 });
    expect(parseWidths(null)).toEqual({});
  });

  it("keeps a width between a few letters and the widest a column may be", () => {
    expect([clampWidth(0), clampWidth(80.4), clampWidth(5000)]).toEqual([32, 80, 1200]);
  });

  it("shows every column of the form when all are hidden", () => {
    expect(shownColumns("raw", ["time", "dir", "via", "packet"])).toEqual(["time", "dir", "via", "packet"]);
    expect(shownColumns("raw", ["dir", "source"])).toEqual(["time", "via", "packet"]);
  });
});
