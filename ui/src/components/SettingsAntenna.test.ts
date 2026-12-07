import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import SettingsAntenna from "@/components/SettingsAntenna.vue";
import { useSettingsForm } from "@/composables/useSettingsForm";
import { fakeDaemon, withDaemon } from "@/test/context";
import { configValues, radioRow, radiosTopic } from "@/test/fixtures";

// The Antenna fold on its own, over the real settings and form of a page whose daemon is a record of
// the commands: one line per radio that is there (on or off, of any type), and what each cell does with typed, chosen and
// cancelled values.
function make(radios: Record<string, string> = {}, disabled?: (key: string) => boolean) {
  const daemon = fakeDaemon({
    config: configValues({}, { "radio/2/power_w": "", "radio/3/power_w": "", ...radios }),
    radios: radiosTopic(
      radioRow(1, "kiss", { name: "Home" }),
      radioRow(2, "tnc-text", { name: "Listener" }),
      radioRow(3, "dummy-hf", { name: "Shack" }),
      radioRow(4, "kiss", { name: "Spare", enabled: false }),
      radioRow(5, "kiss", { name: "Gone", removed: true, enabled: false }),
    ),
  });
  const form = useSettingsForm(daemon.config, daemon.settings, "beacon", () => false);
  const wrapper = mount(SettingsAntenna, {
    props: { settings: daemon.settings, form, defaults: form.defaults.value, disabled },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  return { wrapper, daemon };
}

const sent = (daemon: ReturnType<typeof make>["daemon"]) => daemon.send.mock.calls.map(([command]) => command);

describe("SettingsAntenna", () => {
  it("is a closed heading with one head line and one line per radio that is there: on or off, receive-only too", () => {
    const { wrapper } = make();
    const fold = wrapper.find("details.settings-fold");
    expect(fold.attributes("open")).toBeUndefined();
    expect(fold.find("summary").text()).toBe("Antenna");
    expect(wrapper.findAll(".antenna-head .antenna-col").map((head) => head.text())).toEqual([
      "Power",
      "Height",
      "Gain",
      "Direction",
    ]);
    expect(wrapper.findAll(".antenna-line .field-label").map((name) => name.text())).toEqual([
      "Home",
      "Listener",
      "Shack",
      "Spare",
    ]);
    expect(wrapper.findAll("button.info-toggle")).toHaveLength(1);
    for (const line of wrapper.findAll(".antenna-line")) expect(line.findAll(".antenna-cell")).toHaveLength(4);
    wrapper.unmount();
  });

  it("names each cell by its radio and its column", () => {
    const { wrapper } = make();
    expect(wrapper.find("#set-radio-3-antenna_gain_db").attributes("aria-labelledby")).toBe(
      "antenna-radio-3 antenna-head-antenna_gain_db",
    );
    wrapper.unmount();
  });

  it("types into a radio's power and sends it when left, and Esc puts the value in force back", async () => {
    const { wrapper, daemon } = make({ "radio/1/power_w": "5" });
    const field = wrapper.find<HTMLInputElement>("#set-radio-1-power_w");
    await field.setValue("9");
    expect(daemon.settings.draft["radio/1/power_w"]).toBe("9");
    expect(sent(daemon)).toEqual([]);
    await field.trigger("keydown", { key: "Escape" });
    expect(daemon.settings.draft["radio/1/power_w"]).toBe("5");
    await field.setValue("9");
    await field.trigger("blur");
    expect(sent(daemon)).toEqual([{ cmd: "set_config", values: { "radio/1/power_w": "9" } }]);
    wrapper.unmount();
  });

  it("sends a direction at once, for its own radio only", async () => {
    const { wrapper, daemon } = make({ "radio/3/power_w": "50" });
    await wrapper.find<HTMLSelectElement>("#set-radio-3-antenna_direction").setValue("NE");
    expect(sent(daemon)).toEqual([{ cmd: "set_config", values: { "radio/3/antenna_direction": "NE" } }]);
    wrapper.unmount();
  });

  it("greys height, gain and direction of a radio without power, and keeps the line's shape", async () => {
    const { wrapper } = make({ "radio/1/power_w": "5" });
    const greyed = (id: number) =>
      ["power_w", "antenna_height_m", "antenna_gain_db", "antenna_direction"].map(
        (field) => wrapper.find<HTMLInputElement>(`#set-radio-${id}-${field}`).element.disabled,
      );
    expect(greyed(1)).toEqual([false, false, false, false]);
    expect(greyed(3)).toEqual([false, true, true, true]);
    await wrapper.find("#set-radio-3-power_w").setValue("50");
    expect(greyed(3)).toEqual([false, false, false, false]);
    wrapper.unmount();
  });

  it("shows a cell the form greys out with its value", () => {
    const { wrapper } = make({ "radio/1/power_w": "5" }, () => true);
    const power = wrapper.find<HTMLInputElement>("#set-radio-1-power_w").element;
    expect(power.disabled).toBe(true);
    expect(power.value).toBe("5");
    wrapper.unmount();
  });

  it("shows the reason the page found under the radio's line and sends nothing", async () => {
    const { wrapper, daemon } = make();
    await wrapper.find("#set-radio-1-power_w").setValue("many");
    await wrapper.find("#set-radio-1-power_w").trigger("blur");
    const lines = wrapper.findAll(".antenna-line");
    expect(lines[0]?.find("p.field-error[role='alert']").text()).toBe(daemon.settings.errors["radio/1/power_w"]);
    expect(lines[1]?.find("p.field-error").exists()).toBe(false);
    expect(wrapper.find("#set-radio-1-power_w").attributes("aria-invalid")).toBe("true");
    expect(sent(daemon)).toEqual([]);
    wrapper.unmount();
  });
});
