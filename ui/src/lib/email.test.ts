import { describe, expect, it } from "vitest";
import { message } from "@/test/fixtures";
import {
  ADDRESSES_KEPT,
  GET_HELD,
  canAddPerson,
  canSendEmail,
  emailBytesLeft,
  emailLine,
  checkingMail,
  forgetAddress,
  isCheck,
  isNotConfirmed,
  mailMarkOf,
  parseAddresses,
  parsePeople,
  rememberAddress,
  sentNoAnswer,
  shortcutOf,
} from "@/lib/email";

describe("the line to the gateway", () => {
  it("is the addressee, a space and the text", () => {
    expect(emailLine("jane@example.com", "Hello")).toBe("jane@example.com Hello");
    expect(emailLine(" me ", "Hello")).toBe("me Hello");
  });

  it("counts the addressee, the space and the text of the 67 bytes, in UTF-8", () => {
    expect(emailBytesLeft("", "")).toBe(66);
    expect(emailBytesLeft("me", "Hello")).toBe(67 - 8);
    expect(emailBytesLeft("jane@example.com", "x".repeat(50))).toBe(0);
    expect(emailBytesLeft("jane@example.com", "x".repeat(49) + "å")).toBe(-1);
    expect(emailBytesLeft("jörg@example.com", "Hello")).toBe(67 - 17 - 1 - 5);
  });
});

describe("canSendEmail", () => {
  it("is on with the TNC connected, an addressee and a text that fit", () => {
    expect(canSendEmail(true, "jane@example.com", "Hello")).toBe(true);
    expect(canSendEmail(true, "me", "x".repeat(64))).toBe(true);
  });

  it("is off with the TNC not connected, with no addressee, with no text, or with an addressee of two words", () => {
    expect(canSendEmail(false, "me", "Hello")).toBe(false);
    expect(canSendEmail(true, "", "Hello")).toBe(false);
    expect(canSendEmail(true, "   ", "Hello")).toBe(false);
    expect(canSendEmail(true, "me", "")).toBe(false);
    expect(canSendEmail(true, "me", "   ")).toBe(false);
    expect(canSendEmail(true, "me too", "Hello")).toBe(false);
  });

  it("is off when the line passes 67 bytes, and on at exactly 67", () => {
    expect(canSendEmail(true, "me", "x".repeat(64))).toBe(true);
    expect(canSendEmail(true, "me", "x".repeat(65))).toBe(false);
    expect(canSendEmail(true, "me", "x".repeat(63) + "å")).toBe(false);
  });
});

describe("isCheck", () => {
  it("is the get of Check email, in any letters and with blanks round it, and no other text", () => {
    expect([isCheck("get"), isCheck(" GET "), isCheck("get mail"), isCheck("me get"), isCheck("")]).toEqual([
      true,
      true,
      false,
      false,
      false,
    ]);
    expect(GET_HELD).toBe("get");
  });
});

describe("checkingMail", () => {
  const get = (state: "sending" | "unconfirmed" | "acked", extra = {}) =>
    message(1, { to_call: "EMAIL-2", text: GET_HELD, state, ...extra });
  it("is true only while a get of ours is still being sent", () => {
    expect(checkingMail([get("sending")])).toBe(true);
    expect(checkingMail([get("unconfirmed"), get("acked")])).toBe(false);
    expect(checkingMail([get("sending", { direction: "in", state: "received" })])).toBe(false);
    expect(checkingMail([message(2, { to_call: "EMAIL-2", text: "jane@example.com hi" })])).toBe(false);
    expect(checkingMail([])).toBe(false);
  });
});

describe("the addressees used before", () => {
  it("puts the newest first, once, whatever the letters", () => {
    expect(rememberAddress([], "me")).toEqual(["me"]);
    expect(rememberAddress(["me", "a@b.c"], "a@b.c")).toEqual(["a@b.c", "me"]);
    expect(rememberAddress(["me", "Jane"], "jane")).toEqual(["jane", "me"]);
    expect(rememberAddress(["me"], "  ")).toEqual(["me"]);
  });

  it("keeps at most ADDRESSES_KEPT, dropping the oldest", () => {
    let list: string[] = [];
    for (let i = 0; i < ADDRESSES_KEPT + 3; i++) list = rememberAddress(list, `n${i}`);
    expect(list).toHaveLength(ADDRESSES_KEPT);
    expect(list[0]).toBe(`n${ADDRESSES_KEPT + 2}`);
    expect(list).not.toContain("n0");
  });

  it("forgets one and leaves the rest in order", () => {
    expect(forgetAddress(["c", "b", "a"], "b")).toEqual(["c", "a"]);
    expect(forgetAddress(["a"], "x")).toEqual(["a"]);
  });

  it("reads what was stored and nothing wrong", () => {
    expect(parseAddresses('["a@b.c","me"]')).toEqual(["a@b.c", "me"]);
    expect(parseAddresses(null)).toEqual([]);
    expect(parseAddresses("not json")).toEqual([]);
    expect(parseAddresses('{"a":1}')).toEqual([]);
    expect(parseAddresses('["a", 3, "", null, "b"]')).toEqual(["a", "b"]);
  });
});

