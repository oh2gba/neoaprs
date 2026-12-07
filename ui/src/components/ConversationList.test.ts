import { mount } from "@vue/test-utils";
import { shown } from "@/test/shown";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ConversationList from "@/components/ConversationList.vue";
import { conversations } from "@/lib/messages";
import { NOW, incoming, message } from "@/test/fixtures";
import { cssRule } from "@/test/css";

const rows = [
  message(1, { to_call: "OH2RDG", text: "Hello Pekka", state: "acked", attempts: 2 }),
  incoming(2, "OH2RDG", { text: "Moi!" }),
  message(4, { to_call: "OH2RDG", text: "Hello?", state: "sending", attempts: 2 }),
  incoming(5, "OH2XYZ", { text: "73 de OH2XYZ" }),
];
const heard = [
  ...rows,
  message(6, { direction: "in", state: "overheard", from_call: "OH2AAA", to_call: "OH2BBB", text: "chatter" }),
];

function list(extra: Record<string, unknown> = {}) {
  return mount(ConversationList, {
    props: {
      conversations: conversations(rows, () => 0),
      selected: "OH2RDG",
      now: NOW,
      showOverheard: false,
      ...extra,
    },
  });
}

describe("ConversationList", () => {
  it("has a row for each conversation: the call, the age, the last text on one line and the unread count", () => {
    const items = list().findAll(".conv");
    expect(items.map((i) => i.find(".conv-call").text())).toEqual(["OH2XYZ", "OH2RDG"]);
    expect(items[0]?.find(".conv-age").text()).not.toBe("");
    expect(items[0]?.find(".conv-text").text()).toBe("73 de OH2XYZ");
    expect(items[0]?.find(".badge").attributes("title")).toBe("1 message not seen yet");
    expect(items[1]?.find(".conv-text").text()).toBe("You: Hello?");
    expect(items[1]?.find(".badge").exists()).toBe(true);
  });

  it("has under the conversations Show overheard with its (i), and Services with Write", () => {
    const wrapper = list();
    expect(wrapper.text()).not.toContain("New message");
    expect(wrapper.findAll(".convlist-overheard input").map((i) => i.attributes("type"))).toEqual(["checkbox"]);
    expect(wrapper.find(".convlist-overheard .info-toggle").attributes("aria-label")).toBe("What overheard means");
    expect(wrapper.find(".convlist-services").exists()).toBe(false);
  });

  it("marks the selected row, and only that one", () => {
    const wrapper = list();
    expect(wrapper.findAll(".conv").map((c) => c.classes().includes("active"))).toEqual([false, true]);
    expect(list({ selected: null }).findAll(".conv.active")).toHaveLength(0);
  });

  it("says the call of the row that was picked", async () => {
    const wrapper = list();
    await wrapper.findAll(".conv")[0]?.trigger("click");
    expect(wrapper.emitted("select")).toEqual([["OH2XYZ"]]);
  });

  it("can be walked with Tab: every row and every trash is a button", () => {
    const wrapper = list();
    const stops = wrapper.findAll("button");
    expect(stops.map((b) => b.attributes("tabindex"))).not.toContain("-1");
    expect(
      wrapper.findAll(".conv-item button").map((b) => b.classes().includes("conv") || b.classes().includes("xbtn")),
    ).toEqual([true, true, true, true]);
  });

  it("says there is no message yet", () => {
    expect(list({ conversations: [], selected: null }).find(".convs").text()).toContain("No message yet");
  });

  it("has Show overheard with an (i), and says what was ticked", async () => {
    const wrapper = list();
    expect(wrapper.find(".convlist-overheard").text()).toContain("Show overheard");
    expect(wrapper.find(".convlist-overheard .info-toggle").attributes("aria-label")).toBe("What overheard means");
    await wrapper.find<HTMLInputElement>(".convlist-overheard input").setValue(true);
    expect(wrapper.emitted("update:showOverheard")).toEqual([[true]]);
  });

  describe("deleting a conversation", () => {
    beforeEach(() => vi.useFakeTimers());
    afterEach(() => vi.useRealTimers());

    const x = (wrapper: ReturnType<typeof list>, i: number) => wrapper.findAll(".conv-item")[i]?.find(".conv-delete");

    it("has a trash at the right end of every row, outside the button that opens the row", () => {
      const wrapper = list();
      expect(wrapper.findAll(".conv-delete").map((b) => shown(b))).toEqual(["", ""]);
      expect(x(wrapper, 1)?.attributes("aria-label")).toBe("Delete the conversation with OH2RDG");
      expect(wrapper.find(".conv .conv-delete").exists()).toBe(false);
    });

    it("asks twice: the first click says sure?, the second sends the call, and neither opens the row", async () => {
      const wrapper = list();
      await x(wrapper, 1)?.trigger("click");
      expect(x(wrapper, 1)?.text()).toBe("sure?");
      expect(shown(x(wrapper, 0))).toBe("");
      expect(wrapper.emitted("deleteConversation")).toBeUndefined();
      await x(wrapper, 1)?.trigger("click");
      expect(wrapper.emitted("deleteConversation")).toEqual([["OH2RDG"]]);
      expect(shown(x(wrapper, 1))).toBe("");
      expect(wrapper.emitted("select")).toBeUndefined();
    });

    it("forgets the first click after 5 seconds, and is armed for one row at a time", async () => {
      const wrapper = list();
      await x(wrapper, 0)?.trigger("click");
      await vi.advanceTimersByTimeAsync(5100);
      expect(shown(x(wrapper, 0))).toBe("");
      await x(wrapper, 0)?.trigger("click");
      await x(wrapper, 1)?.trigger("click");
      expect(wrapper.findAll(".conv-delete").map((b) => shown(b))).toEqual(["", "sure?"]);
      expect(wrapper.emitted("deleteConversation")).toBeUndefined();
    });

    describe("an overheard pair", () => {
      const wide = () => list({ conversations: conversations(heard, () => 0, true), showOverheard: true });
      const at = (wrapper: ReturnType<typeof list>, call: string) =>
        wrapper
          .findAll(".conv-item")
          .find((item) => item.find(".conv-call").text() === call)
          ?.find(".conv-delete");

      it("has the same trash, only when the overheard rows are listed", () => {
        const wrapper = wide();
        expect(wrapper.findAll(".conv")).toHaveLength(3);
        expect(wrapper.findAll(".conv-delete")).toHaveLength(3);
        expect(at(wrapper, "OH2AAA > OH2BBB")?.attributes("aria-label")).toBe(
          "Delete the overheard messages OH2AAA > OH2BBB",
        );
        expect(
          list({ conversations: conversations(heard, () => 0, false), showOverheard: false }).findAll(".conv-delete"),
        ).toHaveLength(2);
      });

      it("asks twice and then says which pair, as two calls, and not as a conversation", async () => {
        const wrapper = wide();
        await at(wrapper, "OH2AAA > OH2BBB")?.trigger("click");
        expect(at(wrapper, "OH2AAA > OH2BBB")?.text()).toBe("sure?");
        expect(shown(at(wrapper, "OH2RDG"))).toBe("");
        expect(wrapper.emitted("deleteOverheard")).toBeUndefined();
        await at(wrapper, "OH2AAA > OH2BBB")?.trigger("click");
        expect(wrapper.emitted("deleteOverheard")).toEqual([["OH2AAA", "OH2BBB"]]);
        expect(wrapper.emitted("deleteConversation")).toBeUndefined();
        expect(wrapper.emitted("select")).toBeUndefined();
        expect(shown(at(wrapper, "OH2AAA > OH2BBB"))).toBe("");
      });

      it("forgets the first click after 5 seconds, and a conversation still sends deleteConversation", async () => {
        const wrapper = wide();
        await at(wrapper, "OH2AAA > OH2BBB")?.trigger("click");
        await vi.advanceTimersByTimeAsync(5100);
        expect(shown(at(wrapper, "OH2AAA > OH2BBB"))).toBe("");
        await at(wrapper, "OH2RDG")?.trigger("click");
        await at(wrapper, "OH2RDG")?.trigger("click");
        expect(wrapper.emitted("deleteConversation")).toEqual([["OH2RDG"]]);
        expect(wrapper.emitted("deleteOverheard")).toBeUndefined();
      });
    });
  });
});

