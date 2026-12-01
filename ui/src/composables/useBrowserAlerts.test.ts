import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, nextTick } from "vue";
import { useBrowserAlerts } from "@/composables/useBrowserAlerts";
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
import { incoming } from "@/test/fixtures";
import type { ChatFreshMessage, StationAlertMessage } from "@/protocol/protocol";

const scopes: { stop: () => void }[] = [];

function make(open: (call: string) => void = vi.fn(), daemonNotifies: () => boolean = () => true) {
  const scope = effectScope();
  scopes.push(scope);
  const alerts = scope.run(() => useBrowserAlerts(open, undefined, daemonNotifies));
  if (alerts === undefined) throw new Error("no scope");
  return alerts;
}

const STATION: StationAlertMessage = {
  type: "station_alert",
  call: "OH2DPN",
  kind: "on_air",
  at: "2026-12-01T10:00:00Z",
  km: null,
};
const chat = (count: number): ChatFreshMessage => ({ type: "chat_fresh", id: 9, call: "IK2XYA", count, text: "QRV" });

/** Lets the audio's promises settle. */
async function flush(): Promise<void> {
  for (let i = 0; i < 4; i++) await Promise.resolve();
}

/** A click on the page: the first one unlocks the audio. */
async function click(): Promise<void> {
  window.dispatchEvent(new Event("pointerdown"));
  await Promise.resolve();
  await Promise.resolve();
}

beforeEach(() => {
  localStorage.clear();
  stubBrowser();
  setSeen(false);
});
afterEach(() => {
  scopes.splice(0).forEach((scope) => scope.stop());
  vi.useRealTimers();
  vi.unstubAllGlobals();
  resetSeen();
  document.title = "NeoAPRS";
});

describe("the default of this browser", () => {
  it("is off for a page on the loopback, where the daemon's own alert notifies", () => {
    for (const host of ["127.0.0.1", "localhost", "[::1]"]) {
      localStorage.clear();
      openedAt(host);
      expect(make().mode.value, host).toBe("off");
    }
  });

  it("is sound and notification for a page from another device where a notification is allowed", () => {
    openedAt("192.168.1.20");
    const alerts = make();
    expect(alerts.mode.value).toBe("both");
    expect(alerts.why.value).toBeUndefined();
  });

  it("is sound alone where the address does not allow a notification, or the browser blocked it", () => {
    openedAt("192.168.1.20");
    stubBrowser({ secure: false });
    expect(make().mode.value).toBe("sound");
    stubBrowser();
    FakeNotification.permission = "denied";
    expect(make().mode.value).toBe("sound");
  });

  it("is what the person chose, kept in the browser", async () => {
    openedAt("192.168.1.20");
    await make().choose("off");
    expect(localStorage.getItem("NeoAPRS.alert.mode")).toBe("off");
    expect(make().mode.value).toBe("off");
    openedAt("127.0.0.1");
    localStorage.setItem("NeoAPRS.alert.mode", "sound");
    expect(make().mode.value).toBe("sound");
  });

  it("is made from the switches of an earlier page, once", () => {
    openedAt("192.168.1.20");
    localStorage.setItem("NeoAPRS.alert.web", "on");
    localStorage.setItem("NeoAPRS.alert.sound", "off");
    localStorage.setItem("NeoAPRS.alert.notify", "on");
    expect(make().mode.value).toBe("popup");
    expect(localStorage.getItem("NeoAPRS.alert.mode")).toBe("popup");
    expect(localStorage.getItem("NeoAPRS.alert.web")).toBeNull();
  });
});

