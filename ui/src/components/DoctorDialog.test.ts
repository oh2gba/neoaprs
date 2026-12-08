// The window of Check this computer: the doctor's own lines in mono (the first line, each finding
// with its fix, the summary), Copy of the text as `neoaprs doctor` prints it, Feedback
// and Close; the same size while the check runs and with the result.
import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import DoctorDialog from "@/components/DoctorDialog.vue";
import { doctorText } from "@/composables/useDoctor";
import type { DoctorResultMessage } from "@/protocol/protocol";
import { cssRule } from "@/test/css";
import { shown } from "@/test/shown";

const RESULT: DoctorResultMessage = {
  type: "doctor_result",
  header: "NeoAPRS 0.31.0 on Linux 6.12 (x86_64)",
  lines: [
    { status: "ok", text: "data folder /home/op/.local/share/neoaprs", fix: "" },
    {
      status: "warn",
      text: "radio FTDX101 keys by RTS on /dev/ttyUSB0, the Enhanced COM Port of a CP2105",
      fix: "choose /dev/ttyUSB1 as the radio's keying port",
    },
    { status: "fail", text: "port 7303 is in use by another program", fix: "stop it, or choose another port" },
  ],
  summary: "1 to fix, 1 to look at",
};

let wrapper: VueWrapper | null = null;
afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  document.body.innerHTML = "";
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function make(props: Partial<InstanceType<typeof DoctorDialog>["$props"]> = {}) {
  wrapper = mount(DoctorDialog, {
    props: { report: RESULT, running: false, opener: null, feedback: true, ...props },
    attachTo: document.body,
  });
  return wrapper;
}
const result = () => wrapper?.get(".doctordialog-result");
const buttons = () => wrapper?.findAll(".logsdialog-foot button") ?? [];

