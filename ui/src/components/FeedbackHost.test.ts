// The page's one Send feedback / logs window (FeedbackHost in App): opened by the top bar's button,
// by Settings → Help's and by the doctor window's, the focus going back to where it was opened from.
import "@/test/mockmap";
import { flushPromises } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { open, tabButton, useAppHarness } from "@/test/app";

useAppHarness();

const windowOf = () => document.body.querySelector<HTMLElement>(".logsdialog:not(.doctordialog)");
const doctorWindow = () => document.body.querySelector<HTMLElement>(".doctordialog");
const shownText = (element: Element): string => {
  const copy = element.cloneNode(true) as Element;
  copy.querySelectorAll(".twowords-off").forEach((off) => off.remove());
  return copy.textContent?.trim() ?? "";
};

describe("the feedback window", () => {
  it("opens from the speech bubble of the top bar, over the page, and gives the focus back to it when closed", async () => {
    const { wrapper } = await open();
    expect(windowOf()).toBeNull();
    const bubble = wrapper.get(".appheader .headfeedback");
    await bubble.trigger("click");
    await flushPromises();
    expect(windowOf()?.querySelector("h2")?.textContent).toBe("Send feedback / logs");
    expect(windowOf()?.parentElement?.parentElement).toBe(document.body);
    const cancel = [...(windowOf()?.querySelectorAll<HTMLButtonElement>(".logsdialog-foot button") ?? [])].at(-1);
    cancel?.click();
    await flushPromises();
    expect(windowOf()).toBeNull();
    expect(document.activeElement).toBe(bubble.element);
  });

  it("opens from Settings → Help's Send feedback / logs as the same one window, with what was written there", async () => {
    const { wrapper } = await open();
    await wrapper.get(".appheader .headfeedback").trigger("click");
    await flushPromises();
    const words = windowOf()?.querySelector<HTMLTextAreaElement>("textarea");
    expect(words).not.toBeNull();
    words!.value = "the bubble's words";
    words!.dispatchEvent(new Event("input"));
    await flushPromises();
    windowOf()?.querySelector<HTMLButtonElement>(".xbtn")?.click();
    await flushPromises();
    await tabButton(wrapper, "Settings")?.trigger("click");
    await flushPromises();
    const send = wrapper.get("#pane-settings .help-logs #set-help-send");
    await send.trigger("click");
    await flushPromises();
    expect(document.body.querySelectorAll(".logsdialog")).toHaveLength(1);
    expect(windowOf()?.querySelector<HTMLTextAreaElement>("textarea")?.value).toBe("the bubble's words");
    windowOf()?.querySelector<HTMLButtonElement>(".xbtn")?.click();
    await flushPromises();
    expect(windowOf()).toBeNull();
    expect(document.activeElement).toBe(send.element);
  });

  it("opens from the doctor window, which closes, and is the same one window", async () => {
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "Settings")?.trigger("click");
    await flushPromises();
    const help = wrapper.get("#pane-settings .help-logs");
    const check = help.get("#set-help-check");
    await check.trigger("click");
    await flushPromises();
    expect(socket.sent).toContainEqual({ cmd: "doctor_run" });
    socket.say({
      type: "doctor_result",
      header: "NeoAPRS 0.31.0 on Linux 6.12 (x86_64)",
      lines: [{ status: "ok", text: "data folder /home/op/.local/share/neoaprs", fix: "" }],
      summary: "all is well",
    });
    await flushPromises();
    expect(doctorWindow()?.textContent).toContain("all is well");
    const send = [...(doctorWindow()?.querySelectorAll<HTMLButtonElement>("button") ?? [])].find(
      (b) => shownText(b) === "Send feedback / logs",
    );
    send?.click();
    await flushPromises();
    expect(doctorWindow()).toBeNull();
    expect(document.body.querySelectorAll(".logsdialog")).toHaveLength(1);
    expect(windowOf()?.querySelector("h2")?.textContent).toBe("Send feedback / logs");
    const cross = windowOf()?.querySelector<HTMLButtonElement>(".xbtn");
    cross?.click();
    await flushPromises();
    expect(document.activeElement).toBe(check.element);
  });
});
