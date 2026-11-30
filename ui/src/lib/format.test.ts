import { describe, expect, it } from "vitest";
import { setLocale } from "@/i18n";
import {
  addDays,
  agoWords,
  ageSeconds,
  ageText,
  bearingText,
  bearingTitle,
  bytesText,
  calendarDayText,
  carriedText,
  clockText,
  compassPoint,
  dateTimeText,
  dayOf,
  dayOfMonth,
  dayText,
  fileStamp,
  hourMinuteText,
  momentOf,
  monthDayText,
  monthShort,
  pad2,
  pathText,
  positionText,
  processText,
  sameDay,
  silentText,
  takeClock,
  timeOfDay,
  untilText,
  useUtc,
  wallOf,
  weekdayDayText,
  weekdayShort,
  zoneText,
} from "@/lib/format";
import { distanceText, speedText, verticalText } from "@/lib/units";
import { NOW, ago } from "@/test/fixtures";

describe("untilText", () => {
  const later = (s: number): string => new Date(NOW + s * 1000).toISOString();
  it("counts seconds, minutes, hours and days ahead, rounding up", () => {
    expect(untilText(later(12), NOW)).toBe("in 12 s");
    expect(untilText(later(61), NOW)).toBe("in 2 min");
    expect(untilText(later(3600 + 1), NOW)).toBe("in 2 h");
    expect(untilText(later(2 * 86400), NOW)).toBe("in 2 d");
  });
  it("is now for a time that has come, and a dash for none", () => {
    expect(untilText(later(0), NOW)).toBe("now");
    expect(untilText(later(-30), NOW)).toBe("now");
    expect(untilText(null, NOW)).toBe("-");
  });
});

describe("silentText", () => {
  it("says since when in the viewer's time and how long ago", () => {
    expect(silentText(ago(5 * 3600 + 100), NOW)).toMatch(/^nothing heard since \d\d:\d\d \(5 h\)$/);
    expect(silentText(ago(17 * 60), NOW)).toMatch(/\(17 min\)$/);
  });
  it("says only that nothing was heard when the time is not known", () => {
    expect(silentText(null, NOW)).toBe("nothing heard");
  });
});

describe("ageText", () => {
  it("counts seconds, minutes, hours and days", () => {
    expect(ageText(ago(12), NOW)).toBe("12 s");
    expect(ageText(ago(3 * 60 + 20), NOW)).toBe("3 min");
    expect(ageText(ago(5 * 3600 + 100), NOW)).toBe("5 h");
    expect(ageText(ago(2 * 86400 + 5), NOW)).toBe("2 d");
  });
  it("is a dash for no time and zero for a time in the future", () => {
    expect(ageText(null, NOW)).toBe("-");
    expect(ageText("not a time", NOW)).toBe("-");
    expect(ageText(ago(-30), NOW)).toBe("0 s");
  });
  it("has the age in seconds, infinite for none", () => {
    expect(ageSeconds(ago(90), NOW)).toBe(90);
    expect(ageSeconds(null, NOW)).toBe(Infinity);
  });
});

describe("numbers", () => {
  it("writes a distance with a decimal under ten", () => {
    expect(distanceText(0.74)).toBe("0.7");
    expect(distanceText(25.4)).toBe("25");
    expect(distanceText(null)).toBe("-");
    expect(distanceText(9.96)).toBe("10");
    expect(distanceText(9.94)).toBe("9.9");
    expect(distanceText(10.4)).toBe("10");
  });
  it("names the compass point of a bearing", () => {
    expect(compassPoint(0)).toBe("N");
    expect(compassPoint(258)).toBe("WSW");
    expect(compassPoint(259)).toBe("W");
    expect(compassPoint(359)).toBe("N");
    expect(compassPoint(-90)).toBe("W");
    expect(bearingText(150)).toBe("150° SSE");
    expect(bearingText(null)).toBe("-");
    expect(bearingText(359.6)).toBe("0° N");
    expect(bearingText(359.4)).toBe("359° N");
    expect(bearingTitle(359.6)).toBe("N, 0°");
  });
  it("writes a position with the hemispheres", () => {
    expect(positionText(60.17, 24.94)).toBe("60.17000 N 24.94000 E");
    expect(positionText(-33.5, -70.25)).toBe("33.50000 S 70.25000 W");
    expect(positionText(null, 24)).toBe("-");
    expect(positionText(60.42951, 24.14519, 4)).toBe("60.4295 N 24.1452 E");
  });
  it("writes a vertical speed with one decimal and its sign, level flight as 0", () => {
    expect(verticalText(3.2)).toBe("+3.2 m/s");
    expect(verticalText(-10.7)).toBe("\u221210.7 m/s");
    expect(verticalText(0)).toBe("0 m/s");
    expect(verticalText(-0.04)).toBe("0 m/s");
    expect(verticalText(3)).toBe("+3.0 m/s");
    expect(verticalText(null)).toBe("-");
  });
  it("writes speed, path and bytes", () => {
    expect(speedText(12.6)).toBe("13 km/h");
    expect(pathText(["A*", "B"])).toBe("A*,B");
    expect(pathText([])).toBe("-");
    expect(bytesText(512)).toBe("512 B");
    expect(bytesText(2048)).toBe("2.0 kB");
    expect(bytesText(3 * 1024 * 1024)).toBe("3.1 MB");
  });
  it("wraps a negative bearing and gives the sign of a position from what is shown", () => {
    expect(bearingText(-10)).toBe("350° N");
    expect(bearingTitle(-10)).toBe("N, 350°");
    expect(positionText(-0.000001, 0)).toBe("0.00000 N 0.00000 E");
    expect(positionText(-0.00001, -0.00001)).toBe("0.00001 S 0.00001 W");
  });
});

