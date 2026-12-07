import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import { nextTick } from "vue";
import ChatBox from "@/components/ChatBox.vue";
import type { ChatLineRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";

let daemon: FakeDaemon;
beforeEach(() => {
  localStorage.clear();
  daemon = fakeDaemon({ chatState: { state: "ok" } });
});

const line = (id: number, over: Partial<ChatLineRow> = {}): ChatLineRow => ({
  id,
  at: "2026-10-21T12:00:00Z",
  call: "OH2XYZ",
  text: `line ${id}`,
  ours: false,
  ...over,
});
const table = (...rows: ChatLineRow[]): ReadonlyMap<string, ChatLineRow> => new Map(rows.map((r) => [String(r.id), r]));
const box = () => mount(ChatBox, { global: withDaemon(daemon), attachTo: document.body });
const said = () => daemon.send.mock.calls.map(([command]) => command).filter((command) => command.cmd === "chat_say");

describe("ChatBox", () => {
  it("lists the lines oldest first with the time, the call and the text, and markup in a line is text", async () => {
    const wrapper = box();
    await tell(daemon, {
      chatLines: table(
        line(3, { text: "<b>bold</b> <img src=x onerror=alert(1)>" }),
        line(1),
        line(2, { call: "OH3ABC" }),
      ),
    });
    const rows = wrapper.findAll(".chat-line");
    expect(rows.map((r) => r.find(".chat-call").text())).toEqual(["OH2XYZ", "OH3ABC", "OH2XYZ"]);
    expect(rows[0]?.find(".chat-at").text()).toMatch(/^\d{2}:\d{2}$/);
    expect(rows[2]?.find(".chat-text").text()).toBe("<b>bold</b> <img src=x onerror=alert(1)>");
    expect(wrapper.find(".chat-text b").exists()).toBe(false);
    expect(wrapper.find(".chat-text img").exists()).toBe(false);
  });

  it("puts the day before the first line of each day, since a line shows only its time", async () => {
    const wrapper = box();
    await tell(daemon, {
      chatLines: table(
        line(1, { at: "2026-10-21T12:00:00Z" }),
        line(2, { at: "2026-10-21T12:30:00Z" }),
        line(3, { at: "2026-10-22T09:00:00Z" }),
      ),
    });
    const items = wrapper.findAll(".chat-lines > li");
    expect(items.map((li) => li.classes()[0])).toEqual(["chat-day", "chat-line", "chat-line", "chat-day", "chat-line"]);
    expect(wrapper.findAll(".chat-day").map((d) => d.text())).toEqual(["Wed 21 Oct", "Thu 22 Oct"]);
  });

  it("says when nothing was said yet, and that a closed chat is closed, in a line that is always there", async () => {
    const wrapper = box();
    await tell(daemon, { chatLines: table() });
    expect(wrapper.find(".chat-lines .empty").text()).toBe("Nothing said yet.");
    expect(wrapper.find(".chat-state").exists()).toBe(true);
    expect(wrapper.find(".chat-state").text()).toBe("");
    await tell(daemon, { chatState: { state: "closed" } });
    expect(wrapper.find(".chat-state").text()).toBe("Sked is closed.");
    expect(wrapper.find<HTMLInputElement>("#chat-text").element.disabled).toBe(true);
  });

  it("sends the line on Enter and keeps it until the daemon has it as ours", async () => {
    const wrapper = box();
    await tell(daemon, { chatLines: table(line(1)) });
    const input = wrapper.find<HTMLInputElement>("#chat-text");
    await input.setValue("  QRV   on 7.0541 ");
    await wrapper.find("form").trigger("submit");
    expect(said()).toEqual([{ cmd: "chat_say", text: "  QRV   on 7.0541 " }]);
    expect(daemon.chat.draft.value).toBe("  QRV   on 7.0541 ");
    await wrapper.find("form").trigger("submit");
    expect(said()).toHaveLength(1);
    await tell(daemon, { chatLines: table(line(1), line(2, { call: "OH2GBA", text: "QRV on 7.0541", ours: true })) });
    expect(daemon.chat.draft.value).toBe("");
  });

  it("sends a line once when Enter and Send come in the same instant, and has Send off while it is on its way", async () => {
    const wrapper = box();
    await wrapper.find<HTMLInputElement>("#chat-text").setValue("hello");
    const form = wrapper.find("form").element;
    form.dispatchEvent(new Event("submit", { cancelable: true }));
    form.dispatchEvent(new Event("submit", { cancelable: true }));
    await nextTick();
    expect(said()).toHaveLength(1);
    expect(wrapper.find<HTMLButtonElement>("button[type=submit]").element.disabled).toBe(true);
  });

  it("keeps the text when the daemon refuses the line", async () => {
    const wrapper = box();
    await wrapper.find<HTMLInputElement>("#chat-text").setValue("hello");
    await wrapper.find("form").trigger("submit");
    await tell(daemon, {
      lastError: { cmd: "chat_say", key: null, code: "chat.rate", params: {}, text: "", id: null, n: 1 },
    });
    expect(daemon.chat.draft.value).toBe("hello");
    expect(wrapper.find<HTMLButtonElement>("button[type=submit]").element.disabled).toBe(false);
  });

  it("has Send off for an empty or invisible line, and the line off without a call", async () => {
    const wrapper = box();
    const send = () => wrapper.find<HTMLButtonElement>("button[type=submit]").element.disabled;
    expect(send()).toBe(true);
    await wrapper.find<HTMLInputElement>("#chat-text").setValue("\u200b ");
    expect(send()).toBe(true);
    await tell(daemon, { call: null });
    expect(wrapper.find<HTMLInputElement>("#chat-text").element.disabled).toBe(true);
  });

  it("keeps a line being written when the tab goes and comes back", async () => {
    const first = mount(ChatBox, { global: withDaemon(daemon) });
    await first.find<HTMLInputElement>("#chat-text").setValue("half a thought");
    first.unmount();
    const again = mount(ChatBox, { global: withDaemon(daemon) });
    expect(again.find<HTMLInputElement>("#chat-text").element.value).toBe("half a thought");
  });

  it("counts the lines of others not seen yet, never ours, and a browser without a mark counts none at first", async () => {
    await tell(daemon, { chatLines: table(line(1), line(2)) });
    expect(daemon.chat.unread.value).toBe(0);
    await tell(daemon, { chatLines: table(line(1), line(2), line(3), line(4, { ours: true })) });
    expect(daemon.chat.unread.value).toBe(1);
    daemon.panel.show("messages");
    await tell(daemon, {});
    expect(daemon.chat.unread.value).toBe(0);
  });

  it("takes a list scrolled up to its end on Send, where the line sent comes", async () => {
    const wrapper = box();
    await tell(daemon, { chatLines: table(...Array.from({ length: 40 }, (_, n) => line(n + 1))) });
    const lines = wrapper.find(".chat-lines").element as HTMLElement;
    Object.defineProperty(lines, "scrollHeight", { configurable: true, value: 900 });
    Object.defineProperty(lines, "clientHeight", { configurable: true, value: 100 });
    lines.scrollTop = 200;
    lines.dispatchEvent(new Event("scroll"));
    await wrapper.find<HTMLInputElement>("#chat-text").setValue("QRV");
    await wrapper.find("form").trigger("submit");
    await nextTick();
    expect(lines.scrollTop).toBe(900);
  });

  it("says Connected after a read went well and Not connected while trying or failing, as a plain word in one cell kept in every state", async () => {
    const wrapper = box();
    const mark = () => wrapper.find("button.chat-mark");
    const shown = () =>
      mark()
        .findAll("span:not(.unseen)")
        .map((word) => word.text());
    expect(
      mark()
        .findAll("span")
        .map((word) => word.text()),
    ).toEqual(["Connected", "Not connected"]);
    expect(shown()).toEqual(["Connected"]);
    expect(mark().find(".tag").exists()).toBe(false);
    expect(mark().attributes("title")).toBeUndefined();
    for (const now of ["connecting", "offline"] as const) {
      await tell(daemon, { chatState: { state: now } });
      expect(shown()).toEqual(["Not connected"]);
    }
    for (const now of ["off", "closed"] as const) {
      await tell(daemon, { chatState: { state: now } });
      expect(mark().classes()).toContain("unseen");
      expect(mark().attributes("disabled")).toBeDefined();
      expect(mark().findAll("span")).toHaveLength(2);
    }
  });

  it("opens on the word a dialog that names the server and says where the connection stands", async () => {
    const wrapper = box();
    const line = () => document.querySelector(".explaindialog .chat-link")?.textContent;
    await wrapper.find("button.chat-mark").trigger("click");
    expect(line()).toBe("Connected to neo.oh2gba.eu.");
    await tell(daemon, { chatState: { state: "offline" } });
    expect(line()).toBe("No answer from neo.oh2gba.eu. NeoAPRS keeps trying.");
    await tell(daemon, { chatState: { state: "offline", why: "server" } });
    expect(line()).toBe("neo.oh2gba.eu answered with an error. NeoAPRS keeps trying.");
    await tell(daemon, { chatState: { state: "connecting" } });
    expect(line()).toBe("Connecting to neo.oh2gba.eu…");
    document.querySelector<HTMLElement>(".explaindialog button")?.click();
    await nextTick();
    expect(document.querySelector(".explaindialog")).toBeNull();
  });

  describe("the calls offered after an @", () => {
    const lines = () =>
      table(
        line(1, { call: "SM5ABC" }),
        line(2, { call: "OH2GBA", ours: true }),
        line(3, { call: "OH3XYZ" }),
        line(4, { call: "DL1ABC-10" }),
      );
    async function typing(text: string) {
      const wrapper = box();
      await tell(daemon, { chatLines: lines() });
      const input = wrapper.find<HTMLInputElement>("#chat-text");
      input.element.focus();
      input.element.value = text;
      input.element.setSelectionRange(text.length, text.length);
      await input.trigger("input");
      return { wrapper, input };
    }
    const offered = (wrapper: ReturnType<typeof box>) =>
      wrapper.findAll("#chat-mentions [role=option]").map((option) => option.text());
    const open = (wrapper: ReturnType<typeof box>) =>
      (wrapper.find("#chat-mentions").element as HTMLElement).style.display !== "none";

    it("opens on an @ at the start with the calls seen, newest first, ours left out", async () => {
      const { wrapper, input } = await typing("@");
      expect(open(wrapper)).toBe(true);
      expect(offered(wrapper)).toEqual(["DL1ABC-10", "OH3XYZ", "SM5ABC"]);
      expect(input.attributes("role")).toBe("combobox");
      expect(input.attributes("aria-expanded")).toBe("true");
      expect(input.attributes("aria-activedescendant")).toBe("chat-mention-0");
      expect(wrapper.find("#chat-mentions").attributes("role")).toBe("listbox");
      expect(wrapper.find("#chat-mentions").attributes("aria-label")).toBe("Calls in Sked");
    });

    it("filters by what follows the @ after a space, and stays shut inside a word", async () => {
      const after = await typing("hi @oh");
      expect(offered(after.wrapper)).toEqual(["OH3XYZ"]);
      after.wrapper.unmount();
      const inside = await typing("mail@oh");
      expect(open(inside.wrapper)).toBe(false);
      expect(inside.input.attributes("aria-expanded")).toBe("false");
    });

    it("moves by Up and Down and puts @CALL and a space in on Enter, without sending", async () => {
      const { wrapper, input } = await typing("hi @");
      await input.trigger("keydown", { key: "ArrowDown" });
      expect(input.attributes("aria-activedescendant")).toBe("chat-mention-1");
      expect(wrapper.find("#chat-mention-1").attributes("aria-selected")).toBe("true");
      await input.trigger("keydown", { key: "ArrowUp" });
      await input.trigger("keydown", { key: "ArrowUp" });
      expect(input.attributes("aria-activedescendant")).toBe("chat-mention-2");
      const enter = new KeyboardEvent("keydown", { key: "Enter", cancelable: true });
      input.element.dispatchEvent(enter);
      await nextTick();
      expect(enter.defaultPrevented).toBe(true);
      expect(daemon.chat.draft.value).toBe("hi @SM5ABC ");
      expect(open(wrapper)).toBe(false);
      expect(said()).toEqual([]);
    });

    it("takes the call by Tab or a click", async () => {
      const tab = await typing("@o");
      await tab.input.trigger("keydown", { key: "Tab" });
      expect(daemon.chat.draft.value).toBe("@OH3XYZ ");
      tab.wrapper.unmount();
      const click = await typing("@");
      await click.wrapper.findAll("#chat-mentions [role=option]")[2]?.trigger("click");
      expect(daemon.chat.draft.value).toBe("@SM5ABC ");
    });

    it("closes on Esc and leaves the text", async () => {
      const { wrapper, input } = await typing("@s");
      await input.trigger("keydown", { key: "Escape" });
      expect(open(wrapper)).toBe(false);
      expect(daemon.chat.draft.value).toBe("@s");
    });

    it("leaves an IME's Enter to the IME", async () => {
      const { wrapper, input } = await typing("@");
      const enter = new KeyboardEvent("keydown", { key: "Enter", cancelable: true, isComposing: true });
      input.element.dispatchEvent(enter);
      await nextTick();
      expect(enter.defaultPrevented).toBe(false);
      expect(daemon.chat.draft.value).toBe("@");
      expect(open(wrapper)).toBe(true);
    });

    it("leaves Up, Down, Tab and Esc to an IME that composes", async () => {
      const { wrapper, input } = await typing("@");
      const active = (): string | undefined => input.attributes("aria-activedescendant");
      const was = active();
      for (const key of ["ArrowDown", "ArrowUp", "Tab", "Escape"]) {
        for (const composing of [{ isComposing: true }, { keyCode: 229 }]) {
          const event = new KeyboardEvent("keydown", { key, cancelable: true, ...composing });
          input.element.dispatchEvent(event);
          await nextTick();
          expect(event.defaultPrevented, key).toBe(false);
        }
      }
      expect(active()).toBe(was);
      expect(daemon.chat.draft.value).toBe("@");
      expect(open(wrapper)).toBe(true);
    });
  });
});
