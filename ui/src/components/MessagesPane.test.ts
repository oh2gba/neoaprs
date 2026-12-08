import { flushPromises, mount } from "@vue/test-utils";
import { shallowReactive } from "vue";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import MessagesPane from "@/components/MessagesPane.vue";
import { useStationPrefs } from "@/composables/useStationPrefs";
import { MESSAGES_WIDE } from "@/lib/layout";
import { conversations } from "@/lib/messages";
import type { StationPref } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";
import {
  attemptRow,
  configValues,
  heardBy,
  incoming,
  message,
  radioRow,
  radiosTopic,
  station,
  table,
} from "@/test/fixtures";
import { stubWidth } from "@/test/width";
import { cssRule } from "@/test/css";

const rows = [
  message(1, { to_call: "OH2RDG", text: "Hello Pekka", state: "acked", attempts: 2 }),
  incoming(2, "OH2RDG", { text: "Moi!" }),
  message(3, { to_call: "OH2RDG", text: "Where are you?", state: "failed", attempts: 6 }),
  message(4, { to_call: "OH2RDG", text: "Hello?", state: "sending", attempts: 2, radio_id: 1 }),
  incoming(5, "OH2XYZ", { text: "73 de OH2XYZ" }),
];

const WIDE = MESSAGES_WIDE + 120;
const NARROW = MESSAGES_WIDE - 120;

let width: ReturnType<typeof stubWidth>;
beforeEach(() => (width = stubWidth(WIDE)));
afterEach(() => {
  width.restore();
  document.body.innerHTML = "";
});

/** The page's context of the pane just made: what it sent, and what the page tells it later. */
let daemon: FakeDaemon;
const sent = (cmd: string) =>
  daemon.send.mock.calls.map(([command]) => command).filter((command) => command.cmd === cmd);

/** The tab, as wide as the test says, with the conversation with OH2RDG open. The page's part of
 * it is given as `paths`, `rfOnly`, `heardPaths`, `heardDirect` and `connected`. */
async function pane({
  paths = new Map<string, string>(),
  rfOnly = new Set<string>(),
  heardPaths,
  heardDirect,
  connected = true,
  ...extra
}: Record<string, unknown> = {}) {
  const props = {
    conversations: conversations(rows, () => 0),
    selected: "OH2RDG",
    thread: rows.filter((r) => r.to_call === "OH2RDG" || r.from_call === "OH2RDG"),
    showOverheard: false,
    ...extra,
  };
  const book = new Map<string, StationPref>();
  for (const [call, path] of paths as Map<string, string>) book.set(call, { path, rf_only: [], alert: null });
  for (const call of rfOnly as Set<string>)
    book.set(call, { path: book.get(call)?.path ?? null, rf_only: [1], alert: null });
  daemon = fakeDaemon({ connected: connected as boolean, fallbackPath: "WIDE1-1,WIDE2-1" });
  daemon.prefs = useStationPrefs(shallowReactive(book), daemon.send);
  if (heardPaths !== undefined) daemon.heardPaths.value = heardPaths as Map<string, string | null>;
  if (heardDirect !== undefined) daemon.heardDirect.value = heardDirect as Set<string>;
  const wrapper = mount(MessagesPane, { props, global: withDaemon(daemon), attachTo: document.body });
  await flushPromises();
  return wrapper;
}

