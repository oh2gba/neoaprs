import { beforeEach, describe, expect, it } from "vitest";
import { setLocale } from "@/i18n";
import { takeClock } from "@/lib/format";
import {
  DAYS,
  NOTE_MAX,
  TIMES,
  timeChoices,
  callsOf,
  dayChoices,
  draftOn,
  DIAL,
  dialOfNumber,
  draftOk,
  ended,
  groups,
  pastGroups,
  hasCall,
  instants,
  mayPostAs,
  newCount,
  noteOf,
  postCommand,
  startDraft,
  boardDial,
  timeLabel,
  tooFar,
  tooLong,
  whenText,
  type SkedDraft,
} from "@/lib/skeds";
import { NOW, sked, skedsState } from "@/test/fixtures";

// The fixtures' time is Wednesday 21 October 2026, 12:00 UTC. The station's clock is UTC unless a
// test says otherwise; the viewer is in Helsinki (src/test/setup.ts).
const UTC = { "units/utc": "true" };
beforeEach(() => takeClock(UTC));
const FREQUENCIES = skedsState().frequencies;
const draft = (extra: Partial<SkedDraft> = {}): SkedDraft => ({
  day: "2026-10-22",
  from: "18:00",
  to: "20:00",
  dial: "7.0541 MHz USB",
  typed: false,
  note: "",
  ...extra,
});
const at = (hours: number) => new Date(NOW + hours * 3_600_000).toISOString().slice(0, 19) + "Z";

describe("the times of the form", () => {
  it("are the 48 half hours of a day", () => {
    expect(TIMES).toHaveLength(48);
    expect(TIMES[0]).toBe("00:00");
    expect(TIMES[1]).toBe("00:30");
    expect(TIMES.at(-1)).toBe("23:30");
  });

  it("makes To after From the same day, and To at or before From the next day", () => {
    expect(instants(draft())).toEqual({
      from: Date.parse("2026-10-22T18:00:00Z"),
      to: Date.parse("2026-10-22T20:00:00Z"),
    });
    expect(instants(draft({ from: "22:00", to: "02:00" }))).toEqual({
      from: Date.parse("2026-10-22T22:00:00Z"),
      to: Date.parse("2026-10-23T02:00:00Z"),
    });
    expect(instants(draft({ from: "18:00", to: "18:00" }))).toEqual({
      from: Date.parse("2026-10-22T18:00:00Z"),
      to: Date.parse("2026-10-23T18:00:00Z"),
    });
    expect(instants(draft({ from: "23:30", to: "00:00" }))?.to).toBe(Date.parse("2026-10-23T00:00:00Z"));
  });

  it("is never longer than 24 hours, whatever From and To are", () => {
    for (const from of TIMES) {
      for (const to of TIMES) {
        const span = (instants(draft({ from, to }))?.to ?? 0) - (instants(draft({ from, to }))?.from ?? 0);
        expect(span).toBeGreaterThan(0);
        expect(span).toBeLessThanOrEqual(24 * 3_600_000);
      }
    }
  });

  it("is none for a day or a time that is not one, and takes a joined test's own minutes", () => {
    expect(instants(draft({ day: "" }))).toBeNull();
    expect(instants(draft({ day: "22 Oct" }))).toBeNull();
    expect(instants(draft({ to: "24:00" }))).toBeNull();
    expect(instants(draft({ from: "18:5" }))).toBeNull();
    expect(instants(draft({ from: "18:15" }))?.from).toBe(Date.parse(`${draft().day}T18:15:00Z`));
  });

  it("offers the half hours for From and To, and a time of the draft between them", () => {
    expect(timeChoices(draft())).toEqual(TIMES);
    const odd = timeChoices(draft({ from: "18:15", to: "19:45" }));
    expect(odd).toHaveLength(TIMES.length + 2);
    expect(odd.slice(odd.indexOf("18:00"), odd.indexOf("20:00") + 1)).toEqual([
      "18:00",
      "18:15",
      "18:30",
      "19:00",
      "19:30",
      "19:45",
      "20:00",
    ]);
  });
});