describe("a message to us", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("is a notification when one can be shown, with the chime for sound and notification, and no flash of the tab", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN", { text: "Moi!" })]);
    await nextTick();
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body])).toEqual([
      ["APRS message from OH2DPN", "Moi!"],
    ]);
    expect(FakeAudioContext.played()).toBeGreaterThan(0);
    expect(alerts.tabTitle.value).toBeNull();
  });

  it("is a notification without the chime for notification only", async () => {
    FakeNotification.permission = "granted";
    localStorage.setItem("NeoAPRS.alert.mode", "popup");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toHaveLength(1);
    expect(FakeAudioContext.played()).toBe(0);
  });

  it("is the chime and the alert of the browser tab, and no notification, for sound", async () => {
    FakeNotification.permission = "granted";
    localStorage.setItem("NeoAPRS.alert.mode", "sound");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(2);
    expect(alerts.tabTitle.value).toBe("✉ OH2DPN");
  });

  it("is nothing for off, not even the tab", async () => {
    FakeNotification.permission = "granted";
    localStorage.setItem("NeoAPRS.alert.mode", "off");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(0);
    expect(alerts.tabTitle.value).toBeNull();
  });

  it("alerts the browser tab when the browser could not show the notification after all", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(alerts.tabTitle.value).toBeNull();
    FakeNotification.shown[0]?.onerror?.();
    await nextTick();
    expect(alerts.tabTitle.value).not.toBeNull();
  });

  it("is the chime and the tab alert where no notification can be shown, and where the permission was not given", async () => {
    stubBrowser({ secure: false });
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(2);
    expect(alerts.tabTitle.value).toBe("✉ OH2DPN");
    stubBrowser();
    const asked = make();
    await click();
    asked.announce([incoming(6, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(asked.tabTitle.value).toBe("✉ OH2DPN");
  });

  it("is the tab alert when the permission was taken back after the page loaded", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await click();
    FakeNotification.permission = "denied";
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(alerts.tabTitle.value).toBe("✉ OH2DPN");
    expect(alerts.popupOn.value).toBe(false);
  });

  it("is the chime again when the browser refuses the notification", async () => {
    FakeNotification.permission = "granted";
    FakeNotification.refuses = true;
    const alerts = make();
    await click();
    alerts.announce([incoming(6, "OH2DPN")]);
    expect(FakeAudioContext.played()).toBe(2);
    expect(alerts.tabTitle.value).toBe("✉ OH2DPN");
  });

  it("falls back to the tab alone, silently, while the audio is still locked", () => {
    stubBrowser({ secure: false });
    const alerts = make();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeAudioContext.played()).toBe(0);
    expect(alerts.tabTitle.value).toBe("✉ OH2DPN");
  });

  it("opens the conversation when the notification is clicked", () => {
    FakeNotification.permission = "granted";
    const open = vi.fn();
    const focus = vi.spyOn(window, "focus").mockImplementation(() => undefined);
    make(open).announce([incoming(5, "OH2DPN")]);
    const note = FakeNotification.shown[0];
    expect(note).toBeDefined();
    note?.onclick?.();
    expect(focus).toHaveBeenCalled();
    expect(note?.closed).toBe(true);
    expect(open).toHaveBeenCalledWith("OH2DPN");
  });

  it("is one notification for each message, the same tag for the same one", () => {
    FakeNotification.permission = "granted";
    make().announce([incoming(5, "OH2DPN"), incoming(6, "OH2RDG")]);
    expect(FakeNotification.shown.map((n) => n.options.tag)).toEqual(["neoaprs-5", "neoaprs-6"]);
  });
});

describe("an alert set on a station", () => {
  beforeEach(() => openedAt("192.168.1.20"));
  const fired = {
    type: "station_alert" as const,
    call: "OH2XYZ",
    kind: "within" as const,
    text: "OH2XYZ is 8.2 km from you",
    at: "2026-10-21T12:00:00Z",
    km: 8.2,
  };

  it("is a notification of its own, not a message's, with the chime for sound and notification", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await click();
    alerts.announceStation(fired);
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body])).toEqual([
      ["APRS alert: OH2XYZ", "OH2XYZ is 8.2 km from you"],
    ]);
    expect(FakeAudioContext.played()).toBeGreaterThan(0);
  });

  it("flashes the browser tab with a bell, not the envelope of a message, where no notification is shown", async () => {
    localStorage.setItem("NeoAPRS.alert.mode", "sound");
    const alerts = make();
    await click();
    alerts.announceStation({ ...fired, kind: "on_air", km: null });
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(2);
    expect(alerts.tabTitle.value).toBe("🔔 OH2XYZ");
  });

  it("is nothing for off, as a message is", async () => {
    FakeNotification.permission = "granted";
    localStorage.setItem("NeoAPRS.alert.mode", "off");
    const alerts = make();
    await click();
    alerts.announceStation(fired);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(0);
    expect(alerts.tabTitle.value).toBeNull();
  });
});