describe("ConversationList: the chats and the foot line", () => {
  const cq = (radio: number, extra: Record<string, unknown> = {}) => ({
    id: `CQ:${radio}`,
    name: "CQ",
    radio: null,
    last: null,
    unread: 0,
    clearable: false,
    ...extra,
  });
  const sked = { id: "sked", name: "Sked", radio: null, last: null, unread: 0, clearable: false };

  it("pins the CQ chats on top, a line under the last, then the conversations; Sked in the box On the Internet", () => {
    const wrapper = list({ pinned: [cq(1, { radio: "Mobile" }), cq(3, { radio: "Mercury" })], fixed: [sked] });
    const [main, internet] = wrapper.findAll(".convlist > fieldset");
    expect(main?.findAll(".conv").map((row) => row.attributes("data-call"))).toEqual([
      "CQ:1",
      "CQ:3",
      "OH2XYZ",
      "OH2RDG",
    ]);
    expect(main?.findAll(".conv-item").map((row) => row.classes("cq-last"))).toEqual([false, true, false, false]);
    expect(internet?.find("legend").text()).toBe("On the Internet");
    expect(internet?.findAll(".conv").map((row) => row.attributes("data-call"))).toEqual(["sked"]);
    expect(wrapper.find('[data-call="CQ:3"] .conv-radio').text()).toBe("Mercury");
  });

  it("has no box On the Internet when no chat is fixed there", () => {
    const wrapper = list();
    expect(wrapper.findAll(".convlist > fieldset").map((box) => box.find("legend").text())).toEqual([
      expect.stringContaining("Messages"),
    ]);
  });

  it("has the title Messages, the tab's (i) beside it and the + at the end of the box's head", () => {
    const head = list().find(".convlist > fieldset.convbox-main > legend");
    expect([...head.element.children].map((child) => child.className.split(" ")[0])).toEqual(["", "infotip", "xbtn"]);
    expect(head.find(".boxcount").exists()).toBe(false);
    expect(cssRule(".convlist-head")).toMatch(/max-width:\s*calc\(100% - 48px\)/);
    expect(head.find("#convbox-main-title").text()).toBe("Messages");
    expect(head.find(".info-toggle").attributes("aria-label")).toBe("About messages");
    expect(head.find(".info-toggle").attributes("title")).toBeUndefined();
    expect(head.find(".convlist-add").attributes("aria-label")).toBe("New conversation");
    expect(list().find("fieldset.convbox-main").attributes("aria-labelledby")).toBe("convbox-main-title");
  });

  it("has Show overheard, Services and the foot line under the conversations, in that order", () => {
    const main = list().find("fieldset.convbox-main");
    expect([...main.element.children].map((child) => child.className.split(" ")[0])).toEqual([
      "boxhead",
      "convs",
      "convlist-overheard",
      "disclosure",
      "foot",
    ]);
  });

  describe("Services", () => {
    beforeEach(() => localStorage.clear());

    it("is folded at first and opens above its heading, which this browser remembers", async () => {
      const wrapper = list();
      const fold = wrapper.find<HTMLDetailsElement>("details.convlist-servicesfold");
      expect(fold.find("summary").text()).toBe("Services");
      expect(fold.element.open).toBe(false);
      expect(wrapper.find(".convlist-services").exists()).toBe(false);
      fold.element.open = true;
      await fold.trigger("toggle");
      expect(fold.element.open).toBe(true);
      const main = wrapper.find("fieldset.convbox-main");
      expect([...main.element.children].map((child) => child.className.split(" ")[0])).toEqual([
        "boxhead",
        "convs",
        "convlist-overheard",
        "convlist-services",
        "disclosure",
        "foot",
      ]);
      expect(wrapper.find(".convlist-services button").text()).toBe("Write");
      wrapper.unmount();
      expect(list().find<HTMLDetailsElement>("details.convlist-servicesfold").element.open).toBe(true);
    });
  });

  it("names the radio of a CQ chat in its bin's label where several radios send", () => {
    const wrapper = list({ pinned: [cq(1, { radio: "Mobile", clearable: true }), cq(2, { clearable: true })] });
    expect(wrapper.findAll(".chat-item .conv-delete").map((bin) => bin.attributes("aria-label"))).toEqual([
      "Delete the lines of Mobile: CQ",
      "Delete the lines of CQ",
    ]);
  });

  it("empties a CQ chat with its bin pressed twice; an empty one keeps the bin's room", async () => {
    const wrapper = list({ pinned: [cq(1, { clearable: true }), cq(2)] });
    const bins = wrapper.findAll(".chat-item .conv-delete");
    expect(bins[1]?.classes()).toContain("conv-delete-off");
    await bins[0]?.trigger("click");
    expect(wrapper.emitted("clearChat")).toBeUndefined();
    await bins[0]?.trigger("click");
    expect(wrapper.emitted("clearChat")).toEqual([["CQ:1"]]);
  });

  it("has Delete all at the foot, which asks once more before it deletes", async () => {
    const wrapper = list({ fixed: [sked] });
    expect(wrapper.find(".convs-foot .footcount").exists()).toBe(false);
    const button = wrapper.find(".convs-foot .deleteall");
    expect(button.text()).toContain("Delete all");
    await button.trigger("click");
    expect(button.classes()).toContain("danger");
    expect(wrapper.emitted("deleteAll")).toBeUndefined();
    await button.trigger("click");
    expect(wrapper.emitted("deleteAll")).toEqual([[]]);
  });

  it("offers Delete all only while there is something to delete, a CQ line too", () => {
    const empty = list({ conversations: [], pinned: [cq(1)], fixed: [sked] });
    expect(empty.find(".convs-foot .deleteall").attributes("disabled")).toBeDefined();
    const lines = list({ conversations: [], pinned: [cq(1, { clearable: true })] });
    expect(lines.find(".convs-foot .deleteall").attributes("disabled")).toBeUndefined();
    const hidden = list({ conversations: [], overheardHidden: true });
    expect(hidden.find(".convs-foot .deleteall").attributes("disabled")).toBeUndefined();
  });
});

