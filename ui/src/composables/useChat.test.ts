import { beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, ref } from "vue";
import { useChat } from "@/composables/useChat";
import type { ChatFreshMessage, ChatLineRow } from "@/protocol/protocol";
import { fakeDaemon, tell, type FakeDaemon } from "@/test/context";

const line = (id: number, over: Partial<ChatLineRow> = {}): ChatLineRow => ({
  id,
  at: "2026-10-21T12:00:00Z",
  call: "OH2XYZ",
  text: `line ${id}`,
  ours: false,
  ...over,
});
const table = (...rows: ChatLineRow[]): ReadonlyMap<string, ChatLineRow> => new Map(rows.map((r) => [String(r.id), r]));
const fresh: ChatFreshMessage = { type: "chat_fresh", count: 1, id: 2, call: "OH3ABC", text: "hi" };

let daemon: FakeDaemon;
let announce: ReturnType<typeof vi.fn<(fresh: ChatFreshMessage) => void>>;
let chat: ReturnType<typeof useChat>;
const viewing = ref(false);

beforeEach(() => {
  localStorage.clear();
  viewing.value = false;
  daemon = fakeDaemon({ chatState: { state: "ok" } });
  announce = vi.fn<(fresh: ChatFreshMessage) => void>();
  chat = effectScope().run(() => useChat(daemon, viewing, announce))!;
});

describe("useChat", () => {
  it("lowers the stored mark when the server's ids started again, so new lines count", async () => {
    localStorage.setItem("NeoAPRS.chatseen", "500");
    chat = effectScope().run(() => useChat(daemon, viewing, announce))!;
    await tell(daemon, { chatLines: table(line(1), line(2)) });
    expect(localStorage.getItem("NeoAPRS.chatseen")).toBe("2");
    await tell(daemon, { chatLines: table(line(1), line(2), line(3)) });
    expect(chat.unread.value).toBe(1);
  });

  it("clears the draft only when the line said comes back as a newer line of ours", async () => {
    await tell(daemon, { chatLines: table(line(1, { text: "73", ours: true })) });
    chat.draft.value = "73";
    expect(chat.say()).toBe(true);
    await tell(daemon, { chatLines: table(line(1, { text: "73", ours: true }), line(2, { call: "OH3ABC" })) });
    expect(chat.draft.value).toBe("73");
    expect(chat.busy.value).toBe(true);
    await tell(daemon, {
      lastError: { cmd: "chat_say", key: null, code: "chat.rate", params: {}, text: "", id: null, n: 1 },
    });
    expect(chat.draft.value).toBe("73");
    expect(chat.say()).toBe(true);
    await tell(daemon, { chatLines: table(line(1, { text: "73", ours: true }), line(3, { text: "7 3", ours: true })) });
    expect(chat.draft.value).toBe("");
    expect(chat.busy.value).toBe(false);
  });

  it("settles a line answered after Send was offered again once: the late line clears the box, the text is not sent twice", async () => {
    vi.useFakeTimers();
    try {
      chat = effectScope().run(() => useChat(daemon, viewing, announce))!;
      await tell(daemon, { chatLines: table(line(1)) });
      chat.draft.value = "slow";
      expect(chat.say()).toBe(true);
      vi.advanceTimersByTime(20_000);
      expect(chat.busy.value).toBe(true);
      expect(chat.say()).toBe(false);
      expect(vi.mocked(daemon.send).mock.calls.filter(([c]) => c.cmd === "chat_say")).toHaveLength(1);
      chat.draft.value = "slow, really";
      expect(chat.busy.value).toBe(false);
      chat.draft.value = "slow";
      await tell(daemon, { chatLines: table(line(1), line(2, { text: "slow", ours: true })) });
      expect(chat.draft.value).toBe("");
      expect(chat.busy.value).toBe(false);
    } finally {
      vi.useRealTimers();
    }
  });

  it("rings for a new line of others only while the HF tests tab is not in front", async () => {
    await tell(daemon, { chatFresh: fresh });
    expect(announce).toHaveBeenCalledTimes(1);
    viewing.value = true;
    await tell(daemon, { chatFresh: { ...fresh, text: "again" } });
    expect(announce).toHaveBeenCalledTimes(1);
  });
});
