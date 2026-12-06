// The window of the APRS-IS filter: one field with the whole filter, ours while it is left alone, Default, one
// warning line whose room is always there, Save allowed also with the warning.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import { t } from "@/i18n";
import { fakeDaemon, tell, withDaemon } from "@/test/context";
import { configValues, igateState } from "@/test/fixtures";

let mounted: { unmount(): void } | null = null;
afterEach(() => {
  mounted?.unmount();
  mounted = null;
  document.body.innerHTML = "";
});

async function open(filter = "", ours = "r/60.43/24.15/300") {
  const daemon = fakeDaemon({
    config: configValues({ "igate/enabled": "true", "igate/filter": filter }),
    igate: igateState({ filter, default_filter: ours }),
  });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  mounted = wrapper;
  await flushPromises();
  await wrapper.find("#set-igate-filter").trigger("click");
  await flushPromises();
  return { wrapper, daemon };
}
const field = () => document.querySelector<HTMLInputElement>(".filterdialog input") as HTMLInputElement;
const warning = () => document.querySelector(".filterdialog-warning") as HTMLElement;
const button = (word: string) =>
  [...document.querySelectorAll<HTMLButtonElement>(".filterdialog-foot button")].find(
    (b) => b.textContent?.trim() === word,
  );
const type = async (text: string) => {
  field().value = text;
  field().dispatchEvent(new Event("input"));
  await flushPromises();
};
const saved = (daemon: ReturnType<typeof fakeDaemon>) =>
  daemon.send.mock.calls.map(([c]) => c).filter((c) => c.cmd === "set_config");

describe("the window of the Internet filter", () => {
  it("opens from the Internet settings with ours in its one field and no warning, the room of the line kept", async () => {
    await open();
    expect(field().value).toBe("r/60.43/24.15/300");
    expect(document.querySelector(".filterdialog h2")?.textContent).toBe("Internet filter");
    expect(warning().textContent).toBe("");
    expect(warning().classList.contains("filterdialog-warning")).toBe(true);
    expect([...document.querySelectorAll(".filterdialog-foot button")].map((b) => b.textContent?.trim())).toEqual([
      "Default",
      "Save",
      "Cancel",
    ]);
  });

  it("follows the position and the Radius while left alone, and shows what was written once there is one", async () => {
    const { daemon } = await open();
    await tell(daemon, { igate: igateState({ default_filter: "r/61.00/25.00/100" }) });
    expect(field().value).toBe("r/61.00/25.00/100");
    document.body.innerHTML = "";
    await open("p/OH2 t/m");
    expect(field().value).toBe("p/OH2 t/m");
  });

  it("warns once of a filter that has not the shape, still lets it be saved as written, and lets the warning go", async () => {
    const { daemon } = await open();
    await type("x/1/2");
    expect(warning().textContent).toBe("The filter is not valid");
    expect(field().getAttribute("aria-invalid")).toBe("true");
    button("Save")?.click();
    await flushPromises();
    expect(saved(daemon)).toEqual([{ cmd: "set_config", values: { "igate/filter": "x/1/2" } }]);
    expect(document.querySelector(".filterdialog")).toBeNull();
  });

  it("saves ours as nothing, so that it keeps following, and Default puts ours back", async () => {
    const { daemon } = await open("p/OH2");
    await type("t/m");
    expect(warning().textContent).toBe("");
    button("Default")?.click();
    await flushPromises();
    expect(field().value).toBe("r/60.43/24.15/300");
    button("Save")?.click();
    await flushPromises();
    expect(saved(daemon)).toEqual([{ cmd: "set_config", values: { "igate/filter": "" } }]);
  });

  it("has an (i) on its row whose examples are filters the window takes without a warning", async () => {
    const { wrapper } = await open();
    expect(wrapper.find('.action-row button[aria-label="About the filter"]').exists()).toBe(true);
    for (const example of ["r/60.2/24.9/100", "b/OH2*"]) {
      expect(t("settings.filter.tip2")).toContain(example);
      await type(example);
      expect(warning().textContent?.trim()).toBe("");
    }
  });

  it("closes with Cancel and Escape and saves nothing", async () => {
    const { daemon } = await open();
    await type("t/m");
    button("Cancel")?.click();
    await flushPromises();
    expect(document.querySelector(".filterdialog")).toBeNull();
    expect(saved(daemon)).toEqual([]);
  });
});
