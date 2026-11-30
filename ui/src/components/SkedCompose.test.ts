import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import SkedCompose from "@/components/SkedCompose.vue";
import { setViewerZone, takeClock } from "@/lib/format";
import { DIAL } from "@/lib/skeds";
import type { SkedsState } from "@/protocol/protocol";
import { configValues } from "@/test/fixtures";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";
import { NOW, fmRow, hfRow, radiosTopic, rigRow, sked, skedsState } from "@/test/fixtures";
import { cssRule } from "@/test/css";

// The fixtures' time is Wednesday 21 October 2026, 12:00 UTC: the form opens on that day, from
// 12:00 to 13:00, on 3.5850 MHz USB (80 m, the first of the list). The station's clock is UTC
// unless a test says otherwise; the viewer is in Helsinki, three hours ahead that day.
const UTC = { "units/utc": "true" };
let daemon: FakeDaemon;
beforeEach(() => {
  takeClock(UTC);
  daemon = fakeDaemon({ skeds: skedsState() });
});
const sent = (cmd: string) =>
  daemon.send.mock.calls.map(([command]) => command).filter((command) => command.cmd === cmd);

function form(state: Partial<SkedsState> = {}) {
  daemon.skeds.value = skedsState([], state);
  return mount(SkedCompose, { global: withDaemon(daemon), attachTo: document.body });
}
const post = (wrapper: ReturnType<typeof form>) => wrapper.find("button[type='submit']");
const select = (wrapper: ReturnType<typeof form>, id: string) => wrapper.find<HTMLSelectElement>(`#${id}`);

