import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick, shallowReactive } from "vue";
import { readChatCards, useMessagesView } from "@/composables/useMessagesView";
import { usePanel } from "@/composables/usePanel";
import type { Command, MessageRow } from "@/protocol/protocol";
import { incoming, message } from "@/test/fixtures";

/** The conversations that are cards, oldest first. */
const ids = (view: ReturnType<typeof setUp>["view"]) => view.cards.value.map((card) => card.id);

function setUp(...rows: MessageRow[]) {
  const messages = shallowReactive(new Map(rows.map((r) => [String(r.id), r])));
  const send = vi.fn((_command: Command) => true);
  let made: { panel: ReturnType<typeof usePanel>; view: ReturnType<typeof useMessagesView> } | undefined;
  mount(
    defineComponent({
      setup() {
        const panel = usePanel();
        made = { panel, view: useMessagesView(messages, panel, send) };
        return () => h("div");
      },
    }),
  );
  if (made === undefined) throw new Error("not set up");
  return { send, ...made };
}

beforeEach(() => localStorage.clear());

describe("useMessagesView", () => {
  it("opens the Messages tab on a station from its card, the panel unfolded", () => {
    const { panel, view } = setUp();
    panel.collapsed.value = true;
    view.writeTo("OH2RDG");
    expect([view.selected.value, panel.tab.value, panel.collapsed.value]).toEqual(["OH2RDG", "messages", false]);
  });

  it("opens the Email tab, not a conversation, from the card of the email gateway", () => {
    const { panel, view } = setUp();
    view.writeTo("EMAIL-2");
    expect([view.selected.value, panel.tab.value]).toEqual([null, "email"]);
  });

  it("lists no conversation with the email gateway and counts none of its messages", () => {
    const { view } = setUp(message(1, { to_call: "EMAIL-2" }), incoming(2, "EMAIL-2"), incoming(3, "OH2RDG"));
    expect(view.list.value.map((c) => c.call)).toEqual(["OH2RDG"]);
    expect(view.unread.value).toBe(1);
  });

  it("opens the newest conversation with something new from the header, unless the open one has some", () => {
    const { view } = setUp(message(1, { to_call: "OH2XYZ" }), incoming(2, "OH2RDG"), incoming(3, "OH2PU-9"));
    view.selected.value = "OH2XYZ";
    view.openMessages();
    expect(view.selected.value).toBe("OH2PU-9");
    view.selected.value = "OH2RDG";
    view.openMessages();
    expect(view.selected.value).toBe("OH2RDG");
  });

  it("sends a message and opens its conversation; deletes a conversation and closes its thread if it was open", () => {
    const { send, view } = setUp();
    view.sendMessage("OH2RDG", "Moi");
    expect(send).toHaveBeenLastCalledWith({ cmd: "send_message", to: "OH2RDG", text: "Moi" });
    expect(view.selected.value).toBe("OH2RDG");
    view.deleteConversation("OH2XYZ");
    expect(view.selected.value).toBe("OH2RDG");
    view.deleteConversation("OH2RDG");
    expect(send).toHaveBeenLastCalledWith({ cmd: "conversation_delete", call: "OH2RDG" });
    expect(view.selected.value).toBeNull();
  });

  it("sends the same text to several stations, a command for each, and leaves the open conversation as it is", () => {
    const { send, view } = setUp();
    view.selected.value = "OH2XYZ";
    view.sendMessages(["OH2AAA", "OH2BBB", "OH2CCC"], "Net at 20:00");
    expect(send.mock.calls.map(([c]) => c)).toEqual([
      { cmd: "send_message", to: "OH2AAA", text: "Net at 20:00" },
      { cmd: "send_message", to: "OH2BBB", text: "Net at 20:00" },
      { cmd: "send_message", to: "OH2CCC", text: "Net at 20:00" },
    ]);
    expect(view.selected.value).toBe("OH2XYZ");
  });

  describe("the group compose", () => {
    it("opens the Messages tab, unfolded, on the group of calls, and leaves the open conversation", () => {
      const { panel, view } = setUp();
      panel.collapsed.value = true;
      panel.tab.value = "stations";
      view.selected.value = "OH2XYZ";
      view.openGroup(["OH2AAA", "OH2BBB", "OH2CCC"]);
      expect(view.group.value).toEqual(["OH2AAA", "OH2BBB", "OH2CCC"]);
      expect([view.selected.value, panel.tab.value, panel.collapsed.value]).toEqual([null, "messages", false]);
    });

    it("writes the calls in capitals and leaves out what is no call, the email gateway and a call that is there already", () => {
      const { view } = setUp();
      view.openGroup(["oh2aaa", "not a call", "EMAIL-2", "OH2AAA", " oh2bbb-9 "]);
      expect(view.group.value).toEqual(["OH2AAA", "OH2BBB-9"]);
    });

    it("opens nothing for a list with no call to write to, and the tab stays as it was", () => {
      const { panel, view } = setUp();
      panel.tab.value = "stations";
      view.openGroup([]);
      view.openGroup(["EMAIL-2", "not a call"]);
      expect(view.group.value).toBeNull();
      expect(panel.tab.value).toBe("stations");
    });

    it("takes the place of an open group, and gives way to a conversation that is opened", async () => {
      const { view } = setUp();
      view.openGroup(["OH2AAA", "OH2BBB"]);
      view.openGroup(["OH2CCC"]);
      expect(view.group.value).toEqual(["OH2CCC"]);
      view.writeTo("OH2RDG");
      await nextTick();
      expect(view.selected.value).toBe("OH2RDG");
      expect(view.group.value).toBeNull();
    });

    it("gives way to the conversation the mail in the header opens", async () => {
      const { view } = setUp(incoming(1, "OH2RDG"));
      view.openGroup(["OH2AAA", "OH2BBB"]);
      view.openMessages();
      await nextTick();
      expect(view.selected.value).toBe("OH2RDG");
      expect(view.group.value).toBeNull();
    });

    it("sends a message to each recipient, exactly as one by one, and opens no conversation", () => {
      const { send, view } = setUp();
      view.openGroup(["OH2AAA", "OH2BBB"]);
      view.sendMessages(["OH2AAA", "OH2BBB"], "Net at 20:00");
      expect(send.mock.calls.map(([c]) => c)).toEqual([
        { cmd: "send_message", to: "OH2AAA", text: "Net at 20:00" },
        { cmd: "send_message", to: "OH2BBB", text: "Net at 20:00" },
      ]);
      expect(view.selected.value).toBeNull();
    });
  });

  it("deletes an overheard pair both ways, and closes its thread if it was open", () => {
    const heard = (id: number, from: string, to: string) =>
      incoming(id, from, { to_call: to, state: "overheard", msg_id: null });
    const { send, view } = setUp(
      heard(1, "OH2AAA", "OH2BBB"),
      heard(2, "OH2BBB", "OH2AAA"),
      heard(3, "OH2AAA", "OH2CCC"),
      heard(4, "OH2AAA", "CQ"),
    );
    view.selected.value = "OH2AAA>OH2BBB";
    view.deleteOverheard("OH2AAA", "OH2CCC");
    expect(send.mock.calls.map(([c]) => c)).toEqual([
      { cmd: "overheard_delete", from_call: "OH2AAA", to_call: "OH2CCC" },
    ]);
    expect(view.selected.value).toBe("OH2AAA>OH2BBB");
    send.mockClear();
    view.deleteOverheard("OH2AAA", "OH2BBB");
    expect(send.mock.calls.map(([c]) => c)).toEqual([
      { cmd: "overheard_delete", from_call: "OH2AAA", to_call: "OH2BBB" },
      { cmd: "overheard_delete", from_call: "OH2BBB", to_call: "OH2AAA" },
    ]);
    expect(view.selected.value).toBeNull();
  });

  it("takes the card of an overheard pair off the map when the pair is deleted", () => {
    const { view } = setUp(incoming(1, "OH2AAA", { to_call: "OH2BBB", state: "overheard", msg_id: null }));
    view.openCard("OH2AAA>OH2BBB");
    view.deleteOverheard("OH2AAA", "OH2BBB");
    expect(ids(view)).toEqual([]);
  });

  it("leaves a CQ chat whose radio no longer sends, in the tab and on the map, and keeps the others", () => {
    const { view } = setUp();
    view.selected.value = "CQ:2";
    view.openCard("CQ:3");
    view.leaveGoneCq(["CQ:1", "CQ:2", "CQ:3"]);
    expect([view.selected.value, ids(view)]).toEqual(["CQ:2", ["CQ:3"]]);
    view.leaveGoneCq(["CQ:1"]);
    expect([view.selected.value, ids(view)]).toEqual([null, []]);
    view.selected.value = "OH2AAA";
    view.openCard("sked");
    view.leaveGoneCq([]);
    expect([view.selected.value, ids(view)]).toEqual(["OH2AAA", ["sked"]]);
  });

  it("empties a radio's CQ chat, and deletes all, leaving a chat that is open", () => {
    const { send, view } = setUp();
    view.emptyCq(2);
    expect(send).toHaveBeenLastCalledWith({ cmd: "group_delete", radio: 2 });
    view.selected.value = "CQ:2";
    view.deleteAll();
    expect(send).toHaveBeenLastCalledWith({ cmd: "messages_delete_all" });
    expect(view.selected.value).toBe("CQ:2");
    view.selected.value = "OH2AAA";
    view.deleteAll();
    expect(view.selected.value).toBeNull();
  });

  it("counts the unseen lines of the chats into the tab's count and opens the chat that has some", () => {
    const { view, panel } = setUp();
    view.addChats(() => [
      { id: "CQ:1", unread: 0 },
      { id: "CQ:2", unread: 2 },
    ]);
    view.addChats(() => [{ id: "sked", unread: 1 }]);
    expect(view.unread.value).toBe(3);
    view.openMessages();
    expect([view.selected.value, panel.tab.value]).toEqual(["CQ:2", "messages"]);
  });

  it("remembers whether the overheard messages are listed", async () => {
    const { view } = setUp();
    expect(view.showOverheard.value).toBe(false);
    view.showOverheard.value = true;
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.overheard")).toBe("on");
  });
});

