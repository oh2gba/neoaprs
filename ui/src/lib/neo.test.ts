import { describe, expect, it } from "vitest";
import { neoLineText } from "@/lib/neo";
import type { NeoLineRow } from "@/protocol/protocol";

const line = (code: string, text = ""): NeoLineRow =>
  ({ id: 1, at: "2026-12-06T10:00:00Z", sender: "neo", text, code, state: "done" }) as NeoLineRow;

describe("neoLineText", () => {
  it("says a fixed line in the page's words, a line with a text as its text", () => {
    expect(neoLineText(line("received"))).toBe("Thank you, received. We will come back to you.");
    expect(neoLineText(line("", "Hello"))).toBe("Hello");
  });

  it("falls back to the line's text for a code this page does not know", () => {
    expect(neoLineText(line("later", "Come back later"))).toBe("Come back later");
  });
});
