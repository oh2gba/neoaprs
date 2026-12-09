// The layout of the box to write in on every tab (Bulletins, Email, Objects; Messages is the
// model): the list fills the tab, the box is the last thing in it, and in the box the last row is
// the row that sends: the radio, the button right after it and the counter at the right end. The
// behaviour of each box is tested with its tab.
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

/** The last row of the fields is the row that sends: its one button, the primary one that submits,
 * stands first in the control column (one radio: no list), and the counter ends the row; no line
 * under the fields. */
function expectTheBar(wrapper: VueWrapper, primary: string): void {
  const fields = barOf(wrapper).find(".composebar-fields").element;
  const row = fields.lastElementChild;
  expect(row?.classList.contains("sendon-row")).toBe(true);
  const act = row?.querySelector(".sendon-act");
  const buttons = [...(act?.querySelectorAll("button") ?? [])];
  expect(buttons).toHaveLength(1);
  const [button] = buttons;
  expect(button?.textContent?.trim()).toBe(primary);
  expect(button?.classList.contains("primary")).toBe(true);
  expect(button?.getAttribute("type")).toBe("submit");
  expect(act?.querySelector(".sendon-pair")?.firstElementChild).toBe(button);
  expect(act?.lastElementChild?.classList.contains("compose-left")).toBe(true);
  expect(barOf(wrapper).find(".composebar-foot").exists()).toBe(false);
}

describe("Bulletins", () => {
  it("has the board and under it, last in the tab, the box with the counter and Post at its right", () => {
    const wrapper = bulletins();
    expectAtTheBottom(wrapper, ".boardpane");
    expectTheBar(wrapper, "Post");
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
  it("has first in the tab the box with the counter and Send at its right, with no button to open it, and under it the box Mail with the list", () => {
    const wrapper = email();
    expect(kids(wrapper)[0]).toBe(barOf(wrapper).element);
    expect(kids(wrapper)[1]?.matches("fieldset.mailbox")).toBe(true);
    expect(wrapper.find("fieldset.mailbox .maillist-wrap").exists()).toBe(true);
    expectTheBar(wrapper, "Send");
    expect(barOf(wrapper).find(".compose-left").text()).toMatch(/left$/);
    wrapper.unmount();
  });

  it("lists the mail newest first, the newest at the top next to the box", () => {
    const wrapper = email();
    expect(wrapper.findAll(".mail").map((m) => m.find(".mail-title").text())).toEqual([
      "From bob@example.org",
      "To jane@example.com",
    ]);
    const newest = wrapper.findAll(".mail")[0]?.element ?? document.body;
    expect(newest.compareDocumentPosition(barOf(wrapper).element) & Node.DOCUMENT_POSITION_PRECEDING).toBeTruthy();
    wrapper.unmount();
  });

  it("puts mail that comes in at the top of the list", async () => {
    const wrapper = email();
    await wrapper.setProps({
      thread: [...(wrapper.props("thread") as []), incoming(3, "EMAIL-2", { text: "bob@example.org Again" })],
    });
    expect(wrapper.findAll(".mail")[0]?.find(".mail-text").text()).toBe("Again");
    wrapper.unmount();
  });

  it("opens the suggestions of the address under its field", async () => {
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
  it("has the form first in the tab, in its own box, its last row Add and the counter, no Cancel (the map button is in its Location row)", () => {
    const { wrapper } = objects();
    const list = wrapper.find(".objectlist").element;
    expect(list.firstElementChild).toBe(barOf(wrapper).element);
    expectTheBar(wrapper, "Add");
    expect(
      barOf(wrapper)
        .findAll("button")
        .some((b) => b.text() === "Cancel"),
    ).toBe(false);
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
    expectTheBar(wrapper, "Save");
  });
});

describe("every form of fields is a group box, a chat line is not", () => {
  it("boxes the forms of Bulletins, Email and Objects in a fieldset with a legend; the chat line under a conversation is none", () => {
    const bulletinsTab = bulletins();
    expect(barOf(bulletinsTab).find("fieldset.composebox > legend").text()).toBe("Post a bulletin");
    const mail = email();
    expect(barOf(mail).find("fieldset.composebox > legend > span").text()).toBe("Write an email");
    mail.unmount();
    const { wrapper } = objects();
    expect(barOf(wrapper).find("fieldset.composebox").exists()).toBe(true);
    const chat = mount(MessageCompose, { props: { to: ["OH2ABC"], connected: true }, global: withDaemon() });
    expect(chat.find("fieldset").exists()).toBe(false);
    expect(chat.classes()).not.toContain("boxed");
  });

  it("gives every field of the Bulletins and Email boxes the row of the Settings fields: a label, the control and its (i)", () => {
    const rows = [...barOf(bulletins()).findAll(".field:not(.sendon-row)")];
    expect(rows.map((r) => r.find("label").text())).toEqual(["Kind", "Sent for", "Group", "Text"]);
    for (const row of rows) expect(row.find(".field-control > .input").exists()).toBe(true);
    expect(rows.map((row) => row.find(".field-control .infotip").exists())).toEqual([true, true, true, false]);
    const mail = email();
    const mailRows = [...barOf(mail).findAll(".field:not(.sendon-row)")];
    expect(mailRows.map((r) => r.find("label").text())).toEqual(["To", "Text"]);
    for (const row of mailRows) expect(row.find(".field-control .infotip").exists()).toBe(true);
    mail.unmount();
  });
});
