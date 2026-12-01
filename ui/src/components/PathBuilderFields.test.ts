// The path builder from each field a path is typed in: a station's Path, the beacon's path, the
// Path of Ask around and Local info, and the path of an object. Use puts the path into the field,
// which saves it as it saves typed text; Default gives the field back its empty Default; Cancel
// leaves the field as it was. Radio only is offered where the field's owner does not add RFONLY.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import ObjectForm from "@/components/ObjectForm.vue";
import RequestPath from "@/components/RequestPath.vue";
import SettingsPath from "@/components/SettingsPath.vue";
import StationPath from "@/components/StationPath.vue";
import { useOwnObjects } from "@/composables/useOwnObjects";
import type { Panel } from "@/composables/usePanel";
import { FIELDS } from "@/lib/settings";
import { fakeDaemon, withDaemon } from "@/test/context";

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

  it("of the beacon's path starts from the default one, applies at once, and Default empties it", async () => {
    const wrapper = mount(SettingsPath, {
      props: {
        id: "set-beacon-path",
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

  it("of the beacon's path is off while the field is", () => {
    const wrapper = mount(SettingsPath, {
      props: {
        id: "set-beacon-path",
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

  it("of a request's Path gives it the path built, with no Radio only tick and no room for one too long for it", async () => {
    const wrapper = mount(RequestPath, {
      props: { path: "", usual: "", problem: "" },
      attachTo: document.body,
    });
    expect(wrapper.find("input[type='text']").attributes("placeholder")).toBe("Default (direct)");
    await wrapper.find("button.pathbuild-open").trigger("click");
    expect(field()?.value).toBe("");
    expect(radioOnly()).toBeNull();
    const input = field();
    if (!input) throw new Error("no PATH field");
    input.value = "OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H";
    input.dispatchEvent(new Event("input"));
    await flush();
    expect(button("Use")?.disabled).toBe(true);
    expect(dialog()?.querySelector(".pathbuild-judgement")?.textContent).toBe("A PATH has 7 elements at most");
    await pick("Direct", "Fill-in digipeater", "Use");
    expect(wrapper.emitted("update:path")).toEqual([["WIDE1-1"]]);
  });

  it("of an object puts the path built into the form, Radio only too", async () => {
    const view = useOwnObjects(new Map(), () => true, { show: vi.fn(), tab: ref("objects") } as unknown as Panel);
    const wrapper = mount(ObjectForm, {
      props: { form: view },
      attachTo: document.body,
      global: withDaemon(fakeDaemon()),
    });
    const opener = wrapper.findAll("button.pathbuild-open");
    expect(opener).toHaveLength(1);
    await opener[0]?.trigger("click");
    await pick("Direct", "Fill-in digipeater", "Cancel");
    expect(view.draft.path).toBe("");
    await opener[0]?.trigger("click");
    await pick("Direct", "Fill-in digipeater");
    radioOnly()?.click();
    await flush();
    await pick("Use");
    expect(view.draft.path).toBe("WIDE1-1,RFONLY");
  });
});
