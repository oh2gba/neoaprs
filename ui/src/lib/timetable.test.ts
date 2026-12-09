// A radio's timetable as the page reads, shows and stores it (lib/timetable.ts): rows of a UTC time and a frequency,
// shown and typed on the page's clock, the day bar around midnight.
import { describe, expect, it } from "vitest";
import {
  dayStretches,
  draftsOf,
  nextTime,
  nowMinute,
  offsetNow,
  readDrafts,
  reshown,
  rowsOf,
  shownMinute,
  textOf,
  utcMinuteOf,
} from "@/lib/timetable";
import { NOW } from "@/test/fixtures";

// NOW is 2026-10-21 12:00 UTC: 15:00 in Helsinki (UTC+3), 08:00 in New York (UTC-4)
const HELSINKI = "Europe/Helsinki";
const NEW_YORK = "America/New_York";

describe("the stored timetable", () => {
  it("is read in time order and written back the daemon's way", () => {
    const rows = rowsOf("18:00=3585000,06:00=7041000");
    expect(rows).toEqual([
      { minute: 360, hz: 7_041_000 },
      { minute: 1080, hz: 3_585_000 },
    ]);
    expect(textOf(rows)).toBe("06:00=7041000,18:00=3585000");
    expect(rowsOf("")).toEqual([]);
    expect(rowsOf("6:00=7041000"), "not the stored form").toEqual([]);
  });
});

describe("the times on the page's clock", () => {
  it("are UTC with the UTC setting, the viewer's own time without it", () => {
    expect(shownMinute(360, NOW, "UTC")).toBe(360);
    expect(shownMinute(360, NOW, HELSINKI)).toBe(9 * 60);
    expect(shownMinute(1380, NOW, HELSINKI), "23:00 UTC is 02:00 the next morning").toBe(2 * 60);
    expect(shownMinute(60, NOW, NEW_YORK), "01:00 UTC is 21:00 the evening before").toBe(21 * 60);
  });

  it("are typed on the page's clock and stored in UTC; a time that is none is null", () => {
    expect(utcMinuteOf("09:00", NOW, HELSINKI)).toBe(360);
    expect(utcMinuteOf("0200", NOW, HELSINKI)).toBe(23 * 60);
    expect(utcMinuteOf("6.30", NOW, "UTC")).toBe(390);
    expect(utcMinuteOf("21:00", NOW, NEW_YORK)).toBe(60);
    for (const wrong of ["", "24:00", "12:60", "noon", "1:2"]) expect(utcMinuteOf(wrong, NOW, "UTC"), wrong).toBeNull();
  });

  it("are the fields of the stored rows, the frequency in MHz as it was typed, never rounded to another", () => {
    expect(draftsOf(rowsOf("06:00=7041000,18:00=3585000,20:00=7047500"), NOW, HELSINKI)).toEqual([
      { time: "09:00", mhz: "7.041", minute: 360 },
      { time: "21:00", mhz: "3.585", minute: 1080 },
      { time: "23:00", mhz: "7.0475", minute: 1200 },
    ]);
  });

  it("keep their UTC minute across a change of summer time, and are shown again at the new offset", () => {
    const winter = NOW + 5 * 24 * 3_600_000; // 26 October: Helsinki is UTC+2
    expect(offsetNow(NOW, HELSINKI)).not.toBe(offsetNow(winter, HELSINKI));
    const drafts = [...draftsOf(rowsOf("06:00=7041000"), NOW, HELSINKI), { time: "21:00", mhz: "3.585" }];
    const read = readDrafts(drafts, winter, HELSINKI);
    expect(read.rows === null ? null : textOf(read.rows), "only the typed time at the new offset").toBe(
      "06:00=7041000,19:00=3585000",
    );
    expect(reshown(drafts, winter, HELSINKI).map((d) => d.time)).toEqual(["08:00", "21:00"]);
  });
});

describe("the fields", () => {
  it("store the rows when every field is right, in UTC", () => {
    const read = readDrafts(
      [
        { time: "21:00", mhz: "3,585" },
        { time: "09:00", mhz: "7.041" },
      ],
      NOW,
      HELSINKI,
    );
    expect(read.rows === null ? null : textOf(read.rows)).toBe("06:00=7041000,18:00=3585000");
  });

  it("store nothing with a wrong time, a time twice or a frequency that is none, and say which field", () => {
    const read = readDrafts(
      [
        { time: "06:00", mhz: "7.041" },
        { time: "06:00", mhz: "3.585" },
        { time: "25:00", mhz: "x" },
      ],
      NOW,
      "UTC",
    );
    expect(read.rows).toBeNull();
    expect(read.wrongTime).toEqual([false, true, true]);
    expect(read.wrongMhz).toEqual([false, false, true]);
  });

  it("give a new row the first free whole hour after the last row's", () => {
    expect(nextTime([], NOW, HELSINKI)).toBe("15:00");
    expect(nextTime([{ time: "06:00", mhz: "" }], NOW, "UTC")).toBe("07:00");
    expect(
      nextTime(
        [
          { time: "23:00", mhz: "" },
          { time: "00:00", mhz: "" },
        ],
        NOW,
        "UTC",
      ),
    ).toBe("01:00");
  });

  it("read the times typed as the field does and compare them by minute", () => {
    expect(nextTime([{ time: "6:30", mhz: "" }], NOW, "UTC")).toBe("07:00");
    expect(
      nextTime(
        [
          { time: "9:00", mhz: "" },
          { time: "8.00", mhz: "" },
        ],
        NOW,
        "UTC",
      ),
    ).toBe("10:00");
  });
});

describe("the day bar", () => {
  it("holds each row from its time to the next one's, the last over midnight into the morning", () => {
    expect(dayStretches(rowsOf("06:00=7041000,18:00=3585000"), NOW, "UTC")).toEqual([
      { from: 0, to: 360, hz: 3_585_000, tone: 1 },
      { from: 360, to: 1080, hz: 7_041_000, tone: 0 },
      { from: 1080, to: 1440, hz: 3_585_000, tone: 1 },
    ]);
  });

  it("is drawn on the page's clock: a row over the viewer's midnight is two stretches", () => {
    expect(dayStretches(rowsOf("06:00=7041000,22:00=3585000"), NOW, HELSINKI)).toEqual([
      { from: 0, to: 60, hz: 7_041_000, tone: 0 },
      { from: 60, to: 540, hz: 3_585_000, tone: 1 },
      { from: 540, to: 1440, hz: 7_041_000, tone: 0 },
    ]);
  });

  it("is one frequency all day for a single row, and nothing without rows", () => {
    expect(dayStretches(rowsOf("12:00=14105000"), NOW, "UTC")).toEqual([
      { from: 0, to: 720, hz: 14_105_000, tone: 0 },
      { from: 720, to: 1440, hz: 14_105_000, tone: 0 },
    ]);
    expect(dayStretches([], NOW, "UTC")).toEqual([]);
  });

  it("has its line at now on the page's clock", () => {
    expect(nowMinute(NOW, "UTC")).toBe(720);
    expect(nowMinute(NOW, HELSINKI)).toBe(900);
  });
});