describe("SkedCompose", () => {
  it("is a dialog titled Plan a test with the day, the time with its label saying UTC, the frequency and the note, Post and Cancel", () => {
    const wrapper = form();
    expect(wrapper.find("[role='dialog'] h2").text()).toBe("Plan a test");
    expect(wrapper.find("legend").exists()).toBe(false);
    expect(wrapper.findAll("footer button").map((b) => b.text())).toEqual(["Post", "Cancel"]);
    expect(wrapper.findAll("label").map((l) => l.text())).toEqual(["Day", "Time (UTC)", "Frequency", "Dial", "Note"]);
    expect(post(wrapper).text()).toBe("Post");
    expect(wrapper.find("#sked-from").attributes("aria-label")).toBe("From");
    expect(wrapper.find("#sked-to").attributes("aria-label")).toBe("To");
  });

  it("is built of selects, the dial's number and one line for the note: no date or time field", () => {
    const wrapper = form();
    expect(wrapper.findAll("select")).toHaveLength(4);
    expect(wrapper.findAll("input").map((i) => i.attributes("id"))).toEqual(["sked-dial", "sked-note"]);
    expect(wrapper.find("input[type='date'], input[type='time'], input[type='datetime-local']").exists()).toBe(false);
  });

  it("offers the next 30 UTC days, today first, written in the language of the page", () => {
    const wrapper = form();
    const options = select(wrapper, "sked-day").findAll("option");
    expect(options).toHaveLength(30);
    expect(options[0]?.text()).toBe("Wed 21 Oct");
    expect(options[0]?.element.value).toBe("2026-10-21");
    expect(options.at(-1)?.element.value).toBe("2026-11-19");
  });

  it("offers the half hours for From and To", () => {
    const wrapper = form();
    for (const id of ["sked-from", "sked-to"]) {
      const times = select(wrapper, id).findAll("option");
      expect(times).toHaveLength(48);
      expect(times[0]?.text()).toBe("00:00");
      expect(times[47]?.text()).toBe("23:30");
    }
  });

  it("opens on today, from the next half hour for an hour, on the first dial the project suggests, with Post on", () => {
    const wrapper = form();
    expect(select(wrapper, "sked-day").element.value).toBe("2026-10-21");
    expect(select(wrapper, "sked-from").element.value).toBe("12:00");
    expect(select(wrapper, "sked-to").element.value).toBe("13:00");
    expect(select(wrapper, "sked-frequency").element.value).toBe("3.5850 MHz USB");
    expect(post(wrapper).attributes("disabled")).toBeUndefined();
  });

  it("offers the suggested frequencies with their bands, and Other", () => {
    const options = select(form(), "sked-frequency").findAll("option");
    expect(options.map((o) => o.text())).toEqual([
      "3.5850 MHz USB (80 m)",
      "7.0541 MHz USB (40 m)",
      "14.1070 MHz USB (20 m)",
      "28.1800 MHz USB (10 m)",
      "50.6200 MHz USB (6 m)",
      "Other",
    ]);
  });

  it("posts what is chosen with one command, and never the call", async () => {
    const wrapper = form();
    await select(wrapper, "sked-day").setValue("2026-10-24");
    await select(wrapper, "sked-from").setValue("18:00");
    await select(wrapper, "sked-to").setValue("20:30");
    await select(wrapper, "sked-frequency").setValue("14.1070 MHz USB");
    await wrapper.find("#sked-note").setValue("  Mercury, 10 W ");
    await wrapper.find("form").trigger("submit");
    expect(sent("sked_post")).toEqual([
      {
        cmd: "sked_post",
        from: "2026-10-24T18:00:00Z",
        to: "2026-10-24T20:30:00Z",
        dial: "14.1070 MHz USB",
        note: "Mercury, 10 W",
      },
    ]);
    expect(Object.keys(sent("sked_post")[0] ?? {})).not.toContain("call");
  });

  it("takes a To that is not after From as the next day", async () => {
    const wrapper = form();
    await select(wrapper, "sked-from").setValue("22:00");
    await select(wrapper, "sked-to").setValue("02:00");
    await wrapper.find("form").trigger("submit");
    expect(sent("sked_post")).toMatchObject([{ from: "2026-10-21T22:00:00Z", to: "2026-10-22T02:00:00Z" }]);
  });

  it("marks the To and turns Post off for a sked that has ended, and has it on for one that runs", async () => {
    const wrapper = form();
    await select(wrapper, "sked-from").setValue("08:00");
    await select(wrapper, "sked-to").setValue("10:00");
    expect(select(wrapper, "sked-to").classes()).toContain("invalid");
    expect(select(wrapper, "sked-from").classes()).not.toContain("invalid");
    expect(post(wrapper).attributes("disabled")).toBeDefined();
    await wrapper.find("form").trigger("submit");
    expect(sent("sked_post")).toEqual([]);
    await select(wrapper, "sked-to").setValue("13:00");
    expect(select(wrapper, "sked-to").classes()).not.toContain("invalid");
    expect(post(wrapper).attributes("disabled")).toBeUndefined();
  });

  describe("the frequency", () => {
    it("opens on the frequency of the station's Mercury radio, as its control reads it, else the radio's last choice", () => {
      daemon.radios.value = radiosTopic(fmRow(), hfRow({ rig: rigRow({ hz: 14_107_030 }) }));
      expect(select(form(), "sked-frequency").element.value).toBe("14.1070 MHz USB");
      document.body.innerHTML = "";
      daemon.radios.value = radiosTopic(fmRow(), hfRow({ rig: rigRow({ hz: 10_147_300 }) }));
      const off = form();
      expect([
        select(off, "sked-frequency").element.value,
        off.find<HTMLInputElement>("#sked-dial").element.value,
      ]).toEqual(["other", "10.1473"]);
    });

    it("keeps the row of the number in every state: greyed with the dial's number, open and empty with Other", async () => {
      const wrapper = form();
      const number = () => wrapper.find<HTMLInputElement>("#sked-dial");
      const rows = () => wrapper.findAll(".field").length;
      const before = rows();
      expect(number().element.disabled).toBe(true);
      expect(number().element.value).toBe("3.5850");
      expect(number().element.closest(".field")?.classList.contains("disabled")).toBe(true);
      await select(wrapper, "sked-frequency").setValue("other");
      expect(rows()).toBe(before);
      expect(number().element.disabled).toBe(false);
      expect(number().element.value).toBe("");
      expect(number().attributes("placeholder")).toBeUndefined();
      expect(wrapper.find("#sked-dial").element.nextElementSibling?.outerHTML).toBe(
        '<span class="unit muted">MHz</span>',
      );
      expect(post(wrapper).attributes("disabled")).toBeDefined(); // (nothing typed yet)
      expect(wrapper.find("#sked-dial").classes()).not.toContain("invalid");
      await select(wrapper, "sked-frequency").setValue("14.1070 MHz USB");
      expect(rows()).toBe(before);
      expect(number().element.disabled).toBe(true);
      expect(number().element.value).toBe("14.1070");
      expect(post(wrapper).attributes("disabled")).toBeUndefined();
      await wrapper.find("form").trigger("submit");
      expect(sent("sked_post")).toMatchObject([{ dial: "14.1070 MHz USB" }]);
    });

    it.each([
      ["28.140", "28.1400 MHz USB"],
      ["28.14", "28.1400 MHz USB"],
      ["28,140", "28.1400 MHz USB"],
      ["7.0541", "7.0541 MHz USB"],
    ])("posts the number typed (%s) as the board's dial, always USB", async (typed, dial) => {
      const wrapper = form();
      await select(wrapper, "sked-frequency").setValue("other");
      await wrapper.find("#sked-dial").setValue(typed);
      expect(wrapper.find("#sked-dial").classes()).not.toContain("invalid");
      await wrapper.find("form").trigger("submit");
      expect(sent("sked_post")).toMatchObject([{ dial }]);
      expect((sent("sked_post")[0] as { dial: string }).dial).toMatch(DIAL);
    });

    it.each(["7.05412", "28.14a", "abc", "7.0541 MHz USB"])(
      "marks %j, which is not a number of MHz with at most four decimals, and keeps Post off; the row keeps its shape",
      async (typed) => {
        const wrapper = form();
        await select(wrapper, "sked-frequency").setValue("other");
        const row = () =>
          wrapper
            .find("#sked-dial")
            .element.closest(".field")
            ?.innerHTML.replace(/ ?invalid/g, "");
        await wrapper.find("#sked-dial").setValue("28.140");
        const shape = row()?.replace(/value="[^"]*"/, "");
        await wrapper.find("#sked-dial").setValue(typed);
        expect(wrapper.find("#sked-dial").classes()).toContain("invalid");
        expect(post(wrapper).attributes("disabled")).toBeDefined();
        expect(row()?.replace(/value="[^"]*"/, "")).toBe(shape);
        await wrapper.find("form").trigger("submit");
        expect(sent("sked_post")).toEqual([]);
      },
    );

    it("leaves an empty dial unmarked and Post off", async () => {
      const wrapper = form();
      await select(wrapper, "sked-frequency").setValue("other");
      await wrapper.find("#sked-dial").setValue("");
      expect(wrapper.find("#sked-dial").classes()).not.toContain("invalid");
      expect(post(wrapper).attributes("disabled")).toBeDefined();
    });

    it("types the dial where the project suggests none", async () => {
      const wrapper = form({ frequencies: [] });
      expect(wrapper.find("#sked-dial").exists()).toBe(true);
      expect(
        select(wrapper, "sked-frequency")
          .findAll("option")
          .map((o) => o.text()),
      ).toEqual(["Other"]);
      await wrapper.find("#sked-dial").setValue("7.0541");
      expect(post(wrapper).attributes("disabled")).toBeUndefined();
    });

    it("keeps Other where it was chosen when the board is told again", async () => {
      const wrapper = form();
      await select(wrapper, "sked-frequency").setValue("other");
      await tell(daemon, { skeds: skedsState([sked("a")]) });
      expect(select(wrapper, "sked-frequency").element.value).toBe("other");
      expect(wrapper.find("#sked-dial").exists()).toBe(true);
    });

    it("starts on the first dial when the list arrives after the form is made", async () => {
      daemon.skeds.value = null;
      const wrapper = mount(SkedCompose, { global: withDaemon(daemon) });
      expect(post(wrapper).attributes("disabled")).toBeDefined();
      await tell(daemon, { skeds: skedsState() });
      expect(select(wrapper, "sked-frequency").element.value).toBe("3.5850 MHz USB");
      expect(post(wrapper).attributes("disabled")).toBeUndefined();
    });
  });

  describe("the note", () => {
    it("counts the characters it has left and takes no more: a paste is cut at the limit", async () => {
      const wrapper = form();
      expect(wrapper.find(".compose-left").text()).toBe("80 left");
      await wrapper.find("#sked-note").setValue("Mercury, 10 W");
      expect(wrapper.find(".compose-left").text()).toBe("67 left");
      await wrapper.find("#sked-note").setValue("x".repeat(81));
      expect(wrapper.find<HTMLInputElement>("#sked-note").element.value).toBe("x".repeat(80));
      expect(wrapper.find(".compose-left").text()).toBe("0 left");
      expect(post(wrapper).attributes("disabled")).toBeUndefined();
    });

    it("may be empty", async () => {
      const wrapper = form();
      await wrapper.find("form").trigger("submit");
      expect(sent("sked_post")).toMatchObject([{ note: "" }]);
    });

    it("is cleared when the daemon has the sked, and stays when it has not", async () => {
      const wrapper = form();
      await wrapper.find("#sked-note").setValue("Mercury");
      await wrapper.find("form").trigger("submit");
      const [command] = sent("sked_post") as { from: string; to: string; dial: string }[];
      await tell(daemon, {
        skeds: skedsState([sked("x", { ours: false, from: command?.from, to: command?.to, dial: command?.dial })]),
      });
      // somebody else's sked of the same times is not ours
      expect(wrapper.find<HTMLInputElement>("#sked-note").element.value).toBe("Mercury");
      await tell(daemon, {
        skeds: skedsState([sked("y", { ours: true, from: command?.from, to: command?.to, dial: command?.dial })]),
      });
      expect(wrapper.find<HTMLInputElement>("#sked-note").element.value).toBe("");
    });

    it("is kept when it was changed after Post was pressed", async () => {
      const wrapper = form();
      await wrapper.find("#sked-note").setValue("Mercury");
      await wrapper.find("form").trigger("submit");
      await wrapper.find("#sked-note").setValue("something else");
      const [command] = sent("sked_post") as { from: string; to: string; dial: string }[];
      await tell(daemon, {
        skeds: skedsState([sked("y", { ours: true, from: command?.from, to: command?.to, dial: command?.dial })]),
      });
      expect(wrapper.find<HTMLInputElement>("#sked-note").element.value).toBe("something else");
    });
  });

  describe("when Post is off", () => {
    it("is off while there is no call, or a placeholder, and on with one", async () => {
      const wrapper = form();
      await tell(daemon, { call: null });
      expect(post(wrapper).attributes("disabled")).toBeDefined();
      await tell(daemon, { call: "N0CALL" });
      expect(post(wrapper).attributes("disabled")).toBeDefined();
      await tell(daemon, { call: "OH2GBA" });
      expect(post(wrapper).attributes("disabled")).toBeUndefined();
    });

    it("is off while the board cannot be reached or the check is off, and says nothing about it", () => {
      for (const state of ["offline", "off"] as const) {
        const wrapper = form({ state });
        expect(post(wrapper).attributes("disabled"), state).toBeDefined();
        expect(post(wrapper).attributes("title")).toBeUndefined();
        expect(wrapper.text()).not.toMatch(/offline|reach|error/i);
      }
    });

    it("is not off for RX only: nothing here is sent by radio", async () => {
      const wrapper = form();
      await tell(daemon, { config: configValues({ "station/transmit": "false" }) });
      expect(post(wrapper).attributes("disabled")).toBeUndefined();
      expect(post(wrapper).attributes("title")).toBeUndefined();
      await wrapper.find("form").trigger("submit");
      expect(sent("sked_post")).toHaveLength(1);
    });
  });

  it("carries the room of nothing: no hint, range or reason line in the form", () => {
    const wrapper = form();
    expect(wrapper.find(".field-error, .infotip").exists()).toBe(false);
  });

  it("keeps the day chosen as the UTC day turns, never moving the test a day later: an ended one marks the To", async () => {
    const wrapper = form();
    await select(wrapper, "sked-day").setValue("2026-10-21");
    await tell(daemon, { now: NOW + 13 * 3_600_000 }); // (Thursday 22 October 01:00 UTC: the list starts a day later)
    expect(select(wrapper, "sked-day").element.value).toBe("2026-10-21");
    expect(
      select(wrapper, "sked-day")
        .findAll("option")
        .slice(0, 2)
        .map((o) => o.element.value),
    ).toEqual(["2026-10-21", "2026-10-22"]);
    expect(select(wrapper, "sked-to").classes()).toContain("invalid");
  });
});

describe("SkedCompose's dials", () => {
  it("asks the daemon to look at the project's list of dials again when it opens, as a Mercury radio's box does", () => {
    form();
    expect(sent("frequencies")).toEqual([{ cmd: "frequencies" }]);
  });

  it("asks for the dials when the socket opens if it opened before the socket was open (a reload with the tab in front), and once", async () => {
    daemon.connection.value = "connecting";
    form();
    await flushPromises();
    expect(sent("frequencies")).toEqual([]);
    daemon.connection.value = "open";
    await flushPromises();
    expect(sent("frequencies")).toEqual([{ cmd: "frequencies" }]);
    daemon.connection.value = "connecting";
    await flushPromises();
    daemon.connection.value = "open";
    await flushPromises();
    expect(sent("frequencies")).toHaveLength(1); // (asked already: it was not opened again)
  });
});

describe("a sked post in flight", () => {
  it("is posted once for two submits before the board is told, and again once it is", async () => {
    const wrapper = form();
    await wrapper.find("form").trigger("submit");
    expect(post(wrapper).attributes("disabled")).toBeDefined();
    await wrapper.find("form").trigger("submit");
    expect(sent("sked_post")).toHaveLength(1);
    await tell(daemon, { skeds: skedsState([sked("mine", { ours: true })]) });
    await wrapper.find("form").trigger("submit");
    expect(sent("sked_post")).toHaveLength(2);
  });
});

describe("SkedCompose on a phone", () => {
  it("is the whole screen as the update window is, with its lists under their labels the whole width", () => {
    const before = [window.innerWidth, window.innerHeight];
    Object.assign(window, { innerWidth: 360, innerHeight: 740 });
    try {
      const wrapper = form();
      expect(wrapper.find(".skeddialog-backdrop").classes()).toContain("size-phone");
      const sheet = cssRule(".size-phone .skeddialog");
      expect(sheet).toMatch(/width:\s*100%/);
      expect(sheet).toMatch(/height:\s*100%/);
      expect(sheet).toMatch(/max-height:\s*none/);
      expect(cssRule(".skeddialog-backdrop.size-phone")).toMatch(/padding:\s*0/);
      expect(cssRule(".size-phone .field:has(> .field-control select)")).toMatch(
        /grid-template-columns:\s*minmax\(0, 1fr\)/,
      );
      wrapper.unmount();
    } finally {
      Object.assign(window, { innerWidth: before[0], innerHeight: before[1] });
    }
    expect(form().find(".skeddialog-backdrop").classes()).not.toContain("size-phone");
  });
});

describe("SkedCompose on the viewer's clock", () => {
  beforeEach(() => takeClock(undefined));

  it("labels the times with the viewer's zone and opens at the next half hour of the viewer's clock", () => {
    const wrapper = form();
    expect(wrapper.findAll("label").map((l) => l.text())).toContain("Time (UTC+3)");
    expect(select(wrapper, "sked-day").element.value).toBe("2026-10-21");
    expect(select(wrapper, "sked-from").element.value).toBe("15:00");
    expect(select(wrapper, "sked-to").element.value).toBe("16:00");
  });

  it("posts the times typed in the viewer's time as the same moment in UTC, over midnight too", async () => {
    const wrapper = form();
    await select(wrapper, "sked-day").setValue("2026-10-24");
    await select(wrapper, "sked-from").setValue("23:30");
    await select(wrapper, "sked-to").setValue("01:00");
    await wrapper.find("form").trigger("submit");
    expect(sent("sked_post")).toMatchObject([{ from: "2026-10-24T20:30:00Z", to: "2026-10-24T22:00:00Z" }]);
  });

  it("keeps the moment when the tick turns while it is open: the same command either way", async () => {
    const wrapper = form();
    await select(wrapper, "sked-day").setValue("2026-10-22");
    await select(wrapper, "sked-from").setValue("01:00");
    await select(wrapper, "sked-to").setValue("02:30");
    takeClock(UTC);
    await flushPromises();
    expect(wrapper.findAll("label").map((l) => l.text())).toContain("Time (UTC)");
    expect(select(wrapper, "sked-day").element.value).toBe("2026-10-21");
    expect(select(wrapper, "sked-from").element.value).toBe("22:00");
    expect(select(wrapper, "sked-to").element.value).toBe("23:30");
    await wrapper.find("form").trigger("submit");
    takeClock(undefined);
    await flushPromises();
    expect(select(wrapper, "sked-from").element.value).toBe("01:00");
    expect(sent("sked_post")).toMatchObject([{ from: "2026-10-21T22:00:00Z", to: "2026-10-21T23:30:00Z" }]);
  });
});

describe("SkedCompose with the viewer's zone as the page has it, the browser's own", () => {
  const machine = process.env["TZ"];
  beforeEach(() => {
    process.env["TZ"] = "America/New_York";
    setViewerZone(undefined);
    takeClock(undefined);
  });
  afterEach(() => {
    if (machine === undefined) delete process.env["TZ"];
    else process.env["TZ"] = machine;
    setViewerZone("Europe/Helsinki");
  });

  it("keeps the moments when the tick turns on and off while it is open, and posts them", async () => {
    const wrapper = form();
    expect(wrapper.findAll("label").map((l) => l.text())).toContain("Time (UTC-4)");
    await select(wrapper, "sked-day").setValue("2026-10-22");
    await select(wrapper, "sked-from").setValue("20:00");
    await select(wrapper, "sked-to").setValue("22:00");
    takeClock(UTC);
    await flushPromises();
    expect(wrapper.findAll("label").map((l) => l.text())).toContain("Time (UTC)");
    expect(select(wrapper, "sked-day").element.value).toBe("2026-10-23");
    expect([select(wrapper, "sked-from").element.value, select(wrapper, "sked-to").element.value]).toEqual([
      "00:00",
      "02:00",
    ]);
    takeClock(undefined);
    await flushPromises();
    expect(select(wrapper, "sked-day").element.value).toBe("2026-10-22");
    expect([select(wrapper, "sked-from").element.value, select(wrapper, "sked-to").element.value]).toEqual([
      "20:00",
      "22:00",
    ]);
    await wrapper.find("form").trigger("submit");
    const posted = { from: "2026-10-23T00:00:00Z", to: "2026-10-23T02:00:00Z" };
    expect(sent("sked_post")).toMatchObject([posted]);
  });
});