describe("the days of the form", () => {
  it("are the next 30 UTC days, today first", () => {
    const days = dayChoices(NOW);
    expect(days).toHaveLength(DAYS);
    expect(days[0]?.value).toBe("2026-10-21");
    expect(days[1]?.value).toBe("2026-10-22");
    expect(days.at(-1)?.value).toBe("2026-11-19");
  });

  it("are the UTC days even when the UTC day is not the viewer's", () => {
    expect(dayChoices(Date.parse("2026-10-21T23:59:00Z"))[0]?.value).toBe("2026-10-21");
    expect(dayChoices(Date.parse("2026-10-22T00:00:00Z"))[0]?.value).toBe("2026-10-22");
  });

  it("are written in the language of the page, weekday first", () => {
    setLocale("en");
    expect(dayChoices(NOW)[0]?.label).toBe("Wed 21 Oct");
    setLocale("de");
    expect(dayChoices(NOW)[0]?.label).toMatch(/^Mi/);
    setLocale("en");
  });

  it("never offer a start more than 30 days after any moment of today, at the latest half hour of the last day", () => {
    for (const now of [Date.parse("2026-10-21T00:00:00Z"), NOW, Date.parse("2026-10-21T23:59:59Z")]) {
      const last = dayChoices(now).at(-1)?.value ?? "";
      expect(tooFar(draft({ day: last, from: "23:30", to: "00:30" }), now)).toBe(false);
    }
    // The day after the last the form offers, half an hour past the 30 days.
    expect(tooFar(draft({ day: "2026-11-20", from: "12:30" }), NOW)).toBe(true);
    expect(tooFar(draft({ day: "2026-11-20", from: "12:00" }), NOW)).toBe(false);
  });
});

describe("the form as it opens", () => {
  it("starts at the next half hour for an hour, on the first dial the project suggests", () => {
    expect(startDraft(NOW, FREQUENCIES)).toEqual({
      day: "2026-10-21",
      from: "12:00",
      to: "13:00",
      dial: "3.5850 MHz USB",
      typed: false,
      note: "",
    });
    expect(startDraft(NOW + 60_000, FREQUENCIES)).toMatchObject({ from: "12:30", to: "13:30" });
  });

  it("starts on the dial of the station's Mercury radio when it has one: chosen when listed, else as the number typed", () => {
    expect(startDraft(NOW, FREQUENCIES, "14.1070 MHz USB")).toMatchObject({ dial: "14.1070 MHz USB", typed: false });
    expect(startDraft(NOW, FREQUENCIES, "14.1095 MHz USB")).toMatchObject({ dial: "14.1095", typed: true });
    expect(startDraft(NOW, [], null)).toMatchObject({ dial: "", typed: true });
    expect([boardDial(14_109_530), boardDial(144_800_000), boardDial(475_000)]).toEqual([
      "14.1095 MHz USB",
      null,
      "0.4750 MHz USB",
    ]);
  });

  it("goes over midnight to the next UTC day", () => {
    expect(startDraft(Date.parse("2026-10-21T23:40:00Z"), FREQUENCIES)).toMatchObject({
      day: "2026-10-22",
      from: "00:00",
      to: "01:00",
    });
  });

  it("asks for a dial to be typed where the project suggests none", () => {
    expect(startDraft(NOW, [])).toMatchObject({ dial: "", typed: true });
  });
});

