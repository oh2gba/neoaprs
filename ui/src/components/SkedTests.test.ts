import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import ChatBox from "@/components/ChatBox.vue";
import SkedTests from "@/components/SkedTests.vue";
import { takeClock } from "@/lib/format";
import type { SkedPast } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";
import { frequenciesState, NOW, sked, skedsState } from "@/test/fixtures";

// The fixtures' time is Wednesday 21 October 2026, 12:00 UTC; the viewer is in Helsinki (UTC+3 that day).
const UTC = { "units/utc": "true" };
const at = (hours: number) => new Date(NOW + hours * 3_600_000).toISOString().slice(0, 19) + "Z";
const told = (id: string, from: number, to: number): SkedPast => {
  const { ours: _ours, ...row } = sked(id, { from: at(from), to: at(to) });
  return row;
};

let daemon: FakeDaemon;
beforeEach(() => {
  localStorage.clear();
  takeClock(UTC);
  daemon = fakeDaemon({ skeds: skedsState(), frequencies: frequenciesState() });
});
afterEach(() => takeClock(UTC));

const box = () => mount(SkedTests, { global: withDaemon(daemon), attachTo: document.body });
const sent = (cmd: string) => daemon.send.mock.calls.map(([command]) => command).filter((c) => c.cmd === cmd);
const words = (button: { findAll: (s: string) => { text: () => string }[] }) =>
  button.findAll("span:not(.unseen)").map((s) => s.text());

