import { mount } from "@vue/test-utils";
import { cssRule } from "@/test/css";
import { shown } from "@/test/shown";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import StationsTable from "@/components/StationsTable.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { ago, station, table } from "@/test/fixtures";

const heard = table(
  station("OH2GBA", { is_me: true, distance_km: null, bearing_deg: null, last_heard: ago(10) }),
  station("OH2RDG", { distance_km: 25, last_heard: ago(20) }),
  station("OH2OBJ", { kind: "object", can_message: false, reported_by: "OH2GBA", own: true, last_heard: ago(50) }),
);
const alone = table(station("OH2GBA", { is_me: true, distance_km: null, bearing_deg: null, last_heard: ago(10) }));
function make(stations = heard) {
  const daemon = fakeDaemon({ stations, aging: { defaultMin: 0 } });
  const wrapper = mount(StationsTable, { props: { selected: null }, global: withDaemon(daemon) });
  return { wrapper, daemon, button: () => wrapper.find(".foot button.forgetall") };
}

beforeEach(() => localStorage.clear());
afterEach(() => vi.useRealTimers());

describe("Forget all at the foot of the Stations table", () => {
  it("asks twice: the first press says Really forget all? and sends nothing, the second sends the command", async () => {
    const { button, daemon } = make();
    expect(shown(button())).toBe("Forget all");
    await button().trigger("click");
    expect(daemon.send).not.toHaveBeenCalled();
    expect(shown(button())).toBe("Really forget all?");
    expect(button().classes()).toContain("danger");
    await button().trigger("click");
    expect(daemon.send).toHaveBeenCalledExactlyOnceWith({ cmd: "forget_all_stations" });
    expect(shown(button())).toBe("Forget all");
    expect(button().classes()).not.toContain("danger");
  });

  it("has both words in one place, the one not said hidden, so that the button keeps its width through the first press", async () => {
    const { button } = make();
    const faces = () =>
      button()
        .findAll(".twowords > span")
        .map((face) => [face.text(), face.classes().includes("twowords-off")]);
    expect(faces()).toEqual([
      ["Forget all", false],
      ["Really forget all?", true],
    ]);
    await button().trigger("click");
    expect(faces()).toEqual([
      ["Forget all", true],
      ["Really forget all?", false],
    ]);
    expect(cssRule(".twowords > .twowords-off")).toMatch(/visibility:\s*hidden/);
    // The trash can of a row is as wide as its two faces, not a guess.
    expect(cssRule(".grid.stations td.actions .forgetbtn")).not.toMatch(/min-width/);
  });

  it("takes the question back after 5 seconds", async () => {
    vi.useFakeTimers();
    const { button, daemon } = make();
    await button().trigger("click");
    vi.advanceTimersByTime(5001);
    await button().trigger("click");
    expect(daemon.send).not.toHaveBeenCalled();
    expect(shown(button())).toBe("Really forget all?");
  });

  it("has an (i) that says what goes and what stays, and is greyed while only our own station and objects are in the list", () => {
    const { wrapper, button } = make();
    expect(button().attributes("disabled")).toBeUndefined();
    expect(wrapper.find(".foot .infotip button").attributes("aria-label")).toBe("About Forget all");
    const bare = make(alone);
    expect(bare.button().attributes("disabled")).toBeDefined();
    expect(bare.wrapper.find(".foot .infotip").exists()).toBe(true);
  });

  it("is a button of the normal height (not small: it is in no row), and no inline style; the count is in the box's head", () => {
    const { wrapper, button } = make();
    expect(button().classes()).toContain("btn");
    expect(button().classes()).not.toContain("small");
    expect(button().attributes("style")).toBeUndefined();
    expect(wrapper.find("legend .boxcount").text()).toContain("of 3 stations");
  });
});
