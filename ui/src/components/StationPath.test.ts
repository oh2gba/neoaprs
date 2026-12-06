import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import PathBuilder from "@/components/PathBuilder.vue";
import StationPath from "@/components/StationPath.vue";

function path(paths: [string, string][] = [], heard: string | null = null, fallback = "WIDE1-1,WIDE2-1") {
  return mount(StationPath, { props: { call: "OH2RDG", paths: new Map(paths), fallback, heard } });
}

const line = (wrapper: ReturnType<typeof path>) => wrapper.find(".path-line").text();

describe("StationPath", () => {
  it("has an empty field and says on one line what the automatic choice is, when the station has no path of its own", () => {
    const wrapper = path();
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("");
    expect(wrapper.find("input").attributes("placeholder")).toBe("WIDE1-1,WIDE2-1");
    expect(wrapper.find(".use-default").exists()).toBe(false);
    expect(line(wrapper)).toBe("Default: WIDE1-1,WIDE2-1");
    expect(wrapper.find("p").exists()).toBe(false);
  });

  it("shows greyed in the empty field the path the next message takes: the way back, the path heard, or the beacon's", () => {
    const shown = (wrapper: ReturnType<typeof mount>) => wrapper.find("input").attributes("placeholder");
    expect(shown(path([], "OH2RDG,OH2RCH-2"))).toBe("OH2RDG,OH2RCH-2");
    expect(shown(path([], ""))).toBe("DIRECT");
    expect(shown(path([], null, ""))).toBe("DIRECT");
    const back = mount(StationPath, {
      props: { call: "OH2RDG", paths: new Map(), fallback: "WIDE1-1,WIDE2-1", heard: "OH2RCH-2", reply: "OH2GBA" },
    });
    expect(shown(back)).toBe("OH2GBA");
  });

  describe("the line of the automatic choice", () => {
    it("names the path lately heard, then the beacon's", () => {
      expect(line(path([], "OH2RDG,OH2RCH-2"))).toBe("Default: via OH2RDG,OH2RCH-2, then WIDE1-1,WIDE2-1");
    });

    it("says direct, then the beacon's path, when the station is heard direct", () => {
      expect(line(path([], ""))).toBe("Default: direct, then WIDE1-1,WIDE2-1");
    });

    it("is the beacon's path alone when nothing has been heard", () => {
      expect(line(path([], null))).toBe("Default: WIDE1-1,WIDE2-1");
    });

    it("says direct for a beacon path that is direct only, and does not repeat itself", () => {
      expect(line(path([], null, ""))).toBe("Default: direct");
      expect(line(path([], "", ""))).toBe("Default: direct");
      expect(line(path([], "OH2RCH-2", ""))).toBe("Default: via OH2RCH-2, then direct");
    });

    it("does not say the same path twice", () => {
      expect(line(path([], "WIDE1-1,WIDE2-1"))).toBe("Default: WIDE1-1,WIDE2-1");
    });
  });

  it("shows the station's own path in the field, and the line says it is yours", () => {
    const wrapper = path([["OH2RDG", "OH2RCH-2"]], "OH2RDG");
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("OH2RCH-2");
    expect(line(wrapper)).toBe("Your path: OH2RCH-2");
    expect(wrapper.find(".use-default").exists()).toBe(true);
  });

  it("shows an own path with no digipeaters as DIRECT", () => {
    const wrapper = path([["OH2RDG", ""]]);
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("DIRECT");
    expect(line(wrapper)).toBe("Your path: direct");
  });

  it("saves what was typed when the field is left, written the way the frame carries it", async () => {
    const wrapper = path();
    await wrapper.find("input").setValue(" oh2rch-2 , wide2-1 ");
    expect(wrapper.emitted("set")).toEqual([["OH2RDG", "OH2RCH-2,WIDE2-1"]]);
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("OH2RCH-2,WIDE2-1");
  });

  it("saves the word direct as the word, never an empty path", async () => {
    const wrapper = path();
    await wrapper.find("input").setValue("direct");
    expect(wrapper.emitted("set")).toEqual([["OH2RDG", "DIRECT"]]);
    expect(wrapper.emitted("clear")).toBeUndefined();
  });

  it("gives the choice back to the automatic one when the field is emptied", async () => {
    const wrapper = path([["OH2RDG", "OH2RCH-2"]]);
    await wrapper.find("input").setValue("  ");
    expect(wrapper.emitted("clear")).toEqual([["OH2RDG"]]);
    expect(wrapper.emitted("set")).toBeUndefined();
  });

  it("sends nothing for an empty field when the station has no path of its own", async () => {
    const wrapper = path();
    await wrapper.find("input").trigger("change");
    expect(wrapper.emitted("set")).toBeUndefined();
    expect(wrapper.emitted("clear")).toBeUndefined();
  });

  it("saves nothing that is not changed, and nothing that is no path (DIRECT among calls is none)", async () => {
    const wrapper = path([["OH2RDG", "OH2RCH-2"]]);
    await wrapper.find("input").trigger("change");
    await wrapper.find("input").setValue("OH2RCH-2");
    expect(wrapper.emitted("set")).toBeUndefined();
    await wrapper.find("input").setValue("not a call");
    expect(wrapper.emitted("set")).toBeUndefined();
    expect(wrapper.find("input").classes()).toContain("invalid");
    expect(wrapper.find("input").attributes("title")).toContain("separated by commas");
    await wrapper.find("input").setValue("DIRECT,WIDE1-1");
    expect(wrapper.emitted("set")).toBeUndefined();
  });

  describe("Radio only, the last element of the path", () => {
    const only = (paths: [string, string][] = [], more: Record<string, unknown> = {}) =>
      mount(StationPath, {
        props: { call: "OH2RDG", paths: new Map(paths), fallback: "WIDE1-1,WIDE2-1", rfOnly: true, radio: 2, ...more },
      });

    it("is shown as RFONLY last, at Default as DEFAULT,RFONLY, and the x is there for it alone", () => {
      expect(only().find<HTMLInputElement>("input").element.value).toBe("DEFAULT,RFONLY");
      expect(only().find(".use-default").exists()).toBe(true);
      expect(only([["OH2RDG", "OH2RCH-2"]]).find<HTMLInputElement>("input").element.value).toBe("OH2RCH-2,RFONLY");
      expect(only([["OH2RDG", ""]]).find<HTMLInputElement>("input").element.value).toBe("DIRECT,RFONLY");
      expect(path().find<HTMLInputElement>("input").element.value).toBe("");
    });

    it("is the same thing typed in the field: RFONLY alone is Default with it, and the path is kept apart from it", async () => {
      const wrapper = path();
      await wrapper.find("input").setValue("rfonly");
      expect(wrapper.emitted("rfOnly")).toEqual([["OH2RDG", true]]);
      expect(wrapper.emitted("set")).toBeUndefined();
      expect(wrapper.emitted("clear")).toBeUndefined();
      expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("DEFAULT,RFONLY");
      const own = path();
      await own.find("input").setValue("oh2rch-2,wide2-1,rfonly");
      expect(own.emitted("set")).toEqual([["OH2RDG", "OH2RCH-2,WIDE2-1"]]);
      expect(own.emitted("rfOnly")).toEqual([["OH2RDG", true]]);
    });

    it("leaves the Default path alone: a station on Default that is Radio only keeps following it", async () => {
      const wrapper = only();
      await wrapper.find("input").trigger("change");
      expect([wrapper.emitted("set"), wrapper.emitted("clear"), wrapper.emitted("rfOnly")]).toEqual([
        undefined,
        undefined,
        undefined,
      ]);
      await wrapper.find("input").setValue("DEFAULT");
      expect(wrapper.emitted("rfOnly")).toEqual([["OH2RDG", false]]);
      expect(wrapper.emitted("clear")).toBeUndefined();
    });

    it("goes by taking RFONLY out of the field, and the x takes it and the path away", async () => {
      const wrapper = only([["OH2RDG", "OH2RCH-2"]]);
      await wrapper.find("input").setValue("OH2RCH-2");
      expect(wrapper.emitted("rfOnly")).toEqual([["OH2RDG", false]]);
      expect(wrapper.emitted("set")).toBeUndefined();
      const both = only([["OH2RDG", "OH2RCH-2"]]);
      await both.find(".use-default").trigger("click");
      expect([both.emitted("clear"), both.emitted("rfOnly")]).toEqual([[["OH2RDG"]], [["OH2RDG", false]]]);
    });

    it("takes eight elements with it and no more", async () => {
      const wrapper = path();
      await wrapper.find("input").setValue("A1,A2,A3,A4,A5,A6,A7,A8,RFONLY");
      expect(wrapper.find("input").classes()).toContain("invalid");
      await wrapper.find("input").setValue("A1,A2,A3,A4,A5,A6,A7,RFONLY");
      expect(wrapper.find("input").classes()).not.toContain("invalid");
    });
  });

  it("explains nothing in sentences: a field, a mark, a button and the one line", () => {
    for (const wrapper of [path(), path([["OH2RDG", "OH2RCH-2"]]), path([], "OH2RCH-2")]) {
      expect(wrapper.find(".hint").exists()).toBe(false);
      expect(wrapper.find("p").exists()).toBe(false);
      expect(wrapper.find(".use-suggested").exists()).toBe(false);
      expect(wrapper.text().length).toBeLessThan(80);
    }
  });

  describe("on a radio that carries no path", () => {
    const pathless = (reply?: string, more: Record<string, unknown> = {}) =>
      mount(StationPath, {
        props: {
          call: "OH2RDG",
          paths: new Map(),
          fallback: "",
          pathless: "Mercury: no path",
          ...(reply === undefined ? {} : { reply }),
          ...more,
        },
      });

    it("takes a path as on any radio: the field, the path builder and the x are live, and nothing says why not", async () => {
      const wrapper = pathless("OH2GBA-15,OH2RCH-2,OH2RDK-7");
      const field = wrapper.find<HTMLInputElement>("input");
      expect([field.element.disabled, field.attributes("title"), wrapper.find(".pathbox").classes()]).toEqual([
        false,
        undefined,
        ["pathbox"],
      ]);
      expect(wrapper.find<HTMLButtonElement>(".pathbuild-open").element.disabled).toBe(false);
      await field.setValue("oh2gba-15,oh2rch-3");
      expect(wrapper.emitted("set")).toEqual([["OH2RDG", "OH2GBA-15,OH2RCH-3"]]);
      const own = pathless("OH2GBA-15", { paths: new Map([["OH2RDG", "OH2GBA-15,OH2RCH-3"]]) });
      expect([line(own), own.find<HTMLButtonElement>(".use-default").element.disabled]).toEqual([
        "Your path: OH2GBA-15,OH2RCH-3",
        false,
      ]);
    });

    it("marks a path that leaves no room for any text, as it is typed, and keeps it", async () => {
      const wrapper = pathless("", { room: 15 });
      const field = wrapper.find<HTMLInputElement>("input");
      await field.setValue("OH2GBA-15");
      expect([field.classes("invalid"), wrapper.emitted("draft")?.at(-1)]).toEqual([false, ["OH2GBA-15"]]);
      field.element.value = "OH2GBA-15,OH2RCH-2,RFONLY";
      await field.trigger("input");
      expect(field.classes("invalid"), "two hops and RFONLY take more than the 15 bytes").toBe(true);
      await field.trigger("change");
      expect(wrapper.emitted("set")).toEqual([["OH2RDG", "OH2GBA-15"]]);
    });

    it("says the reply through a gateway the daemon gives", () => {
      expect(line(pathless("OH2GBA-12"))).toBe("Default: via OH2GBA-12");
      expect(line(pathless("OH2GBA-12,WIDE2-1"))).toBe("Default: via OH2GBA-12,WIDE2-1");
    });

    it("says direct when there is none", () => {
      expect(line(pathless(""))).toBe("Default: direct");
      expect(line(pathless())).toBe("Default: direct");
    });
  });

  it("takes the station's own path away with the x", async () => {
    const wrapper = path([["OH2RDG", "OH2RCH-2"]]);
    expect(wrapper.find(".use-default").text()).toBe("×");
    expect(wrapper.find(".use-default").attributes("aria-label")).toBe("Default path");
    await wrapper.find(".use-default").trigger("click");
    expect(wrapper.emitted("clear")).toEqual([["OH2RDG"]]);
  });

  it("follows the path it is given and the station it is for", async () => {
    const wrapper = path();
    await wrapper.setProps({ paths: new Map([["OH2RDG", "WIDE2-2"]]) });
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("WIDE2-2");
    expect(line(wrapper)).toBe("Your path: WIDE2-2");
    await wrapper.setProps({ call: "OH2XYZ" });
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("");
    expect(line(wrapper)).toBe("Default: WIDE1-1,WIDE2-1");
  });

  it("gives the builder the Default path, never the station's own path, as what Default stands for", () => {
    const usual = (wrapper: ReturnType<typeof mount>) => wrapper.findComponent(PathBuilder).props("usual");
    expect(usual(path([["OH2RDG", "OH2RCH-2"]], null, "WIDE2-2"))).toBe("WIDE2-2");
    expect(usual(path([], null, "WIDE1-1"))).toBe("WIDE1-1");
    const pathless = mount(StationPath, {
      props: {
        call: "OH2RDG",
        paths: new Map([["OH2RDG", "OH2RCH-2"]]),
        fallback: "WIDE2-2",
        pathless: "",
        reply: "OH2RCH-3",
      },
    });
    expect(usual(pathless)).toBe("OH2RCH-3");
  });
});
