// The Path column's blocks: a path of up to three blocks stays on one line in the table, a longer one
// may wrap between its blocks.
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import PacketPath from "@/components/PacketPath.vue";
import { packet } from "@/test/fixtures";

const hops = (path: string[]) => mount(PacketPath, { props: { row: packet(1, { path }) } }).get(".hops");

describe("the blocks of a path", () => {
  it("are long, and may wrap, past three", () => {
    expect(hops(["OH2RDK-7*", "WIDE2-1"]).classes()).not.toContain("long");
    expect(hops(["A1*", "B2*", "C3*", "D4", "E5"]).classes()).toContain("long");
  });
});
