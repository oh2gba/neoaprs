import { describe, expect, it } from "vitest";
import { filterIsValid } from "@/lib/aprsfilter";

describe("filterIsValid", () => {
  it.each([
    "",
    "r/60.43/24.15/300",
    "r/-33.87/151.21/50",
    "p/OH/OG t/m",
    "b/OH2GBA*/OH2DPN-9",
    "-p/CW",
    "o/FIRE*/RP70",
    "os/ABC*",
    "t/poimqstunw",
    "t/m/OH2GBA/100",
    "s//#",
    "s/->/",
    "d/OH2RDK-7/WIDE*",
    "a/61/23/60/25",
    "e/OH2GBA*",
    "g/OH2GBA",
    "u/APRS/APRX*",
    "q/C",
    "q/rR",
    "q//I",
    "m/100",
    "f/OH2GBA/50",
    "r/60.43/24.15/300  t/m",
  ])("lets %j through", (text) => expect(filterIsValid(text)).toBe(true));

  it.each([
    "x/1/2",
    "r/60.43/24.15",
    "r/60.43/24.15/abc",
    "r/95/24/50",
    "r/60/200/50",
    "r/60/24/-5",
    "p",
    "p/",
    "p/OH//OG",
    "-",
    "-/p",
    "t/z",
    "t/m/OH2GBA",
    "t/m/OH2GBA/far",
    "t/",
    "a/61/23/60",
    "m/",
    "m/1/2",
    "f/OH2GBA",
    "q/C/X",
    "q//",
    "s/a/b/c/d",
    "os/A os/B",
    "os/A t/m",
    "h/OH2",
    "r/60/24/50å",
  ])("warns of %j", (text) => expect(filterIsValid(text)).toBe(false));

  it("holds r, a and f to nine each, and the whole to 500 characters", () => {
    expect(filterIsValid(Array(9).fill("r/60/24/50").join(" "))).toBe(true);
    expect(filterIsValid(Array(10).fill("r/60/24/50").join(" "))).toBe(false);
    expect(filterIsValid(`p/${"A".repeat(498)}`)).toBe(true);
    expect(filterIsValid(`p/${"A".repeat(499)}`)).toBe(false);
  });
});
