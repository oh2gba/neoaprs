import { flushPromises, mount } from "@vue/test-utils";
import { effectScope } from "vue";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import BrowserAlerts from "@/components/BrowserAlerts.vue";
import { useBrowserAlerts, type Computer } from "@/composables/useBrowserAlerts";
import {
  APP_WINDOWS,
  FakeAudioContext,
  FakeNotification,
  openedAt,
  openedInApp,
  resetSeen,
  setSeen,
  stubBrowser,
} from "@/test/fakealert";

const scope = effectScope();

function make(host: string | null = "192.168.1.20", computer: Computer = { local: false, popup: false }) {
  if (host !== null) openedAt(host);
  const alerts = scope.run(() =>
    useBrowserAlerts(
      {},
      () => ({ messages: true, chats: true }),
      () => computer,
    ),
  );
  if (alerts === undefined) throw new Error("no scope");
  const say = vi.fn<(text: string) => void>();
  return { alerts, say, wrapper: mount(BrowserAlerts, { props: { alerts, say } }) };
}

const box = (wrapper: ReturnType<typeof make>["wrapper"], id: string) => wrapper.find<HTMLInputElement>(`#${id}`);

beforeEach(() => {
  localStorage.clear();
  stubBrowser();
  setSeen(false);
});
afterEach(() => {
  vi.unstubAllGlobals();
  resetSeen();
});

