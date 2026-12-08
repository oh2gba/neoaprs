// Contact with the project's server switched off (lib/projectserver.ts): Sked and Neo leave the Messages tab, an
// open one included, and the top bar's Help & feedback becomes the project's e-mail address; on again, both return.
import "@/test/mockmap";
import { describe, expect, it } from "vitest";
import { flushPromises } from "@vue/test-utils";
import { FakeSocket } from "@/test/fakesocket";
import { configValues, DAEMON_VERSION, hello, status } from "@/test/fixtures";
import { mountApp, open, tabButton, useAppHarness } from "@/test/app";

useAppHarness();

const server = async (socket: FakeSocket, rev: number, on: boolean) => {
  socket.say({ type: "state", topic: "config", rev, value: configValues({ "update/server": String(on) }) });
  await flushPromises();
};

describe("contact with the project's server off", () => {
  it("puts the project's address as a mail link in the top bar where Help & feedback was", async () => {
    const { wrapper, socket } = await open();
    expect(wrapper.get(".appheader .headhelp").element.tagName).toBe("BUTTON");
    await server(socket, 1, false);
    const help = wrapper.get(".appheader .headhelp");
    expect(help.element.tagName).toBe("A");
    expect(help.attributes("href")).toBe("mailto:neo@oh2gba.eu");
    expect(help.text()).toBe("neo@oh2gba.eu");
    expect(wrapper.find(".appheader").element.lastElementChild).toBe(help.element);
    await server(socket, 2, true);
    expect(wrapper.get(".appheader .headhelp").text()).toBe("Help & feedback");
  });

  it("takes Sked and Neo out of the Messages tab, and leaves the one that was open", async () => {
    const { wrapper, socket } = await open();
    await wrapper.get(".appheader .headhelp").trigger("click");
    expect(wrapper.find(".neoconvo").exists()).toBe(true);
    expect(wrapper.find(".convbox-internet").exists()).toBe(true);
    await server(socket, 1, false);
    expect(wrapper.find(".neoconvo").exists()).toBe(false);
    expect(wrapper.find(".convbox-internet").exists()).toBe(false);
    expect(tabButton(wrapper, "Messages")?.attributes("aria-selected")).toBe("true");
    await server(socket, 2, true);
    expect(wrapper.find(".convbox-internet").text()).toContain("Sked");
  });

  it("closes a Sked or Neo conversation that was a card on the map", async () => {
    localStorage.setItem("NeoAPRS.chatcard", "0=sked 1=neo 2=OH2RDG");
    const { wrapper, socket } = await open();
    const cards = () => wrapper.findAll(".mapwrap .chatcard").map((card) => card.attributes("data-call"));
    expect(cards()).toEqual(["sked", "neo", "OH2RDG"]);
    await server(socket, 1, false);
    expect(cards()).toEqual(["OH2RDG"]);
  });

  it("does not say after an update what is new while it is off", async () => {
    localStorage.setItem("NeoAPRS.seen-version", "1.0.0");
    const { wrapper, socket } = await open();
    expect(wrapper.find(".toast.notice").text()).toContain(`Updated to NeoAPRS ${DAEMON_VERSION}`);
    await server(socket, 1, false);
    expect(wrapper.find(".toast.notice").exists()).toBe(false);
  });

  it("draws neither Help & feedback nor the address, nor Sked and Neo, until the settings have come", async () => {
    localStorage.setItem("NeoAPRS.chatcard", "0=sked 1=neo");
    const wrapper = mountApp();
    await flushPromises();
    const socket = FakeSocket.last();
    socket.say(hello());
    socket.say(status());
    await flushPromises();
    const drawn = () => ({
      help: wrapper.findAll(".appheader .headhelp").length,
      cards: wrapper.findAll(".mapwrap .chatcard").length,
      fixed: wrapper.findAll(".convbox-internet, .neoconvo").length,
    });
    await tabButton(wrapper, "Messages")?.trigger("click");
    expect(drawn()).toEqual({ help: 0, cards: 0, fixed: 0 });
    await server(socket, 0, false);
    expect(wrapper.get(".appheader .headhelp").element.tagName).toBe("A");
    expect(drawn()).toEqual({ help: 1, cards: 0, fixed: 0 });
  });
});
