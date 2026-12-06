import { describe, expect, it } from "vitest";
import { cqId, cqRadio } from "@/lib/chats";

describe("cqRadio", () => {
  it("is the radio of a CQ chat's id, and null for any other id", () => {
    expect(cqRadio(cqId(3))).toBe(3);
    expect(cqRadio("CQ:0")).toBe(0);
    for (const id of ["CQ:", "CQ: 1", "CQ:1e1", "CQ:-1", "CQ:1.5", "OH2RDG", null]) expect(cqRadio(id)).toBeNull();
  });
});
