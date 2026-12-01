// The picture of the path builder fits its frame: one unit a pixel from 300 to 560 px, so that on a
// phone the labels stay readable and the × of a hop is large enough for a finger.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import { nextTick } from "vue";
import PathDrawing from "@/components/PathDrawing.vue";
import { stubWidth } from "@/test/width";

let width: ReturnType<typeof stubWidth> | null = null;
afterEach(() => width?.restore());

async function draw(px: number, path: string[]) {
  width = stubWidth(px);
  const wrapper = mount(PathDrawing, { props: { path } });
  await nextTick();
  return wrapper;
}

describe("the picture of the path builder", () => {
  it("is drawn at the width of its frame on a phone, with labels of full size and a larger ×", async () => {
    const wrapper = await draw(324, ["WIDE1-1", "WIDE2-2"]);
    expect(wrapper.get("svg").attributes("viewBox")).toBe("0 0 324 150");
    const labels = wrapper.findAll("text.pathbuild-label");
    expect(labels.length).toBe(5);
    for (const label of labels) expect(label.attributes("style")).toContain("font-size: 13px");
    expect(wrapper.get(".pathbuild-x").attributes("transform")).toContain("scale(1.4)");
  });

  it("is 560 units wide on a wide screen, as before", async () => {
    const wrapper = await draw(900, ["WIDE2-1"]);
    expect(wrapper.get("svg").attributes("viewBox")).toBe("0 0 560 150");
    expect(wrapper.get(".pathbuild-x").attributes("transform")).toContain("scale(1)");
  });
});