describe("the browser's box of the Notifications group", () => {
  it("is In this browser, with Sound (tick, sound, Test) and Notification (tick, Test), and no hint sentence", () => {
    const { wrapper } = make();
    expect(wrapper.find("fieldset.subbox > legend").text()).toBe("In this browser");
    expect(wrapper.findAll("label").map((l) => l.text())).toEqual(["Sound", "Notification"]);
    expect(wrapper.findAll("input[type=checkbox]").map((i) => i.attributes("id"))).toEqual([
      "alert-sound",
      "alert-popup",
    ]);
    expect(wrapper.findAll("select")).toHaveLength(1);
    expect(wrapper.find("#alert-sound-name").exists()).toBe(true);
    expect(wrapper.find("#alert-test-sound").exists()).toBe(true);
    expect(wrapper.find("#alert-test-popup").exists()).toBe(true);
    expect(wrapper.find("p").exists()).toBe(false);
  });

  it("says behind the (i), not beside the controls, that the ticked notification is not allowed yet", async () => {
    const { wrapper } = make();
    const field = wrapper.find("#alert-popup").element.closest(".field");
    if (!(field instanceof HTMLElement)) throw new Error("no field");
    expect(field.querySelector('[role="status"], .muted')).toBeNull();
    const toggle = field.querySelector<HTMLButtonElement>(".info-toggle");
    toggle?.click();
    await flushPromises();
    expect(field.querySelector(".info-text")?.textContent).toContain("The browser has not allowed notifications yet");
  });

  it("starts with the sound and the notification ticked for another device, and writes nothing", () => {
    const { wrapper } = make();
    expect([box(wrapper, "alert-sound").element.checked, box(wrapper, "alert-popup").element.checked]).toEqual([
      true,
      true,
    ]);
    expect(localStorage.length).toBe(0);
  });

  it("keeps the ticks and the chosen sound in the browser", async () => {
    const { wrapper } = make();
    await box(wrapper, "alert-sound").setValue(false);
    expect(localStorage.getItem("NeoAPRS.alert.sound.on")).toBe("off");
    expect(box(wrapper, "alert-sound-name").element.disabled).toBe(true);
    await box(wrapper, "alert-sound").setValue(true);
    await wrapper.find("#alert-sound-name").setValue("bell");
    expect(localStorage.getItem("NeoAPRS.alert.sound.name")).toBe("bell");
    await box(wrapper, "alert-popup").setValue(false);
    expect(localStorage.getItem("NeoAPRS.alert.popup.on")).toBe("off");
  });

  it("has no Notification row in a browser on the NeoAPRS computer whose pop-up is the computer's own", () => {
    const { wrapper } = make("127.0.0.1", { local: true, popup: true });
    expect(wrapper.findAll("label").map((l) => l.text())).toEqual(["Sound"]);
    expect(wrapper.find("#alert-popup").exists()).toBe(false);
  });

  it("disables the Notification tick outside a secure context, with the reason on hover", () => {
    stubBrowser({ secure: false });
    const { wrapper } = make();
    expect(box(wrapper, "alert-popup").element.disabled).toBe(true);
    expect(box(wrapper, "alert-popup").attributes("title")).toBe(
      "Notifications are off in this browser for this address",
    );
    expect(box(wrapper, "alert-popup").element.checked).toBe(false);
  });

  it("disables it where the browser has blocked notifications for the page", () => {
    FakeNotification.permission = "denied";
    const { wrapper } = make();
    expect(box(wrapper, "alert-popup").element.disabled).toBe(true);
    expect(box(wrapper, "alert-popup").attributes("title")).toBe(
      "Notifications are blocked for this page in the browser",
    );
  });

  it("asks for the permission only when the tick is made, and leaves it off when refused", async () => {
    FakeNotification.answer = "denied";
    localStorage.setItem("NeoAPRS.alert.popup.on", "off");
    const { wrapper } = make();
    await flushPromises();
    expect(FakeNotification.asked).toBe(0);
    await box(wrapper, "alert-popup").setValue(true);
    await flushPromises();
    expect(FakeNotification.asked).toBe(1);
    expect(box(wrapper, "alert-popup").element.checked).toBe(false);
    expect(localStorage.getItem("NeoAPRS.alert.popup.on")).toBe("off");
  });

  it("plays the chosen sound from Test and says played, not beside the button", async () => {
    const { wrapper, say } = make();
    await wrapper.find("#alert-test-sound").trigger("click");
    await flushPromises();
    expect(FakeAudioContext.played()).toBeGreaterThan(0);
    expect(say).toHaveBeenCalledExactlyOnceWith("played");
    expect(wrapper.find("#alert-test-sound ~ [role='status']").exists()).toBe(false);
  });

  it("says that the sound is locked when the browser will not let the audio run", async () => {
    FakeAudioContext.afterResume = "suspended";
    const { wrapper, say } = make();
    await wrapper.find("#alert-test-sound").trigger("click");
    await flushPromises();
    expect(say).toHaveBeenCalledExactlyOnceWith("sound locked: click the page once");
  });

  it("shows a notification from Test and says notification sent", async () => {
    FakeNotification.permission = "granted";
    const { wrapper, say } = make();
    await wrapper.find("#alert-test-popup").trigger("click");
    await flushPromises();
    expect(FakeNotification.shown).toHaveLength(1);
    expect(say).toHaveBeenCalledExactlyOnceWith("notification sent");
  });

  it("says in plain words that notifications are off for this address", async () => {
    stubBrowser({ secure: false });
    const { wrapper, say } = make();
    await wrapper.find("#alert-test-popup").trigger("click");
    await flushPromises();
    expect(say).toHaveBeenCalledExactlyOnceWith("notifications are off for this address");
  });

  it("has no Enable notifications where the page is a secure context", () => {
    const { wrapper } = make();
    expect(wrapper.find("#alert-enable-popups").exists()).toBe(false);
    expect(wrapper.find(".popuphelp").exists()).toBe(false);
  });

  it("offers Enable notifications… beside the Notification tick where the page is not a secure context, and opens the steps", async () => {
    stubBrowser({ secure: false });
    vi.stubGlobal("navigator", {
      userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0",
    });
    const { wrapper } = make("neoaprs-pi.local");
    expect(wrapper.find(".popuphelp").exists()).toBe(false);
    const link = wrapper.find("#alert-popup ~ #alert-enable-popups");
    expect(link.text()).toBe("Enable notifications…");
    await link.trigger("click");
    expect(wrapper.find(".popuphelp h4").text()).toBe("Enable notifications in Firefox");
    await wrapper.find(".popuphelp header button").trigger("click");
    expect(wrapper.find(".popuphelp").exists()).toBe(false);
  });
});

describe("in the desktop app's own window", () => {
  it("renders nothing: the box there is the computer's", () => {
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    const { wrapper } = make(null);
    expect(wrapper.find("fieldset").exists()).toBe(false);
    expect(wrapper.text()).toBe("");
  });
});