describe("the doctor window", () => {
  it("is a dialog titled Check of this computer, with a cross named Close and no title on it", () => {
    make();
    const dialog = wrapper?.get("[role=dialog]");
    expect(dialog?.attributes("aria-modal")).toBe("true");
    expect(wrapper?.get("h2").text()).toBe("Check of this computer");
    expect(dialog?.attributes("aria-labelledby")).toBe(wrapper?.get("h2").attributes("id"));
    const cross = wrapper?.get(".updatedialog-head .xbtn");
    expect(cross?.attributes("aria-label")).toBe("Close");
  });

  it("shows the doctor's lines as it prints them, in mono: the first line, each finding with its status and its fix under it, the summary", () => {
    make();
    expect(result()?.classes()).toContain("mono");
    const parts = result()?.element.children ?? [];
    expect([...parts].map((part) => part.textContent)).toEqual([
      RESULT.header,
      "ok",
      "data folder /home/op/.local/share/neoaprs",
      "warn",
      "radio FTDX101 keys by RTS on /dev/ttyUSB0, the Enhanced COM Port of a CP2105",
      "",
      "fix: choose /dev/ttyUSB1 as the radio's keying port",
      "FAIL",
      "port 7303 is in use by another program",
      "",
      "fix: stop it, or choose another port",
      RESULT.summary,
    ]);
    expect(
      result()
        ?.findAll(".doctor-status")
        .map((s) => s.classes().join(" ")),
    ).toEqual(["doctor-status doctor-ok", "doctor-status doctor-warn", "doctor-status doctor-fail"]);
  });

  it("marks a warning on the warn plate and a failure in orange; the status words stand in a column of their own", () => {
    expect(cssRule(".doctor-warn")).toMatch(/background:\s*var\(--warn-soft-bg\)/);
    expect(cssRule(".doctor-warn")).toMatch(/color:\s*var\(--warn-soft-fg\)/);
    // the plate is as large as the word, not as the finding's lines
    expect(cssRule(".doctor-warn")).toMatch(/align-self:\s*start/);
    expect(cssRule(".doctor-warn")).toMatch(/justify-self:\s*start/);
    expect(cssRule(".doctor-fail")).toMatch(/color:\s*var\(--bad\)/);
    expect(cssRule(".doctordialog-result")).toMatch(/grid-template-columns:\s*5ch minmax\(0, 1fr\)/);
    expect(cssRule(".doctordialog-whole")).toMatch(/grid-column:\s*1 \/ -1/);
  });

  it("says Checking… while the check runs, with Copy off, and is as large then as with the result: the result scrolls inside", async () => {
    make({ report: null, running: true });
    expect(result()?.text()).toBe("Checking…");
    expect(wrapper?.get("[role=dialog]").attributes("aria-busy")).toBe("true");
    expect(buttons()[0]?.attributes("disabled")).toBeDefined();
    const shape = () => wrapper?.get("[role=dialog]").element.className;
    const before = shape();
    await wrapper?.setProps({ report: RESULT, running: false });
    expect(shape()).toBe(before);
    expect(cssRule(".doctordialog")).toMatch(/height:\s*min\(560px, 88vh\)/);
    expect(cssRule(".doctordialog")).toMatch(/width:\s*min\(640px, 100%\)/);
    expect(cssRule(".doctordialog-result")).toMatch(/overflow:\s*auto/);
    expect(cssRule(".doctordialog-result")).toMatch(/min-height:\s*0/);
    expect(cssRule(".doctordialog-result")).toMatch(/flex:\s*1/);
  });

  it("opened while the check runs, has the focus on Close, Copy being off", async () => {
    make({ report: null, running: true });
    await flushPromises();
    expect(document.activeElement).toBe(buttons()[2]?.element);
  });

  it("says No answer when the check ended without a result", () => {
    make({ report: null, running: false });
    expect(result()?.text()).toBe("No answer from NeoAPRS.");
    expect(wrapper?.get("[role=dialog]").attributes("aria-busy")).toBe("false");
  });

  it("has Copy, Feedback and Close, Close the filled one, and the focus starts on Copy's row", async () => {
    make();
    await flushPromises();
    expect(buttons().map((b) => shown(b))).toEqual(["Copy", "Feedback", "Close"]);
    expect(buttons()[2]?.classes()).toContain("primary");
    expect(document.activeElement).toBe(buttons()[0]?.element);
  });

  it("copies the text as `neoaprs doctor` prints it, and says Copied in Copy's own room for a moment", async () => {
    const writeText = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    vi.useFakeTimers();
    make();
    const faces = () =>
      buttons()[0]
        ?.findAll(".twowords span")
        .map((s) => s.text());
    const before = faces();
    await buttons()[0]?.trigger("click");
    await flushPromises();
    expect(writeText).toHaveBeenCalledWith(
      [
        "NeoAPRS 0.31.0 on Linux 6.12 (x86_64)",
        "ok    data folder /home/op/.local/share/neoaprs",
        "warn  radio FTDX101 keys by RTS on /dev/ttyUSB0, the Enhanced COM Port of a CP2105",
        "      fix: choose /dev/ttyUSB1 as the radio's keying port",
        "FAIL  port 7303 is in use by another program",
        "      fix: stop it, or choose another port",
        "1 to fix, 1 to look at",
        "",
      ].join("\n"),
    );
    expect(shown(buttons()[0])).toBe("Copied");
    expect(faces()).toEqual(before);
    vi.advanceTimersByTime(2000);
    await flushPromises();
    expect(shown(buttons()[0])).toBe("Copy");
    vi.useRealTimers();
  });

  it("writes the text for the clipboard as the command line does", () => {
    expect(doctorText({ ...RESULT, lines: [], summary: "all is well" })).toBe(
      "NeoAPRS 0.31.0 on Linux 6.12 (x86_64)\nall is well\n",
    );
  });

  it("asks for Neo with Feedback, and closes with Close, the cross and Escape", async () => {
    make();
    await buttons()[1]?.trigger("click");
    expect(wrapper?.emitted("feedback")).toHaveLength(1);
    await buttons()[2]?.trigger("click");
    await wrapper?.get(".updatedialog-head .xbtn").trigger("click");
    await wrapper?.get("[role=dialog]").trigger("keydown", { key: "Escape" });
    expect(wrapper?.emitted("close")).toHaveLength(3);
  });

  it("offers no Feedback where Neo cannot be opened", () => {
    make({ feedback: false });
    expect(buttons().map((b) => shown(b))).toEqual(["Copy", "Close"]);
  });

  it("gives the project's address as a mail link in place of Feedback while contact with its server is off", () => {
    const dialog = make({ mail: true });
    expect(buttons().map((b) => shown(b))).toEqual(["Copy", "Close"]);
    const mail = dialog.get(".logsdialog-foot a.btn");
    expect(mail.attributes("href")).toBe("mailto:neo@oh2gba.eu");
    expect(mail.text()).toBe("neo@oh2gba.eu");
    expect(mail.element.nextElementSibling?.textContent?.trim()).toBe("Close");
  });
});

describe("a finding of several lines", () => {
  it("keeps its lines, as the doctor prints the serial ports one a line", () => {
    expect(cssRule(".doctor-text")).toMatch(/white-space:\s*pre-wrap/);
    expect(cssRule(".doctor-fix")).toMatch(/white-space:\s*pre-wrap/);
    expect(cssRule(".doctordialog-whole")).toMatch(/white-space:\s*pre-wrap/);
  });
});