describe("the dial", () => {
  it("is typed as the number of MHz alone, with a point or a comma, and goes as the board writes it, always USB", () => {
    expect(dialOfNumber("28.140")).toBe("28.1400 MHz USB");
    expect(dialOfNumber("28.14")).toBe("28.1400 MHz USB");
    expect(dialOfNumber("28,140")).toBe("28.1400 MHz USB");
    expect(dialOfNumber(" 7.0541 ")).toBe("7.0541 MHz USB");
    expect(dialOfNumber("7")).toBe("7.0000 MHz USB");
    for (const text of ["28.140", "28.14", "28,140", "7.0541", "7"])
      expect(dialOfNumber(text) ?? "", text).toMatch(DIAL);
  });

  it("is none for too many decimals, letters, a unit typed, three digits or nothing", () => {
    for (const text of [
      "",
      " ",
      "7.05412",
      "28.14a",
      "abc",
      "7.0541 MHz USB",
      "7.0541 MHz LSB",
      "107.0541",
      "7.",
      ".5",
      "7..1",
    ]) {
      expect(dialOfNumber(text), text).toBeNull();
    }
  });

  it("matches the form the daemon and the server take", () => {
    expect("7.0541 MHz USB").toMatch(DIAL);
    expect("3.6150 MHz LSB").toMatch(DIAL);
    expect("7.05 MHz USB").not.toMatch(DIAL);
  });
});

describe("the note", () => {
  it("fits at 80 characters once trimmed, counted as characters", () => {
    expect(NOTE_MAX).toBe(80);
    const fits = (note: string) => draftOk(draft({ note }), NOW);
    expect(fits("")).toBe(true);
    expect(fits(`  ${"x".repeat(80)} `)).toBe(true);
    expect(fits("x".repeat(81))).toBe(false);
    expect(fits("é".repeat(80))).toBe(true);
    expect(fits("😀".repeat(80))).toBe(true);
    expect(fits("😀".repeat(81))).toBe(false);
  });
});

describe("whether the form is right", () => {
  it("is right with a day, times, a dial and a note that fit, and the sked not ended", () => {
    expect(draftOk(draft(), NOW)).toBe(true);
    expect(draftOk(draft({ note: "Mercury, 10 W" }), NOW)).toBe(true);
    expect(draftOk(draft({ dial: "14.1070 MHz USB" }), NOW)).toBe(true);
  });

  it("is not right for a sked that has ended, but is for one that is running", () => {
    expect(ended(draft({ day: "2026-10-21", from: "08:00", to: "10:00" }), NOW)).toBe(true);
    expect(draftOk(draft({ day: "2026-10-21", from: "08:00", to: "10:00" }), NOW)).toBe(false);
    expect(draftOk(draft({ day: "2026-10-21", from: "08:00", to: "13:00" }), NOW)).toBe(true);
    expect(draftOk(draft({ day: "2026-10-21", from: "08:00", to: "12:00" }), NOW)).toBe(false); // It ends this moment
  });

  it("takes To at or before From of today as the next day, which has not ended", () => {
    expect(draftOk(draft({ day: "2026-10-21", from: "18:00", to: "02:00" }), NOW)).toBe(true);
    // 24 hours from 08:00 reaches 08:00 tomorrow
    expect(draftOk(draft({ day: "2026-10-21", from: "08:00", to: "08:00" }), NOW)).toBe(true);
  });

  it("is not right with a dial that is not of the form, a typed one included, or a note over 80", () => {
    expect(draftOk(draft({ dial: "" }), NOW)).toBe(false);
    expect(draftOk(draft({ typed: true, dial: "7.0541 MHz USB" }), NOW)).toBe(false);
    expect(draftOk(draft({ typed: true, dial: "7.0541" }), NOW)).toBe(true);
    expect(draftOk(draft({ typed: true, dial: "7.05412" }), NOW)).toBe(false);
    expect(draftOk(draft({ note: "x".repeat(81) }), NOW)).toBe(false);
    expect(draftOk(draft({ note: "x".repeat(80) }), NOW)).toBe(true);
  });

  it("is not right for a day beyond the 30 the board takes", () => {
    expect(draftOk(draft({ day: "2026-11-20", from: "12:30" }), NOW)).toBe(false);
  });
});