describe("a card from the keyboard", () => {
  it("is made by Ctrl+Enter or a Ctrl+click on a row where cards may be made, and a plain one opens the row", async () => {
    const sked = { id: "sked", name: "Sked", radio: null, last: null, unread: 0, clearable: false };
    const wrapper = list({ cards: true, fixed: [sked] });
    const row = wrapper.find('.conv[data-call="OH2XYZ"]');
    await row.trigger("keydown", { key: "Enter", ctrlKey: true });
    await wrapper.find(`.chatrow[data-call="${sked.id}"]`).trigger("click", { metaKey: true });
    await row.trigger("click");
    expect(wrapper.emitted("toCard")).toEqual([["OH2XYZ"], [sked.id]]);
    expect(wrapper.emitted("select")).toEqual([["OH2XYZ"]]);
  });

  it("is not made where cards may not be made (a phone): Ctrl+click opens the row", async () => {
    const wrapper = list();
    await wrapper.find('.conv[data-call="OH2XYZ"]').trigger("keydown", { key: "Enter", ctrlKey: true });
    await wrapper.find('.conv[data-call="OH2XYZ"]').trigger("click", { ctrlKey: true });
    expect(wrapper.emitted("toCard")).toBeUndefined();
    expect(wrapper.emitted("select")).toEqual([["OH2XYZ"]]);
  });
});
