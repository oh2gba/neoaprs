// The card over the map shows each kind of conversation as the tab does: Neo's too.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import ChatCard from "@/components/ChatCard.vue";
import { NEO } from "@/lib/chats";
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