describe("SkedTests", () => {
  it("lists the planned tests nearest first, one per times and dial with its calls, and counts them", async () => {
    const wrapper = box();
    await tell(daemon, {
      skeds: skedsState([
        sked("c", { call: "OH3ABC", from: at(30), to: at(32) }),
        sked("a", { call: "OH2AAA" }),
        sked("b", { call: "OH2BBB" }),
        sked("old", { from: at(-3), to: at(-1) }),
      ]),
    });
    const rows = wrapper.findAll(".sked-list:not(.sked-pastlist) > .sked");
    expect(rows).toHaveLength(2);
    expect(rows[0]?.find(".sked-when strong").text()).toBe("Wed 21 Oct 14:00–16:00 UTC");
    expect(rows[0]?.findAll(".sked-call").map((c) => c.text())).toEqual(["OH2AAA", "OH2BBB"]);
    expect(rows[0]?.find(".sked-dial").text()).toBe("7.0541 MHz USB");
    expect(rows[1]?.find(".sked-when strong").text()).toBe("Thu 22 Oct 18:00–20:00 UTC");
    expect(wrapper.find("legend .boxcount").text()).toBe("2");
    expect(wrapper.find("legend .boxcount").attributes("aria-label")).toBe("2 tests planned");
  });

  it("shows the times on the viewer's own clock when UTC is not set", async () => {
    takeClock(undefined);
    const wrapper = box();
    await tell(daemon, { skeds: skedsState([sked("a")]) });
    expect(wrapper.find(".sked-when strong").text()).toBe("Wed 21 Oct 17:00–19:00 UTC+3");
  });

  it("says when no test is planned, but not of a board that could not be read", async () => {
    const wrapper = box();
    expect(wrapper.find(".sked-empty").text()).toBe("No tests planned.");
    await tell(daemon, { skeds: skedsState([], { state: "offline" }) });
    expect(wrapper.find(".sked-empty").exists()).toBe(false);
  });

  it("joins a test of others with the same times and dial and no note", async () => {
    const wrapper = box();
    await tell(daemon, { skeds: skedsState([sked("a")]) });
    const join = wrapper.find(".sked-act");
    expect(words(join)).toEqual(["Join"]);
    expect(join.attributes("aria-label")).toBe("Join the test of OH2XYZ, Wed 21 Oct 14:00–16:00 UTC");
    await join.trigger("click");
    expect(sent("sked_post")).toEqual([{ cmd: "sked_post", from: at(2), to: at(4), dial: "7.0541 MHz USB", note: "" }]);
  });

  it("deletes a test we planned alone and leaves one we joined, each on the second press", async () => {
    const wrapper = box();
    await tell(daemon, {
      skeds: skedsState([
        sked("mine", { call: "OH2GBA", ours: true, from: at(6), to: at(8) }),
        sked("theirs", { call: "OH3ABC" }),
        sked("joined", { call: "OH2GBA", ours: true }),
      ]),
    });
    const [leave, del] = wrapper.findAll(".sked-act");
    expect(words(leave)).toEqual(["Leave"]);
    expect(words(del)).toEqual(["Delete"]);
    // Every word is in the button, so its width never changes.
    expect(del.findAll("span").map((s) => s.text())).toEqual(["Delete", "Leave", "sure?", "Join"]);
    await del.trigger("click");
    expect(words(del)).toEqual(["sure?"]);
    expect(sent("sked_delete")).toEqual([]);
    await del.trigger("click");
    expect(sent("sked_delete")).toEqual([{ cmd: "sked_delete", id: "mine" }]);
    await leave.trigger("click");
    await leave.trigger("click");
    expect(sent("sked_delete")).toEqual([
      { cmd: "sked_delete", id: "mine" },
      { cmd: "sked_delete", id: "joined" },
    ]);
  });

  it("offers no Join where our call is already, and no Join or + on a closed board", async () => {
    const wrapper = box();
    await tell(daemon, { skeds: skedsState([sked("a", { call: "OH2GBA" })]) });
    expect(wrapper.find(".sked-act").exists()).toBe(false);
    await tell(daemon, { skeds: skedsState([sked("b")], { state: "closed" }) });
    expect(wrapper.find(".sked-act").exists()).toBe(false);
    expect(wrapper.find(".sked-add").exists()).toBe(false);
  });

  it("opens the form with the +, posts its times in UTC from the viewer's clock, and closes when the board has it", async () => {
    takeClock(undefined);
    const wrapper = box();
    const add = wrapper.find(".sked-add");
    expect(add.attributes("aria-expanded")).toBe("false");
    await add.trigger("click");
    expect(add.attributes("aria-expanded")).toBe("true");
    const form = wrapper.find("form.sked-form");
    expect(form.findAll("label").map((l) => l.text())).toEqual(
      expect.arrayContaining(["Day", "From (UTC+3)", "To (UTC+3)", "Note"]),
    );
    const selects = form.findAll("select");
    await selects[1]?.setValue("18:00");
    await selects[2]?.setValue("20:00");
    await form.find(`#${form.findAll("label").at(-1)?.attributes("for")}`).setValue("Mercury, 10 W");
    await form.trigger("submit");
    const command = {
      cmd: "sked_post",
      from: "2026-10-21T15:00:00Z",
      to: "2026-10-21T17:00:00Z",
      dial: "3.5850 MHz USB",
      note: "Mercury, 10 W",
    };
    expect(sent("sked_post")).toEqual([command]);
    await tell(daemon, {
      skeds: skedsState([
        sked("new", { call: "OH2GBA", ours: true, from: command.from, to: command.to, dial: command.dial }),
      ]),
    });
    expect(wrapper.find("form.sked-form").exists()).toBe(false);
    expect(add.attributes("aria-expanded")).toBe("false");
  });

  it("closes the form again with the + and with Esc", async () => {
    const wrapper = box();
    await wrapper.find(".sked-add").trigger("click");
    await wrapper.find(".sked-add").trigger("click");
    expect(wrapper.find("form.sked-form").exists()).toBe(false);
    await wrapper.find(".sked-add").trigger("click");
    await wrapper.find("form.sked-form select").trigger("keydown", { key: "Escape" });
    expect(wrapper.find("form.sked-form").exists()).toBe(false);
  });

  it("keeps the past tests folded until opened, and takes one off on the second press", async () => {
    const wrapper = box();
    await tell(daemon, { skeds: skedsState([], { past: [told("p1", -5, -3), told("p2", -5, -3)] }) });
    const past = wrapper.find("details.sked-past");
    expect(past.attributes("open")).toBeUndefined();
    expect(past.find("summary .boxcount").text()).toBe("1");
    expect(past.find(".sked-call").text()).toBe("OH2XYZ");
    const trash = past.find(".sked button");
    await trash.trigger("click");
    expect(sent("sked_past_delete")).toEqual([]);
    await trash.trigger("click");
    expect(sent("sked_past_delete")).toEqual([{ cmd: "sked_past_delete", ids: ["p1", "p2"] }]);
  });

  it("asks for the board as it shows", () => {
    box();
    expect(sent("skeds_wanted")).toEqual([{ cmd: "skeds_wanted" }]);
  });
});

describe("ChatBox and its Tests", () => {
  it("shows the box above the chat only while the board is not off", async () => {
    daemon = fakeDaemon({ chatState: { state: "ok" }, skeds: null });
    const wrapper = mount(ChatBox, { global: withDaemon(daemon), attachTo: document.body });
    expect(wrapper.find(".sked-tests").exists()).toBe(false);
    await tell(daemon, { skeds: skedsState() });
    expect(wrapper.find(".sked-tests").exists()).toBe(true);
    await tell(daemon, { skeds: skedsState([], { state: "off" }) });
    expect(wrapper.find(".sked-tests").exists()).toBe(false);
  });
});
