// The card over the map shows each kind of conversation as the tab does: Neo's too.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import ChatCard from "@/components/ChatCard.vue";
import { NEO } from "@/lib/chats";
import { cssRule } from "@/test/css";
import { fakeDaemon, withDaemon } from "@/test/context";

afterEach(() => document.body.replaceChildren());

describe("ChatCard", () => {
  it("is Neo's conversation for Neo, with its first line and its field, and no station conversation", () => {
    const wrapper = mount(ChatCard, { props: { id: NEO }, global: withDaemon(fakeDaemon()), attachTo: document.body });
    expect(wrapper.find(".card-call").text()).toBe("Neo");
    expect(wrapper.find(".neoconvo .neo-first").exists()).toBe(true);
    expect(wrapper.find(".convo:not(.neoconvo)").exists()).toBe(false);
  });

  it("gives the fields of its view ids of their own, so the tab's view of the same kind shares none", () => {
    const wrapper = mount(ChatCard, {
      props: { id: "CQ:1" },
      global: withDaemon(fakeDaemon()),
      attachTo: document.body,
    });
    expect(wrapper.find("input#cq-text-card").exists()).toBe(true);
    expect(wrapper.find("label[for='cq-text-card']").exists()).toBe(true);
    expect(document.getElementById("cq-text")).toBeNull();
  });
});

describe("ChatCard in a slot", () => {
  const card = (props: Record<string, unknown>) =>
    mount(ChatCard, { props: { id: "CQ:1", ...props }, global: withDaemon(fakeDaemon()), attachTo: document.body });

  it("stands a step left and higher than the card of the slot before, so that none lies exactly on another", () => {
    const first = card({ right: 10 }).element as HTMLElement;
    const third = card({ id: "sked", right: 10, cardSlot: 2 }).element as HTMLElement;
    expect([first.style.right, first.style.bottom]).toEqual(["10px", "30px"]);
    expect([third.style.right, third.style.bottom]).toEqual(["58px", "78px"]);
  });

  it("gives its fields ids of its slot, so that two cards share none", () => {
    card({});
    card({ id: "CQ:2", cardSlot: 1 });
    expect(document.querySelectorAll("#cq-text-card")).toHaveLength(1);
    expect(document.querySelectorAll("#cq-text-card-1")).toHaveLength(1);
  });

  it("remembers its place for its slot, the slot 0 under the key of the one card there was before", () => {
    localStorage.setItem("NeoAPRS.chatcardplace", "40,50");
    localStorage.setItem("NeoAPRS.chatcardplace1", "200,60");
    const zero = card({ movable: true }).element as HTMLElement;
    const one = card({ id: "CQ:2", movable: true, cardSlot: 1 }).element as HTMLElement;
    expect([zero.style.left, zero.style.top, one.style.left, one.style.top]).toEqual(["40px", "50px", "200px", "60px"]);
    localStorage.clear();
  });

  it("closes on Esc while the focus is in it, and leaves an Esc that a field with text keeps", async () => {
    const wrapper = card({});
    const field = wrapper.find<HTMLInputElement>("#cq-text-card");
    await field.setValue("hello");
    await field.trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("close")).toBeUndefined();
    await field.setValue("");
    await field.trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("close")).toEqual([[]]);
  });
});

describe("ChatCard's head", () => {
  it("is the only head of Neo and a CQ chat: their own, which holds only the title, is not drawn", () => {
    for (const convo of [".neoconvo", ".cqconvo"])
      expect(cssRule(`.chatcard ${convo} > .convo-head`)).toMatch(/display:\s*none/);
  });
});