describe("MessagesPane, wide", () => {
  it("has the (i) of the tab beside the title of the box Messages, which says what a message is and where one starts", async () => {
    const wrapper = await pane();
    expect(wrapper.find(".tab-help").exists()).toBe(false);
    const head = wrapper.find(".convlist > fieldset.convbox-main > legend");
    expect(head.find("#convbox-main-title").text()).toBe("Messages");
    await head.find(".info-toggle").trigger("click");
    expect(head.find(".info-text").text()).toContain(
      "A message is a short text to one station, which acknowledges it.",
    );
    expect(head.find(".info-text").text()).toContain("Message on a station's card");
    wrapper.unmount();
  });

  it("has Sked and Neo in the second box, On the Internet", async () => {
    const wrapper = await pane();
    const boxes = wrapper.findAll(".convlist > fieldset");
    expect(
      boxes.map((box) => box.find("legend").element.firstElementChild?.textContent ?? box.find("legend").text()),
    ).toEqual(["Messages", "On the Internet"]);
    expect(boxes[1]?.findAll(".conv").map((row) => row.find(".conv-call").text())).toEqual(["Sked", "Neo"]);
    expect(boxes[0]?.findAll(".conv").map((row) => row.attributes("data-call"))).not.toContain("sked");
    wrapper.unmount();
  });

  it("lists the conversations with the count of unread messages and the newest text", async () => {
    const items = (await pane()).findAll(".conv:not(.chatrow)");
    expect(items.map((i) => i.find(".conv-call").text())).toEqual(["OH2XYZ", "OH2RDG"]);
    expect(items[0]?.find(".badge").text()).toBe("1");
    expect(items[0]?.text()).toContain("73 de OH2XYZ");
    expect(items[1]?.text()).toContain("You: Hello?");
    expect(items[1]?.classes()).toContain("active");
  });

  it("has the list at the left and the open conversation at the right, side by side", async () => {
    const wrapper = await pane();
    expect(wrapper.classes()).toContain("wide");
    expect(wrapper.find(".convlist").exists()).toBe(true);
    expect(wrapper.find(".convo").exists()).toBe(true);
    expect(wrapper.find(".convo-back").exists()).toBe(false);
    expect(Array.from((wrapper.element as HTMLElement).children).map((c) => c.className.split(" ")[0])).toEqual([
      "convlist",
      "convo",
    ]);
  });

  it("is wide from MESSAGES_WIDE on, by the width of the tab", async () => {
    width.set(MESSAGES_WIDE);
    expect((await pane()).classes()).toContain("wide");
    width.set(MESSAGES_WIDE - 1);
    expect((await pane()).classes()).toContain("narrow");
  });

  it("highlights the open conversation in the list as the selected one", async () => {
    const wrapper = await pane();
    expect(wrapper.findAll(".conv-item:not(.chat-item)").map((i) => i.classes().includes("open"))).toEqual([
      false,
      true,
    ]);
    expect(wrapper.findAll(".conv:not(.chatrow)").map((c) => c.attributes("aria-current"))).toEqual(["false", "true"]);
    await wrapper.setProps({ selected: "OH2XYZ" });
    expect(wrapper.findAll(".conv:not(.chatrow)").map((c) => c.classes().includes("active"))).toEqual([true, false]);
  });

  it("highlights a conversation with something not seen unless it is the open one", async () => {
    const wrapper = await pane();
    expect(wrapper.findAll(".conv:not(.chatrow)").map((c) => c.classes().includes("fresh"))).toEqual([true, false]);
    await wrapper.setProps({ selected: "OH2XYZ" });
    expect(wrapper.findAll(".conv:not(.chatrow)").map((c) => c.classes().includes("fresh"))).toEqual([false, true]);
  });

  it("says a conversation was picked, also the one that is open (no toggle: the right side keeps showing it)", async () => {
    const wrapper = await pane();
    await wrapper.findAll(".conv:not(.chatrow)")[0]?.trigger("click");
    await wrapper.findAll(".conv:not(.chatrow)")[1]?.trigger("click");
    expect(wrapper.emitted("select")).toEqual([["OH2XYZ"], ["OH2RDG"]]);
  });

  it("shows a quiet empty state that points to a station's Message button while no conversation is open, and has no New message anywhere", async () => {
    const wrapper = await pane({ selected: null, thread: [] });
    expect(wrapper.find(".convo").exists()).toBe(false);
    expect(wrapper.find(".convo-empty").text()).toBe("Choose a conversation, or a station's Message button");
    expect(wrapper.find(".convo-empty button").exists()).toBe(false);
    expect(wrapper.find(".new-message").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("New message");
    expect(wrapper.findAll(".conv:not(.chatrow)")).toHaveLength(2);
  });

  it("explains what overheard means in an (i)", async () => {
    const wrapper = await pane();
    expect(wrapper.find(".convlist-overheard .info-toggle").attributes("aria-label")).toBe("What overheard means");
  });

  it("lists the overheard pairs only when asked, and has nothing to reply with: the bubbles and the header only", async () => {
    const heard = [
      ...rows,
      message(6, {
        direction: "in",
        state: "overheard",
        from_call: "OH2AAA",
        to_call: "OH2BBB",
        text: "chatter",
        attempts: 0,
      }),
    ];
    const wrapper = await pane({ conversations: conversations(heard, () => 0, true), showOverheard: true });
    expect(wrapper.findAll(".conv:not(.chatrow)").map((c) => c.find(".conv-call").text())).toContain("OH2AAA > OH2BBB");
    expect(wrapper.find(".conv.heard .badge").exists()).toBe(false);
    await wrapper.find<HTMLInputElement>(".convlist-overheard input").setValue(false);
    expect(wrapper.emitted("update:showOverheard")).toEqual([[false]]);
    await wrapper.setProps({ selected: "OH2AAA>OH2BBB", thread: [heard[5]] });
    expect(wrapper.find(".convo-head").text()).toBe("Overheard: OH2AAA > OH2BBB");
    expect(wrapper.find(".route-button").exists()).toBe(false);
    expect(wrapper.find(".bubble").text()).toContain("chatter");
    expect(wrapper.find(".compose").exists()).toBe(false);
    expect(wrapper.find("form").exists()).toBe(false);
    expect(wrapper.find("#msg-text").exists()).toBe(false);
    expect(wrapper.find("#msg-to").exists()).toBe(false);
    expect(wrapper.find(".convo .btn.primary").exists()).toBe(false);
    expect([...wrapper.find(".convo").element.children].map((c) => c.className.split(" ")[0])).toEqual([
      "convo-head",
      "bubbles",
    ]);
  });

  it("has no To and no Stations in the box of a conversation: the conversation is the station", async () => {
    const wrapper = await pane();
    expect(wrapper.find("#msg-to").exists()).toBe(false);
    expect(wrapper.find(".compose").text()).not.toContain("Stations");
    expect(wrapper.find(".picker").exists()).toBe(false);
    expect(wrapper.find(".compose input").attributes("placeholder")).toBe("Message");
  });

  it("keeps the text being written in its own conversation: another one has its own box", async () => {
    const wrapper = await pane();
    const box = () => wrapper.find<HTMLInputElement>("#msg-text").element;
    await wrapper.find("#msg-text").setValue("half a message");
    await wrapper.setProps({ selected: "OH2XYZ" });
    expect(box().value).toBe("");
    await wrapper.find("#msg-text").setValue("73");
    await wrapper.setProps({ selected: "OH2RDG" });
    expect(box().value).toBe("half a message");
    await wrapper.setProps({ selected: "OH2XYZ" });
    expect(box().value).toBe("73");
  });
});

describe("MessagesPane, the route in the header", () => {
  const routeBox = (wrapper: Awaited<ReturnType<typeof pane>>) => wrapper.find(".convo-head .route-box");

  it("is a small Path button in the header bar, above the thread and not a block in it, closed until pressed", async () => {
    const wrapper = await pane();
    const head = wrapper.find(".convo-head");
    expect(head.find(".route-button").text()).toBe("Path");
    expect(head.find(".route-button").attributes("aria-expanded")).toBe("false");
    expect(routeBox(wrapper).exists()).toBe(false);
    await head.find(".route-button").trigger("click");
    expect(routeBox(wrapper).find(".pathbox").exists()).toBe(true);
    expect(head.find(".route-button").attributes("aria-expanded")).toBe("true");
    expect(wrapper.find(".bubbles .pathbox").exists()).toBe(false);
  });

  it("has a dot on the button when the station has a path of its own, or is RF only, and none otherwise", async () => {
    const dot = async (extra: Record<string, unknown>) => (await pane(extra)).find(".route-dot").exists();
    expect(await dot({})).toBe(false);
    expect(await dot({ paths: new Map([["OH2RDG", "OH2RCH-2"]]) })).toBe(true);
    expect(await dot({ rfOnly: new Set(["OH2RDG"]) })).toBe(true);
    expect(await dot({ paths: new Map([["OH2XYZ", "OH2RCH-2"]]) })).toBe(false);
  });

  it("has the path in the box: shown, saved when changed, cleared by the x, and the automatic choice said when it has none", async () => {
    const wrapper = await pane({ paths: new Map([["OH2RDG", "OH2RCH-2"]]) });
    await wrapper.find(".route-button").trigger("click");
    const input = () => wrapper.find<HTMLInputElement>(".route-box .pathbox input");
    expect(input().element.value).toBe("OH2RCH-2");
    expect(wrapper.find(".route-box .path-line").text()).toBe("Your path: OH2RCH-2");
    await input().setValue("WIDE2-1");
    expect(sent("set_station_path")).toEqual([{ cmd: "set_station_path", call: "OH2RDG", path: "WIDE2-1" }]);
    await wrapper.find(".route-box .use-default").trigger("click");
    expect(sent("clear_station_path")).toEqual([{ cmd: "clear_station_path", call: "OH2RDG" }]);
    expect(wrapper.findAll(".route-box label").map((l) => l.text())).toEqual(["Path"]);
    const plain = await pane();
    await plain.find(".route-button").trigger("click");
    expect(plain.find(".route-box .path-line").text()).toBe("Default: WIDE1-1,WIDE2-1");
    expect(plain.find<HTMLInputElement>(".route-box input").element.value).toBe("");
  });

  it("has no attempts field and no map timeout: the daemon decides the attempts", async () => {
    const wrapper = await pane();
    await wrapper.find(".route-button").trigger("click");
    expect(wrapper.find(".route-box .timeout-input").exists()).toBe(false);
    expect(wrapper.find(".route-box .attempts-input").exists()).toBe(false);
    expect(wrapper.find(".route-box").text()).not.toContain("Attempts");
  });

  it("says Radio only in the path, as the last element, also at Default, and saves a change of it by the radio", async () => {
    const wrapper = await pane({ rfOnly: new Set(["OH2RDG"]) });
    await wrapper.find(".route-button").trigger("click");
    const input = wrapper.find<HTMLInputElement>(".route-box .pathbox input[type='text']");
    expect(input.element.value).toBe("DEFAULT,RFONLY");
    await input.setValue("OH2RCH-2,RFONLY");
    expect(sent("set_station_path")).toEqual([{ cmd: "set_station_path", call: "OH2RDG", path: "OH2RCH-2" }]);
    expect(sent("set_station_rf_only")).toEqual([]);
    await input.setValue("OH2RCH-2");
    expect(sent("set_station_rf_only")).toEqual([{ cmd: "set_station_rf_only", call: "OH2RDG", on: false, radio: 1 }]);
  });

  it("says on one line what the automatic path of the open conversation's station is, and has no suggestion to click", async () => {
    const wrapper = await pane({ heardPaths: new Map([["OH2RDG", "OH2RCH-3,OH2RCH-1"]]) });
    await wrapper.find(".route-button").trigger("click");
    expect(wrapper.find(".route-box .path-line").text()).toBe("Default: via OH2RCH-3,OH2RCH-1, then WIDE1-1,WIDE2-1");
    expect(wrapper.find(".route-box .use-suggested").exists()).toBe(false);
    expect(sent("set_station_path")).toEqual([]);
    const direct = await pane({ heardPaths: new Map([["OH2RDG", ""]]) });
    await direct.find(".route-button").trigger("click");
    expect(direct.find(".route-box .path-line").text()).toBe("Default: direct, then WIDE1-1,WIDE2-1");
    const none = await pane({ heardPaths: new Map([["OH2XYZ", "OH2RCH-2"]]) });
    await none.find(".route-button").trigger("click");
    expect(none.find(".route-box .path-line").text()).toBe("Default: WIDE1-1,WIDE2-1");
  });

  it("closes on Esc without leaving the conversation, on a click outside, and for the next conversation", async () => {
    width.set(NARROW);
    const wrapper = await pane();
    await wrapper.find(".route-button").trigger("click");
    await wrapper.find(".route-box input").trigger("keydown", { key: "Escape" });
    expect(wrapper.find(".route-box").exists()).toBe(false);
    expect(wrapper.emitted("select")).toBeUndefined();
    await wrapper.find(".route-button").trigger("click");
    document.body.dispatchEvent(new Event("pointerdown", { bubbles: true }));
    await flushPromises();
    expect(wrapper.find(".route-box").exists()).toBe(false);
    await wrapper.find(".route-button").trigger("click");
    await wrapper.setProps({ selected: "OH2XYZ" });
    expect(wrapper.find(".route-box").exists()).toBe(false);
  });
});

describe("MessagesPane, the thread", () => {
  it("shows the bubbles: the text, the side, and the state with the attempts for ours", async () => {
    const messages = (await pane()).findAll(".bubble");
    expect(messages.map((m) => m.classes().includes("in"))).toEqual([false, true, false, false]);
    expect(messages.map((m) => m.classes().includes("out"))).toEqual([true, false, true, true]);
    expect(messages[0]?.text()).toContain("Hello Pekka");
    expect(messages[0]?.text()).toContain("acked, sent 2 times");
    expect(messages[1]?.text()).toContain("Moi!");
    expect(messages[1]?.find(".msg-state").exists()).toBe(false);
    expect(messages[2]?.text()).toContain("no answer after 6 attempts");
    expect(messages[3]?.text()).toContain("sending, attempt 2 of 6");
  });

  it("shows the delivery chain under a message of ours that has attempts, judging a hop that was not heard by the stations heard direct, and none under one that came in", async () => {
    const chained = message(1, {
      to_call: "OH2RDG",
      attempts_detail: [attemptRow({ hops: [{ call: "OH2RCH-2", heard: false, heard_at: null, by_internet: false }] })],
    });
    const wrapper = await pane({ thread: [chained, incoming(2, "OH2RDG")], heardDirect: new Set(["OH2RCH-2"]) });
    const chains = wrapper.findAll(".chain");
    expect(chains).toHaveLength(1);
    expect(wrapper.findAll(".bubble")[0]?.find(".chain").exists()).toBe(true);
    expect(chains[0]?.findAll(".chip-hop").map((c) => c.attributes("data-kind"))).toEqual([
      "you",
      "unheard",
      "waiting",
    ]);
    expect(chains[0]?.findAll(".chip-hop")[1]?.attributes("title")).toBe("not heard");
  });

  it("shows the route a message that came in came by, small under its time, and none on ours", async () => {
    const messages = (await pane()).findAll(".bubble");
    expect(messages.map((m) => m.find(".bubble-route").exists())).toEqual([false, true, false, false]);
    expect(messages[1]?.find(".bubble-route").text()).toBe("via OH2RCH-2");
    const direct = [
      ...rows.slice(0, 1),
      incoming(2, "OH2RDG", { text: "Moi!", route: "direct" }),
      incoming(6, "OH2RDG", { route: "" }),
    ];
    const wrapper = await pane({ thread: direct });
    expect(wrapper.findAll(".bubble-route").map((r) => r.text())).toEqual(["direct"]);
  });

  it("offers Retry for the message that failed and Cancel for the one being sent, and says which", async () => {
    const wrapper = await pane();
    const messages = wrapper.findAll(".bubble");
    const names = (i: number) => messages[i]?.findAll("button:not(.bubble-delete)").map((b) => b.text());
    expect(names(0)).toEqual([]);
    expect(names(2)).toEqual(["Retry"]);
    expect(names(3)).toEqual(["Send now", "Cancel"]);
    await messages[2]?.find("button").trigger("click");
    await messages[3]?.find(".msg-acts button:last-child").trigger("click");
    expect(wrapper.emitted("retry")).toEqual([[3]]);
    expect(wrapper.emitted("cancel")).toEqual([[4]]);
  });

  it("has a small trash can on a message of ours that is no longer being sent and was never acked, which deletes it on the second press; none on the others", async () => {
    const wrapper = await pane({
      thread: [
        ...rows.filter((r) => r.to_call === "OH2RDG" || r.from_call === "OH2RDG"),
        message(9, { direction: "in", state: "overheard", from_call: "OH2AAA", to_call: "OH2RDG" }),
      ],
    });
    const bubbles = wrapper.findAll(".bubble");
    const states = bubbles.map((b) => b.find(".bubble-delete").exists());
    expect(states.filter(Boolean)).toHaveLength(1); // (the failed one; not the acked, the one being sent, or theirs)
    const failed = bubbles.find((b) => b.find(".bubble-delete").exists());
    await failed?.find(".bubble-delete").trigger("click");
    expect(wrapper.emitted("deleteMessage")).toBeUndefined(); // (the first press only arms it)
    await failed?.find(".bubble-delete").trigger("click");
    expect(wrapper.emitted("deleteMessage")).toHaveLength(1);
    expect(wrapper.findAll(".conv-item:not(.chat-item) .conv-delete")).toHaveLength(2);
  });

  it("puts a mark on each message of ours and none on one that came in", async () => {
    const marks = (await pane())
      .findAll(".bubble")
      .map((m) => (m.find(".mark").exists() ? m.find(".mark").attributes("data-mark") : null));
    expect(marks).toEqual(["check", null, "cross", "clock"]);
  });

  it("says that there is no message with the station", async () => {
    expect((await pane({ selected: "OH2NEW", thread: [] })).find(".bubbles").text()).toContain(
      "No message with OH2NEW yet",
    );
    expect((await pane({ conversations: [], selected: null, thread: [] })).find(".convs").text()).toContain(
      "No message yet",
    );
  });

  it("scrolls to the newest message when it is shown and when one is added", async () => {
    const scroll = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "scrollHeight");
    Object.defineProperty(HTMLElement.prototype, "scrollHeight", { configurable: true, get: () => 900 });
    try {
      const wrapper = await pane();
      expect(wrapper.find<HTMLElement>(".bubbles").element.scrollTop).toBe(900);
      wrapper.find<HTMLElement>(".bubbles").element.scrollTop = 10;
      await wrapper.setProps({ thread: [...rows.slice(0, 1), incoming(7, "OH2RDG", { text: "new" })] });
      await flushPromises();
      expect(wrapper.find<HTMLElement>(".bubbles").element.scrollTop).toBe(900);
    } finally {
      if (scroll) Object.defineProperty(HTMLElement.prototype, "scrollHeight", scroll);
      else Reflect.deleteProperty(HTMLElement.prototype, "scrollHeight");
    }
  });
});

