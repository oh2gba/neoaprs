// How a mail leaves, said truly (the Send on list with the Internet, the row's tag, the way a mail waits), the people
// who may mail the station (the fold, Add, remove, the text to copy) and a mail that arrives with a shortcut name.
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import EmailPane from "@/components/EmailPane.vue";
import type { MailPerson } from "@/lib/email";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import {
  attemptRow,
  configValues,
  igateState,
  incoming,
  message,
  radioRow,
  radiosTopic,
  status,
} from "@/test/fixtures";

beforeEach(() => localStorage.clear());
afterEach(() => document.body.replaceChildren());

const ONE = radiosTopic(radioRow(1, "kenwood-tnc2"));
const TWO = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"));
const ON = igateState({ gate: true, state: "connected" });
const OFF = igateState({ gate: false, state: "listening" });
const NEO: MailPerson = { name: "neo", address: "someone@example.org", added: true };

function pane(given: Given, props: Record<string, unknown> = {}) {
  const daemon = fakeDaemon(given);
  const wrapper = mount(EmailPane, {
    props: { thread: [], addresses: [], ...props },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  return { daemon, wrapper };
}
type Wrapper = ReturnType<typeof pane>["wrapper"];
const list = (wrapper: Wrapper) => wrapper.find<HTMLSelectElement>(".mailform .sendon-row select");
const offered = (wrapper: Wrapper) =>
  list(wrapper)
    .findAll("option")
    .map((option) => option.text());
const check = (wrapper: Wrapper) => wrapper.findAll("button").find((b) => b.text() === "Check email");

describe("Send on for email: the Internet beside the radios", () => {
  it("offers the Internet while it carries, beside one radio too, and not while it does not", async () => {
    const { daemon, wrapper } = pane({ radios: ONE, igate: ON, status: status({ email_radio: 1 }) });
    expect(offered(wrapper)).toEqual(["Packet", "Internet"]);
    expect(list(wrapper).element.value).toBe("1");
    await tell(daemon, { igate: OFF });
    expect(list(wrapper).exists()).toBe(false);
  });

  it("offers every radio that can send and the Internet with several", () => {
    const { wrapper } = pane({ radios: TWO, igate: ON, status: status({ email_radio: 1 }) });
    expect(offered(wrapper)).toEqual(["Packet", "Mercury", "Internet"]);
  });

  it("stores the Internet as 0, shows it as the way in force and leaves the radio of the daemon out of it", async () => {
    const { daemon, wrapper } = pane({ radios: TWO, igate: ON, status: status({ email_radio: 1 }) });
    await list(wrapper).setValue("0");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "email/radio": "0" } });
    await tell(daemon, { config: configValues({}, { "email/radio": "0" }), status: status({ email_radio: null }) });
    expect(list(wrapper).element.value).toBe("0");
    expect(check(wrapper)?.element.disabled).toBe(false);
  });

  it("keeps the Internet listed while it is the choice and cannot carry, and says why nothing goes", () => {
    const { wrapper } = pane({
      radios: TWO,
      igate: OFF,
      config: configValues({}, { "email/radio": "0" }),
      status: status({ email_radio: null }),
    });
    expect(offered(wrapper)).toEqual(["Packet", "Mercury", "Internet"]);
    expect(list(wrapper).element.value).toBe("0");
    expect([check(wrapper)?.element.disabled, check(wrapper)?.attributes("title")]).toEqual([
      true,
      "The Internet connection is not up",
    ]);
    expect(wrapper.find<HTMLButtonElement>("form.composebar button[type='submit']").element.disabled).toBe(true);
  });

  it("has the same list in the row of Check email and in the row of Add, a pick in either stored as the one way", async () => {
    const { daemon, wrapper } = pane({ radios: TWO, igate: ON, status: status({ email_radio: 1 }) });
    const rows = wrapper.findAll(".sendon-row");
    expect(rows).toHaveLength(3);
    const [, mail, people] = rows;
    expect(mail?.element.closest(".mailbox")).not.toBeNull();
    expect(people?.element.closest(".mail-people form")).not.toBeNull();
    for (const row of [mail, people]) {
      expect(row?.findAll("option").map((option) => option.text())).toEqual(["Packet", "Mercury", "Internet"]);
      expect(row?.find<HTMLSelectElement>("select").element.value).toBe("1");
    }
    expect(mail?.find("select").element.nextElementSibling?.textContent?.trim()).toBe("Check email");
    expect(people?.find("select").element.nextElementSibling?.textContent?.trim()).toBe("Add");
    expect(people?.findAll("input, select, button").map((one) => one.element.tagName)).toEqual([
      "INPUT",
      "INPUT",
      "SELECT",
      "BUTTON",
    ]);
    await mail?.find("select").setValue("2");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "email/radio": "2" } });
    expect(list(wrapper).element.value).toBe("2");
    const other = pane({ radios: TWO, igate: ON, status: status({ email_radio: 1 }) });
    await other.wrapper.find(".mail-people .sendon-row select").setValue("0");
    expect(other.daemon.send).toHaveBeenLastCalledWith({ cmd: "set_config", values: { "email/radio": "0" } });
  });

  it("shows no list for a station with no radio that sends: the Internet is the way, and it carries", () => {
    const { wrapper } = pane({ radios: radiosTopic(), igate: ON, status: status({ email_radio: null }) });
    expect(list(wrapper).exists()).toBe(false);
    expect(check(wrapper)?.element.disabled).toBe(false);
  });
});

