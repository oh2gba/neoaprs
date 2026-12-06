// A radio's Set-up is parted by a thin line with a word (Connection, Sound, Control, Keying, Level) where it holds
// rows of more than one kind; a type with rows of one kind only gets no line.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { configValues, radioRow, radiosTopic, soundCardModem, status } from "@/test/fixtures";

let mounted: { unmount(): void } | null = null;
afterEach(() => {
  mounted?.unmount();
  mounted = null;
});

async function box(type: string, values: Record<string, string> = {}) {
  const config = configValues({});
  const daemon = fakeDaemon({
    config: { ...config, radio_values: { ...config.radio_values, ...values } },
    radios: radiosTopic(radioRow(3, type, { name: "Attic", number: 2, modem: soundCardModem() })),
    status: status(),
  });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  mounted = wrapper;
  await flushPromises();
  const root = wrapper.find(".radiosetup").element;
  const words = [...root.querySelectorAll(".setuppart")].map((part) => part.getAttribute("aria-label"));
  return { wrapper, root, words };
}

describe("the parts of a radio's Set-up", () => {
  it("are Sound, Control, Keying and Level on a Sound card radio, in that order", async () => {
    expect((await box("direwolf")).words).toEqual(["Sound", "Control", "Keying", "Level"]);
  });

  it("are the same on a Mercury radio with a sound card", async () => {
    expect((await box("mercury")).words).toEqual(["Sound", "Control", "Keying", "Level"]);
  });

  it("are Connection and Control on a Mercury modem running elsewhere", async () => {
    expect((await box("mercury-own")).words).toEqual(["Connection", "Control"]);
  });

  it.each(["kenwood-tnc2", "kiss"])("are none on %s, whose rows are of one kind", async (type) => {
    expect((await box(type)).words).toEqual([]);
  });

  it("put each row under its word", async () => {
    const { root } = await box("direwolf");
    const order = [
      ...root.querySelectorAll(".setuppart, #set-radio-3-sound_card, #set-radio-3-rig, #set-radio-3-keying"),
    ].map((e) => e.getAttribute("id") ?? e.getAttribute("aria-label"));
    expect(order).toEqual([
      "Sound",
      "set-radio-3-sound_card",
      "Control",
      "set-radio-3-rig",
      "Keying",
      "set-radio-3-keying",
      "Level",
    ]);
  });
});