describe("MessagesPane, the box to write in", () => {
  it("is the last thing of the conversation, under the thread", async () => {
    const wrapper = await pane();
    const parts = [...wrapper.find(".convo").element.children].map((c) => c.className.split(" ")[0]);
    expect(parts).toEqual(["convo-head", "bubbles", "composebar"]);
  });

  it("shows the bytes left of 67 as the text grows, and takes no more", async () => {
    const wrapper = await pane();
    expect(wrapper.find(".compose-left").text()).toBe("67 left");
    await wrapper.find("#msg-text").setValue("hello");
    expect(wrapper.find(".compose-left").text()).toBe("62 left");
    await wrapper.find("#msg-text").setValue("x".repeat(68));
    expect(wrapper.find<HTMLInputElement>("#msg-text").element.value).toBe("x".repeat(67));
    expect(wrapper.find(".compose-left").text()).toBe("0 left");
  });

  it("sends the text to the station of the conversation, and empties the box", async () => {
    const wrapper = await pane();
    await wrapper.find("#msg-text").setValue("Moi Pekka");
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toEqual([["OH2RDG", "Moi Pekka", false]]);
    expect(wrapper.find<HTMLInputElement>("#msg-text").element.value).toBe("");
  });

  it("sends to the station of the conversation that is open when another is picked, and for an overheard pair's sender nothing is possible", async () => {
    const wrapper = await pane({ selected: "OH2XYZ", thread: [] });
    await wrapper.find("#msg-text").setValue("Hi");
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toEqual([["OH2XYZ", "Hi", false]]);
  });

  it("sends on Enter in the text box", async () => {
    const wrapper = await pane();
    await wrapper.find("#msg-text").setValue("hello");
    await wrapper.find("#msg-text").trigger("keydown.enter");
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toHaveLength(1);
  });

  it("has Send off while the text is empty or the TNC is not connected, and explains nothing in words", async () => {
    const wrapper = await pane();
    const send = () => wrapper.find(".compose button[type='submit']");
    expect(send().attributes("disabled")).toBeDefined();
    await wrapper.find("#msg-text").setValue("hello");
    expect(send().attributes("disabled")).toBeUndefined();
    expect(send().attributes("title")).toBeUndefined();
    await tell(daemon, { connected: false });
    expect(send().attributes("disabled")).toBeDefined();
    expect(send().attributes("title")).toBe("The radio is not connected");
    expect(wrapper.find(".compose p").exists()).toBe(false);
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toBeUndefined();
  });
});

