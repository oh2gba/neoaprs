// The stations a Mercury radio reported to PSK Reporter, behind its status row's arrow (PskReported.vue):
// the Internet group's list in its look and behaviour (IgateSent.vue), shown while reporting is on, newest
// last, each with the time, the call, the dial and the signal, and the call other stations' text.
import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import PskReportStatus from "@/components/PskReportStatus.vue";
import { clockText } from "@/lib/format";
import type { PskRadioState, PskReportedRow } from "@/protocol/protocol";
import { NOW } from "@/test/fixtures";

const at = (seconds: number): string => new Date(NOW + seconds * 1000).toISOString();
const reported = (n: number, snr: number | null = -n): PskReportedRow => ({
  at: at(n),
  call: `OH${n}ABC`,
  frequency_hz: 28180000,
  snr,
});
const state = (over: Partial<PskRadioState> = {}): PskRadioState => ({
  state: "reporting",
  last_at: at(0),
  last_count: 1,
  sent: 1,
  failed_at: null,
  reported: [],
  ...over,
});

let mounted: VueWrapper | null = null;
afterEach(() => mounted?.unmount());

async function opened(row: PskRadioState): Promise<VueWrapper> {
  const wrapper = mount(PskReportStatus, { props: { row }, attachTo: document.body });
  mounted = wrapper;
  const details = wrapper.find<HTMLDetailsElement>("details").element;
  details.open = true;
  details.dispatchEvent(new Event("toggle"));
  await flushPromises();
  return wrapper;
}

describe("the stations reported to PSK Reporter", () => {
  it("say so in the Internet list's empty words while none went", async () => {
    const wrapper = await opened(state({ state: "waiting", last_at: null, last_count: 0, sent: 0 }));
    expect(wrapper.find(".igatesent").text()).toBe("No station reported yet.");
    expect(wrapper.find(".igatesent").attributes()).toMatchObject({
      role: "log",
      "aria-label": "Stations reported to PSK Reporter",
    });
  });

  it("are listed newest last with the time, the call, the dial and the signal, as the Internet list's rows", async () => {
    const wrapper = await opened(state({ reported: [reported(1), reported(2, null), reported(3)] }));
    const rows = wrapper.findAll(".igatesent-row");
    expect(rows.map((row) => row.find(".igatesent-time").text())).toEqual([1, 2, 3].map((n) => clockText(at(n))));
    expect(rows.map((row) => row.find(".pskreported-call").text())).toEqual(["OH1ABC", "OH2ABC", "OH3ABC"]);
    expect(rows.map((row) => row.find(".pskreported-frequency").text())).toEqual(Array(3).fill("28.1800 MHz"));
    expect(rows.map((row) => row.find(".pskreported-signal").text())).toEqual(["SNR -1 dB", "", "SNR -3 dB"]);
  });

  it("add a row that came without drawing the others again", async () => {
    const wrapper = await opened(state({ reported: [reported(1)] }));
    const first = wrapper.find(".igatesent-row").element;
    await wrapper.setProps({ row: state({ reported: [reported(1), reported(2)] }) });
    expect(wrapper.findAll(".igatesent-row")).toHaveLength(2);
    expect(wrapper.find(".igatesent-row").element).toBe(first);
  });

  it("are not there while reporting is off: no empty frame is left behind", () => {
    const wrapper = mount(PskReportStatus, { props: { row: state({ state: "off", reported: [reported(1)] }) } });
    mounted = wrapper;
    expect(wrapper.find(".igatesent").exists()).toBe(false);
  });

  it("show a call as text, never as markup", async () => {
    const evil = "<img src=x onerror=alert(1)>";
    const wrapper = await opened(state({ reported: [{ ...reported(1), call: evil }] }));
    expect(wrapper.find(".igatesent img").exists()).toBe(false);
    expect(wrapper.find(".pskreported-call").text()).toBe(evil);
  });
});