describe("the command that posts", () => {
  it("has the two instants in UTC to the second, the dial in the form of the board and the trimmed note, and never the call", () => {
    expect(postCommand(draft({ typed: true, dial: "7,0541", note: "  Mercury, 10 W " }), NOW)).toEqual({
      cmd: "sked_post",
      from: "2026-10-22T18:00:00Z",
      to: "2026-10-22T20:00:00Z",
      dial: "7.0541 MHz USB",
      note: "Mercury, 10 W",
    });
  });

  it("has the end on the next day for a To that is not after From", () => {
    expect(postCommand(draft({ from: "22:00", to: "02:00" }), NOW)).toMatchObject({
      from: "2026-10-22T22:00:00Z",
      to: "2026-10-23T02:00:00Z",
    });
  });

  it("is none while the form is not right", () => {
    expect(postCommand(draft({ day: "2026-10-21", from: "08:00", to: "10:00" }), NOW)).toBeNull();
    expect(postCommand(draft({ dial: "x" }), NOW)).toBeNull();
    expect(postCommand(draft({ day: "" }), NOW)).toBeNull();
  });
});

describe("the call a sked may be posted under", () => {
  it("is an amateur's call, set, and no placeholder", () => {
    expect(mayPostAs("OH2GBA")).toBe(true);
    expect(mayPostAs("OH2GBA-7")).toBe(true);
    expect(mayPostAs("N0CALL")).toBe(false);
    expect(mayPostAs("")).toBe(false);
    expect(mayPostAs(null)).toBe(false);
    expect(mayPostAs("NOT A CALL")).toBe(false);
  });
});

describe("the rows of the board", () => {
  it("are the skeds to come in the order of their start, then end", () => {
    const rows = [
      sked("c", { from: at(30), to: at(32) }),
      sked("a", { from: at(2), to: at(3) }),
      sked("b", { from: at(2), to: at(4) }),
    ];
    expect(groups(rows, NOW).map((g) => g.rows[0]?.id)).toEqual(["a", "b", "c"]);
  });

  it("leave out a sked that has ended by the page's clock, and keep one that is running", () => {
    const rows = [
      sked("old", { from: at(-3), to: at(-1) }),
      sked("now", { from: at(-1), to: at(1) }),
      sked("end", { from: at(-2), to: at(0) }),
    ];
    expect(groups(rows, NOW).map((g) => g.rows[0]?.id)).toEqual(["now"]);
    expect(groups([sked("x", { to: "not a time" })], NOW)).toEqual([]);
  });

  it("are one row for skeds with the same times and dial, which lists the calls, and two for another dial or another end", () => {
    const rows = [
      sked("a", { call: "OH2AAA" }),
      sked("b", { call: "OH2BBB", ours: true }),
      sked("c", { call: "OH2CCC", dial: "14.1070 MHz USB" }),
      sked("d", { call: "OH2DDD", to: at(5) }),
    ];
    const found = groups(rows, NOW);
    expect(found).toHaveLength(3);
    const shared = found.find((g) => g.rows.length === 2);
    expect(callsOf(shared!)).toEqual(["OH2AAA", "OH2BBB"]);
    expect(shared?.ours.map((r) => r.id)).toEqual(["b"]);
    expect(found.filter((g) => g.rows.length === 1).map((g) => g.ours)).toEqual([[], []]);
  });

  it("know whether a call is on the row, our call without an SSID of 0 as the board has it", () => {
    const [row] = groups([sked("a", { call: "OH2GBA" }), sked("b", { call: "OH2XYZ-7" })], NOW);
    expect(hasCall(row, "OH2GBA")).toBe(true);
    expect(hasCall(row, "OH2GBA-0")).toBe(true);
    expect(hasCall(row, "oh2xyz-7")).toBe(true);
    expect(hasCall(row, "OH2XYZ")).toBe(false);
    expect(hasCall(row, null)).toBe(false);
  });

  it("have the note on one line: the one note, or each with its call when there are several, and none when nobody wrote one", () => {
    expect(noteOf(groups([sked("a", { note: "Mercury, 10 W" })], NOW)[0])).toBe("Mercury, 10 W");
    expect(noteOf(groups([sked("a")], NOW)[0])).toBe("");
    expect(
      noteOf(
        groups(
          [
            sked("a", { call: "OH2AAA", note: "one" }),
            sked("b", { call: "OH2BBB", note: "" }),
            sked("c", { call: "OH2CCC", note: "two" }),
          ],
          NOW,
        )[0],
      ),
    ).toBe("OH2AAA: one; OH2CCC: two");
    expect(noteOf(groups([sked("a", { call: "OH2AAA", note: "one" }), sked("b", { call: "OH2BBB" })], NOW)[0])).toBe(
      "OH2AAA: one",
    );
  });
});