describe("a sent mail says how it goes", () => {
  const row = (extra: Partial<Parameters<typeof message>[1]>) =>
    message(1, { to_call: "EMAIL-2", text: "jane@example.org hi", ...extra });
  const tagsOf = (wrapper: Wrapper) => wrapper.findAll(".mail-meta .tag").map((tag) => tag.text());

  it("names the Internet for an attempt over the Internet connection and the radio for one by radio", () => {
    const { wrapper } = pane(
      { radios: TWO, igate: ON },
      {
        thread: [
          row({
            id: 1,
            state: "acked",
            attempts: 1,
            attempts_detail: [attemptRow({ by_internet: true, radio_id: null })],
          }),
          row({ id: 2, state: "unconfirmed", attempts: 2, attempts_detail: [attemptRow({ radio_id: 2 })] }),
        ],
      },
    );
    expect(tagsOf(wrapper)).toEqual(["Mercury", "Internet"]);
  });

  it("says nothing for a mail with no attempt yet and no way known", () => {
    const { wrapper } = pane({ radios: TWO }, { thread: [row({ state: "sending", attempts: 0 })] });
    expect(tagsOf(wrapper)).toEqual([]);
  });
});

describe("the people who may mail the station", () => {
  const fold = (wrapper: Wrapper) => wrapper.find(".mail-people");

  it("is a closed fold under the bar with its (i) beside the heading, a list and the two fields, nothing explained", () => {
    const { wrapper } = pane({ radios: ONE }, { people: [NEO] });
    expect(fold(wrapper).find("summary").text()).toBe("Who may email you");
    expect(fold(wrapper).find("summary button").exists()).toBe(false);
    expect(wrapper.find(".peoplebox > .peoplebox-info .info-toggle").attributes("aria-label")).toBe(
      "About Who may email you",
    );
    expect(fold(wrapper).find("details").element.hasAttribute("open")).toBe(false);
    expect(fold(wrapper).find(".mail-people-body").isVisible()).toBe(false);
    expect(
      fold(wrapper)
        .findAll(".person")
        .map((p) => p.text()),
    ).toEqual([expect.stringContaining("neo")]);
    expect(
      fold(wrapper)
        .findAll("input")
        .map((i) => i.attributes("aria-label")),
    ).toEqual(["Name", "Email address"]);
  });

  it("adds a person with Add once both fields are a name and an address, and clears the fields", async () => {
    const { wrapper } = pane({ radios: ONE });
    const add = fold(wrapper).find<HTMLButtonElement>("form button[type='submit']");
    const [name, address] = fold(wrapper).findAll<HTMLInputElement>("form input");
    expect(add.element.disabled).toBe(true);
    await name?.setValue("neo");
    await address?.setValue("not an address");
    expect(add.element.disabled).toBe(true);
    await address?.setValue("someone@example.org");
    expect(add.element.disabled).toBe(false);
    await fold(wrapper).find("form").trigger("submit");
    expect(wrapper.emitted("addPerson")).toEqual([["neo", "someone@example.org"]]);
    expect([name?.element.value, address?.element.value]).toEqual(["", ""]);
  });

  it("offers Add only while a mail could go, as Send does: not while the chosen Internet does not carry", async () => {
    const { wrapper } = pane({
      radios: TWO,
      igate: OFF,
      config: configValues({}, { "email/radio": "0" }),
      status: status({ email_radio: null }),
    });
    const [name, address] = fold(wrapper).findAll<HTMLInputElement>("form input");
    await name?.setValue("neo");
    await address?.setValue("someone@example.org");
    expect(fold(wrapper).find<HTMLButtonElement>("form button[type='submit']").element.disabled).toBe(true);
  });

  it("says a person waits for the gateway until it has answered", () => {
    const { wrapper } = pane({ radios: ONE }, { people: [{ ...NEO, added: false }] });
    expect(fold(wrapper).find(".person-state").text()).toBe("Waiting for the gateway");
    const { wrapper: done } = pane({ radios: ONE }, { people: [NEO] });
    expect(done.find(".person-state").exists()).toBe(false);
  });

  it("removes a person after a second press", async () => {
    const { wrapper } = pane({ radios: ONE }, { people: [NEO] });
    const trash = () => fold(wrapper).find(".person .xbtn");
    expect(trash().attributes("aria-label")).toBe("Remove neo");
    await trash().trigger("click");
    expect(wrapper.emitted("removePerson")).toBeUndefined();
    await trash().trigger("click");
    expect(wrapper.emitted("removePerson")).toEqual([["neo"]]);
  });

  it("copies the text that tells the person how to mail the station", async () => {
    const written = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { value: { writeText: written }, configurable: true });
    const { wrapper } = pane({ radios: ONE, status: status({ call: "oh2gba" }) }, { people: [NEO] });
    await fold(wrapper).find(".person .btn").trigger("click");
    expect(written).toHaveBeenCalledWith(
      [
        "To email my radio station OH2GBA, send a mail like this (a plain reply to my mail does not get through):",
        "",
        "From: someone@example.org",
        "To: aprsemail2@ae5pl.net",
        "Subject: OH2GBA:your text",
        "",
        "In the body of the mail, write: userid:neo:",
      ].join("\n"),
    );
  });

  it("offers the names in To, with no forget button, before the addresses used", async () => {
    const { wrapper } = pane({ radios: ONE }, { people: [NEO], addresses: ["jane@example.org"] });
    await wrapper.find("#mail-to").trigger("focus");
    const shownIn = () =>
      wrapper.findAll(".suggestion").map((i) => [i.find(".suggestion-pick").text(), i.find(".xbtn").exists()]);
    expect(shownIn()).toEqual([
      ["neo", false],
      ["jane@example.org", true],
    ]);
    await wrapper.find("#mail-to").setValue("neo");
    expect(shownIn()).toEqual([]);
  });
});

describe("a mail that arrives with a shortcut name", () => {
  it("shows as from the address of the shortcut with only the text under it", () => {
    const { wrapper } = pane(
      { radios: ONE },
      { people: [NEO], thread: [incoming(2, "EMAIL-2", { text: "neo Mail test one." })] },
    );
    const mail = wrapper.find(".mail");
    expect([mail.find(".mail-title").text(), mail.find(".mail-text").text()]).toEqual([
      "From someone@example.org",
      "Mail test one.",
    ]);
  });

  it("leaves the gateway's own answers as they are, also one that starts with a shortcut name", () => {
    const { wrapper } = pane(
      { radios: ONE },
      { people: [NEO], thread: [incoming(2, "EMAIL-2", { text: "neo added." })] },
    );
    expect(wrapper.find(".mail-title").text()).toBe("From EMAIL-2");
  });
});
