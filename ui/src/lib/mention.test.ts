import { describe, expect, it } from "vitest";
import { MENTIONS_MAX, mentionAt, mentionCalls, putMention } from "@/lib/mention";
import type { ChatLineRow } from "@/protocol/protocol";

const row = (id: number, call: string, ours = false): ChatLineRow => ({
  id,
  at: "2026-11-29T10:00:00Z",
  call,
  text: `line ${id}`,
  ours,
});

describe("mentionAt", () => {
  it("finds an @ at the start of the field or after a space, with what is typed after it up to the caret", () => {
    expect(mentionAt("@", 1)).toEqual({ start: 0, prefix: "" });
    expect(mentionAt("@oh2", 4)).toEqual({ start: 0, prefix: "oh2" });
    expect(mentionAt("hi @SM5", 7)).toEqual({ start: 3, prefix: "SM5" });
    expect(mentionAt("hi @SM5 there", 7)).toEqual({ start: 3, prefix: "SM5" });
  });

  it("finds none inside a word, after a finished call, or with the caret elsewhere", () => {
    expect(mentionAt("mail@oh2", 8)).toBeNull();
    expect(mentionAt("@OH2GBA ", 8)).toBeNull();
    expect(mentionAt("hi @SM5 there", 13)).toBeNull();
    expect(mentionAt("hi @SM5", 2)).toBeNull();
    expect(mentionAt("", 0)).toBeNull();
  });
});

describe("mentionCalls", () => {
  it("offers the calls of the lines newest first, each once, without our own", () => {
    const lines = [row(1, "OH2XYZ"), row(2, "SM5ABC"), row(3, "OH2GBA", true), row(4, "oh2xyz"), row(5, "DL1ABC-10")];
    expect(mentionCalls(lines, "", "OH2GBA")).toEqual(["DL1ABC-10", "oh2xyz", "SM5ABC"]);
  });

  it("filters by the prefix in any case", () => {
    const lines = [row(1, "OH2XYZ"), row(2, "SM5ABC"), row(3, "OH3ABC")];
    expect(mentionCalls(lines, "oh", null)).toEqual(["OH3ABC", "OH2XYZ"]);
    expect(mentionCalls(lines, "Oh2", null)).toEqual(["OH2XYZ"]);
    expect(mentionCalls(lines, "G4", null)).toEqual([]);
  });

  it("leaves out our call by its name too, whatever its case", () => {
    expect(mentionCalls([row(1, "oh2gba"), row(2, "SM5ABC")], "", "OH2GBA")).toEqual(["SM5ABC"]);
  });

  it("offers at most eight", () => {
    const lines = Array.from({ length: 12 }, (_, n) => row(n + 1, `OH${n}ABC`));
    const offered = mentionCalls(lines, "", null);
    expect(offered).toHaveLength(MENTIONS_MAX);
    expect(MENTIONS_MAX).toBe(8);
    expect(offered[0]).toBe("OH11ABC");
  });
});

describe("putMention", () => {
  it("puts @CALL and a space in place of the typed prefix, the caret after it", () => {
    expect(putMention("@oh", { start: 0, prefix: "oh" }, 3, "OH2XYZ")).toEqual({ text: "@OH2XYZ ", caret: 8 });
    expect(putMention("hi @s there", { start: 3, prefix: "s" }, 5, "SM5ABC")).toEqual({
      text: "hi @SM5ABC there",
      caret: 11,
    });
  });

  it("replaces the whole word the caret is in, not only what stands before the caret", () => {
    expect(putMention("@OH2GBA hello", { start: 0, prefix: "OH2" }, 4, "OH2XYZ")).toEqual({
      text: "@OH2XYZ hello",
      caret: 8,
    });
    expect(putMention("hi @OH2GBA", { start: 3, prefix: "O" }, 5, "OH2XYZ")).toEqual({
      text: "hi @OH2XYZ ",
      caret: 11,
    });
  });
});
