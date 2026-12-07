import "@/test/mockmap";
import { describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";
import { FakeSocket } from "@/test/fakesocket";
import { configValues, fmRow, hello, hfRow, radioRow, radiosValue } from "@/test/fixtures";
import { mountApp, open, tabButton, useAppHarness } from "@/test/app";

useAppHarness();

describe("App", () => {
  it("opened on the Settings tab, shows no 'not connected' toast and asks for the ports once the daemon is connected", async () => {
    localStorage.setItem("NeoAPRS.tab", "settings");
    const wrapper = mountApp();
    await flushPromises();
    const socket = FakeSocket.last();
    expect(socket.sent.filter((c) => (c as { cmd: string }).cmd === "list_ports")).toHaveLength(0);
    socket.say(hello());
    await flushPromises();
    // Not before the daemon has told its radios.
    expect(socket.sent.filter((c) => (c as { cmd: string }).cmd === "list_ports")).toHaveLength(0);
    socket.say({ type: "state", topic: "radios", rev: 0, value: radiosValue(fmRow()) });
    socket.say({ type: "state", topic: "config", rev: 0, value: configValues() });
    await flushPromises();
    expect(socket.sent.filter((c) => (c as { cmd: string }).cmd === "list_ports")).toHaveLength(1);
    expect(wrapper.text()).not.toContain("there is no connection to NeoAPRS");
  });

  it("says Daemon: connecting… in the header while the socket opens, then Daemon and Radio; the header has the title and not our call, and the panel has no footer", async () => {
    const wrapper = mountApp();
    await flushPromises();
    expect(wrapper.find(".appheader .pill-daemon").text()).toBe("NeoAPRS: connecting…");
    expect(wrapper.find(".appheader .pill-daemon").classes()).toContain("tag-warn");
    const socket = FakeSocket.last();
    socket.say(hello());
    socket.say({ type: "state", topic: "radios", rev: 0, value: radiosValue(fmRow()) });
    socket.say({ type: "state", topic: "config", rev: 0, value: configValues() });
    await flushPromises();
    expect(wrapper.find(".appheader h1").text()).toBe("NeoAPRSbeta");
    expect(wrapper.findAll(".appheader .headpills .tag:not(.headmail)").map((m) => m.text())).toEqual([
      "NeoAPRS",
      "Packet",
    ]);
    expect(wrapper.find(".appheader").text()).not.toContain("OH2GBA");
    expect(wrapper.find(".appheader a").attributes("href")).toBe("https://neo.oh2gba.eu/");
    expect(wrapper.find(".panelfoot").exists()).toBe(false);
    expect(wrapper.find("footer").exists()).toBe(false);
  });

  it("shows the radio in the header all the time, in the colour of its state, and the mark does not move", async () => {
    const { wrapper, socket } = await open();
    const mark = () => wrapper.find(".appheader .pill-radio");
    expect([mark().text(), mark().classes().includes("tag-ok")]).toEqual(["Packet", true]);
    socket.say({
      type: "state",
      topic: "radios",
      rev: 1,
      value: radiosValue(
        fmRow({ state: "waiting", problem: { code: "radio.not_connected", params: { name: "Packet", radio: 1 } } }),
      ),
    });
    await flushPromises();
    expect([mark().text(), mark().classes().includes("tag-warn"), mark().attributes("title")]).toEqual([
      "Packet: not connected",
      true,
      "Not connected. Settings → Radio", // (the daemon's English of the search names ports: the log has it)
    ]);
    socket.say({ type: "state", topic: "radios", rev: 2, value: radiosValue(fmRow()) });
    await flushPromises();
    expect(mark().text()).toBe("Packet");
    expect(wrapper.findAll(".appheader .headpills .tag:not(.headmail)").map((m) => m.text())).toEqual([
      "NeoAPRS",
      "Packet",
    ]);
  });

  it("says Daemon: offline in orange when the socket closes, with the radio unknown meanwhile, and connects again", async () => {
    const { wrapper, socket } = await open();
    vi.useFakeTimers();
    socket.hangUp();
    await flushPromises();
    const daemon = wrapper.find(".appheader .pill-daemon");
    expect([daemon.text(), daemon.classes().includes("tag-bad")]).toEqual(["NeoAPRS: offline", true]);
    expect(wrapper.find(".appheader .pill-radio").text()).toBe("Packet: waiting…");
    vi.advanceTimersByTime(1000);
    vi.useRealTimers();
    expect(FakeSocket.all).toHaveLength(2);
  });

  it("asks for the ports by the radio that has sound cards, on the first connection and again when the socket opens anew, never the ports alone that would leave its box without its cards", async () => {
    const wrapper = mountApp();
    await flushPromises();
    const first = FakeSocket.last();
    // (each frame is a task of its own in a browser: the page's watchers run between them)
    first.say(hello());
    await flushPromises();
    first.say({ type: "state", topic: "radios", rev: 0, value: radiosValue(fmRow(), hfRow()) });
    await flushPromises();
    first.say({ type: "state", topic: "config", rev: 0, value: configValues() });
    await flushPromises();
    const asks = (socket: FakeSocket) => socket.sent.filter((c) => (c as { cmd: string }).cmd === "list_ports");
    expect(asks(first)).toEqual([{ cmd: "list_ports", radio: 2 }]);
    vi.useFakeTimers();
    first.hangUp();
    await flushPromises();
    vi.advanceTimersByTime(1000);
    vi.useRealTimers();
    const again = FakeSocket.last();
    again.say(hello());
    await flushPromises();
    expect(asks(again)).toEqual([{ cmd: "list_ports", radio: 2 }]);
    wrapper.unmount();
  });

  it("asks for the ports again when a radio lets go of what it held, so that its sound card is free for another radio", async () => {
    // A sound card released by a radio changed to a Dummy is offered to another radio.
    const wrapper = mountApp();
    await flushPromises();
    const socket = FakeSocket.last();
    const asks = () => socket.sent.filter((c) => (c as { cmd: string }).cmd === "list_ports");
    const card = [{ resource: "sound_card" as const, value: "plughw:CARD=Device,DEV=0" }];
    socket.say(hello());
    await flushPromises();
    socket.say({
      type: "state",
      topic: "radios",
      rev: 0,
      value: radiosValue(radioRow(1, "direwolf", { holds: card }), radioRow(2, "direwolf")),
    });
    await flushPromises();
    expect(asks()).toHaveLength(2); // (each radio with sound cards, by its id)
    socket.say({
      type: "state",
      topic: "radios",
      rev: 1,
      value: radiosValue(radioRow(1, "direwolf", { holds: card, state: "silent" }), radioRow(2, "direwolf")),
    });
    await flushPromises();
    expect(asks()).toHaveLength(2); // (a change that lets go of nothing asks nothing)
    socket.say({
      type: "state",
      topic: "radios",
      rev: 2,
      value: radiosValue(radioRow(1, "dummy"), radioRow(2, "direwolf")),
    });
    await flushPromises();
    expect(asks().slice(2)).toEqual([{ cmd: "list_ports", radio: 2 }]);
    wrapper.unmount();
  });

  it("remembers the tab and the folding of the panel and its width", async () => {
    const { wrapper } = await open();
    await tabButton(wrapper, "Packets")?.trigger("click");
    await wrapper.find("[role='separator']").trigger("keydown", { key: "ArrowLeft" });
    await wrapper.find(".panel-fold").trigger("click");
    expect(localStorage.getItem("NeoAPRS.tab")).toBe("packets");
    expect(localStorage.getItem("NeoAPRS.panel")).toBe("collapsed");
    expect(Number(localStorage.getItem("NeoAPRS.panelwidth"))).toBeGreaterThan(480);
    wrapper.unmount();
    const again = await open();
    expect(again.wrapper.find(".panel").classes()).toContain("collapsed");
    await again.wrapper.find(".panel-fold").trigger("click");
    expect(again.wrapper.find("[aria-selected='true']").text()).toBe("Packets");
  });

  it("remembers a panel wider than 900 px, shows it as wide as the window allows, and keeps it for a wider window", async () => {
    const wide = window.innerWidth;
    localStorage.setItem("NeoAPRS.panelwidth", "1200");
    const { wrapper } = await open();
    expect(wrapper.find(".panel").attributes("style")).toContain(
      `--panel-width: ${Math.min(Math.floor(wide * 0.8), wide - 360)}px`,
    );
    window.innerWidth = 2000;
    window.dispatchEvent(new Event("resize"));
    await flushPromises();
    expect(wrapper.find(".panel").attributes("style")).toContain("--panel-width: 1200px");
    expect(localStorage.getItem("NeoAPRS.panelwidth")).toBe("1200");
    window.innerWidth = wide;
  });

  it("works without localStorage", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    const { wrapper } = await open();
    await tabButton(wrapper, "Settings")?.trigger("click");
    expect(wrapper.find("[aria-selected='true']").text()).toBe("Settings");
    vi.restoreAllMocks();
  });
});
