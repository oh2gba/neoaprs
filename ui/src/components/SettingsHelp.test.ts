// The Help group: Check this computer runs the doctor and opens its result in a window; Send
// feedback / logs is no longer here (it is the top bar's).
import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import SettingsHelp from "@/components/SettingsHelp.vue";
import { FEEDBACK_KEY, makeFeedback } from "@/composables/useFeedback";
import { en } from "@/i18n/en";
import { LOCALES } from "@/i18n/locales";
import type { DoctorResultMessage } from "@/protocol/protocol";
import { fakeDaemon, withDaemon, type FakeDaemon } from "@/test/context";
import { shown } from "@/test/shown";

const RESULT: DoctorResultMessage = {
  type: "doctor_result",
  header: "NeoAPRS 0.31.0 on Linux 6.12 (x86_64)",
  lines: [
    { status: "ok", text: "data folder /home/op/.local/share/neoaprs", fix: "" },
    {
      status: "warn",
      text: "radio Mercury keys by RTS on /dev/ttyUSB0, the Enhanced COM Port of a CP2105",
      fix: "choose /dev/ttyUSB1 as the radio's keying port",
    },
  ],
  summary: "0 to fix, 1 to look at",
};

let wrapper: VueWrapper | null = null;
afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  document.body.innerHTML = "";
});

function make(over = {}) {
  const daemon: FakeDaemon = fakeDaemon({ call: "OH2GBA", version: "0.9.0", ...over });
  const feedback = makeFeedback();
  const global = withDaemon(daemon);
  wrapper = mount(SettingsHelp, {
    global: { provide: { ...global.provide, [FEEDBACK_KEY as symbol]: feedback } },
    attachTo: document.body,
  });
  return { wrapper, daemon, feedback };
}
const check = () => document.getElementById("set-help-check") as HTMLButtonElement;
const doctor = () => document.body.querySelector<HTMLElement>(".doctordialog");

