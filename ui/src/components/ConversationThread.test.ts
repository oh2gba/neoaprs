import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ConversationThread from "@/components/ConversationThread.vue";
import { refusedAtField } from "@/lib/settinglinks";
import type { MessageRow, RadioRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";
import { message, modemState, radioRow, radiosTopic } from "@/test/fixtures";
import { shown } from "@/test/shown";

describe("a queued message in the conversation", () => {
  it("is a quiet bubble that says it waits for the message before, with a clock and Cancel but no Retry, while the one before it is sent", () => {
    const thread = [
      message(1, { text: "first", state: "sending", attempts: 1 }),
      message(2, { text: "second", state: "queued", attempts: 0 }),
    ];
    const wrapper = mount(ConversationThread, { props: { thread, peer: "OH2RDG" } });
    const [sending, queued] = wrapper.findAll(".bubble");
    expect(sending?.classes()).not.toContain("queued");
    expect(queued?.classes()).toContain("queued");
    expect(shown(queued?.find(".msg-state"))).toBe("waits for the message before");
    expect(queued?.find(".mark").attributes("data-mark")).toBe("clock");
    expect(queued?.findAll("button:not(.msg-acts-off)").map((b) => b.text())).toEqual(["Cancel"]);
  });
});

describe("a failed message in the conversation", () => {
  it("shows its reason where the attempts are told, in the same place, with Retry as for any failed message", () => {
    const thread = [
      message(1, { text: "long", state: "failed", attempts: 0, failure: "too_long_for_radio" }),
      message(2, { text: "unanswered", state: "failed", attempts: 4 }),
    ];
    const wrapper = mount(ConversationThread, { props: { thread, peer: "OH2RDG" } });
    const [refused, unanswered] = wrapper.findAll(".bubble");
    expect(refused?.find(".msg-state").text()).toBe("too long for the radio");
    expect(refused?.text()).not.toContain("no answer");
    expect(refused?.find(".msg-state").classes()).toContain("state-failed");
    expect(refused?.findAll(".bubble-meta").length).toBe(1);
    expect(refused?.findAll("button").map((b) => b.text())).toContain("Retry");
    expect(unanswered?.find(".msg-state").text()).toBe("no answer after 4 attempts");
  });
});

describe("encrypted messages and keys in the conversation", () => {
  const mounted = (thread: ReturnType<typeof message>[]) =>
    mount(ConversationThread, { props: { thread, peer: "OH2RDG" } });

  it("marks a message that was read with a padlock and shows its text, and one that cannot be read here as encrypted, not as the letters that came", () => {
    const wrapper = mounted([
      message(1, { text: "Moi, täällä ok", state: "acked", seal: "open" }),
      message(2, {
        direction: "in",
        from_call: "OH2RDG",
        to_call: "OH2GBA",
        text: "!EAQIDBAUGq8z6pHk2Aun7/N4nDjtT1TgF8GQi4UWwXn4",
        state: "received",
        seal: "shut",
      }),
    ]);
    const [open, shut] = wrapper.findAll(".bubble");
    expect(open?.find(".bubble-text").text()).toBe("Moi, täällä ok");
    expect(open?.find("[data-mark='lock']").attributes("title")).toBe("Encrypted");
    expect(shut?.find(".bubble-text").text()).toBe("Encrypted; no key to read it here");
    expect(shut?.find(".bubble-text").classes()).toContain("sealed");
    expect(shut?.find("[data-mark='lock']").attributes("title")).toBe("Encrypted; no key to read it here");
  });

  it("shows a key announcement as what it is, ours and theirs, with a key mark, and one that differs from the key kept as not taken", () => {
    const wrapper = mounted([
      message(1, { text: "!KhSDS6YIjgKTWQfj0A8M8GuVgrzMI3ARSKyXNn1aQD2U", state: "acked", seal: "key" }),
      message(2, {
        direction: "in",
        from_call: "OH2RDG",
        to_call: "OH2GBA",
        text: "!KhSDS6YIjgKTWQfj0A8M8GuVgrzMI3ARSKyXNn1aQD2U",
        state: "received",
        seal: "key",
      }),
      message(3, {
        direction: "in",
        from_call: "OH2RDG",
        to_call: "OH2GBA",
        text: "!KhSDS6YIjgKTWQfj0A8M8GuVgrzMI3ARSKyXNn1aQD2U",
        state: "received",
        seal: "key_other",
      }),
    ]);
    expect(wrapper.findAll(".bubble-text").map((b) => b.text())).toEqual([
      "Your key",
      "Its key",
      "A different key: not taken",
    ]);
    expect(wrapper.findAll("[data-mark='key']")).toHaveLength(3);
    expect(wrapper.findAll(".bubble-text").every((b) => b.classes().includes("sealed"))).toBe(true);
  });

  it("shows a plain message with no such mark", () => {
    const wrapper = mounted([message(1, { text: "plain", state: "acked" })]);
    expect(wrapper.find("[data-mark='lock']").exists()).toBe(false);
    expect(wrapper.find("[data-mark='key']").exists()).toBe(false);
    expect(wrapper.find(".bubble-text").classes()).not.toContain("sealed");
  });
});

describe("a message of ours that waits", () => {
  const PACKET = radioRow(1, "kenwood-tnc2");
  const mercury = (modem: Partial<RadioRow["modem"]> = {}, extra: Partial<RadioRow> = {}) =>
    radioRow(2, "mercury", { modem: modemState(modem ?? {}), ...extra });
  let daemon: FakeDaemon;
  const sent = () => daemon.send.mock.calls.map(([c]) => c).filter((c) => c.cmd === "message_send_now");

  function thread(rows: MessageRow[], radios: RadioRow[] = [PACKET, mercury()], receiveOnly = false) {
    daemon = fakeDaemon({ radios: radiosTopic(...radios), receiveOnly });
    return mount(ConversationThread, { props: { thread: rows, peer: "HG7WHD" }, global: withDaemon(daemon) });
  }
  const states = (wrapper: ReturnType<typeof thread>) => wrapper.findAll(".msg-state").map((s) => shown(s));
  const sendNow = (wrapper: ReturnType<typeof thread>, i = 0) =>
    wrapper.findAll(".bubble")[i]?.find<HTMLButtonElement>(".msg-sendnow");
  const offered = (wrapper: ReturnType<typeof thread>, i = 0) => !sendNow(wrapper, i)?.classes("msg-acts-off");

  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("says why it waits from its row and its radio's state: behind another, the channel busy, the radio keyed, no radio", async () => {
    const rows = [
      message(1, { state: "sending", attempts: 2, attempts_max: 4, radio_id: 2 }),
      message(2, { state: "queued", attempts: 0, attempts_max: 4, radio_id: 2 }),
      message(3, { state: "sending", attempts: 0, attempts_max: 4, radio_id: 2 }),
    ];
    const wrapper = thread(rows);
    expect(states(wrapper)).toEqual([
      "sending, attempt 2 of 4",
      "waits for the message before",
      "waiting for the radio",
    ]);
    await tell(daemon, { radios: radiosTopic(PACKET, mercury({ busy: true })) });
    expect(states(wrapper)).toEqual([
      "waits: the channel is busy",
      "waits for the message before",
      "waits: the channel is busy",
    ]);
    await tell(daemon, { radios: radiosTopic(PACKET, mercury({ busy: true, keyed: true })) });
    expect(states(wrapper)[0]).toBe("waits: the radio is transmitting");
    await tell(daemon, { radios: radiosTopic(PACKET, mercury({}, { state: "waiting" })) });
    expect(states(wrapper)[0]).toBe("waiting for the radio");
    await wrapper.setProps({ thread: [message(4, { state: "sending", attempts: 1, radio_id: null })] });
    expect(states(wrapper)).toEqual(["waiting for the radio"]);
  });

  it("has Send now beside Cancel, sends it once and is off for 10 s after a press", async () => {
    const wrapper = thread([message(1, { state: "queued", attempts: 0, attempts_max: 4, radio_id: 2 })]);
    const button = sendNow(wrapper);
    expect(wrapper.findAll(".msg-acts button").map((b) => b.text())).toEqual(["Send now", "Cancel"]);
    expect([offered(wrapper), button?.element.disabled, button?.attributes("title")]).toEqual([true, false, undefined]);
    await button?.trigger("click");
    await button?.trigger("click");
    expect(sent()).toEqual([{ cmd: "message_send_now", id: 1 }]);
    expect(button?.element.disabled).toBe(true);
    await vi.advanceTimersByTimeAsync(9_900);
    expect(button?.element.disabled).toBe(true);
    await vi.advanceTimersByTimeAsync(200);
    expect(button?.element.disabled).toBe(false);
  });

  it("stays on after a press that was not sent", async () => {
    const wrapper = thread([message(1, { state: "queued", attempts: 0, attempts_max: 4, radio_id: 2 })]);
    daemon.send.mockReturnValue(false);
    await sendNow(wrapper)?.trigger("click");
    expect(sendNow(wrapper)?.element.disabled).toBe(false);
    daemon.send.mockReturnValue(true);
    await sendNow(wrapper)?.trigger("click");
    expect(sent()).toHaveLength(2);
    expect(sendNow(wrapper)?.element.disabled).toBe(true);
  });

  it("does not have a screen reader tell each change of why it waits, and tells the end", async () => {
    const waiting = message(1, { state: "sending", attempts: 2, attempts_max: 4, radio_id: 2 });
    const wrapper = thread([waiting]);
    expect(wrapper.get(".bubbles").attributes("role")).toBe("log");
    expect(wrapper.get(".msg-state").attributes("aria-live")).toBe("off");
    await wrapper.setProps({ thread: [{ ...waiting, state: "acked" }] });
    expect(wrapper.get(".msg-state").attributes("aria-live")).toBeUndefined();
  });

  it("keeps the room of Send now where it is not offered: over the Internet, with no radio, while the radio is keyed", async () => {
    const rows = [
      message(1, { to_call: "ANSRVR", state: "sending", attempts: 1, radio_now: null, internet_now: true }),
      message(2, { state: "sending", attempts: 1, radio_id: null }),
      message(3, { state: "sending", attempts: 1, radio_id: 2 }),
    ];
    const wrapper = thread(rows, [PACKET, mercury({ keyed: true })]);
    expect([0, 1, 2].map((i) => offered(wrapper, i))).toEqual([false, false, false]);
    for (const i of [0, 1, 2]) {
      const off = sendNow(wrapper, i);
      expect([off?.exists(), off?.attributes("aria-hidden"), off?.attributes("tabindex")]).toEqual([
        true,
        "true",
        "-1",
      ]);
    }
    await tell(daemon, { radios: radiosTopic(PACKET, mercury()) });
    expect([0, 1, 2].map((i) => offered(wrapper, i))).toEqual([false, false, true]);
    const css = readFileSync(resolve(__dirname, "../styles/messages.css"), "utf8");
    expect(css).toMatch(/\.msg-acts > \.msg-acts-off \{\s*visibility: hidden;/);
  });

  it("is off where the daemon would refuse it: no attempt left, receive only, its radio not connected", () => {
    const last = message(1, { state: "sending", attempts: 4, attempts_max: 4, radio_id: 1 });
    expect(sendNow(thread([last]))?.element.disabled).toBe(true);
    const fresh = message(2, { state: "sending", attempts: 1, attempts_max: 4, radio_id: 1 });
    expect(sendNow(thread([fresh], undefined, true))?.element.disabled).toBe(true);
    const down = { ...PACKET, state: "waiting" as const };
    expect(sendNow(thread([fresh], [down, mercury()]))?.element.disabled).toBe(true);
    expect(sendNow(thread([fresh]))?.element.disabled).toBe(false);
  });

  it("shows no error when Send now is refused: the row says what became of the message", () => {
    expect(refusedAtField({ cmd: "message_send_now" })).toBe(true);
    expect(refusedAtField({ cmd: "message_retry" })).toBe(false);
  });

  it("lays every text its state can say in one cell, the one shown first, so the buttons after it keep their place", () => {
    const wrapper = thread([message(1, { state: "sending", attempts: 1, attempts_max: 4, radio_id: 2 })]);
    const state = wrapper.find(".msg-state");
    expect(state.classes()).toContain("twowords");
    expect(state.findAll("span").map((s) => [s.text(), s.classes("twowords-off")])).toEqual([
      ["sending, attempt 1 of 4", false],
      ["waits for the message before", true],
      ["waiting for the radio", true],
      ["waits: the channel is busy", true],
      ["waits: the radio is transmitting", true],
      ["sending, attempt 4 of 4", true],
    ]);
    expect(wrapper.find(".bubble-meta").element.lastElementChild?.classList.contains("msg-acts")).toBe(true);
    const css = readFileSync(resolve(__dirname, "../styles/messages.css"), "utf8");
    expect(css).toMatch(/\.msg-state\.twowords \{\s*white-space: nowrap;/);
    const done = thread([message(2, { state: "acked", attempts: 1 })]);
    expect([done.findAll(".msg-state span").length, done.find(".msg-acts").exists()]).toEqual([1, false]);
  });
});

describe("a reader scrolled up in the conversation", () => {
  async function scrolledUp() {
    const thread = [message(1, { state: "acked" }), message(2, { state: "sending", attempts: 1 })];
    const wrapper = mount(ConversationThread, { props: { thread, peer: "OH2RDG" }, attachTo: document.body });
    const box = wrapper.find<HTMLElement>(".bubbles").element;
    Object.defineProperty(box, "scrollHeight", { configurable: true, value: 900 });
    Object.defineProperty(box, "clientHeight", { configurable: true, value: 100 });
    await flushPromises();
    await new Promise((done) => requestAnimationFrame(done));
    box.scrollTop = 10;
    box.dispatchEvent(new Event("scroll"));
    return { wrapper, box, thread };
  }

  it("stays where he is when a message changes or another conversation's does", async () => {
    const { wrapper, box, thread } = await scrolledUp();
    const [first, second] = thread;
    await wrapper.setProps({ thread: [first, { ...second, state: "acked" }] });
    await flushPromises();
    expect(box.scrollTop).toBe(10);
    await wrapper.setProps({ thread: [...thread] });
    await flushPromises();
    expect(box.scrollTop).toBe(10);
    wrapper.unmount();
  });

  it("stays where he is when a new message comes, and goes to it when he is at the end", async () => {
    const { wrapper, box, thread } = await scrolledUp();
    await wrapper.setProps({ thread: [...thread, message(3)] });
    await flushPromises();
    expect(box.scrollTop).toBe(10);
    box.scrollTop = 800;
    box.dispatchEvent(new Event("scroll"));
    await wrapper.setProps({ thread: [...thread, message(3), message(4)] });
    await flushPromises();
    expect(box.scrollTop).toBe(900);
    wrapper.unmount();
  });

  it("is taken to the newest when another station's conversation is shown", async () => {
    const { wrapper, box } = await scrolledUp();
    await wrapper.setProps({ peer: "OH2XYZ", thread: [message(5, { to_call: "OH2XYZ" })] });
    await flushPromises();
    expect(box.scrollTop).toBe(900);
    wrapper.unmount();
  });
});

describe("the days of a conversation", () => {
  it("puts a line with the day before the first message of each day, as the chats do", () => {
    const thread = [
      message(1, { at: "2026-10-20T12:00:00Z", state: "acked" }),
      message(2, { at: "2026-10-20T12:05:00Z", state: "acked" }),
      message(3, { at: "2026-10-21T12:00:00Z", state: "acked" }),
    ];
    const wrapper = mount(ConversationThread, { props: { thread, peer: "OH2RDG" } });
    const lines = [...wrapper.find(".bubbles").element.children].map((el) =>
      el.classList.contains("chat-day") ? "day" : (el as HTMLElement).dataset["id"],
    );
    expect(lines).toEqual(["day", "1", "2", "day", "3"]);
    expect(wrapper.findAll(".chat-day")[1]?.text()).not.toBe(wrapper.findAll(".chat-day")[0]?.text());
  });
});

describe("Retry of a failed message", () => {
  it("asks once for two quick presses, and again once the message has left the failed state", async () => {
    const failed = message(1, { state: "failed", attempts: 4 });
    const wrapper = mount(ConversationThread, { props: { thread: [failed], peer: "OH2RDG" } });
    const retry = () => wrapper.findAll("button").find((b) => b.text() === "Retry");
    await retry()?.trigger("click");
    await retry()?.trigger("click");
    expect(wrapper.emitted("retry")).toEqual([[1]]);
    await wrapper.setProps({ thread: [{ ...failed, state: "sending" }] });
    await wrapper.setProps({ thread: [failed] });
    await retry()?.trigger("click");
    expect(wrapper.emitted("retry")).toEqual([[1], [1]]);
  });
});