const HELSINKI = "Europe/Helsinki";
const utcConfig = { "units/utc": "true" };

describe("times on the station's clock", () => {
  it("are the viewer's time unless the station says UTC, and follow the tick at once", () => {
    const iso = "2026-10-21T12:34:56Z";
    expect(useUtc.value).toBe(false);
    expect(clockText(iso)).toBe("15:34:56");
    expect(hourMinuteText(iso)).toBe("15:34");
    expect(dateTimeText(iso)).toBe("2026-10-21 15:34:56");
    expect(zoneText(Date.parse(iso))).toBe("UTC+3");
    takeClock(utcConfig);
    expect(useUtc.value).toBe(true);
    expect(clockText(iso)).toBe("12:34:56");
    expect(hourMinuteText(iso)).toBe("12:34");
    expect(dateTimeText(iso)).toBe("2026-10-21 12:34:56");
    expect(zoneText(Date.parse(iso))).toBe("UTC");
    takeClock({ "units/utc": "false" });
    expect(clockText(iso)).toBe("15:34:56");
  });

  it("write nothing for no time or one that does not parse", () => {
    expect(hourMinuteText("nope")).toBe("-");
    expect(clockText("nope")).toBe("-");
    expect(dateTimeText(null)).toBe("-");
    expect(dateTimeText("nope")).toBe("-");
    expect([pad2(0), pad2(7), pad2(31)]).toEqual(["00", "07", "31"]);
  });

  it("take a moment in ms as well as on the wire", () => {
    const ms = Date.parse("2026-11-28T22:05:09Z");
    expect(clockText(ms)).toBe("00:05:09");
    expect(dateTimeText(ms)).toBe("2026-11-29 00:05:09");
    expect(timeOfDay(new Date(ms))).toBe("00:05:09");
    expect(monthDayText(ms)).toBe("11-29");
    expect(fileStamp(ms)).toBe("20261129-0005");
    takeClock(utcConfig);
    expect(dateTimeText(ms)).toBe("2026-11-28 22:05:09");
    expect(monthDayText(ms)).toBe("11-28");
    expect(fileStamp(ms)).toBe("20261128-2205");
  });

  it("put a day's change where the clock has it", () => {
    const late = Date.parse("2026-11-28T22:30:00Z");
    const next = Date.parse("2026-11-29T00:30:00Z");
    expect(dayOf(late)).toBe("2026-11-29");
    expect(sameDay(late, next)).toBe(true);
    takeClock(utcConfig);
    expect(dayOf(late)).toBe("2026-11-28");
    expect(sameDay(late, next)).toBe(false);
  });

  it("write the zone so a reader anywhere can take it", () => {
    const at = Date.parse("2026-07-01T12:00:00Z");
    expect(zoneText(at, HELSINKI)).toBe("UTC+3");
    expect(zoneText(Date.parse("2026-12-01T12:00:00Z"), HELSINKI)).toBe("UTC+2");
    expect(zoneText(at, "Asia/Kolkata")).toBe("UTC+5:30");
    expect(zoneText(at, "Asia/Kathmandu")).toBe("UTC+5:45");
    expect(zoneText(at, "America/New_York")).toBe("UTC-4");
    expect(zoneText(at, "America/St_Johns")).toBe("UTC-2:30");
    expect(zoneText(Date.parse("2026-12-01T12:00:00Z"), "Europe/London")).toBe("UTC");
    expect(zoneText(at, "UTC")).toBe("UTC");
  });

  it("find the moment a wall clock shows, across midnight and a change of summer time", () => {
    expect(new Date(momentOf("2026-11-29", "00:30", HELSINKI)).toISOString()).toBe("2026-11-28T22:30:00.000Z");
    expect(new Date(momentOf("2026-11-29", "00:30", "UTC")).toISOString()).toBe("2026-11-29T00:30:00.000Z");
    // Helsinki goes to summer time on 28 March 2027 at 03:00, back on 25 October 2026 at 04:00.
    expect(new Date(momentOf("2027-03-28", "02:30", HELSINKI)).toISOString()).toBe("2027-03-28T00:30:00.000Z");
    expect(new Date(momentOf("2027-03-28", "04:30", HELSINKI)).toISOString()).toBe("2027-03-28T01:30:00.000Z");
    expect(new Date(momentOf("2027-03-28", "03:30", HELSINKI)).toISOString()).toBe("2027-03-28T01:00:00.000Z");
    expect(new Date(momentOf("2026-10-25", "02:30", HELSINKI)).toISOString()).toBe("2026-10-24T23:30:00.000Z");
    expect(new Date(momentOf("2026-10-25", "05:00", HELSINKI)).toISOString()).toBe("2026-10-25T03:00:00.000Z");
    expect(new Date(momentOf("2026-11-29", "05:45", "Asia/Kathmandu")).toISOString()).toBe("2026-11-29T00:00:00.000Z");
    expect(momentOf("2026-11-xx", "00:30", HELSINKI)).toBeNaN();
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(addDays("2027-03-27", 2)).toBe("2027-03-29");
  });

  it("take a time the clock skips as the moment it jumps to, and a time it shows twice as the first, in any zone", () => {
    const at = (day: string, clock: string, zone: string) => new Date(momentOf(day, clock, zone)).toISOString();
    const cases: [string, string, string, string][] = [
      // New York: 02:00 EST to 03:00 EDT on 14 March 2027, 02:00 EDT back to 01:00 EST on 1 November 2026
      ["America/New_York", "2027-03-14", "02:30", "2027-03-14T07:00:00.000Z"],
      ["America/New_York", "2026-11-01", "01:30", "2026-11-01T05:30:00.000Z"],
      ["America/New_York", "2026-11-29", "20:00", "2026-11-30T01:00:00.000Z"],
      // Helsinki: 03:00 EET to 04:00 EEST on 28 March 2027, 04:00 EEST back to 03:00 EET on 25 October 2026
      [HELSINKI, "2027-03-28", "03:30", "2027-03-28T01:00:00.000Z"],
      [HELSINKI, "2026-10-25", "03:30", "2026-10-25T00:30:00.000Z"],
      // Kolkata has no change
      ["Asia/Kolkata", "2026-11-29", "20:00", "2026-11-29T14:30:00.000Z"],
      // Chatham: 02:45 to 03:45 on 27 September 2026, 03:45 back to 02:45 on 5 April 2026
      ["Pacific/Chatham", "2026-09-27", "03:00", "2026-09-26T14:00:00.000Z"],
      ["Pacific/Chatham", "2026-04-05", "03:00", "2026-04-04T13:15:00.000Z"],
      // Lord Howe changes by half an hour: 02:00 to 02:30 on 4 October 2026, 02:00 back to 01:30 on 5 April 2026
      ["Australia/Lord_Howe", "2026-10-04", "02:15", "2026-10-03T15:30:00.000Z"],
      ["Australia/Lord_Howe", "2026-04-05", "01:45", "2026-04-04T14:45:00.000Z"],
    ];
    expect(cases.map(([zone, day, clock]) => at(day, clock, zone))).toEqual(cases.map((c) => c[3]));
  });

  it("write the moment of the wire back the same, whatever the zone", () => {
    const zones = [HELSINKI, "UTC", "Asia/Kolkata", "America/New_York", "Pacific/Chatham"];
    for (const zone of zones)
      for (let ms = Date.parse("2026-10-24T20:00:00Z"); ms < Date.parse("2026-10-26T04:00:00Z"); ms += 1_800_000) {
        const w = wallOf(ms, zone);
        const day = `${w.year}-${pad2(w.month)}-${pad2(w.day)}`;
        const back = momentOf(day, `${pad2(w.hour)}:${pad2(w.minute)}`, zone);
        expect(back === ms || zoneText(back, zone) !== zoneText(ms, zone), `${zone} ${ms}`).toBe(true);
      }
  });

  it("write a packet's own local time as it came, whatever the clock", () => {
    expect(carriedText("2026-10-09T23:45:00Z")).toBe("09 23:45");
    takeClock(utcConfig);
    expect(carriedText("2026-10-09T23:45:00Z")).toBe("09 23:45");
  });

  it("remember the station's last word in the browser, and forget it without a config", () => {
    takeClock(utcConfig);
    expect(localStorage.getItem("NeoAPRS.units/utc")).toBe("true");
    takeClock({});
    expect(useUtc.value).toBe(false);
    expect(localStorage.getItem("NeoAPRS.units/utc")).toBe("false");
    takeClock(undefined);
    expect(localStorage.getItem("NeoAPRS.units/utc")).toBeNull();
  });
});

