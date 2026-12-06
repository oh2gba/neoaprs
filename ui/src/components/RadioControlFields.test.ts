// A radio's control in its box (RadioControlFields.vue), in the Settings form of a Sound card radio: the
// rows keep their room whatever the control, the answer to Test has its own line and goes when the control
// it answered for changes, and a keying the control no longer offers is shown in its own words.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import type { RadioRow } from "@/protocol/protocol";
import { cssRule } from "@/test/css";
import { fakeDaemon, tell, withDaemon } from "@/test/context";
import {
  configValues,
  portRow,
  radioRow,
  radiosTopic,
  rigModelRow,
  rigRow,
  soundCardModem,
  status,
} from "@/test/fixtures";

const OWN = { "radio/3/sound_card": "plughw:CARD=AIOC,DEV=0", "radio/3/keying": "cm108" };
let mounted: { unmount: () => void } | null = null;
afterEach(() => {
  mounted?.unmount();
  mounted = null;
  document.body.innerHTML = "";
});

async function box(values: Record<string, string>, row: Partial<RadioRow> = { rig: rigRow({ kind: "hamlib" }) }) {
  const config = configValues({});
  const daemon = fakeDaemon({
    config: {
      ...config,
      radio_values: { ...config.radio_values, ...OWN, ...values },
      radio_defaults: { ...config.radio_defaults, ...OWN },
    },
    radios: radiosTopic(
      radioRow(1, "kenwood-tnc2"),
      radioRow(3, "direwolf", { name: "Attic", number: 2, modem: soundCardModem(), ...row }),
    ),
    ports: {
      type: "ports",
      sound_cards: [],
      keying: "cm108",
      search: true,
      find: true,
      ports: [portRow("/dev/ttyUSB0", "CP2102 USB to UART")],
      radio: 3,
    },
    status: status({ unheard_radio: 1 }),
    rigModels: {
      type: "rig_models",
      hamlib: "4.7.2",
      models: [rigModelRow({ id: 2037, maker: "Kenwood", model: "TS-590SG" })],
    },
  });
  const wrapper = mount(SettingsForm, {
    props: { scope: "settings" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  mounted = wrapper;
  await flushPromises();
  return { wrapper, daemon };
}

const answered = (hz: number | null) =>
  new Map([
    [
      3,
      {
        type: "rig_test" as const,
        radio: 3,
        code: hz === null ? ("radio.rig_no_answer" as const) : ("radio.rig_answers" as const),
        hz,
        mode: hz === null ? "" : "USB",
        at: Date.now(),
      },
    ],
  ]);

describe("the radio's control in its box", () => {
  it.each([[""], ["hamlib:2037"], ["rigctld"], ["flrig"]])(
    "keeps the rows of the CAT port, the Address and Speed, and the room of the answer to Test on its row, under %j",
    async (rig) => {
      const { wrapper } = await box({ "radio/3/rig": rig });
      const field = wrapper.find("#set-radio-3-rig").element.closest(".field");
      const slot = field?.nextElementSibling;
      expect(slot?.classList.contains("rigslot")).toBe(true);
      expect(slot?.children.length).toBe(2);
      expect([...(slot?.children ?? [])].map((room) => room.querySelector("label")?.textContent)).toEqual([
        "CAT port",
        "Address",
      ]);
      expect(slot?.nextElementSibling?.querySelector("label")?.textContent).toBe("Speed");
      expect(field?.querySelector(".field-control > button + .rigtest")).not.toBeNull();
    },
  );

  it.each([
    ["Radio control", "#set-radio-3-rig", "rigctld"],
    ["Speed", "#set-radio-3-rig_speed", "9600"],
  ])("lets the answer to Test go when %s changes", async (_, id, value) => {
    const { wrapper, daemon } = await box({ "radio/3/rig": "hamlib:2037", "radio/3/rig_port": "/dev/ttyUSB0" });
    await tell(daemon, { rigTests: answered(14_074_000) });
    expect(wrapper.find(".rigtest").text()).toBe("14.0740 MHz USB");
    await wrapper.find(id).setValue(value);
    await flushPromises();
    expect(wrapper.find(".rigtest").text()).toBe("");
    await tell(daemon, { rigTests: answered(null) });
    expect(wrapper.find(".rigtest").text()).toBe("No answer");
  });

  it("shows a keying the control no longer offers in its own words, never the stored value", async () => {
    for (const [keying, words] of [
      ["rig", "By the radio's control"],
      ["rig:rts", "RTS of the CAT port"],
      ["rts:/dev/ttyUSB0", "RTS on /dev/ttyUSB0"],
    ] as const) {
      const { wrapper } = await box({
        "radio/3/rig": "",
        "radio/3/keying": keying,
        "radio/3/rig_port": "/dev/ttyUSB0",
      });
      const select = wrapper.find<HTMLSelectElement>("#set-radio-3-keying").element;
      expect(select.selectedOptions[0]?.text, keying).toBe(words);
      mounted?.unmount();
      mounted = null;
    }
  });
});

describe("Radio control's row", () => {
  it("has its list on a line of its own at the other rows' width, Test and its answer on the line under", () => {
    expect(cssRule(".field-control:has(> .rigtest)")).toMatch(/flex-wrap:\s*wrap/);
    expect(cssRule(".field-control:has(> .rigtest) > .input")).toMatch(
      /flex-basis:\s*calc\(100% - var\(--row-slot\) - var\(--info-w\) - 6px\)/,
    );
    expect(cssRule(".field-control:has(> .rigtest) > .infotip")).toMatch(/margin-left:\s*var\(--row-slot\)/);
    expect(cssRule(".field-control:has(> .rigtest) > .rigtest")).toMatch(/order:\s*2/);
  });
});