describe("MessagesPane, narrow", () => {
  beforeEach(() => width.set(NARROW));

  it("shows the list alone, filling the tab, while no conversation is open", async () => {
    const wrapper = await pane({ selected: null, thread: [] });
    expect(wrapper.classes()).toContain("narrow");
    expect(wrapper.find(".convlist").exists()).toBe(true);
    expect(wrapper.find(".convo").exists()).toBe(false);
    expect(wrapper.find(".convo-empty").exists()).toBe(false);
    expect(wrapper.find(".new-message").exists()).toBe(false);
  });

  it("shows the conversation alone, with a back arrow in its header, once one is open", async () => {
    const wrapper = await pane();
    expect(wrapper.find(".convlist").exists()).toBe(false);
    expect(wrapper.find(".convo").exists()).toBe(true);
    const back = wrapper.find(".convo-head .convo-back");
    expect(back.text()).toBe("‹");
    expect(back.attributes("aria-label")).toBe("Back to the conversations");
    expect(wrapper.find(".convo-head .convo-title").text()).toBe("OH2RDG");
  });

  it("goes from the list to the conversation to the list, and says select with the call and with null", async () => {
    const wrapper = await pane({ selected: null, thread: [] });
    await wrapper.findAll(".conv:not(.chatrow)")[1]?.trigger("click");
    expect(wrapper.emitted("select")).toEqual([["OH2RDG"]]);
    await wrapper.setProps({ selected: "OH2RDG" });
    expect(wrapper.find(".convlist").exists()).toBe(false);
    expect(wrapper.find(".convo").exists()).toBe(true);
    await wrapper.find(".convo-back").trigger("click");
    expect(wrapper.emitted("select")).toEqual([["OH2RDG"], [null]]);
    await wrapper.setProps({ selected: null, thread: [] });
    expect(wrapper.find(".convlist").exists()).toBe(true);
    expect(wrapper.find(".convo").exists()).toBe(false);
  });

  it("goes back on Esc in the conversation, and not on Esc while the list is shown", async () => {
    const wrapper = await pane();
    await wrapper.find(".convo").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toEqual([[null]]);
    const list = await pane({ selected: null, thread: [] });
    await list.find(".convlist").trigger("keydown", { key: "Escape" });
    expect(list.emitted("select")).toBeUndefined();
  });

  it("goes back on Esc typed in the text box too", async () => {
    const wrapper = await pane();
    await wrapper.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toEqual([[null]]);
  });

  it("goes to the conversation straight when the page selects one (the Message button of a station card)", async () => {
    const wrapper = await pane({ selected: null, thread: [] });
    await wrapper.setProps({ selected: "OH2XYZ", thread: [] });
    expect(wrapper.find(".convlist").exists()).toBe(false);
    expect(wrapper.find(".convo-title").text()).toBe("OH2XYZ");
    expect(wrapper.find("#msg-to").exists()).toBe(false);
  });

  it("turns into two columns when the tab becomes wide, with the same conversation open", async () => {
    const wrapper = await pane();
    expect(wrapper.find(".convlist").exists()).toBe(false);
    width.set(WIDE);
    await flushPromises();
    expect(wrapper.classes()).toContain("wide");
    expect(wrapper.find(".convlist").exists()).toBe(true);
    expect(wrapper.find(".convo-title").text()).toBe("OH2RDG");
    expect(wrapper.find(".convo-back").exists()).toBe(false);
  });

  it("keeps the delete button on the rows of the list, with two clicks", async () => {
    const wrapper = await pane({ selected: null, thread: [] });
    const trash = () => wrapper.findAll(".conv-delete")[1];
    await trash()?.trigger("click");
    expect(trash()?.text()).toBe("sure?");
    await trash()?.trigger("click");
    expect(wrapper.emitted("deleteConversation")).toEqual([["OH2RDG"]]);
  });
});