describe("conversations as cards over the map", () => {
  const slots = (view: ReturnType<typeof setUp>["view"]) => view.cards.value.map((card) => `${card.slot}=${card.id}`);

  it("holds two at once, each in a slot of its own, and both are seen", () => {
    const { view } = setUp();
    view.openCard("OH2AAA");
    view.openCard("CQ:1");
    expect(slots(view)).toEqual(["0=OH2AAA", "1=CQ:1"]);
    expect([view.onCard("OH2AAA"), view.onCard("CQ:1"), view.onCard("sked")]).toEqual([true, true, false]);
  });

  it("makes a conversation one card however often it is dropped", () => {
    const { view } = setUp();
    view.openCard("OH2AAA");
    view.openCard("sked");
    view.openCard("OH2AAA");
    expect(slots(view)).toEqual(["0=OH2AAA", "1=sked"]);
  });

  it("takes off the map only the card of the conversation opened in the tab, and its slot is the next card's", async () => {
    const { view } = setUp();
    view.openCard("OH2AAA");
    view.openCard("OH2BBB");
    view.openCard("sked");
    view.selected.value = "OH2BBB";
    await nextTick();
    expect(slots(view)).toEqual(["0=OH2AAA", "2=sked"]);
    view.openCard("OH2CCC");
    expect(slots(view)).toEqual(["0=OH2AAA", "2=sked", "1=OH2CCC"]);
  });

  it("closes one card by its conversation, and all of them without one", () => {
    const { view } = setUp();
    view.openCard("OH2AAA");
    view.openCard("OH2BBB");
    expect(view.closeCard("OH2AAA")).toBe(true);
    expect(ids(view)).toEqual(["OH2BBB"]);
    expect(view.closeCard("OH2AAA")).toBe(false);
    view.openCard("sked");
    expect(view.closeCard()).toBe(true);
    expect(ids(view)).toEqual([]);
  });

  it("holds six at most: the seventh takes the place of the oldest, its slot too", () => {
    const { view } = setUp();
    for (const call of ["A1", "A2", "A3", "A4", "A5", "A6", "A7"]) view.openCard(call);
    expect(slots(view)).toEqual(["1=A2", "2=A3", "3=A4", "4=A5", "5=A6", "0=A7"]);
  });

  it("remembers them in this browser, and reads the one card stored before there could be several", async () => {
    localStorage.setItem("NeoAPRS.chatcard", "OH2AAA>OH2BBB");
    const { view } = setUp();
    expect(slots(view)).toEqual(["0=OH2AAA>OH2BBB"]);
    view.openCard("CQ:2");
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.chatcard")).toBe("0=OH2AAA>OH2BBB 1=CQ:2");
    expect(slots(setUp().view)).toEqual(["0=OH2AAA>OH2BBB", "1=CQ:2"]);
  });

  it("reads past what does not belong: a slot out of range, a conversation or a slot twice", () => {
    expect(readChatCards("0=A 9=B 1=A 0=C  2=D")).toEqual([
      { id: "A", slot: 0 },
      { id: "D", slot: 2 },
    ]);
    expect(readChatCards("")).toEqual([]);
  });
});
