// The layout of the box to write in on every tab (Bulletins, Email, Objects; Messages is the
// model): the list fills the tab, the box is the last thing in it, and in the box the counter is
// left of the buttons and the secondary button left of the primary one. The behaviour of each
// box is tested with its tab.
import { mount, type VueWrapper } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import BulletinsPane from "@/components/BulletinsPane.vue";
import EmailPane from "@/components/EmailPane.vue";
import MessageCompose from "@/components/MessageCompose.vue";
import ObjectsPane from "@/components/ObjectsPane.vue";
import { useOwnObjects } from "@/composables/useOwnObjects";
import type { Panel } from "@/composables/usePanel";
import type { OwnBulletinRow } from "@/protocol/protocol";
import { fakeDaemon, withDaemon } from "@/test/context";
import { ago, bulletin, incoming, message, ownObject } from "@/test/fixtures";
import { shown } from "@/test/shown";

function bulletins() {
  const rows = [bulletin("BLN1", { text: "Road closed" })];
  return mount(BulletinsPane, {
    props: {
      bulletins: new Map(rows.map((r) => [`${r.sender}/${r.slot}`, r])),
      ownBulletins: new Map<string, OwnBulletinRow>(),
    },
    global: withDaemon(),
  });
}

function email(
  thread = [
    message(1, { to_call: "EMAIL-2", text: "jane@example.com Hello" }),
    incoming(2, "EMAIL-2", { text: "bob@example.org Hi" }),
  ],
) {
  return mount(EmailPane, { props: { thread, addresses: [] }, global: withDaemon(), attachTo: document.body });
}

function objects() {
  const table = new Map([["LEADER", ownObject("LEADER", { created_at: ago(900) })]]);
  const form = useOwnObjects(table, () => true, { show: vi.fn(), tab: ref("objects") } as unknown as Panel);
  const wrapper = mount(ObjectsPane, { props: { objects: table, form }, global: withDaemon() });
  return { wrapper, form };
}

const barOf = (wrapper: VueWrapper) => wrapper.find<HTMLFormElement>("form.composebar");
const kids = (wrapper: VueWrapper) => [...(wrapper.element as Element).children];

/** The box is the last thing in the tab, after the list. */
function expectAtTheBottom(wrapper: VueWrapper, list: string): void {
  const last = kids(wrapper).at(-1);
  expect(last).toBe(barOf(wrapper).element);
  const listAt = kids(wrapper).findIndex((c) => c.matches(list));
  expect(listAt).toBeGreaterThanOrEqual(0);
  expect(listAt).toBeLessThan(kids(wrapper).length - 1);
}

/** In the line under the fields: the counter before the buttons, Cancel (a plain button) before
 * the primary one, which is the last and the one that submits. */