describe("MessagesPane, the group compose", () => {
  const calls = ["OH2AAA", "OH2BBB", "OH2CCC"];
  const open = (extra: Record<string, unknown> = {}) => pane({ selected: null, thread: [], group: calls, ...extra });

  it("takes the place of the conversation on a wide tab, beside the list, with the recipients as chips and Send to 3", async () => {
    const wrapper = await open();
    expect(wrapper.find(".convlist").exists()).toBe(true);
    expect(wrapper.find(".convo-empty").exists()).toBe(false);
    expect(
      wrapper
        .find(".group .recipients")
        .findAll(".chip")
        .map((c) => c.text()),
    ).toEqual(["OH2AAA ×", "OH2BBB ×", "OH2CCC ×"]);
    expect(wrapper.find(".group .compose button[type='submit']").text()).toBe("Send to 3");
    expect(wrapper.find(".group .compose-left").text()).toBe("67 left");
    expect(wrapper.find("#msg-to").exists()).toBe(false);
    expect(wrapper.find(".route-button").exists()).toBe(false);
  });

  it("takes the whole tab on a narrow one, with a back arrow, instead of the list", async () => {
    width.set(NARROW);
    const wrapper = await open();
    expect(wrapper.find(".convlist").exists()).toBe(false);
    expect(wrapper.find(".group .convo-back").exists()).toBe(true);
    await wrapper.find(".group .convo-back").trigger("click");
    expect(wrapper.emitted("update:group")).toEqual([[null]]);
  });

  it("says which recipients are left when one is taken out, and closes with the last one", async () => {
    const wrapper = await open();
    await wrapper.findAll(".group .chip")[0]?.trigger("click");
    expect(wrapper.emitted("update:group")).toEqual([[["OH2BBB", "OH2CCC"]]]);
    const one = await open({ group: ["OH2AAA"] });
    await one.find(".group .chip").trigger("click");
    expect(one.emitted("update:group")).toEqual([[null]]);
  });

  it("sends one text to all of them as sendMany, empties its box and closes, opening nothing", async () => {
    const wrapper = await open();
    await wrapper.find("#msg-text").setValue("Net at 20:00");
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("sendMany")).toEqual([[calls, "Net at 20:00"]]);
    expect(wrapper.emitted("send")).toBeUndefined();
    expect(wrapper.emitted("update:group")).toEqual([[null]]);
    expect(wrapper.emitted("select")).toBeUndefined();
  });

  it("closes on Esc on a wide tab as on a narrow one, and has no draft of the conversations in it", async () => {
    const wide = await open();
    await wide.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wide.emitted("update:group")).toEqual([[null]]);
    width.set(NARROW);
    const narrow = await open();
    await narrow.find(".group").trigger("keydown", { key: "Escape" });
    expect(narrow.emitted("update:group")).toEqual([[null]]);
    expect(narrow.emitted("select")).toBeUndefined();
    const talk = await pane({ group: null });
    await talk.find("#msg-text").setValue("to one only");
    await talk.setProps({ selected: null, thread: [], group: calls });
    expect(talk.find<HTMLInputElement>("#msg-text").element.value).toBe("");
  });

  it("gives way to a conversation that is open", async () => {
    const wrapper = await pane({ group: calls });
    expect(wrapper.find(".group").exists()).toBe(false);
    expect(wrapper.find(".convo-title").text()).toBe("OH2RDG");
  });
});

