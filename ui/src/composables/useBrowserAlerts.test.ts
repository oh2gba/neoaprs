import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, nextTick } from "vue";
import { useBrowserAlerts, type Computer, type Opens } from "@/composables/useBrowserAlerts";
import type { Sources } from "@/lib/alertmode";
import { SOUNDS, type SoundName } from "@/lib/chime";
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

function make(
  opens: Partial<Opens> = {},
  sources: () => Sources = () => ({ messages: true, chats: true }),
  computer: () => Computer = () => ({ local: false, popup: false }),
) {
  const scope = effectScope();
  scopes.push(scope);
  const alerts = scope.run(() => useBrowserAlerts(opens, sources, computer));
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
/** The tones one play of a sound makes. */
const tones = (name: SoundName): number => SOUNDS[name].length;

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

/** What a device kept: the sound and its name, and the notification. */
function kept(sound: "on" | "off", popup: "on" | "off", name = "chime"): void {
  localStorage.setItem("NeoAPRS.alert.sound.on", sound);
  localStorage.setItem("NeoAPRS.alert.popup.on", popup);
  localStorage.setItem("NeoAPRS.alert.sound.name", name);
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

describe("the default of a device", () => {
  it("is the sound on, off in a browser on the NeoAPRS computer, and the notification where the browser can show one", () => {
    for (const [host, sound] of [
      ["127.0.0.1", false],
      ["localhost", false],
      ["192.168.1.20", true],
    ] as const) {
      localStorage.clear();
      openedAt(host);
      const alerts = make();
      expect(alerts.device.value, host).toEqual({ sound, name: "chime", popup: true });
      expect(alerts.why.value, host).toBeUndefined();
    }
  });

  it("has no notification where the address does not allow one, or the browser blocked it", () => {
    openedAt("192.168.1.20");
    stubBrowser({ secure: false });
    expect(make().device.value).toEqual({ sound: true, name: "chime", popup: false });
    stubBrowser();
    FakeNotification.permission = "denied";
    expect(make().device.value.popup).toBe(false);
  });

  it("is what the person chose, kept in the browser, the sound and its name and the notification", async () => {
    openedAt("192.168.1.20");
    const alerts = make();
    alerts.setSound(false);
    alerts.setName("bell");
    await alerts.setPopup(false);
    expect([
      localStorage.getItem("NeoAPRS.alert.sound.on"),
      localStorage.getItem("NeoAPRS.alert.sound.name"),
      localStorage.getItem("NeoAPRS.alert.popup.on"),
    ]).toEqual(["off", "bell", "off"]);
    expect(make().device.value).toEqual({ sound: false, name: "bell", popup: false });
  });

  it("is made from the one choice of an earlier page, once, as its two ticks", () => {
    openedAt("192.168.1.20");
    localStorage.setItem("NeoAPRS.alert.mode", "popup");
    expect(make().device.value).toEqual({ sound: false, name: "chime", popup: true });
    expect(localStorage.getItem("NeoAPRS.alert.mode")).toBeNull();
    expect(localStorage.getItem("NeoAPRS.alert.popup.on")).toBe("on");
  });
});

describe("a message to us", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("is a silent notification when one can be shown, with the sound the device chose, and no flash of the tab", async () => {
    FakeNotification.permission = "granted";
    kept("on", "on", "ping");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN", { text: "Moi!" })]);
    await nextTick();
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body, n.options.silent])).toEqual([
      ["APRS message from OH2DPN", "Moi!", true],
    ]);
    expect(FakeAudioContext.played()).toBe(tones("ping"));
    expect(alerts.tabTitle.value).toBeNull();
  });

  it("is a notification without the sound where the sound is unticked", async () => {
    FakeNotification.permission = "granted";
    kept("off", "on");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toHaveLength(1);
    expect(FakeAudioContext.played()).toBe(0);
  });

  it("is the sound and the alert of the browser tab, and no notification, where the notification is unticked", async () => {
    FakeNotification.permission = "granted";
    kept("on", "off", "doorbell");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(tones("doorbell"));
    expect(alerts.tabTitle.value).toBe("✉ OH2DPN");
  });

  it("is nothing where both are unticked, not even the tab", async () => {
    FakeNotification.permission = "granted";
    kept("off", "off");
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

  it("is the sound and the tab alert where no notification can be shown, and where the permission was not given", async () => {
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

  it("is the sound again, and the tab, when the browser refuses the notification", async () => {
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
    const conversation = vi.fn();
    const focus = vi.spyOn(window, "focus").mockImplementation(() => undefined);
    make({ conversation }).announce([incoming(5, "OH2DPN")]);
    const note = FakeNotification.shown[0];
    expect(note).toBeDefined();
    note?.onclick?.();
    expect(focus).toHaveBeenCalled();
    expect(note?.closed).toBe(true);
    expect(conversation).toHaveBeenCalledWith("OH2DPN");
  });

  it("is one notification for each message, the same tag for the same one", () => {
    FakeNotification.permission = "granted";
    make().announce([incoming(5, "OH2DPN"), incoming(6, "OH2RDG")]);
    expect(FakeNotification.shown.map((n) => n.options.tag)).toEqual(["neoaprs-5", "neoaprs-6"]);
  });
});

describe("what is told of is the station's, on every device", () => {
  beforeEach(() => {
    openedAt("192.168.1.20");
    FakeNotification.permission = "granted";
  });

  it("tells a message only while Messages is ticked, and a line of a chat only while Chats is ticked", async () => {
    const alerts = make({}, () => ({ messages: false, chats: true }));
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    alerts.announceNeo("Hello");
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(0);
    alerts.announceChat(chat(1));
    alerts.announceCq(1, chat(1));
    expect(FakeNotification.shown).toHaveLength(2);
    const chats = make({}, () => ({ messages: true, chats: false }));
    FakeNotification.shown = [];
    chats.announceChat(chat(1));
    chats.announceCq(1, chat(1));
    expect(FakeNotification.shown).toEqual([]);
    chats.announce([incoming(6, "OH2DPN")]);
    expect(FakeNotification.shown).toHaveLength(1);
  });

  it("tells an alert set on a station whatever is ticked", async () => {
    const alerts = make({}, () => ({ messages: false, chats: false }));
    await click();
    alerts.announceStation({ ...STATION, text: "OH2DPN is on the air" } as StationAlertMessage);
    expect(FakeNotification.shown).toHaveLength(1);
    expect(FakeAudioContext.played()).toBeGreaterThan(0);
  });

  it("tells a line of a CQ chat as a chat, with its own title, and opens that radio's chat on a click", async () => {
    const cq = vi.fn();
    const alerts = make({ cq });
    await click();
    alerts.announceCq(2, chat(1));
    expect(FakeNotification.shown.map((n) => n.title)).toEqual(["CQ: IK2XYA"]);
    FakeNotification.shown[0]?.onclick?.();
    expect(cq).toHaveBeenCalledWith(2);
    alerts.announceCq(2, chat(3));
    expect(FakeNotification.shown[1]?.title).toBe("CQ: 3 new lines, the last from IK2XYA");
  });

  it("tells a reply of Neo as a message and opens Neo on a click", async () => {
    const neo = vi.fn();
    const alerts = make({ neo });
    await click();
    alerts.announceNeo("It is in Settings");
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body])).toEqual([["Neo", "It is in Settings"]]);
    FakeNotification.shown[0]?.onclick?.();
    expect(neo).toHaveBeenCalled();
    expect(FakeAudioContext.played()).toBe(2);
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

  it("is a notification of its own, not a message's, with the sound", async () => {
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
    kept("on", "off");
    const alerts = make();
    await click();
    alerts.announceStation({ ...fired, kind: "on_air", km: null });
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(2);
    expect(alerts.tabTitle.value).toBe("🔔 OH2XYZ");
  });

  it("is nothing where both are unticked, as a message is", async () => {
    FakeNotification.permission = "granted";
    kept("off", "off");
    const alerts = make();
    await click();
    alerts.announceStation(fired);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(0);
    expect(alerts.tabTitle.value).toBeNull();
  });
});

describe("a browser on the NeoAPRS computer", () => {
  beforeEach(() => {
    openedAt("127.0.0.1");
    FakeNotification.permission = "granted";
  });

  it("has its own sound once ticked, and shows no notification where the computer shows its pop-up: never two", async () => {
    const alerts = make({}, undefined, () => ({ local: true, popup: true }));
    alerts.setSound(true);
    await click();
    expect(alerts.computersOwn.value).toBe(true);
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toEqual([]);
    expect(FakeAudioContext.played()).toBe(2);
  });

  it("shows its own notification where the computer has no pop-up", async () => {
    const alerts = make({}, undefined, () => ({ local: true, popup: false }));
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toHaveLength(1);
  });

  it("is a phone or a laptop's, with both, where the page is not on the computer", async () => {
    openedAt("192.168.1.20");
    const alerts = make({}, undefined, () => ({ local: false, popup: true }));
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    expect(FakeNotification.shown).toHaveLength(1);
    expect(FakeAudioContext.played()).toBe(2);
  });
});

describe("the notification tick", () => {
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

  it("never asks for the permission by itself, only in the click that ticks it", async () => {
    kept("on", "off");
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    await nextTick();
    expect(FakeNotification.asked).toBe(0);
    await alerts.setPopup(true);
    expect(FakeNotification.asked).toBe(1);
    expect(alerts.device.value.popup).toBe(true);
    expect(alerts.popupOn.value).toBe(true);
    expect(alerts.note.value).toBe("");
  });

  it("does not ask when unticked, nor again where the browser has answered", async () => {
    const alerts = make();
    await alerts.setPopup(false);
    expect(FakeNotification.asked).toBe(0);
    FakeNotification.permission = "granted";
    await alerts.setPopup(true);
    expect(FakeNotification.asked).toBe(0);
    expect(alerts.device.value.popup).toBe(true);
  });

  it("goes back to unticked, and says the notifications are blocked, when the permission is refused", async () => {
    FakeNotification.answer = "denied";
    kept("on", "off");
    const alerts = make();
    await alerts.setPopup(true);
    expect(alerts.device.value.popup).toBe(false);
    expect(localStorage.getItem("NeoAPRS.alert.popup.on")).toBe("off");
    expect(alerts.why.value).toBe("Notifications are blocked for this page in the browser");
  });

  it("says that it is ticked but not yet allowed, or blocked", () => {
    expect(make().note.value).toBe("The browser has not allowed notifications yet");
    FakeNotification.permission = "denied";
    kept("on", "on");
    expect(make().note.value).toBe("Notifications are blocked for this page in the browser");
    FakeNotification.permission = "granted";
    expect(make().note.value).toBe("");
  });
});

describe("Test sound", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("plays the chosen sound now, unlocking the audio itself, whatever is ticked, and says played for a few seconds", async () => {
    kept("off", "off", "drop");
    const alerts = make();
    vi.useFakeTimers();
    await alerts.testSound();
    expect(FakeAudioContext.played()).toBe(tones("drop"));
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

  it("has eight sounds, each of its own tones, and the first is the default", () => {
    expect(Object.keys(SOUNDS)).toHaveLength(8);
    expect(Object.keys(SOUNDS)[0]).toBe("chime");
  });
});

describe("Test notification", () => {
  beforeEach(() => openedAt("192.168.1.20"));

  it("shows a notification now, whatever is ticked, and says notification sent; a click on it opens no conversation", async () => {
    FakeNotification.permission = "granted";
    kept("on", "off");
    const conversation = vi.fn();
    const alerts = make({ conversation });
    setSeen(true);
    await alerts.testPopup();
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body])).toEqual([
      ["APRS message from NEOAPRS", "This is a test of the NeoAPRS alert"],
    ]);
    expect(alerts.popupStatus.value).toBe("notification sent");
    expect(FakeAudioContext.played()).toBe(0);
    FakeNotification.shown[0]?.onclick?.();
    expect(conversation).not.toHaveBeenCalled();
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

describe("the desktop app's own window", () => {
  it("has the sound on and no notification of its own, on every system: it cannot show one, so none is asked for", async () => {
    for (const [name, agent] of Object.entries(APP_WINDOWS)) {
      localStorage.clear();
      stubBrowser();
      FakeNotification.permission = "granted"; // (even an engine that would say yes is not asked)
      openedInApp(agent);
      const alerts = make();
      expect([alerts.app, alerts.possible, alerts.device.value], name).toEqual([
        true,
        false,
        { sound: true, name: "chime", popup: false },
      ]);
      await alerts.setPopup(true);
      expect(FakeNotification.asked, name).toBe(0);
      await alerts.testPopup();
      expect(FakeNotification.shown, name).toEqual([]);
    }
  });

  it("does not read the one choice an earlier version kept there: it never counted", () => {
    localStorage.setItem("NeoAPRS.alert.mode", "off");
    openedInApp(APP_WINDOWS["Linux, WebKitGTK"]);
    expect(make().device.value.sound).toBe(true);
  });

  it("sounds for a message, a station alert and the lines of a chat, on every system, with the sound of its choice", async () => {
    for (const agent of Object.values(APP_WINDOWS)) {
      FakeAudioContext.reset();
      localStorage.clear();
      kept("on", "off", "rise");
      openedInApp(agent);
      const alerts = make();
      alerts.announce([incoming(5, "OH2DPN")]);
      alerts.announceStation(STATION);
      alerts.announceChat(chat(3));
      alerts.announceCq(1, chat(1));
      await flush();
      expect(FakeAudioContext.played(), agent).toBe(tones("rise") * 4);
      expect(FakeNotification.shown, agent).toEqual([]);
      expect(document.title, agent).toBe("NeoAPRS");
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

  it("is silent for what is not ticked, but not for an alert set on a station", async () => {
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    const alerts = make({}, () => ({ messages: false, chats: false }));
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    alerts.announceChat(chat(1));
    await flush();
    expect(FakeAudioContext.played()).toBe(0);
    alerts.announceStation(STATION);
    await flush();
    expect(FakeAudioContext.played()).toBe(2);
  });

  it("is silent where the sound is unticked", async () => {
    kept("off", "off");
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    const alerts = make();
    await click();
    alerts.announce([incoming(5, "OH2DPN")]);
    alerts.announceStation(STATION);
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

  it("is a browser's again for a page of the same computer opened in a browser", () => {
    openedInApp(APP_WINDOWS["Linux, WebKitGTK"]);
    make();
    openedAt("127.0.0.1");
    expect(make().app).toBe(false);
  });
});