describe("the choice of a notification", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("is impossible outside a secure context, or in a browser without the API, and says why", () => {
    stubBrowser({ secure: false });
    const insecure = make();
    expect(insecure.possible).toBe(false);
    expect(insecure.why.value).toBe("Notifications are off in this browser for this address");
    vi.unstubAllGlobals();
    stubBrowser({ notifications: false });
    vi.stubGlobal("Notification", undefined);
    expect(make().possible).toBe(false);
  });

  it("is impossible once the browser says denied, and says why", () => {
    FakeNotification.permission = "denied";
    expect(make().why.value).toBe("Notifications are blocked for this page in the browser");
  });

  it("never asks for the permission by itself, only in the click that chooses it", async () => {
    localStorage.setItem("NeoAPRS.alert.mode", "sound");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    await nextTick();
    expect(FakeNotification.asked).toBe(0);
    await alerts.choose("both");
    expect(FakeNotification.asked).toBe(1);
    expect(alerts.mode.value).toBe("both");
    expect(alerts.popupOn.value).toBe(true);
    expect(alerts.note.value).toBe("");
  });

  it("does not ask for the choices without a notification", async () => {
    const alerts = make();
    await alerts.choose("sound");
    await alerts.choose("off");
    expect(FakeNotification.asked).toBe(0);
  });

  it("does not ask again where the browser has answered", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await alerts.choose("popup");
    expect(FakeNotification.asked).toBe(0);
    expect(alerts.mode.value).toBe("popup");
  });

  it("falls back to sound, and says so, when the permission is refused", async () => {
    FakeNotification.answer = "denied";
    const alerts = make();
    await alerts.choose("both");
    expect(alerts.mode.value).toBe("sound");
    expect(localStorage.getItem("NeoAPRS.alert.mode")).toBe("sound");
    expect(alerts.note.value).toBe("notifications refused: sound only");
    expect(alerts.why.value).toBe("Notifications are blocked for this page in the browser");
    await alerts.choose("off");
    expect(alerts.note.value).toBe("");
  });

  it("says in a few words that a notification is chosen but not yet allowed, or blocked", () => {
    expect(make().note.value).toBe("notifications not allowed yet");
    FakeNotification.permission = "denied";
    localStorage.setItem("NeoAPRS.alert.mode", "popup");
    expect(make().note.value).toBe("notifications blocked");
    FakeNotification.permission = "granted";
    expect(make().note.value).toBe("");
  });
});

describe("Test sound", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("plays the chime now, unlocking the audio itself, whatever the choice is, and says played for a few seconds", async () => {
    localStorage.setItem("NeoAPRS.alert.mode", "off");
    const alerts = make();
    vi.useFakeTimers();
    await alerts.testSound();
    expect(FakeAudioContext.played()).toBe(2);
    expect(alerts.soundStatus.value).toBe("played");
    expect(alerts.popupStatus.value).toBe("");
    vi.advanceTimersByTime(6000);
    expect(alerts.soundStatus.value).toBe("");
  });

  it("says the sound is locked where the browser does not let the audio run", async () => {
    FakeAudioContext.afterResume = "suspended";
    const alerts = make();
    await alerts.testSound();
    expect(FakeAudioContext.played()).toBe(0);
    expect(alerts.soundStatus.value).toBe("sound locked: click the page once");
  });

  it("neither shows a notification nor flashes the tab", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await alerts.testSound();
    expect(FakeNotification.shown).toEqual([]);
    expect(alerts.tabTitle.value).toBeNull();
  });
});

describe("Test notification", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("shows a notification now, whatever the choice is, and says notification sent; a click on it opens no conversation", async () => {
    FakeNotification.permission = "granted";
    localStorage.setItem("NeoAPRS.alert.mode", "off");
    const open = vi.fn();
    const alerts = make(open);
    setSeen(true);
    await alerts.testPopup();
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body])).toEqual([
      ["APRS message from NEOAPRS", "This is a test of the NeoAPRS alert"],
    ]);
    expect(alerts.popupStatus.value).toBe("notification sent");
    expect(FakeAudioContext.played()).toBe(0);
    FakeNotification.shown[0]?.onclick?.();
    expect(open).not.toHaveBeenCalled();
  });

  it("asks for the permission in its click when the browser has not been asked", async () => {
    const alerts = make();
    await alerts.testPopup();
    expect(FakeNotification.asked).toBe(1);
    expect(alerts.popupStatus.value).toBe("notification sent");
  });

  it("says notification blocked, and flashes the tab, when the permission is refused or the browser refuses", async () => {
    FakeNotification.answer = "denied";
    const refused = make();
    setSeen(true);
    await refused.testPopup();
    expect(FakeNotification.shown).toEqual([]);
    expect(refused.popupStatus.value).toBe("notification blocked");
    expect(refused.tabTitle.value).toBe("✉ NEOAPRS");
    FakeNotification.reset("granted");
    FakeNotification.refuses = true;
    const broken = make();
    await broken.testPopup();
    expect(broken.popupStatus.value).toBe("notification blocked");
  });

  it("says why where the address does not allow notifications", async () => {
    stubBrowser({ secure: false });
    const alerts = make();
    await alerts.testPopup();
    expect(alerts.popupStatus.value).toBe("notifications are off for this address");
    expect(FakeNotification.asked).toBe(0);
  });

  it("gives every test a notification of its own, so that a second one is not a silent replacement", async () => {
    FakeNotification.permission = "granted";
    const alerts = make();
    await alerts.testPopup();
    await new Promise((done) => setTimeout(done, 2));
    await alerts.testPopup();
    const tags = FakeNotification.shown.map((n) => n.options.tag);
    expect(tags).toHaveLength(2);
    expect(new Set(tags).size).toBe(2);
  });
});

