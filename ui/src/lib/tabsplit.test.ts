import { describe, expect, it } from "vitest";
import { TAB_IDS, type TabId } from "@/lib/layout";
import { splitTabs, type TabSizes } from "@/lib/tabsplit";

// The widths of the tabs, made up: 630 px in all, the More button 50 px and 24 px more with a count
// on it.
const tabs: Record<TabId, number> = {
  messages: 80,
  stations: 70,
  nearby: 60,
  email: 50,
  bulletins: 70,
  skeds: 50,
  objects: 50,
  beacon: 50,
  packets: 50,
  digipeater: 50,
  settings: 50,
};
const sizes: TabSizes = { tabs, more: 50, moreCount: 24 };
const split = (room: number, open: TabId = "messages", counts: Partial<Record<TabId, number>> = {}) =>
  splitTabs(sizes, room, open, counts);

describe("which tabs stay in the row", () => {
  it("keeps all of them, and no More, when they fit, to the pixel", () => {
    expect(split(630)).toEqual({ shown: [...TAB_IDS], hidden: [] });
    expect(split(2000).hidden).toEqual([]);
  });

  it("leaves the More button its width when it is there in any case (a phone's Feedback and Masterclass)", () => {
    expect(splitTabs(sizes, 680, "messages", {}, TAB_IDS, true)).toEqual({ shown: [...TAB_IDS], hidden: [] });
    expect(splitTabs(sizes, 679, "messages", {}, TAB_IDS, true).hidden).toEqual(["digipeater"]);
  });

  it("keeps the ones that fit with the More button, the Repeating tab the first to go and Settings kept, listed in their order", () => {
    // 579 beside the More button: all but the Packets and the Repeating tab
    expect(split(629)).toEqual({ shown: [...TAB_IDS.slice(0, 8), "settings"], hidden: ["packets", "digipeater"] });
    expect(split(400)).toEqual({
      shown: ["messages", "stations", "nearby", "email", "settings"],
      hidden: ["bulletins", "skeds", "objects", "beacon", "packets", "digipeater"],
    });
    expect(split(160)).toEqual({ shown: ["messages"], hidden: TAB_IDS.slice(1) });
  });

  it("folds the Repeating tab first: one tab less than all puts it under More, and only it", () => {
    const slim = { tabs, more: 30, moreCount: 24 };
    expect(splitTabs(slim, 629, "messages", {})).toEqual({
      shown: TAB_IDS.filter((id) => id !== "digipeater"),
      hidden: ["digipeater"],
    });
  });

  it("never fills the room with a later tab past one that did not fit: the order is the importance", () => {
    const narrow = splitTabs({ tabs: { ...tabs, stations: 300 }, more: 50, moreCount: 24 }, 400, "messages", {});
    expect(narrow.shown).toEqual(["messages"]);
  });

  it("has the tab on show in the row: it takes the place of the last one kept, the others keep their order", () => {
    expect(split(400, "settings")).toEqual({
      shown: ["messages", "stations", "nearby", "email", "settings"],
      hidden: ["bulletins", "skeds", "objects", "beacon", "packets", "digipeater"],
    });
    expect(split(400, "packets").shown).toEqual(["messages", "stations", "nearby", "settings", "packets"]);
    expect(split(400, "email").shown).toEqual(["messages", "stations", "nearby", "email", "settings"]); // Already there: nothing moves
  });

  it("drops as many of the last ones as the tab on show needs room for", () => {
    const wide = splitTabs({ tabs: { ...tabs, settings: 200 }, more: 50, moreCount: 24 }, 400, "settings", {});
    // 350 of room: the bulletins, the email and the nearby go (330, 260 and 210 with the settings
    // added are too much), 80 + 70 + 200 is just right.
    expect(wide.shown).toEqual(["messages", "stations", "settings"]);
  });

  it("keeps the tab on show even when nothing else fits", () => {
    expect(split(100, "settings")).toEqual({ shown: ["settings"], hidden: TAB_IDS.slice(0, 10) });
    expect(split(0, "messages").shown).toEqual(["messages"]);
  });

  it("keeps room for the count on the More button once a tab under it has one", () => {
    const counts = { email: 1, bulletins: 2 };
    expect(split(320, "messages", {}).shown).toEqual(["messages", "stations", "nearby", "settings"]); // 260 + 50
    expect(split(320, "messages", counts).shown).toEqual(["messages", "stations", "nearby"]); // 260 + 74 is too much
    // What is under it has a count (the bulletins): the room kept still holds Settings
    expect(split(400, "messages", counts).shown).toEqual(["messages", "stations", "nearby", "email", "settings"]);
  });

  it("does not keep room for a count of zero", () => {
    expect(split(320, "messages", { email: 0, bulletins: 0 }).shown).toEqual([
      "messages",
      "stations",
      "nearby",
      "settings",
    ]);
  });

  it("gives every width the same answer when asked twice", () => {
    for (let room = 0; room <= 640; room += 7) {
      for (const open of TAB_IDS) {
        const answer = split(room, open, { messages: 2 });
        expect(answer).toEqual(split(room, open, { messages: 2 }));
        expect(answer.shown).toContain(open);
        expect([...answer.shown, ...answer.hidden].sort()).toEqual([...TAB_IDS].sort());
      }
    }
  });
});

describe("which of the tabs offered stay in the row", () => {
  const ten = TAB_IDS.filter((id) => id !== "digipeater");

  it("splits the tabs offered only, each list in their order", () => {
    for (let room = 0; room <= 640; room += 7) {
      const answer = splitTabs(sizes, room, "messages", {}, ten);
      expect([...answer.shown, ...answer.hidden].sort()).toEqual([...ten].sort());
      expect(answer.shown).toEqual(ten.filter((id) => answer.shown.includes(id)));
      expect(answer.hidden).toEqual(ten.filter((id) => answer.hidden.includes(id)));
    }
  });

  it("keeps all of them in a row that has room for them and not for eleven", () => {
    const all = TAB_IDS.reduce((sum, id) => sum + sizes.tabs[id], 0);
    const room = all - sizes.tabs.digipeater;
    expect(splitTabs(sizes, room, "messages", {}, ten)).toEqual({ shown: ten, hidden: [] });
    expect(splitTabs(sizes, room, "messages", {}).hidden.length).toBeGreaterThan(0);
  });
});