describe("the words of a row", () => {
  it("write the time in UTC with the tick, the end with its day when it is another", () => {
    setLocale("en");
    expect(whenText("2026-11-14T18:00:00Z", "2026-11-14T20:00:00Z")).toBe("Sat 14 Nov 18:00 to 20:00\u00a0UTC");
    expect(whenText("2026-11-14T22:00:00Z", "2026-11-15T02:00:00Z")).toBe(
      "Sat 14 Nov 22:00 to Sun 15 Nov 02:00\u00a0UTC",
    );
  });

  it("write the viewer's own time without it, with the zone's offset, and the day as the viewer has it", () => {
    takeClock(undefined);
    expect(whenText("2026-11-14T18:00:00Z", "2026-11-14T20:00:00Z")).toBe("Sat 14 Nov 20:00 to 22:00\u00a0UTC+2");
    expect(whenText("2026-11-14T21:00:00Z", "2026-11-14T23:00:00Z")).toBe(
      "Sat 14 Nov 23:00 to Sun 15 Nov 01:00\u00a0UTC+2",
    );
    setLocale("ja");
    expect(whenText("2026-11-14T18:00:00Z", "2026-11-14T20:00:00Z")).toMatch(/20:00〜22:00\u00a0UTC\+2$/);
  });

  it("give the start its own zone when the clock changes during the test", () => {
    takeClock(undefined);
    expect(whenText("2026-10-24T23:00:00Z", "2026-10-25T03:00:00Z")).toBe("Sun 25 Oct 02:00 UTC+3 to 05:00\u00a0UTC+2");
  });

  it("label the form's times with the clock's zone at the start", () => {
    expect(timeLabel(draft(), NOW)).toBe("Time (UTC)");
    takeClock(undefined);
    expect(timeLabel(draft(), NOW)).toBe("Time (UTC+3)");
    expect(timeLabel(draft({ day: "2026-11-02" }), NOW)).toBe("Time (UTC+2)");
    expect(timeLabel(draft({ day: "" }), NOW)).toBe("Time (UTC+3)");
  });
});