describe("the alert of the desktop app's own window", () => {
  it("is off by default, as on the loopback (the sound on a Mac, where the daemon's command has nothing to run), and is never a notification: the window cannot show one, so none is asked for", async () => {
    for (const [name, agent] of Object.entries(APP_WINDOWS)) {
      localStorage.clear();
      stubBrowser();
      FakeNotification.permission = "granted"; // (even an engine that would say yes is not asked)
      openedInApp(agent);
      const alerts = make();
      expect([alerts.app, alerts.possible, alerts.mode.value], name).toEqual([
        true,
        false,
        name.startsWith("macOS") ? "sound" : "off",
      ]);
      await alerts.choose("both");
      expect(FakeNotification.asked, name).toBe(0);
      await alerts.testPopup();
      expect(FakeNotification.shown, name).toEqual([]);
    }
  });

  it("is the chime alone under the daemon's Notify me where the daemon's own alert tells (Linux and Windows), whatever the window kept before, and keeps what it had kept", async () => {
    for (const stored of ["off", "sound", "both", "popup"]) {
      for (const agent of ["Windows, WebView2", "Linux, WebKitGTK"] as const) {
        const said = `${stored}, ${agent}`;
        localStorage.setItem("NeoAPRS.alert.mode", stored);
        FakeAudioContext.reset();
        FakeNotification.permission = "granted";
        openedInApp(APP_WINDOWS[agent]);
        const alerts = make();
        expect([alerts.daemonAlone, alerts.mode.value], said).toEqual([true, "off"]);
        alerts.announce([incoming(5, "OH2DPN")]);
        await flush();
        expect(FakeNotification.shown, said).toEqual([]);
        expect(FakeAudioContext.played(), said).toBe(2);
        expect(document.title, said).toBe("NeoAPRS");
        expect(localStorage.getItem("NeoAPRS.alert.mode"), said).toBe(stored);
      }
    }
  });

  it("sounds for the first message after the start, before any click, where the engine lets the audio run", async () => {
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    const alerts = make();
    await flush();
    expect(FakeAudioContext.made.map((context) => context.state)).toEqual(["running"]);
    alerts.announce([incoming(5, "OH2DPN"), incoming(6, "OH2DPN")]);
    await flush();
    expect(FakeAudioContext.played()).toBe(2);
  });

  it("is the chime once for a station alert and once for the chat lines of one reading, as for a message", async () => {
    openedInApp(APP_WINDOWS["Linux, WebKitGTK"]);
    const alerts = make();
    alerts.announceStation(STATION);
    await flush();
    expect(FakeAudioContext.played()).toBe(2);
    alerts.announceChat(chat(3));
    await flush();
    expect(FakeAudioContext.played()).toBe(4);
    expect(FakeNotification.shown).toEqual([]);
  });

  it("is silent where the daemon's Notify me is off", async () => {
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    const alerts = make(vi.fn(), () => false);
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    alerts.announceStation(STATION);
    alerts.announceChat(chat(1));
    await flush();
    expect(FakeAudioContext.played()).toBe(0);
  });

  it("stays silent, and waits for the first click, where the engine does not let the audio run by itself", async () => {
    FakeAudioContext.afterResume = "suspended";
    openedInApp(APP_WINDOWS["Linux, WebKitGTK"]);
    const alerts = make();
    alerts.announce([incoming(5, "OH2DPN")]);
    await flush();
    expect(FakeAudioContext.played()).toBe(0);
    FakeAudioContext.afterResume = "running";
    await click();
    alerts.announce([incoming(6, "OH2DPN")]);
    await flush();
    expect(FakeAudioContext.played()).toBe(2);
  });

  it("plays the window's chime for the Test of the daemon's alert", async () => {
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    expect(await make().chimeNow()).toBe(true);
    expect(FakeAudioContext.played()).toBe(2);
  });

  it("is the chime for a message to us on a Mac, where a kept choice had the sound and a notification", async () => {
    localStorage.setItem("NeoAPRS.alert.mode", "both");
    FakeNotification.permission = "granted";
    openedInApp(APP_WINDOWS["macOS, WKWebView"]);
    const alerts = make();
    expect([alerts.daemonAlone, alerts.mode.value]).toEqual([false, "sound"]);
    expect(alerts.note.value).toBe("");
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(2);
  });

  it("is nothing on a Mac where a kept choice was the notification alone", () => {
    localStorage.setItem("NeoAPRS.alert.mode", "popup");
    openedInApp(APP_WINDOWS["macOS, WKWebView"]);
    expect(make().mode.value).toBe("off");
  });

  it("is a browser's again for a page of the same computer opened in a browser", () => {
    openedInApp(APP_WINDOWS["Linux, WebKitGTK"]);
    make();
    openedAt("127.0.0.1");
    expect(make().app).toBe(false);
  });
});