describe.each([
  ["wide", WIDE],
  ["narrow", NARROW],
])("MessagesPane, Esc, %s", (_name, size) => {
  beforeEach(() => width.set(size));

  it("deselects the open conversation, and the page shows the empty state or the list as it is", async () => {
    const wrapper = await pane();
    await wrapper.find(".convo").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toEqual([[null]]);
    await wrapper.setProps({ selected: null, thread: [] });
    expect(wrapper.find(".convo").exists()).toBe(false);
    expect(wrapper.find(".convo-empty").exists()).toBe(size === WIDE);
    expect(wrapper.find(".convlist").exists()).toBe(true);
    expect(wrapper.findAll(".conv.active:not(.chatrow)")).toHaveLength(0);
  });

  it("deselects with Esc in an empty text box, and does nothing to the selection while the box has text in it", async () => {
    const wrapper = await pane();
    await wrapper.find("#msg-text").setValue("half a message");
    await wrapper.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toBeUndefined();
    expect(wrapper.find<HTMLInputElement>("#msg-text").element.value).toBe("half a message");
    await wrapper.find("#msg-text").setValue("");
    await wrapper.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toEqual([[null]]);
  });

  it("closes the Route box first, and only the next Esc deselects", async () => {
    const wrapper = await pane();
    await wrapper.find(".route-button").trigger("click");
    await wrapper.find(".route-box input").trigger("keydown", { key: "Escape" });
    expect(wrapper.find(".route-box").exists()).toBe(false);
    expect(wrapper.emitted("select")).toBeUndefined();
    await wrapper.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toEqual([[null]]);
  });

  it("does nothing to a list with no conversation open", async () => {
    const wrapper = await pane({ selected: null, thread: [] });
    await wrapper.find(".convlist").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("select")).toBeUndefined();
    expect(wrapper.emitted("update:group")).toBeUndefined();
  });

  it("closes the group compose with Esc, and keeps it while its text box has text", async () => {
    const wrapper = await pane({ selected: null, thread: [], group: ["OH2AAA", "OH2BBB"] });
    await wrapper.find("#msg-text").setValue("Net at 20:00");
    await wrapper.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("update:group")).toBeUndefined();
    await wrapper.find("#msg-text").setValue("");
    await wrapper.find("#msg-text").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("update:group")).toEqual([[null]]);
    expect(wrapper.emitted("select")).toBeUndefined();
  });
});

