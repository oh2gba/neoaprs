import { beforeEach, describe, expect, it } from "vitest";
import { popupWhy, sourcesOf, storedDevice } from "@/lib/alertmode";
import { readStored, writeStored } from "@/lib/storage";

beforeEach(() => localStorage.clear());

const DEFAULT = { sound: true, name: "chime", popup: true };

describe("why a notification cannot be had", () => {
  it("is the address outside a secure context, or the block in the browser, else nothing", () => {
    expect(popupWhy(false, "default")).toBe("Notifications are off in this browser for this address");
    expect(popupWhy(true, "denied")).toBe("Notifications are blocked for this page in the browser");
    expect(popupWhy(true, "default")).toBeUndefined();
    expect(popupWhy(true, "granted")).toBeUndefined();
  });
});

describe("the default of a device", () => {
  it("is the sound on, the first sound, and the notification where one is allowed; and writes nothing", () => {
    expect(storedDevice(false, undefined)).toEqual(DEFAULT);
    expect(storedDevice(false, "blocked")).toEqual({ ...DEFAULT, popup: false });
    expect(readStored("alert.sound.on")).toBeNull();
  });

  it("has the sound off in a browser on the NeoAPRS computer, as before 0.40.0", () => {
    expect(storedDevice(true, undefined)).toEqual({ ...DEFAULT, sound: false });
  });

  it("has no notification in the app's window", () => {
    expect(storedDevice(true, undefined, true)).toEqual({ ...DEFAULT, popup: false });
  });
});

describe("what a device kept", () => {
  it("is used, and a sound that is none of the eight is ignored", () => {
    writeStored("alert.sound.on", "off");
    writeStored("alert.popup.on", "off");
    writeStored("alert.sound.name", "bell");
    expect(storedDevice(false, undefined)).toEqual({ sound: false, name: "bell", popup: false });
    writeStored("alert.sound.name", "organ");
    expect(storedDevice(false, undefined).name).toBe("chime");
  });

  it("keeps a tick that was never touched at its default", () => {
    writeStored("alert.sound.on", "off");
    expect(storedDevice(false, undefined)).toEqual({ ...DEFAULT, sound: false });
  });
});

describe("the one choice of an earlier version, a browser's old choice, becomes its two ticks", () => {
  it.each([
    ["off", false, false],
    ["sound", true, false],
    ["both", true, true],
    ["popup", false, true],
  ] as const)(
    "%s is sound %s and notification %s, kept under the new keys, the old one removed",
    (mode, sound, popup) => {
      writeStored("alert.mode", mode);
      expect(storedDevice(false, undefined)).toEqual({ sound, name: "chime", popup });
      expect(readStored("alert.mode")).toBeNull();
      expect([readStored("alert.sound.on"), readStored("alert.popup.on")]).toEqual([
        sound ? "on" : "off",
        popup ? "on" : "off",
      ]);
    },
  );

  it("drops the notification that this address cannot show", () => {
    writeStored("alert.mode", "both");
    expect(storedDevice(false, "blocked")).toEqual({ ...DEFAULT, popup: false });
  });

  it("leaves the new keys alone when they are there already", () => {
    writeStored("alert.mode", "off");
    writeStored("alert.popup.on", "on");
    expect(storedDevice(false, undefined)).toEqual({ ...DEFAULT, sound: true, popup: true });
    expect(readStored("alert.mode")).toBe("off");
  });

  it("is not read in the app's window, where it never counted", () => {
    writeStored("alert.mode", "off");
    expect(storedDevice(true, undefined, true).sound).toBe(true);
  });
});

describe("the three oldest switches of a page before that", () => {
  const keep = (web: string | null, sound: string | null, notify: string | null) => {
    localStorage.clear();
    if (web !== null) writeStored("alert.web", web);
    if (sound !== null) writeStored("alert.sound", sound);
    if (notify !== null) writeStored("alert.notify", notify);
  };

  it.each([
    ["on", "on", "on", true, true],
    ["on", "on", "off", true, false],
    ["on", "off", "on", false, true],
    ["on", "off", "off", false, false],
    ["off", "on", "on", false, false],
    ["on", null, null, true, true],
  ] as const)("turn web %s, sound %s, notify %s into sound %s and notification %s", (web, sound, notify, s, p) => {
    keep(web, sound, notify);
    expect(storedDevice(false, undefined)).toEqual({ sound: s, name: "chime", popup: p });
    expect([readStored("alert.web"), readStored("alert.notify")]).toEqual([null, null]);
  });

  it("treat a missing web alert as its default: off on the loopback, on elsewhere", () => {
    keep(null, "on", "on");
    expect(storedDevice(true, undefined)).toEqual({ ...DEFAULT, sound: false, popup: false });
    keep(null, "on", "on");
    expect(storedDevice(false, undefined)).toEqual(DEFAULT);
  });
});

describe("what the station tells of", () => {
  it("is nothing until the settings have come, then as they say, each by itself", () => {
    expect(sourcesOf(null)).toEqual({ messages: false, chats: false });
    expect(sourcesOf({ values: {} })).toEqual({ messages: true, chats: true });
    expect(sourcesOf({ values: { "messages/alert": "false" } })).toEqual({ messages: false, chats: true });
    expect(sourcesOf({ values: { "messages/chat_alert": "false" } })).toEqual({ messages: true, chats: false });
  });
});