describe("the form on the viewer's clock", () => {
  beforeEach(() => takeClock(undefined));

  it("reads the day and times in the viewer's time and posts the same moment in UTC", () => {
    expect(instants(draft({ from: "21:00", to: "23:00" }))).toEqual({
      from: Date.parse("2026-10-22T18:00:00Z"),
      to: Date.parse("2026-10-22T20:00:00Z"),
    });
    expect(postCommand(draft({ from: "21:00", to: "23:00" }), NOW)).toMatchObject({
      from: "2026-10-22T18:00:00Z",
      to: "2026-10-22T20:00:00Z",
    });
  });

  it("turns the UTC day near midnight: a test after midnight here is the evening before in UTC", () => {
    expect(postCommand(draft({ day: "2026-10-23", from: "00:30", to: "02:00" }), NOW)).toMatchObject({
      from: "2026-10-22T21:30:00Z",
      to: "2026-10-22T23:00:00Z",
    });
    expect(postCommand(draft({ day: "2026-10-22", from: "23:00", to: "01:00" }), NOW)).toMatchObject({
      from: "2026-10-22T20:00:00Z",
      to: "2026-10-22T22:00:00Z",
    });
  });

  it("counts the hours over a change of summer time as they are", () => {
    // Helsinki leaves summer time on 25 October 2026 at 04:00: 02:00 to 06:00 is five hours.
    const at = instants(draft({ day: "2026-10-25", from: "02:00", to: "06:00" }));
    expect(at).toEqual({ from: Date.parse("2026-10-24T23:00:00Z"), to: Date.parse("2026-10-25T04:00:00Z") });
    // To before From is the next day on the clock, which that night is 25 hours later.
    const over = instants(draft({ day: "2026-10-24", from: "23:00", to: "23:00" }));
    expect(over).toEqual({ from: Date.parse("2026-10-24T20:00:00Z"), to: Date.parse("2026-10-25T21:00:00Z") });
    // The board takes 24 hours at most: that one is not posted, a day later it is.
    expect(tooLong(draft({ day: "2026-10-24", from: "23:00", to: "23:00" }))).toBe(true);
    expect(postCommand(draft({ day: "2026-10-24", from: "23:00", to: "23:00" }), NOW - 86_400_000)).toBeNull();
    expect(tooLong(draft({ day: "2026-10-25", from: "23:00", to: "23:00" }))).toBe(false);
  });

  it("offers the viewer's days and opens at the next half hour of the viewer's clock", () => {
    expect(dayChoices(Date.parse("2026-10-21T21:30:00Z"))[0]?.value).toBe("2026-10-22");
    expect(dayChoices(Date.parse("2026-10-21T20:59:00Z"))[0]?.value).toBe("2026-10-21");
    expect(startDraft(Date.parse("2026-10-21T20:40:00Z"), FREQUENCIES)).toMatchObject({
      day: "2026-10-22",
      from: "00:00",
      to: "01:00",
    });
    expect(startDraft(NOW, FREQUENCIES)).toMatchObject({ day: "2026-10-21", from: "15:00", to: "16:00" });
  });

  it("keeps the same moments when the clock turns, the day included", () => {
    const utc = draft({ day: "2026-10-22", from: "22:00", to: "23:30" });
    const local = draftOn(utc, "UTC");
    expect(local).toMatchObject({ day: "2026-10-23", from: "01:00", to: "02:30" });
    expect(instants(local)).toEqual(instants(utc, "UTC"));
    takeClock(UTC);
    expect(draftOn(local, "Europe/Helsinki")).toMatchObject({ day: "2026-10-22", from: "22:00", to: "23:30" });
    expect(draftOn(draft({ day: "" }), "UTC")).toMatchObject({ day: "" });
  });
});

describe("the skeds not seen", () => {
  it("are the ones of others whose id is not in the seen ones; ours never count", () => {
    const rows = [sked("a"), sked("b"), sked("c", { ours: true })];
    expect(newCount(rows, new Set())).toBe(2);
    expect(newCount(rows, new Set(["a"]))).toBe(1);
    expect(newCount(rows, new Set(["a", "b"]))).toBe(0);
  });
});

describe("the past tests", () => {
  const at = (hours: number) => new Date(NOW + hours * 3_600_000).toISOString().slice(0, 19) + "Z";
  const told = (id: string, from: number, to: number) => {
    const { ours: _ours, ...row } = sked(id, { from: at(from), to: at(to) });
    return row;
  };

  it("are what the daemon told and what has ended on the board by the page's clock, each once and none ours", () => {
    const board = [
      sked("a", { from: at(-2), to: at(-1), ours: true }),
      sked("b"),
      sked("c", { from: at(-3), to: at(-1) }),
    ];
    const found = pastGroups([told("c", -3, -1), told("d", -9, -8)], board, NOW);
    expect(found.map((g) => g.rows.map((r) => r.id))).toEqual([["a"], ["c"], ["d"]]);
    expect(found.every((g) => g.ours.length === 0 && g.rows.every((r) => !r.ours))).toBe(true);
  });

  it("are kept 30 days after their end", () => {
    expect(pastGroups([told("a", -721, -720), told("b", -720, -719)], [], NOW).map((g) => g.key)).toHaveLength(1);
  });
});