function expectTheBar(wrapper: VueWrapper, primary: string, secondary: string | null): void {
  const foot = barOf(wrapper).find(".composebar-foot");
  const buttons = foot.findAll("button");
  const last = buttons.at(-1);
  expect(shown(last)).toBe(primary);
  expect(last?.classes()).toContain("primary");
  expect(last?.attributes("type")).toBe("submit");
  if (secondary !== null) expect(buttons.at(-2)?.text()).toBe(secondary);
  expect(buttons.filter((b) => b.classes().includes("primary") && shown(b) === primary)).toHaveLength(1);
  const counter = foot.find(".compose-left").element;
  expect(counter).not.toBeNull();
  for (const b of foot.findAll("button").filter((x) => !foot.find(".composebar-aside").element.contains(x.element))) {
    expect(counter.compareDocumentPosition(b.element) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  }
  expect(counter.closest("form")).toBe(barOf(wrapper).element);
}

describe("Bulletins", () => {
  it("has the board and under it, last in the tab, the box with the counter and Post at its right", () => {
    const wrapper = bulletins();
    expectAtTheBottom(wrapper, ".boardpane");
    expectTheBar(wrapper, "Post", null);
    expect(barOf(wrapper).find(".compose-left").text()).toBe("67 left");
    expect(barOf(wrapper).find("#post-kind").exists()).toBe(true);
    expect(barOf(wrapper).find("#post-text").exists()).toBe(true);
  });

  it("keeps the board newest first in its sections", () => {
    const rows = [
      bulletin("BLN1", { text: "old", last_heard: ago(900) }),
      bulletin("BLN2", { text: "new", last_heard: ago(30) }),
    ];
    const wrapper = mount(BulletinsPane, {
      props: {
        bulletins: new Map(rows.map((r) => [`${r.sender}/${r.slot}`, r])),
        ownBulletins: new Map<string, OwnBulletinRow>(),
      },
      global: withDaemon(fakeDaemon({ call: null })),
    });
    expect(wrapper.findAll(".bulletin-text").map((t) => t.text())).toEqual(["new", "old"]);
  });
});

describe("Email", () => {
  it("has the box Mail with the list and under it, last in the tab, the box with the counter and Send at its right, with no button to open it", () => {
    const wrapper = email();
    expectAtTheBottom(wrapper, "fieldset.mailbox");
    expect(wrapper.find("fieldset.mailbox .maillist-wrap").exists()).toBe(true);
    expectTheBar(wrapper, "Send", null);
    expect(barOf(wrapper).find(".compose-left").text()).toMatch(/left$/);
    wrapper.unmount();
  });

  it("lists the mail oldest first, the newest at the bottom next to the box", () => {
    const wrapper = email();
    expect(wrapper.findAll(".mail").map((m) => m.find(".mail-title").text())).toEqual([
      "To jane@example.com",
      "From bob@example.org",
    ]);
    const newest = wrapper.findAll(".mail").at(-1)?.element ?? document.body;
    expect(newest.compareDocumentPosition(barOf(wrapper).element) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    wrapper.unmount();
  });

  it("scrolls the list to the newest when mail comes in", async () => {
    const wrapper = email();
    const list = wrapper.find(".maillist-wrap").element;
    Object.defineProperty(list, "scrollHeight", { configurable: true, value: 500 });
    await wrapper.setProps({
      thread: [...(wrapper.props("thread") as []), incoming(3, "EMAIL-2", { text: "bob@example.org Again" })],
    });
    await wrapper.vm.$nextTick();
    expect(list.scrollTop).toBe(500);
    wrapper.unmount();
  });

  it("opens the suggestions of the address upward, inside the box", async () => {
    const wrapper = mount(EmailPane, {
      props: { thread: [], addresses: ["carl@example.net"] },
      global: withDaemon(),
      attachTo: document.body,
    });
    await wrapper.find("#mail-to").trigger("focus");
    expect(barOf(wrapper).find(".mail-address .suggestions").exists()).toBe(true);
    wrapper.unmount();
  });
});

describe("Objects", () => {
  it("has the form first in the tab, in its own box, with the counter, Cancel and Add at its right (the map button is in its Location row)", () => {
    const { wrapper } = objects();
    const list = wrapper.find(".objectlist").element;
    expect(list.firstElementChild).toBe(barOf(wrapper).element);
    expectTheBar(wrapper, "Add", "Cancel");
    expect(barOf(wrapper).find(".composebar-aside").findAll("button")).toHaveLength(0);
    expect(barOf(wrapper).find(".location-field button").text()).toBe("Choose on map");
    expect(barOf(wrapper).find(".compose-left").text()).toBe("43 left");
  });

  it("has no toolbar: the three boxes are the tab", () => {
    const { wrapper } = objects();
    expect(kids(wrapper).map((c) => c.className.split(" ")[0])).toEqual(["objectlist"]);
    expect([...wrapper.find(".objectlist").element.children].map((c) => c.className.split(" ")[0])).toEqual([
      "composebar",
      "myobjects",
      "objects-qru",
    ]);
  });

  it("names the form's box for a new object and for the one being changed, which Save changes", async () => {
    const { wrapper, form } = objects();
    expect(barOf(wrapper).attributes("aria-label")).toBe("Add an object");
    expect(barOf(wrapper).find("fieldset > legend > span").text()).toBe("Add an object");
    form.edit("LEADER");
    await wrapper.vm.$nextTick();
    expect(barOf(wrapper).attributes("aria-label")).toBe("Edit LEADER");
    expect(barOf(wrapper).find("fieldset > legend > span").text()).toBe("Edit LEADER");
    expectTheBar(wrapper, "Save", "Cancel");
  });
});

describe("every form of fields is a group box, a chat line is not", () => {
  it("boxes the forms of Bulletins, Email and Objects in a fieldset with a legend; the chat line under a conversation is none", () => {
    const bulletinsTab = bulletins();
    expect(barOf(bulletinsTab).find("fieldset.composebox > legend").text()).toBe("Post a bulletin");
    const mail = email();
    expect(barOf(mail).find("fieldset.composebox > legend").text()).toBe("Write an email");
    mail.unmount();
    const { wrapper } = objects();
    expect(barOf(wrapper).find("fieldset.composebox").exists()).toBe(true);
    const chat = mount(MessageCompose, { props: { to: ["OH2ABC"], connected: true }, global: withDaemon() });
    expect(chat.find("fieldset").exists()).toBe(false);
    expect(chat.classes()).not.toContain("boxed");
  });

  it("gives every field of the Bulletins and Email boxes the row of the Settings fields: a label, the control and its (i)", () => {
    const rows = [...barOf(bulletins()).findAll(".field")];
    expect(rows.map((r) => r.find("label").text())).toEqual(["Kind", "Sent for", "Group", "Text"]);
    for (const row of rows) {
      expect(row.find(".field-control > .input").exists()).toBe(true);
      expect(row.find(".field-control .infotip").exists()).toBe(true);
    }
    const mail = email();
    const mailRows = [...barOf(mail).findAll(".field")];
    expect(mailRows.map((r) => r.find("label").text())).toEqual(["To", "Text"]);
    for (const row of mailRows) expect(row.find(".field-control .infotip").exists()).toBe(true);
    mail.unmount();
  });
});
