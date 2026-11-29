// The page's font is the system's (system-ui). The stack after it is for where system-ui fails: a
// font named there must not be one a desktop has only in two weights (Roboto on a Linux desktop,
// whose 600 is then a synthetic bold).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const tokens = readFileSync(join(__dirname, "tokens.css"), "utf-8");
const stack = (/--font:\s*([^;]+);/.exec(tokens)?.[1] ?? "").split(",").map((f) => f.trim());

describe("the font stack", () => {
  it("starts with the system's font and ends with sans-serif", () => {
    expect(stack[0]).toBe("system-ui");
    expect(stack.at(-1)).toBe("sans-serif");
  });

  it("names no Roboto", () => {
    expect(stack).not.toContain("Roboto");
  });
});