describe("the Help group", () => {
  it("is one row, Check this computer, with the one primary button Check and no (i), no text and no Send feedback", () => {
    const { wrapper } = make();
    expect(wrapper.find("legend").text()).toBe("Help");
    expect(wrapper.findAll("p")).toHaveLength(0);
    const rows = wrapper.findAll(".field.action-row");
    expect(rows).toHaveLength(1);
    expect(rows[0]?.get("label").text()).toBe("Check this computer");
    expect(rows[0]?.get("label").attributes("for")).toBe("set-help-check");
    const buttons = wrapper.findAll("button.btn");
    expect(buttons.map((b) => shown(b))).toEqual(["Check"]);
    expect(buttons[0]?.classes()).toEqual(["btn", "primary"]);
    expect(wrapper.find(".infotip").exists()).toBe(false);
    expect(wrapper.find("#set-help-send").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("Send feedback");
  });

  it("sends doctor_run on Check, opens the window, and reads Checking… in the same room until the result comes", async () => {
    const { daemon } = make();
    const faces = () => [...check().querySelectorAll(".twowords > span")].map((s) => s.textContent);
    expect(faces()).toEqual(["Check", "Checking…"]);
    check().click();
    await flushPromises();
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "doctor_run" });
    expect(doctor()).not.toBeNull();
    expect(shown({ element: check() })).toBe("Checking…");
    expect(faces()).toEqual(["Check", "Checking…"]);
    expect(check().disabled).toBe(true);
    expect(doctor()?.querySelector(".doctordialog-result")?.textContent?.trim()).toBe("Checking…");
    daemon.doctorResult.value = RESULT;
    await flushPromises();
    expect(shown({ element: check() })).toBe("Check");
    expect(check().disabled).toBe(false);
    expect(doctor()?.textContent).toContain("0 to fix, 1 to look at");
  });

  it("shows no result the daemon sent before this page asked", async () => {
    const { daemon } = make({ doctorResult: RESULT });
    daemon.doctorResult.value = { ...RESULT, summary: "all is well" };
    await flushPromises();
    check().click();
    await flushPromises();
    expect(doctor()?.textContent).not.toContain("all is well");
  });

  it("keeps Check off while the page has no connection to the daemon", () => {
    make({ connection: "closed" });
    expect(check().disabled).toBe(true);
  });

  it("closes the window with Close, the focus back on Check", async () => {
    const { daemon } = make();
    check().click();
    daemon.doctorResult.value = RESULT;
    await flushPromises();
    const close = [...(doctor()?.querySelectorAll<HTMLButtonElement>(".logsdialog-foot button") ?? [])].at(-1);
    expect(close?.textContent?.trim()).toBe("Close");
    close?.click();
    await flushPromises();
    expect(doctor()).toBeNull();
    expect(document.activeElement).toBe(check());
  });

  it("puts the focus into the window while the check runs, closes on Escape then, and gives the focus to the row's group, Check being off", async () => {
    make();
    check().focus();
    check().click();
    await flushPromises();
    expect(check().disabled).toBe(true);
    expect(doctor()?.contains(document.activeElement)).toBe(true);
    expect(document.activeElement?.textContent?.trim()).toBe("Close");
    document.activeElement?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await flushPromises();
    expect(doctor()).toBeNull();
    const now = document.activeElement as HTMLElement;
    expect(now).not.toBe(check());
    expect([now === document.body, now.matches(":disabled"), now.closest(".help-logs") !== null]).toEqual([
      false,
      false,
      true,
    ]);
  });

  it("says No answer in the window when the check ends without a result, and Check asks again", async () => {
    const { daemon } = make();
    check().click();
    await flushPromises();
    daemon.lastError.value = { cmd: "doctor_run", text: "refused" } as never;
    await flushPromises();
    expect(doctor()?.querySelector(".doctordialog-result")?.textContent?.trim()).toBe("No answer from NeoAPRS.");
    expect(check().disabled).toBe(false);
    const sent = daemon.send.mock.calls.length;
    check().click();
    await flushPromises();
    expect(daemon.send.mock.calls.length).toBe(sent + 1);
    expect(doctor()?.querySelector(".doctordialog-result")?.textContent?.trim()).toBe("Checking…");
    daemon.connection.value = "closed";
    await flushPromises();
    expect(doctor()?.querySelector(".doctordialog-result")?.textContent?.trim()).toBe("No answer from NeoAPRS.");
  });

  it("goes from the window to Send feedback / logs: this window closes and the page's feedback window opens", async () => {
    const { daemon, feedback } = make();
    check().click();
    daemon.doctorResult.value = RESULT;
    await flushPromises();
    const send = [...(doctor()?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find(
      (b) => b.textContent?.trim() === "Send feedback / logs",
    );
    send?.click();
    await flushPromises();
    expect(doctor()).toBeNull();
    expect(feedback.open.value).toBe(true);
    expect(feedback.opener.value).toBe(check());
  });
});

describe("the Help group in the Settings tab", () => {
  it("is the group before About, after Update check, and the My station tab has none", () => {
    const settings = mount(SettingsForm, { props: { scope: "settings" }, global: withDaemon() });
    const titles = settings.findAll("form > fieldset").map((f) => f.find("legend").text());
    expect(titles.slice(-3)).toEqual(["Update check", "Help", "About"]);
    const beacon = mount(SettingsForm, { props: { scope: "beacon" }, global: withDaemon() });
    expect(beacon.find(".help-logs").exists()).toBe(false);
  });
});

describe("the words of the group in every language", () => {
  const english = en as Record<string, unknown>;
  const ids = Object.keys(english).filter((id) => id.startsWith("settings.help."));
  const NEW = ["check_label", "check", "checking", "doctor.title"];

  it("has the ids of the group in English, the new ones of the check, and not those of the old Feedback row", () => {
    for (const id of NEW) expect(ids).toContain(`settings.help.${id}`);
    for (const gone of ["contents", "contents_link", "write", "text", "label", "tip_label", "tip"])
      expect(ids).not.toContain(`settings.help.${gone}`);
    expect(english["settings.help.check_label"]).toBe("Check this computer");
    expect(english["settings.help.check"]).toBe("Check");
    expect(english["settings.help.checking"]).toBe("Checking…");
    expect(english["settings.help.doctor.title"]).toBe("Check of this computer");
  });

  for (const locale of LOCALES.filter((l) => l.code !== "en")) {
    it(`${locale.name} has every one, translated, with the address and the file where English has them`, () => {
      const messages = locale.messages as Record<string, unknown>;
      for (const id of ids) {
        const text = String(messages[id]);
        const source = String(english[id]);
        expect(text, id).not.toBe("undefined");
        // Dutch says "Help" too
        if (!(id === "settings.help.group" && locale.code === "nl")) expect(text, id).not.toBe(source);
        for (const name of source.match(/\{\w+\}/g) ?? []) expect(text, id).toContain(name);
      }
      for (const gone of ["text", "label", "tip_label", "tip"])
        expect(messages).not.toHaveProperty(`settings.help.${gone}`);
      expect(messages).not.toHaveProperty("settings.about.feedback");
    });
  }
});