describe("names of days and months", () => {
  it("are written by the language", () => {
    const monday = new Date("2026-10-19T09:00:00Z");
    expect(weekdayShort(monday)).toBe("Mon");
    expect(monthShort(monday)).toBe("Oct");
    expect(weekdayDayText(monday.getTime())).toBe("Mon 19");
    setLocale("de");
    expect(weekdayShort(monday)).toBe("Mo");
    expect(monthShort(monday)).toBe("Okt");
    setLocale("nl");
    expect(weekdayShort(monday)).toBe("ma");
    expect(monthShort(monday)).toMatch(/^okt\.?$/);
  });

  it("write the weekday, the day and the month, day first in English, on the station's clock", () => {
    const late = new Date("2026-11-14T23:30:00Z");
    expect(dayText(late)).toBe("Sun 15 Nov");
    expect(dayOfMonth(late)).toBe(15);
    expect(weekdayDayText(late.getTime())).toBe("Sun 15");
    takeClock(utcConfig);
    expect(dayText(late)).toBe("Sat 14 Nov");
    expect(dayOfMonth(late)).toBe(14);
    setLocale("de");
    expect(dayText(new Date("2026-11-14T00:30:00Z"))).toMatch(/^Sa\.? 14\. Nov/);
    setLocale("nl");
    expect(dayText(new Date("2026-11-14T00:30:00Z"))).toMatch(/^za\.? 14 nov\.?$/);
  });

  it("write a calendar day the same on either clock", () => {
    expect(calendarDayText("2026-11-14")).toBe("Sat 14 Nov");
    takeClock(utcConfig);
    expect(calendarDayText("2026-11-14")).toBe("Sat 14 Nov");
  });
});

