import { afterEach, describe, expect, it } from "vitest";
import { setLocale } from "@/i18n";
import { LOCALES } from "@/i18n/locales";
import { hourMinuteText } from "@/lib/format";
import { pskLook } from "@/lib/pskstatus";
import type { PskRadioState } from "@/protocol/protocol";

const AT = "2026-12-01T12:02:00Z";
const row = (state: PskRadioState["state"], over: Partial<PskRadioState> = {}): PskRadioState => ({
  state,
  last_at: null,
  last_count: 0,
  sent: 0,
  failed_at: null,
  reported: [],
  ...over,
});

afterEach(() => setLocale("en"));

describe("the status of a radio's reports to PSK Reporter", () => {
  it("says each state the daemon tells in a word, its colour and a line", () => {
    const time = hourMinuteText(AT);
    const looks = [
      row("off"),
      row("waiting"),
      row("reporting", { last_at: AT, last_count: 5, sent: 12 }),
      row("no_call"),
      row("no_position"),
      row("no_dial"),
      row("failed", { failed_at: AT }),
    ].map((r) => {
      const look = pskLook(r);
      return [look.state, look.tone, look.line];
    });
    expect(looks).toEqual([
      ["stopped", "tnc-stopped", "Off"],
      ["waiting", "tnc-waiting", "Nothing to report yet"],
      ["reporting", "tnc-connected", `Last report ${time} · 5 stations`],
      ["waiting", "tnc-waiting", "Held back: no call set"],
      ["waiting", "tnc-waiting", "Held back: the station has no position"],
      ["waiting", "tnc-waiting", "Held back: no frequency known"],
      ["waiting", "tnc-waiting", `Sending failed at ${time}`],
    ]);
    expect(pskLook(undefined).tone).toBe("tnc-stopped");
  });

  it("has the latest round and the reports sent behind the arrow once one went, and nothing before", () => {
    const time = hourMinuteText(AT);
    const sent = pskLook(row("failed", { last_at: AT, last_count: 1, sent: 1, failed_at: AT }));
    expect([sent.last, sent.sent]).toEqual([`Last report: ${time}, 1 station`, "Sent: 1 report since NeoAPRS started"]);
    const none = pskLook(row("waiting"));
    expect([none.last, none.sent]).toEqual(["", ""]);
  });

  it("has words for every state in every language, never a key", () => {
    for (const locale of LOCALES) {
      setLocale(locale.code);
      for (const state of ["off", "waiting", "reporting", "no_call", "no_position", "no_dial", "failed"] as const) {
        const look = pskLook(row(state, { last_at: AT, last_count: 2, sent: 2, failed_at: AT }));
        for (const text of [look.state, look.line, look.last, look.sent])
          expect(text, `${locale.code} ${state}`).not.toMatch(/settings\.psk|\{/);
      }
    }
  });
});
