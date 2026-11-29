import { afterEach, describe, expect, it, vi } from "vitest";
import { FONT_WAIT_MS, waitForFonts } from "./fontwait";

type Load = (font: string) => Promise<FontFace[]>;

function fontSet(load: Load): FontFaceSet {
  return { load } as unknown as FontFaceSet;
}

const face = {} as FontFace;

afterEach(() => {
  vi.useRealTimers();
  document.documentElement.className = "";
});

describe("waitForFonts", () => {
  it("asks for both of the page's fonts and keeps them when they come", async () => {
    const load = vi.fn<Load>(() => Promise.resolve([face]));
    await waitForFonts(fontSet(load), document.documentElement);
    expect(load.mock.calls.map(([font]) => font)).toEqual([
      '14px "Atkinson Hyperlegible Next"',
      '14px "Atkinson Hyperlegible Mono"',
    ]);
    expect(document.documentElement.classList.contains("fonts-late")).toBe(false);
  });

  it("shows the page in the system's fonts for good when they have not come in time", async () => {
    vi.useFakeTimers();
    const waited = waitForFonts(
      fontSet(() => new Promise<FontFace[]>(() => undefined)),
      document.documentElement,
    );
    await vi.advanceTimersByTimeAsync(FONT_WAIT_MS - 1);
    expect(document.documentElement.classList.contains("fonts-late")).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    await waited;
    expect(document.documentElement.classList.contains("fonts-late")).toBe(true);
  });

  it("does so at once when a font fails or is not declared", async () => {
    await waitForFonts(
      fontSet(() => Promise.reject(new Error("network"))),
      document.documentElement,
    );
    expect(document.documentElement.classList.contains("fonts-late")).toBe(true);
    document.documentElement.className = "";
    await waitForFonts(
      fontSet(() => Promise.resolve([])),
      document.documentElement,
    );
    expect(document.documentElement.classList.contains("fonts-late")).toBe(true);
  });

  it("waits for nothing in a browser without the font loading interface", async () => {
    await waitForFonts(undefined, document.documentElement);
    expect(document.documentElement.classList.contains("fonts-late")).toBe(false);
  });
});
