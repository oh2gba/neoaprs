import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import CopyField from "@/components/CopyField.vue";
import { shown } from "@/test/shown";

const copied = vi.hoisted(() => ({ ok: true }));
vi.mock("@/lib/clipboard", () => ({ copyText: () => Promise.resolve(copied.ok) }));

describe("CopyField", () => {
  it("keeps Copy, Copied and Not copied in the button's one room, only the one said shown", async () => {
    const wrapper = mount(CopyField, { props: { text: "AB:CD:EF" } });
    const button = wrapper.find("button");
    const faces = () => button.findAll(".twowords > span").map((face) => face.text());
    expect(faces()).toEqual(["Copy", "Copied", "Not copied"]);
    expect(shown(button)).toBe("Copy");
    await button.trigger("click");
    await flushPromises();
    expect(faces()).toEqual(["Copy", "Copied", "Not copied"]);
    expect(shown(button)).toBe("Copied");
    expect(button.findAll("[aria-hidden='true']")).toHaveLength(2);
    copied.ok = false;
    await button.trigger("click");
    await flushPromises();
    expect(shown(button)).toBe("Not copied");
  });
});
