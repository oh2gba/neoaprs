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
});