describe("a mail that got no ack", () => {
  const to = (state: "failed" | "unconfirmed" | "acked" | "rejected" | "sending" | "cancelled", attempts: number) =>
    message(1, { to_call: "EMAIL-2", state, attempts, attempts_max: Math.max(attempts, 1) });

  it("is sent, not confirmed, whether it was given few attempts (unconfirmed) or many (failed)", () => {
    expect(isNotConfirmed(to("unconfirmed", 2))).toBe(true);
    expect(isNotConfirmed(to("failed", 6))).toBe(true);
    expect([to("acked", 1), to("rejected", 1), to("sending", 1), to("cancelled", 1)].map(isNotConfirmed)).toEqual([
      false,
      false,
      false,
      false,
    ]);
  });

  it("has the hollow check, not the cross, and says why", () => {
    for (const row of [to("unconfirmed", 2), to("failed", 6)]) {
      expect(mailMarkOf(row)?.kind).toBe("hollow");
      expect(mailMarkOf(row)?.title).toBe("Sent, no answer heard");
    }
  });

  it("is the cross for a mail too long for the radio, which never went", () => {
    const mark = mailMarkOf({ ...to("failed", 0), failure: "too_long_for_radio" });
    expect(mark).toEqual({ kind: "cross", title: "Too long for the radio" });
  });

  it("is told as the Messages tab tells the other states", () => {
    expect(mailMarkOf(to("rejected", 1))?.kind).toBe("cross");
    expect(mailMarkOf(to("acked", 1))?.kind).toBe("check");
    expect(mailMarkOf(message(2, { direction: "in", state: "received" }))).toBeNull();
  });
});

describe("canSendEmail and the characters of the line", () => {
  it("is off for an address or a text the daemon would refuse", () => {
    expect(canSendEmail(true, "a@b.fi", "Hei")).toBe(true);
    expect(canSendEmail(true, "a@b.fi", "Hyvää")).toBe(false);
    expect(canSendEmail(true, "ä@b.fi", "Hei")).toBe(false);
    expect(canSendEmail(true, "a@b.fi", "x|y")).toBe(false);
  });
});

describe("the people who may mail the station", () => {
  const people = [{ name: "neo", address: "someone@example.org" }];
  const to = (state: "failed" | "unconfirmed" | "acked", attempts: number) =>
    message(1, { to_call: "EMAIL-2", state, attempts, attempts_max: Math.max(attempts, 1) });

  it("reads a text that starts with a shortcut name as from that address, in any case", () => {
    expect(shortcutOf("neo Mail test one.", people)).toEqual({ person: people[0], rest: "Mail test one." });
    expect(shortcutOf("NEO hi", people)?.rest).toBe("hi");
  });

  it("does not read the gateway's answers, a text of other words or a name alone as a mail", () => {
    expect(shortcutOf("neo added.", people)).toBeNull();
    expect(shortcutOf("neo removed", people)).toBeNull();
    expect(shortcutOf("No unacked email messages.", people)).toBeNull();
    expect(shortcutOf("neo", people)).toBeNull();
  });

  it("tells which name and address the gateway takes", () => {
    expect(canAddPerson("neo", "someone@example.org")).toBe(true);
    expect(canAddPerson("", "someone@example.org")).toBe(false);
    expect(canAddPerson("a b", "someone@example.org")).toBe(false);
    expect(canAddPerson("neo", "someone")).toBe(false);
    expect(canAddPerson("get", "someone@example.org")).toBe(false);
    expect(canAddPerson("ne|o", "someone@example.org")).toBe(false);
    expect(canAddPerson("neo", `${"a".repeat(60)}@example.org`)).toBe(false);
  });

  it("tells a mail that was sent and got no answer from one that failed for another reason", () => {
    expect(sentNoAnswer(to("unconfirmed", 2))).toBe(true);
    expect(sentNoAnswer(to("failed", 6))).toBe(true);
    expect(sentNoAnswer({ ...to("failed", 1), failure: "too_long_for_radio" })).toBe(false);
    expect(sentNoAnswer(to("acked", 1))).toBe(false);
  });

  it("reads the stored list and drops what is no person", () => {
    expect(
      parsePeople(JSON.stringify([{ name: "neo", address: "a@example.org", added: true }, 3, { name: "" }])),
    ).toEqual([{ name: "neo", address: "a@example.org", added: true }]);
    expect(parsePeople("nonsense")).toEqual([]);
    expect(parsePeople(null)).toEqual([]);
  });
});
