// The path builder from each field a path is typed in: a station's Path, the beacon's path, the
// Path of Ask around and Local info, and the path of an object. Use puts the path into the field,
// which saves it as it saves typed text; Default gives the field back its empty Default; Cancel
// leaves the field as it was. Radio only is offered where the field's owner does not add RFONLY.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsPath from "@/components/SettingsPath.vue";
import StationPath from "@/components/StationPath.vue";
import { FIELDS } from "@/lib/settings";

const dialog = (): HTMLElement | null => document.body.querySelector<HTMLElement>(".pathbuild");
const button = (text: string): HTMLButtonElement | undefined =>
  [...(dialog()?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find((b) =>
    (b.textContent ?? "").trim().startsWith(text),
  );
const field = (): HTMLInputElement | null => dialog()?.querySelector<HTMLInputElement>(".pathbuild-field") ?? null;
const radioOnly = (): HTMLInputElement | null =>
  dialog()?.querySelector<HTMLInputElement>(".pathbuild-rfonly input") ?? null;
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

async function pick(...texts: string[]): Promise<void> {
  for (const text of texts) {
    button(text)?.click();
    await flush();
  }
}

afterEach(() => (document.body.innerHTML = ""));

describe("the path builder of each path field", () => {
  it("of a station's Path starts from the path in force and saves the path built as the station's own", async () => {
    const wrapper = mount(StationPath, {
      props: { call: "OH2DPN", paths: new Map(), fallback: "WIDE1-1,WIDE2-1" },
      attachTo: document.body,
    });
    await wrapper.find("button.pathbuild-open").trigger("click");
    expect(field()?.value).toBe("WIDE1-1,WIDE2-1");
    expect(button("As its packets come")).toBeDefined();
    expect(radioOnly(), "the station has its own Radio only tick").toBeNull();
    expect(button("Default")?.disabled, "the field stands at Default").toBe(true);
    await pick("Direct", "Cancel");
    expect(wrapper.emitted("set")).toBeUndefined();
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("");
    await wrapper.find("button.pathbuild-open").trigger("click");
    await pick("Direct", "Fill-in digipeater", "Use");
    expect(wrapper.emitted("set")).toEqual([["OH2DPN", "WIDE1-1"]]);
    expect(wrapper.find<HTMLInputElement>("input").element.value).toBe("WIDE1-1");
    await wrapper.find("button.pathbuild-open").trigger("click");
    await pick("Direct", "Use");
    expect(wrapper.emitted("set")?.[1]).toEqual(["OH2DPN", "DIRECT"]);
    await wrapper.find("button.pathbuild-open").trigger("click");
    expect(button("Default")?.disabled).toBe(false);
    await pick("Default");
    expect(field()?.value).toBe("WIDE1-1,WIDE2-1");
    await pick("Use");
    expect(wrapper.find<HTMLInputElement>("input").element.value, "back to Default: the field is empty").toBe("");
  });

  it("of a radio's path starts from the default one, applies at once, and Default empties it", async () => {
    const wrapper = mount(SettingsPath, {
      props: {
        id: "set-radio-1-path",
        info: FIELDS["beacon/path"],
        modelValue: "",
        error: "",
        changed: false,
        recommended: "WIDE2-1",
      },
      attachTo: document.body,
    });
    await wrapper.find("button.pathbuild-open").trigger("click");
    expect(field()?.value).toBe("WIDE2-1");
    expect(button("As its packets come")).toBeUndefined();
    expect(radioOnly()?.checked).toBe(false);
    await pick("Wide-area digipeater", "Cancel");
    expect(wrapper.emitted("choose")).toBeUndefined();
    await wrapper.find("button.pathbuild-open").trigger("click");
    await pick("Use");
    expect(wrapper.emitted("choose"), "Use at Default keeps the field empty").toEqual([[""]]);
    await wrapper.find("button.pathbuild-open").trigger("click");
    await pick("Wide-area digipeater", "Use");
    expect(wrapper.emitted("choose")?.[1]).toEqual(["WIDE2-2"]);
    await wrapper.setProps({ modelValue: "WIDE2-2" });
    expect(wrapper.find<HTMLSelectElement>("select").element.value).toBe("custom");
    await wrapper.find("button.pathbuild-open").trigger("click");
    expect(field()?.value).toBe("WIDE2-2");
    await pick("Default", "Use");
    expect(wrapper.emitted("choose")?.[2]).toEqual([""]);
    await wrapper.find("button.pathbuild-open").trigger("click");
    await pick("Direct", "Use");
    expect(wrapper.emitted("choose")?.[3]).toEqual(["DIRECT"]);
  });

  it("of a radio's path is off while the field is", () => {
    const wrapper = mount(SettingsPath, {
      props: {
        id: "set-radio-1-path",
        info: FIELDS["beacon/path"],
        modelValue: "",
        error: "",
        changed: false,
        recommended: "WIDE2-1",
        disabled: true,
      },
    });
    expect(wrapper.find("button.pathbuild-open").attributes("disabled")).toBeDefined();
  });
});