describe("MessagesPane, with more than one radio", () => {
  /** Six radios on, the sixth not connected; OH2RDG messaged on radio 3, OH2DX on radio 6. */
  const six = radiosTopic(
    radioRow(1, "kenwood-tnc2", { name: "Shack" }),
    radioRow(2, "mercury", { name: "20 m" }),
    radioRow(3, "kiss", { name: "Mobile", number: 2 }),
    radioRow(4, "dummy-hf", { name: "40 m", number: 2 }),
    radioRow(5, "kiss-tcp", { name: "Portable", number: 3 }),
    radioRow(6, "mercury", { name: "80 m", number: 3, state: "waiting" }),
  );
  const heard = [
    message(1, {
      to_call: "OH2RDG",
      state: "acked",
      attempts: 1,
      attempts_detail: [attemptRow({ acked: true, radio_id: 3 })],
    }),
    incoming(2, "OH2RDG", { text: "Moi!", radio_id: 3, route: "via OH2RCH-2" }),
    incoming(3, "OH2DX", { text: "73", radio_id: 6, route: "direct" }),
  ];
  async function many(selected: string, at: number) {
    width.set(at);
    daemon = fakeDaemon({
      config: configValues(),
      radios: six,
      stations: table(
        station("OH2RDG", { radio_now: 3 }),
        station("OH2DX", { radio_now: 6, heard: heardBy([2, 4, null]) }),
      ),
      fallbackPath: "WIDE1-1,WIDE2-1",
    });
    const props = {
      conversations: conversations(heard, () => 0),
      selected,
      thread: heard.filter((r) => r.to_call === selected || r.from_call === selected),
      showOverheard: false,
    };
    const wrapper = mount(MessagesPane, { props, global: withDaemon(daemon), attachTo: document.body });
    await flushPromises();
    return wrapper;
  }

  it("at a phone's width has the way back, the call, the radio and Route in the header, and the radio in the bubbles", async () => {
    const wrapper = await many("OH2RDG", 375);
    expect(wrapper.find(".msgpane").classes()).toContain("narrow");
    const head = wrapper.find(".convo-head");
    expect([
      head.find(".convo-back").exists(),
      head.find(".convo-title").text(),
      head.find(".convo-radio .tag").text(),
      head.find(".route-button").text(),
    ]).toEqual([true, "OH2RDG", "Mobile", "Path"]);
    expect(wrapper.findAll(".bubble-route").map((line) => line.text())).toEqual(["Mobile via OH2RCH-2"]);
  });

  it("at a phone's width offers the six radios in Route's one list, and the path of the radio in force under it", async () => {
    const wrapper = await many("OH2RDG", 375);
    await wrapper.find(".route-button").trigger("click");
    const box = wrapper.find(".route-box");
    expect(box.findAll(".route-radio select")).toHaveLength(1);
    expect(box.findAll(".route-radio option")).toHaveLength(7);
    expect(box.find<HTMLInputElement>(".pathbox input[type='text']").element.disabled).toBe(false);
    await box.find("select").setValue("4");
    expect(sent("station_radio")).toEqual([{ cmd: "station_radio", call: "OH2RDG", radio: 4 }]);
  });

  it("keeps Send off while the sixth radio, the station's, is not connected, saying which", async () => {
    const wrapper = await many("OH2DX", 375);
    await wrapper.find("#msg-text").setValue("Moi");
    const send = wrapper.find<HTMLButtonElement>(".compose button[type='submit']");
    expect([send.element.disabled, send.attributes("title")]).toEqual([true, "80 m: not connected"]);
    expect(wrapper.find(".convo-radio .tag").text()).toBe("80 m");
  });

  it("is the same wide: the list beside the conversation, the radio in the header", async () => {
    const wrapper = await many("OH2RDG", WIDE);
    expect([
      wrapper.find(".msgpane").classes(),
      wrapper.find(".convlist").exists(),
      wrapper.find(".convo-radio .tag").text(),
    ]).toEqual([expect.arrayContaining(["wide"]), true, "Mobile"]);
  });

  it("keeps the words of the empty pane off its edges", () => {
    expect(cssRule(".convo-empty p")).toMatch(/padding:\s*0 16px/);
    expect(cssRule(".convo-empty p")).toMatch(/text-align:\s*center/);
  });
});