describe("processText", () => {
  it("says in a sentence the share of a core, the memory and the time up, in the units of the page", () => {
    expect(processText(0.3, 42.4, 3 * 3600 + 120)).toBe(
      "NeoAPRS uses 0.3 % of one processor core and 42 MB of memory, running for 3 h",
    );
    expect(processText(12, 100.6, 45)).toBe(
      "NeoAPRS uses 12.0 % of one processor core and 101 MB of memory, running for 45 s",
    );
    expect(processText(1.25, 9, 3 * 86400)).toBe(
      "NeoAPRS uses 1.3 % of one processor core and 9 MB of memory, running for 3 d",
    );
  });
  it("does not count a negative time up", () => {
    expect(processText(0, 9, -5)).toBe("NeoAPRS uses 0.0 % of one processor core and 9 MB of memory, running for 0 s");
  });
  it("leaves the memory out when it is not known", () => {
    expect(processText(0.3, null, 90)).toBe("NeoAPRS uses 0.3 % of one processor core, running for 1 min");
  });
});

describe("the numbers and words of another language", () => {
  it("write the decimal point of the language and the words of its catalogue", () => {
    setLocale("de");
    expect(positionText(60.17, -24.94)).toBe("60,17000 N 24,94000 W");
    expect(distanceText(1.25)).toBe("1,3");
    expect(bytesText(1536)).toBe("1,5 kB");
    expect([verticalText(3.2), verticalText(-10.7), verticalText(0)]).toEqual(["+3,2 m/s", "\u221210,7 m/s", "0 m/s"]);
    expect(agoWords(ago(120), NOW)).toBe("vor 2 min");
    expect(ageText(ago(7200), NOW)).toBe("2 h");
    expect(processText(0.3, 56.4, 3 * 3600)).toBe(
      "NeoAPRS belegt 0,3 % eines Prozessorkerns und 56 MB Arbeitsspeicher, in Betrieb seit 3 h",
    );
  });
  it("says the sentence in every language, with the number written as the language writes it", () => {
    const said: Record<string, string> = {
      fr: "NeoAPRS utilise 0,3 % d'un cœur de processeur et 56 MB de mémoire, en marche depuis 3 h",
      es: "NeoAPRS usa el 0,3 % de un núcleo del procesador y 56 MB de memoria, y lleva 3 h en marcha",
      it: "NeoAPRS usa il 0,3 % di un core del processore e 56 MB di memoria, in funzione da 3 h",
      ja: "NeoAPRSはプロセッサコア1つの0.3 %と56 MBのメモリを使用しています。稼働時間: 3時間",
      nl: "NeoAPRS draait al 3 h, gebruikt 0,3 % van één processorkern en 56 MB geheugen",
      "pt-BR": "O NeoAPRS usa 0,3 % de um núcleo do processador e 56 MB de memória, em execução há 3 h",
    };
    for (const [language, text] of Object.entries(said)) {
      setLocale(language);
      expect(processText(0.3, 56.4, 3 * 3600)).toBe(text);
      expect(processText(0.3, null, 3 * 3600)).not.toContain("MB");
    }
  });
});
