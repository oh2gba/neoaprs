import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ChatBox from "@/components/ChatBox.vue";
import NeoBox from "@/components/NeoBox.vue";
import SkedTests from "@/components/SkedTests.vue";
import { refusedAtField } from "@/lib/settinglinks";
import type { NeoState } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";
import { sked, skedsState } from "@/test/fixtures";

type Registration = "none" | "asked" | "refused";
const neoState = (registration?: Registration): NeoState => ({
  state: "ok",
  can_say: true,
  lines: [],
  ...(registration ? { registration } : {}),
});

let daemon: FakeDaemon;
beforeEach(() => {
  localStorage.clear();
  daemon = fakeDaemon({ chatState: { state: "ok" }, neoState: neoState(), skeds: skedsState([sked("a")]) });
});
afterEach(() => vi.useRealTimers());

const chat = () => mount(ChatBox, { global: withDaemon(daemon), attachTo: document.body });
const neo = () => mount(NeoBox, { global: withDaemon(daemon), attachTo: document.body });
const sent = (cmd: string) => daemon.send.mock.calls.map(([command]) => command).filter((c) => c.cmd === cmd);
/** What the line says: the words not unseen in its one cell. */
const shown = (wrapper: ReturnType<typeof chat>) =>
  wrapper.findAll(".register-cell > :not(.unseen)").map((part) => part.text());

describe("RegisterLine", () => {
  it("is not there while the field is absent: the line to write is", () => {
    for (const wrapper of [chat(), neo()]) {
      expect(wrapper.find(".register-line").exists()).toBe(false);
      expect(wrapper.find("input.compose-text").exists()).toBe(true);
    }
  });

  it.each([
    ["none", ["Register OH2GBA"]],
    ["asked", ["Waiting for approval"]],
    ["refused", ["Not approved"]],
  ] as const)("takes the place of Sked's line to write while the state is %s", async (state, words) => {
    const wrapper = chat();
    await tell(daemon, { chatState: { state: "ok", registration: state } });
    expect(wrapper.find("input.compose-text").exists()).toBe(false);
    expect(wrapper.find("button[type='submit']").exists()).toBe(false);
    expect(shown(wrapper)).toEqual(words);
    expect(wrapper.findAll(".register-cell > *")).toHaveLength(3);
  });

  it.each([
    ["none", ["Register OH2GBA"]],
    ["asked", ["Waiting for approval"]],
    ["refused", ["Not approved"]],
  ] as const)("takes the place of Neo's line to write while the state is %s", async (state, words) => {
    const wrapper = neo();
    await tell(daemon, { neoState: neoState(state) });
    expect(wrapper.find("#neo-text").exists()).toBe(false);
    expect(shown(wrapper)).toEqual(words);
  });

  it("keeps the three words in one cell so that nothing moves, and only Register is a button that can be pressed", async () => {
    const wrapper = chat();
    await tell(daemon, { chatState: { state: "ok", registration: "asked" } });
    const button = wrapper.get<HTMLButtonElement>(".register-cell > button");
    expect(button.classes()).toEqual(expect.arrayContaining(["btn", "primary", "unseen"]));
    expect(button.element.disabled).toBe(true);
    expect(wrapper.findAll(".register-cell .tag")).toHaveLength(2);
    expect(wrapper.find(".register-line [title]").exists()).toBe(false);
  });

  it("sends register on the press, once until the answer", async () => {
    const wrapper = chat();
    await tell(daemon, { chatState: { state: "ok", registration: "none" } });
    await wrapper.get(".register-cell > button").trigger("click");
    await wrapper.get(".register-cell > button").trigger("click");
    expect(sent("register")).toEqual([{ cmd: "register" }]);
  });

  it("asks where it stands every minute while it waits, and stops once approved", async () => {
    vi.useFakeTimers();
    const wrapper = neo();
    await tell(daemon, { neoState: neoState("asked") });
    expect(sent("registration_look")).toHaveLength(1);
    vi.advanceTimersByTime(60_000);
    expect(sent("registration_look")).toHaveLength(2);
    await tell(daemon, { neoState: neoState() });
    vi.advanceTimersByTime(180_000);
    expect(sent("registration_look")).toHaveLength(2);
    expect(wrapper.find("#neo-text").exists()).toBe(true);
  });

  it("keeps the line typed in Sked while it is refused, and gives it back when approved", async () => {
    const wrapper = chat();
    await wrapper.get("input.compose-text").setValue("QRV on 7.0541");
    await wrapper.get("form").trigger("submit");
    await tell(daemon, {
      lastError: { cmd: "chat_say", key: null, code: "registration.needed", params: {}, text: "", id: null, n: 1 },
      chatState: { state: "ok", registration: "none" },
    });
    await tell(daemon, { chatState: { state: "ok" } });
    expect(wrapper.get<HTMLInputElement>("input.compose-text").element.value).toBe("QRV on 7.0541");
  });

  it("puts the line typed for Neo back into its box when it is refused", async () => {
    const wrapper = neo();
    await wrapper.get("#neo-text").setValue("Hello Neo");
    await wrapper.get("form").trigger("submit");
    await tell(daemon, {
      neoState: {
        ...neoState(),
        lines: [
          { id: -1, at: "2026-12-06T12:00:00Z", sender: "user", text: "Hello Neo", by: "", code: "", state: "sent" },
        ],
      },
    });
    await tell(daemon, {
      neoState: neoState("none"),
      lastError: { cmd: "neo_say", key: null, code: "registration.needed", params: {}, text: "", id: null, n: 1 },
    });
    await tell(daemon, { neoState: neoState() });
    expect(wrapper.get<HTMLInputElement>("#neo-text").element.value).toBe("Hello Neo");
  });

  it("hides the + and Join of the test board while the installation is not approved", async () => {
    const wrapper = mount(SkedTests, { global: withDaemon(daemon), attachTo: document.body });
    expect(wrapper.find(".sked-add").exists()).toBe(true);
    await tell(daemon, { skeds: { ...skedsState([sked("a", { call: "OH2XYZ" })]), registration: "asked" } });
    expect(wrapper.find(".sked-add").exists()).toBe(false);
    expect(wrapper.find(".sked-act").exists()).toBe(false);
  });

  it("shows no toast for the refusal: the line's place says it", () => {
    expect(refusedAtField({ cmd: "chat_say", code: "registration.needed" })).toBe(true);
    expect(refusedAtField({ cmd: "sked_post", code: "registration.needed" })).toBe(true);
    expect(refusedAtField({ cmd: "chat_say", code: "chat.rate" })).toBe(false);
  });
});