describe("MessagesPane: a CQ chat", () => {
  const lines = [
    { id: 8, at: rows[0]?.at ?? "", call: "OH2AAA", text: "CQ CQ de OH2AAA", ours: false },
    { id: 9, at: rows[1]?.at ?? "", call: "OH2GBA", text: "QRV", ours: true },
  ];
  const pinned = [
    { id: "CQ:1", name: "CQ", radio: "Mobile", last: null, unread: 0, clearable: true },
    { id: "CQ:3", name: "CQ", radio: "Mercury", last: null, unread: 0, clearable: false },
  ];

  it("opens from its pinned row and shows each line with who wrote it, ours tinted, and no delivered mark", async () => {
    const wrapper = await pane({ selected: "CQ:1", pinned, cqLines: lines, thread: [] });
    expect(wrapper.find(".cqconvo .convo-title").text()).toBe("CQ");
    expect(wrapper.find(".cqconvo .convo-radio").text()).toBe("Mobile");
    const shown = wrapper.findAll(".cqconvo .chat-line");
    expect(shown.map((l) => [l.find(".chat-call").text(), l.find(".chat-text").text(), l.classes("ours")])).toEqual([
      ["OH2AAA", "CQ CQ de OH2AAA", false],
      ["OH2GBA", "QRV", true],
    ]);
    expect(wrapper.find(".cqconvo .msg-mark").exists()).toBe(false);
    wrapper.unmount();
  });

  it("sends a line to CQ on its own radio, at most 67 bytes", async () => {
    const wrapper = await pane({ selected: "CQ:3", pinned, cqLines: [], thread: [] });
    const field = wrapper.find<HTMLInputElement>("#cq-text");
    await field.setValue("x".repeat(80));
    expect(field.element.value).toHaveLength(67);
    await field.setValue("  QRV on 7.0410  ");
    await wrapper.find(".cqconvo form").trigger("submit");
    expect(wrapper.emitted("sendCq")).toEqual([[3, "QRV on 7.0410"]]);
    expect(field.element.value).toBe("");
    wrapper.unmount();
  });

  it("empties the chat from its bin", async () => {
    const wrapper = await pane({ selected: null, pinned, cqLines: [], thread: [] });
    const bin = wrapper.find('.chat-item:has([data-call="CQ:1"]) .conv-delete');
    await bin.trigger("click");
    await bin.trigger("click");
    expect(wrapper.emitted("emptyCq")).toEqual([[1]]);
    wrapper.unmount();
  });
});

describe("MessagesPane, contact with the project's server", () => {
  it("never draws Sked or Neo while it is off or before the settings have come, whatever is selected", async () => {
    for (const [selected, box] of [
      ["sked", ".chatconvo"],
      ["neo", ".neoconvo"],
    ]) {
      const wrapper = await pane({ selected, thread: [] });
      expect(wrapper.find(box).exists()).toBe(true);
      daemon.config.value = configValues({ "update/server": "false" });
      await flushPromises();
      expect(wrapper.find(box).exists()).toBe(false);
      expect(wrapper.find(".convo").exists()).toBe(false);
      daemon.config.value = null;
      await flushPromises();
      expect(wrapper.find(box).exists()).toBe(false);
      wrapper.unmount();
    }
  });
});
