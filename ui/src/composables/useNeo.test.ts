import { beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, nextTick, ref } from "vue";
import { useNeo } from "@/composables/useNeo";
import type { NeoLineRow, NeoState } from "@/protocol/protocol";
import { fakeDaemon, tell, type FakeDaemon } from "@/test/context";

const user = (id: number, text = "How do I set my call?", state: NeoLineRow["state"] = "queued"): NeoLineRow => ({
  id,
  at: "2026-12-06T12:00:00Z",
  sender: "user",
  text,
  by: "",
  code: "",
  state,
});
const neo = (id: number, over: Partial<NeoLineRow> = {}): NeoLineRow => ({
  id,
  at: "2026-12-06T12:01:00Z",
  sender: "neo",
  text: "Settings, My station.",
  by: "",
  code: "",
  state: "done",
  ...over,
});
const state = (lines: NeoLineRow[], can_say = true): NeoState => ({ state: "ok", can_say, lines });

let daemon: FakeDaemon;
let model: ReturnType<typeof useNeo>;
const viewing = ref(false);
const announce = vi.fn();

beforeEach(() => {
  localStorage.clear();
  viewing.value = false;
  announce.mockClear();
  daemon = fakeDaemon({ neoState: state([]) });
  model = effectScope().run(() => useNeo(daemon, viewing, () => ({ build: "b1" }), announce))!;
});

describe("useNeo", () => {
  it("says the line with the page's language and facts, and clears the box once the topic has it", async () => {
    model.draft.value = "  How do I   set my call? ";
    expect(model.say()).toBe(true);
    expect(daemon.send).toHaveBeenLastCalledWith({
      cmd: "neo_say",
      text: "  How do I   set my call? ",
      lang: "en",
      page: { build: "b1" },
    });
    expect(model.busy.value).toBe(true);
    expect(model.say()).toBe(false);
    await tell(daemon, { neoState: state([user(-1, "How do I set my call?", "sent")]) });
    expect(model.draft.value).toBe("");
    expect(model.busy.value).toBe(false);
  });

  it("keeps the text after a refusal and when the socket closes", async () => {
    model.draft.value = "Hello";
    model.say();
    await tell(daemon, {
      lastError: { cmd: "neo_say", key: null, code: "neo.day", params: {}, text: "", id: null, n: 1 },
    });
    expect(model.draft.value).toBe("Hello");
    expect(model.busy.value).toBe(false);
    model.say();
    await tell(daemon, { connection: "closed" });
    expect(model.busy.value).toBe(false);
    expect(model.draft.value).toBe("Hello");
  });

  it("has a line of ours past the day's lines, until a line is taken again", async () => {
    model.draft.value = "Hello";
    model.say();
    await tell(daemon, {
      lastError: { cmd: "neo_say", key: null, code: "neo.day", params: {}, text: "", id: null, n: 1 },
    });
    expect(model.full.value).toBe(true);
    model.say();
    await tell(daemon, { neoState: state([user(-1, "Hello", "sent")]) });
    expect(model.full.value).toBe(false);
  });

  it("says nothing that is empty, or while a line cannot be said", async () => {
    model.draft.value = "   ";
    expect(model.say()).toBe(false);
    await tell(daemon, { neoState: state([], false) });
    model.draft.value = "Hello";
    expect(model.say()).toBe(false);
    expect(daemon.send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "neo_say" }));
  });

  it("counts Neo's lines not seen until the conversation is in front, which asks the daemon to read it", async () => {
    await tell(daemon, { neoState: state([user(1, "Hi", "done"), neo(2), neo(3, { text: "", code: "received" })]) });
    expect(model.unread.value).toBe(2);
    viewing.value = true;
    await nextTick();
    expect(model.unread.value).toBe(0);
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "neo_look" });
    expect(localStorage.getItem("NeoAPRS.neoseen")).toBe("3");
    viewing.value = false;
    await tell(daemon, { neoState: state([user(1, "Hi", "done"), neo(2), neo(3), neo(4)]) });
    expect(model.unread.value).toBe(1);
  });

  it("counts the lines of the first read as seen in a browser with no mark kept", async () => {
    localStorage.clear();
    await tell(daemon, { neoState: { state: "connecting", can_say: true, lines: [] } });
    model = effectScope().run(() => useNeo(daemon, viewing, () => ({})))!;
    await tell(daemon, { neoState: state([user(1, "Hi", "done"), neo(2), neo(3)]) });
    expect(model.unread.value).toBe(0);
    expect(localStorage.getItem("NeoAPRS.neoseen")).toBe("3");
    await tell(daemon, { neoState: state([user(1, "Hi", "done"), neo(2), neo(3), neo(4)]) });
    expect(model.unread.value).toBe(1);
  });

  it("lowers the stored mark when the server's ids started again", async () => {
    localStorage.setItem("NeoAPRS.neoseen", "40");
    await tell(daemon, { neoState: { state: "connecting", can_say: true, lines: [] } });
    model = effectScope().run(() => useNeo(daemon, viewing, () => ({})))!;
    await tell(daemon, { neoState: { state: "offline", can_say: true, lines: [] } });
    expect(localStorage.getItem("NeoAPRS.neoseen")).toBe("40");
    await tell(daemon, { neoState: state([neo(1)]) });
    await tell(daemon, { neoState: state([neo(1), neo(2)]) });
    expect(model.unread.value).toBe(1);
  });

  it("tells of a reply that comes while the conversation is not in view, and not of one that is read", async () => {
    await tell(daemon, { neoState: state([user(1, "Hi", "sent"), neo(2)]) });
    expect(announce).toHaveBeenCalledExactlyOnceWith("Settings, My station.");
    viewing.value = true;
    await tell(daemon, { neoState: state([user(1, "Hi", "sent"), neo(2), neo(3, { text: "Seen." })]) });
    expect(announce).toHaveBeenCalledTimes(1);
  });
});
