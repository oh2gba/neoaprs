import "@/test/mockmap";
import { describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";
import { FakeSocket } from "@/test/fakesocket";
import {
  APP_WINDOWS,
  FakeAudioContext,
  FakeNotification,
  openedAt,
  openedInApp,
  setSeen,
  stubBrowser,
} from "@/test/fakealert";
import { clockText } from "@/lib/format";
import { configValues, hello, incoming, message } from "@/test/fixtures";
import { messages, open, tabButton, useAppHarness } from "@/test/app";

useAppHarness();

describe("App: the alerts of this device", () => {
  const patch = (socket: FakeSocket, rev: number, key: string, row: object) =>
    socket.say({ type: "patch", topic: "messages", rev, ops: [{ op: "set", key, value: row }] });
  const names = (boxes: { find: (s: string) => { text: () => string } }[]) =>
    boxes.map((b) => b.find("legend").text().replace(/ i$/, ""));

  /** The Notifications group of the Settings tab, after `before` has set the page up. */
  async function group(before: () => void = () => undefined) {
    localStorage.clear();
    stubBrowser();
    before();
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "Settings")?.trigger("click");
    const found = wrapper.findAll("#pane-settings fieldset").find((g) => g.find("legend").text() === "Notifications");
    return { wrapper, socket, group: found, boxes: found?.findAll("fieldset.subbox") ?? [] };
  }

  it("has one Notifications group: Notify me of, then In this browser and On the NeoAPRS computer on the computer itself", async () => {
    const { group: found, boxes } = await group();
    expect(names(boxes)).toEqual(["Notify me of", "In this browser", "On the NeoAPRS computer"]);
    expect(boxes[0]?.findAll("label").map((l) => l.text())).toEqual(["Messages", "Chats"]);
    expect(boxes[1]?.findAll("label").map((l) => l.text())).toEqual(["Sound"]);
    expect(boxes[2]?.findAll("label").map((l) => l.text())).toEqual(["Notification", "Command", "Command line"]);
    expect(found?.findAll("h3")).toHaveLength(0);
  });

  it("in the desktop app's own window has one box, Alert me by, with the computer's rows", async () => {
    for (const name of ["Windows, WebView2", "Linux, WebKitGTK"] as const) {
      const { wrapper, socket, boxes } = await group(() => openedInApp(APP_WINDOWS[name]));
      expect(names(boxes), name).toEqual(["Notify me of", "Alert me by"]);
      expect(
        boxes[1]?.findAll("label").map((l) => l.text()),
        name,
      ).toEqual(["Sound", "Notification", "Command", "Command line"]);
      expect(FakeNotification.asked, name).toBe(0);
      socket.hangUp();
      wrapper.unmount();
    }
  });

  it("plays the window's sound in the app for a message to us, before any click, and not when Messages is off", async () => {
    stubBrowser();
    openedInApp(APP_WINDOWS["Windows, WebView2"]);
    const { socket } = await open();
    patch(socket, 1, "4", incoming(4, "OH2DPN"));
    await flushPromises();
    const played = FakeAudioContext.played();
    expect(played).toBeGreaterThan(0);
    socket.say({ type: "state", topic: "config", rev: 1, value: configValues({ "messages/alert": "false" }) });
    patch(socket, 2, "5", incoming(5, "OH2DPN"));
    await flushPromises();
    expect(FakeAudioContext.played()).toBe(played);
  });

  it("chimes once for a message to us that arrives after the page loaded, flashes the tab, and not again on a reconnect", async () => {
    stubBrowser({ secure: false });
    openedAt("192.168.1.20");
    setSeen(false);
    const { socket } = await open();
    window.dispatchEvent(new Event("pointerdown"));
    await flushPromises();
    patch(socket, 1, "4", incoming(4, "OH2DPN", { text: "Moi!" }));
    await flushPromises();
    const played = FakeAudioContext.played();
    expect(played).toBeGreaterThan(0);
    expect(document.title).toBe("✉ OH2DPN");
    patch(socket, 2, "5", incoming(5, "OH2RDG", { state: "overheard", to_call: "OH2XYZ" }));
    patch(socket, 3, "6", message(6, { to_call: "OH2RDG" }));
    await flushPromises();
    expect(FakeAudioContext.played()).toBe(played);
    socket.hangUp();
    vi.useFakeTimers();
    vi.advanceTimersByTime(1000);
    vi.useRealTimers();
    const again = FakeSocket.last();
    again.say(hello());
    again.say({
      type: "state",
      topic: "messages",
      rev: 0,
      value: { ...messages, "4": incoming(4, "OH2DPN", { text: "Moi!" }) },
    });
    await flushPromises();
    expect(FakeAudioContext.played()).toBe(played);
  });

  it("alerts for an alert set on a station with a silent notification of its own and the toast with the time, and counts no message", async () => {
    stubBrowser();
    FakeNotification.permission = "granted";
    openedAt("192.168.1.20");
    const { wrapper, socket } = await open({ local: false });
    const at = "2026-10-21T12:03:00Z";
    socket.say({ type: "station_alert", call: "OH2XYZ", kind: "on_air", text: "OH2XYZ is on the air", at, km: null });
    socket.say({ type: "station_alert", call: "OH2XYZ", kind: "direct", text: "OH2XYZ is heard direct", at, km: null });
    await flushPromises();
    expect(FakeNotification.shown.map((n) => [n.title, n.options.body])).toEqual([
      ["APRS alert: OH2XYZ", "OH2XYZ is on the air"],
      ["APRS alert: OH2XYZ", "OH2XYZ is heard direct"],
    ]);
    expect(FakeNotification.shown.every((n) => n.options.silent === true)).toBe(true);
    expect(wrapper.find(".toast.notice").text()).toBe(`${clockText(at).slice(0, 5)} OH2XYZ is heard direct`);
    expect(document.title).not.toContain("✉");
  });

  it("shows a notification that opens the conversation when it is clicked", async () => {
    stubBrowser();
    FakeNotification.permission = "granted";
    openedAt("192.168.1.20");
    vi.spyOn(window, "focus").mockImplementation(() => undefined);
    const { wrapper, socket } = await open({ local: false });
    patch(socket, 1, "4", incoming(4, "OH2DPN", { text: "Moi!" }));
    await vi.waitFor(() => expect(FakeNotification.shown.map((n) => n.title)).toEqual(["APRS message from OH2DPN"]));
    FakeNotification.shown[0]?.onclick?.();
    await vi.waitFor(() => expect(tabButton(wrapper, "Messages")?.attributes("aria-selected")).toBe("true"));
    expect(wrapper.find("#pane-messages").text()).toContain("Moi!");
  });
});
