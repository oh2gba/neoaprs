import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import { defineComponent, h, nextTick, ref, shallowReactive } from "vue";
import { cqLines, useCqChats, type CqRadio } from "@/composables/useCqChats";
import type { MessageRow } from "@/protocol/protocol";
import { incoming, message } from "@/test/fixtures";

const heard = (id: number, from: string, to: string, radio: number | null) =>
  incoming(id, from, { to_call: to, state: "overheard", msg_id: null, text: `line ${id}`, radio_id: radio });
const ours = (id: number, radio: number) =>
  message(id, { to_call: "CQ", msg_id: null, state: "unconfirmed", text: `ours ${id}`, radio_id: radio });

function setUp(rows: MessageRow[], radios: CqRadio[]) {
  const messages = shallowReactive(new Map(rows.map((r) => [String(r.id), r])));
  const open = ref<string | null>(null);
  const given = ref(radios);
  let chats: ReturnType<typeof useCqChats> | undefined;
  mount(
    defineComponent({
      setup() {
        chats = useCqChats(messages, given, (id) => open.value === id);
        return () => h("div");
      },
    }),
  );
  if (chats === undefined) throw new Error("not set up");
  return { chats, open, messages, given };
}

beforeEach(() => localStorage.clear());

describe("the CQ chat of each radio that can send", () => {
  it("holds the lines to CQ, ALL and QST heard or sent on that radio, oldest first, and no other", () => {
    const rows = [
      heard(5, "OH2AAA", "QST", 1),
      ours(3, 1),
      heard(4, "OH2BBB", "CQ", 2),
      heard(6, "OH2CCC", "OH2DDD", 1),
      heard(7, "OH2CCC", "ALL", null),
    ];
    expect(cqLines(rows, 1)).toEqual([
      { id: 3, at: rows[1]?.at, call: "OH2GBA", text: "ours 3", ours: true },
      { id: 5, at: rows[0]?.at, call: "OH2AAA", text: "line 5", ours: false },
    ]);
    expect(cqLines(rows, 2).map((l) => l.id)).toEqual([4]);
  });

  it("is one row per radio, named CQ, with the radio's name only where several radios send", () => {
    const one = setUp([heard(5, "OH2AAA", "CQ", 1)], [{ id: 1, name: "Mobile" }]);
    const [entry] = one.chats.entries.value;
    expect([entry?.id, entry?.name, entry?.radio, entry?.last?.text, entry?.unread, entry?.clearable]).toEqual([
      "CQ:1",
      "CQ",
      null,
      "OH2AAA: line 5",
      1,
      true,
    ]);
    const two = setUp(
      [],
      [
        { id: 1, name: "Mobile" },
        { id: 3, name: "Mercury" },
      ],
    );
    expect(two.chats.entries.value.map((e) => [e.id, e.radio, e.last, e.clearable])).toEqual([
      ["CQ:1", "Mobile", null, false],
      ["CQ:3", "Mercury", null, false],
    ]);
  });

  it("counts the lines of others as unseen until the chat is in front, never ours", async () => {
    const { chats, open, messages } = setUp([heard(5, "OH2AAA", "CQ", 1), ours(6, 1)], [{ id: 1, name: "Mobile" }]);
    expect(chats.unread.value).toBe(1);
    open.value = "CQ:1";
    await nextTick();
    expect(chats.unread.value).toBe(0);
    open.value = null;
    messages.set("7", heard(7, "OH2BBB", "ALL", 1));
    await nextTick();
    expect(chats.unread.value).toBe(1);
    expect(localStorage.getItem("NeoAPRS.read.CQ:1")).toBe("5");
  });
});
