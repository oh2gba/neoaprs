import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import NeoBox from "@/components/NeoBox.vue";
import type { NeoLineRow, NeoState } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";

const user = (id: number, state: NeoLineRow["state"], text = "How do I set my call?"): NeoLineRow => ({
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
  text: "Settings, My station.\nThen Save.",
  by: "",
  code: "",
  state: "done",
  ...over,
});
const state = (lines: NeoLineRow[], over: Partial<NeoState> = {}): NeoState => ({
  state: "ok",
  can_say: true,
  lines,
  ...over,
});

let daemon: FakeDaemon;
beforeEach(() => {
  localStorage.clear();
  daemon = fakeDaemon({ neoState: state([]) });
});
const box = () => mount(NeoBox, { global: withDaemon(daemon), attachTo: document.body });
const field = (wrapper: ReturnType<typeof box>) => wrapper.get<HTMLInputElement>("#neo-text");

describe("NeoBox", () => {
  it("opens with the page's own first line and its examples, before any line of the server", () => {
    const wrapper = box();
    expect(wrapper.find(".convo-title").text()).toBe("Neo");
    expect(wrapper.find(".convo-what").text()).toBe("Questions and feedback, shared with the developer");
    const first = wrapper.get(".neo-first");
    expect(first.find(".bubble-text").text()).toBe("Leave your questions and feedback here. For example:");
    expect(first.findAll(".neo-examples li")).toHaveLength(3);
  });

  it("shows the user's lines at the right with their state in one cell, and Neo's at the left as text", async () => {
    const wrapper = box();
    await tell(daemon, {
      neoState: state([
        user(1, "done", "First"),
        neo(2, { text: "<b>bold</b>" }),
        user(3, "working"),
        user(-1, "sent", "Later"),
      ]),
    });
    const bubbles = wrapper.findAll(".bubble:not(.neo-first)");
    expect(bubbles.map((b) => b.classes().includes("out"))).toEqual([true, false, true, true]);
    expect(bubbles[1]?.find(".bubble-text").text()).toBe("<b>bold</b>");
    expect(bubbles[1]?.find("b").exists()).toBe(false);
    const faces = (n: number) => bubbles[n].findAll(".msg-state > span").map((s) => s.text());
    const on = (n: number) => bubbles[n].findAll(".msg-state > span:not(.twowords-off)").map((s) => s.text());
    expect(faces(2)).toEqual(["Sent", "Queued", "Working"]);
    expect(on(2)).toEqual(["Working"]);
    expect(on(3)).toEqual(["Sent"]);
    expect(faces(0)).toEqual(["Sent", "Queued", "Working"]);
    expect(on(0)).toEqual([]);
    expect(bubbles[1]?.find(".msg-state").exists()).toBe(false);
  });

  it("names who wrote each line at the left: Neo, or the project's owner over one he wrote himself", async () => {
    const wrapper = box();
    await tell(daemon, {
      neoState: state([user(1, "done"), neo(2), neo(3, { text: "I will look at it tonight.", by: "OH2GBA" })]),
    });
    const bubbles = wrapper.findAll(".bubble.in:not(.neo-first)");
    expect(bubbles.map((b) => b.find(".bubble-from").text())).toEqual(["Neo", "OH2GBA"]);
    expect(wrapper.find(".bubble.neo-first .bubble-from").text()).toBe("Neo");
    expect(wrapper.find(".bubble.out .bubble-from").exists()).toBe(false);
    expect(bubbles[1]?.find(".neo-text").text()).toBe("I will look at it tonight.");
  });

  it("shows a line of an older daemon, which has no by, as Neo's", async () => {
    const wrapper = box();
    const { by: _, ...old } = neo(1);
    await tell(daemon, { neoState: state([old as NeoLineRow]) });
    expect(wrapper.find(".bubble.in:not(.neo-first) .bubble-from").text()).toBe("Neo");
  });

  it("copies a line's text by a right-click, and the owner's call of one he wrote", async () => {
    const wrapper = box();
    await tell(daemon, { neoState: state([user(1, "done"), neo(2, { text: "Noted.", by: "OH2GBA" })]) });
    await wrapper.find(".bubble.out").trigger("contextmenu");
    expect(wrapper.findAll('[role="menuitem"]')).toHaveLength(1);
    await wrapper.find(".bubble.in:not(.neo-first)").trigger("contextmenu");
    expect(wrapper.findAll('[role="menuitem"]')).toHaveLength(2);
  });

  it("says a fixed line of Neo in the page's words", async () => {
    const wrapper = box();
    await tell(daemon, {
      neoState: state([neo(1, { text: "", code: "received" }), neo(2, { text: "", code: "update" })]),
    });
    expect(wrapper.findAll(".bubble.in .neo-text").map((p) => p.text())).toEqual([
      "Thank you, received.",
      "Please update NeoAPRS to the latest version first, then ask again.",
    ]);
  });

  it("says in a line of ours that the day's lines are used up, and keeps the typed text", async () => {
    const wrapper = box();
    await field(wrapper).setValue("One more");
    await wrapper.get("form").trigger("submit");
    await tell(daemon, {
      lastError: { cmd: "neo_say", key: null, code: "neo.day", params: {}, text: "", id: null, n: 1 },
    });
    expect(wrapper.get(".bubble.in.neo-day .bubble-text").text()).toBe("That is all for today. Write again tomorrow.");
    expect(field(wrapper).element.value).toBe("One more");
  });

  it("says in a line of Neo that the chat is locked to an earlier installation, with the field off", async () => {
    const wrapper = box();
    expect(wrapper.find(".bubble.in.neo-day").exists()).toBe(false);
    await tell(daemon, { neoState: state([user(1, "sent")], { state: "key", can_say: false }) });
    expect(wrapper.get(".bubble.in.neo-day .bubble-text").text()).toBe(
      "This chat is locked to an earlier installation. Write to neo@oh2gba.eu to unlock it.",
    );
    expect(field(wrapper).element.disabled).toBe(true);
  });

  it("sends the typed line on Send", async () => {
    const wrapper = box();
    await field(wrapper).setValue("Where is the log?");
    await wrapper.get("form").trigger("submit");
    expect(daemon.send).toHaveBeenCalledWith(
      expect.objectContaining({ cmd: "neo_say", text: "Where is the log?", lang: "en" }),
    );
  });

  it("has the field off, and no error, while a line cannot be said", async () => {
    const wrapper = box();
    await tell(daemon, { neoState: state([], { state: "off", can_say: false }) });
    expect(field(wrapper).element.disabled).toBe(true);
    expect(wrapper.get<HTMLButtonElement>("button[type='submit']").element.disabled).toBe(true);
    expect(wrapper.find(".neo-first").exists()).toBe(true);
    expect(wrapper.find(".field-error").exists()).toBe(false);
  });

  it("carries the id Help & feedback flashes on its name where the list is not beside it, else the row does", () => {
    expect(box().find(".convo-title").attributes("id")).toBeUndefined();
    const narrow = mount(NeoBox, { props: { narrow: true }, global: withDaemon(daemon) });
    expect(narrow.get(".convo-title").attributes("id")).toBe("neo-name");
  });

  it("says in its (i), with the travelling picture, who answers and what goes with a line", async () => {
    const wrapper = box();
    expect(wrapper.findAll(".convo-head .infotip")).toHaveLength(1);
    const tip = wrapper.find(".convo-head .explaininfo button");
    expect(tip.attributes("aria-label")).toBe("About Neo");
    expect(tip.attributes("title")).toBeUndefined();
    await tip.trigger("click");
    const shown = document.querySelector("[role='dialog']") as HTMLElement;
    expect(shown.querySelector("h2, h3")?.textContent).toBe("Who answers here");
    expect(shown.querySelector("svg.explainpic")?.getAttribute("data-scene")).toBe("messages.neo");
    expect([...shown.querySelectorAll("p")].map((p) => p.textContent)).toEqual([
      "Your line goes to neo.oh2gba.eu with your settings and position, your logs and the packets heard lately. An AI answers from the manual and source.",
      "OH2GBA reads every line. When he answers himself, his call is on the line and Neo keeps quiet.",
    ]);
    wrapper.unmount();
  });

  it("shows nothing of a server that cannot be reached: the line stays Sent", async () => {
    const wrapper = box();
    await tell(daemon, { neoState: state([user(-1, "sent")], { state: "offline" }) });
    expect(wrapper.find(".convo-head").text()).toBe(
      "NeoiQuestions and feedback, shared with the developerDownload logsCollecting…",
    );
    expect(wrapper.find(".downloadlogs-said").text()).toBe("");
    expect(wrapper.findAll(".msg-state > span:not(.twowords-off)").map((s) => s.text())).toEqual(["Sent"]);
  });
});
