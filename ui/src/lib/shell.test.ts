import { describe, expect, it } from "vitest";
import { inApp } from "@/lib/shell";

const memory = (): Storage => {
  const kept = new Map<string, string>();
  return { getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => void kept.set(k, v) } as Storage;
};

describe("the app's window", () => {
  it("is known by the fragment, and by what the window remembered of it", () => {
    const kept = memory();
    expect(inApp("", kept)).toBe(false);
    expect(inApp("#app", kept)).toBe(true);
    expect(inApp("", kept)).toBe(true);
  });
});
