import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import RadioStatus from "@/components/RadioStatus.vue";
import TncTerminal from "@/components/TncTerminal.vue";
import { clockText } from "@/lib/format";
import { NOW, ago, fmRow, hfRow, radioRow } from "@/test/fixtures";
import { cssRule } from "@/test/css";

const lines = (...texts: string[]) =>
  texts.map((text, i) => ({ at: new Date(NOW - (texts.length - i) * 1000).toISOString(), text }));
const radio = (row: ReturnType<typeof fmRow>) => mount(RadioStatus, { props: { row, now: NOW } });
const terminal = (row: ReturnType<typeof fmRow>) => mount(TncTerminal, { props: { tnc: row } });

describe("RadioStatus", () => {
  it("is one plain line with the state, the line and the counters as its hover title, with no arrow, nothing behind it and no Reconnect", () => {
    const wrapper = radio(fmRow());
    const head = wrapper.find(".statusflat.radiostatus");
    expect(head.find(".statetext").text()).toBe("connected");
    expect(head.find(".tncstatus").text()).toBe("Last packet 30 s ago");
    expect(head.find(".tncstatus").attributes("title")).toBe(
      "Last packet 30 s ago\n11 packets heard, 2.0 kB in, 0 B out, 0 digipeated",
    );
    expect(wrapper.find("details").exists()).toBe(false);
    expect(wrapper.find("summary").exists()).toBe(false);
    expect(wrapper.find("button").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("Reconnect");
    expect(wrapper.text()).not.toContain("Terminal");
    for (const word of ["Opened", "Bytes", "Frames", "Keep-alive", "Speed", "Last error", "Details"])
      expect(wrapper.text()).not.toContain(word);
  });

  it("is a plain line also while the radio is not connected", () => {
    const wrapper = radio(fmRow({ state: "waiting", problem: { code: "radio.searching", params: {} } }));
    expect(wrapper.find(".statusflat.radiostatus").exists()).toBe(true);
    expect(wrapper.find("details").exists()).toBe(false);
  });

  it("says why it is not connected in the line, in the page's words of the daemon's code", () => {
    const wrapper = radio(
      fmRow({
        state: "waiting",
        problem: { code: "radio.resource_held", params: { resource: "serial", holder: "Mercury 2", held_by: 2 } },
      }),
    );
    expect(wrapper.find(".statetext").classes()).toContain("tnc-waiting");
    expect(wrapper.find(".tncstatus").text()).not.toBe("");
    expect(wrapper.find(".problem").exists()).toBe(false);
  });

  it("says a deaf modem's problem in its line while the radio is connected, not Listening, and keeps one line", () => {
    const wrapper = radio(
      hfRow({ state: "connected", problem: { code: "modem.receive_deaf", params: {} } }, { state: "running" }),
    );
    expect(wrapper.find(".statetext").text()).toBe("connected");
    expect(wrapper.find(".tncstatus").text()).toBe(
      "Mercury hears nothing (its receive side stalled): it is started again shortly",
    );
    expect(wrapper.text()).not.toContain("Listening");
    expect(wrapper.find(".problem").exists()).toBe(false);
  });

  it("says since when a silent radio has said nothing", () => {
    const wrapper = radio(
      fmRow({ state: "silent", problem: { code: "radio.silent", params: { since: ago(7 * 60) } } }),
    );
    expect(wrapper.find(".statetext").text()).toBe("silent");
    expect(wrapper.find(".statetext").classes()).toContain("tnc-silent");
    expect(wrapper.find(".tncstatus").text()).toMatch(/^nothing heard since \d\d:\d\d \(7 min\)$/);
  });

  it("says it is searching", () => {
    const wrapper = radio(fmRow({ state: "waiting", problem: { code: "radio.searching", params: {} } }));
    expect(wrapper.find(".tncstatus").text()).toBe("Searching for the radio…");
  });

  it("shows the lines of the terminal with their time in the viewer's time", () => {
    const at = new Date(NOW - 20_000).toISOString();
    const wrapper = terminal(fmRow({ lines: [{ at, text: "NeoAPRS: opened /dev/brainbox_3" }] }));
    expect(wrapper.find(".tnclines").text()).toBe(`${clockText(at)}  NeoAPRS: opened /dev/brainbox_3`);
  });

  it("follows the end of the lines, unless they were scrolled up", async () => {
    const wrapper = mount(TncTerminal, { props: { tnc: fmRow() }, attachTo: document.body });
    const box = wrapper.find<HTMLElement>(".tnclines").element;
    Object.defineProperty(box, "scrollHeight", { value: 1000, configurable: true });
    Object.defineProperty(box, "clientHeight", { value: 100, configurable: true });
    box.scrollTop = 900;
    await wrapper.setProps({ tnc: fmRow({ lines: lines("a", "b", "c") }) });
    await wrapper.vm.$nextTick();
    expect(box.scrollTop).toBe(1000);
    box.scrollTop = 100;
    await wrapper.setProps({ tnc: fmRow({ lines: lines("a", "b", "c", "d") }) });
    await wrapper.vm.$nextTick();
    expect(box.scrollTop).toBe(100);
    wrapper.unmount();
  });

  it("says in a muted pill and in words that the Dummy radio's traffic is made up and nothing goes on the air", () => {
    const wrapper = radio(radioRow(1, "dummy"));
    expect(wrapper.find(".statetext").text()).toBe("Dummy");
    expect(wrapper.find(".statetext").classes()).toContain("tnc-dummy");
    expect(wrapper.find(".statetext").classes()).not.toContain("tnc-connected");
    expect(wrapper.find(".tncstatus").text()).toBe("Dummy radio: made-up traffic, nothing goes on the air");
  });

  it("is the Dummy's pill and line only while its line is open: before that it is a radio like the others", () => {
    const wrapper = radio(radioRow(1, "dummy", { state: "connecting" }));
    expect(wrapper.find(".statetext").text()).toBe("connecting");
    expect(wrapper.find(".tncstatus").text()).toBe("Connecting…");
  });

  it("has the terminal of the Dummy radio like any radio's", () => {
    const wrapper = terminal(
      radioRow(1, "dummy", {
        lines: lines("NeoAPRS: opened the dummy radio", "Q1ABC>APRS:=6010.95N/02458.58E-Home station  ->  position"),
      }),
    );
    expect(wrapper.find("pre.tnclines").text()).toContain("Q1ABC>APRS");
  });

  describe("the count of damaged frames", () => {
    const damaged = (n: number) => ({ ...fmRow(), damaged: n });
    const line = (wrapper: ReturnType<typeof radio>) => wrapper.find(".radiostatus + .radiodamaged");

    it("is one line right under the status line, with the number in the language's plural", async () => {
      const wrapper = radio(damaged(12));
      expect(line(wrapper).text()).toBe("12 damaged frames");
      await wrapper.setProps({ row: damaged(1) });
      expect(line(wrapper).text()).toBe("1 damaged frame");
      expect(wrapper.find(".radiostatus").text()).not.toContain("damaged");
    });

    it("keeps its line empty while there are none, also from a daemon that does not tell them, so that one coming moves nothing", () => {
      expect(line(radio(damaged(0))).text()).toBe("");
      expect(line(radio(fmRow())).text()).toBe("");
      expect(cssRule(".radiodamaged")).toMatch(/min-height:\s*1\.4em/);
      expect(cssRule(".radiodamaged")).toMatch(/line-height:\s*1\.4/);
    });
  });
});
