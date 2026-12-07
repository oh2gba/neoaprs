import { mount } from "@vue/test-utils";
import { readExplain } from "@/test/explain";
import { shallowRef } from "vue";
import { describe, expect, it } from "vitest";
import ObjectsQru from "@/components/ObjectsQru.vue";
import type { RadioRow } from "@/protocol/protocol";
import { fakeDaemon, ofRadios, tell, withDaemon } from "@/test/context";
import { NOW, ago, configValues, qruState, radioRow, toastOf, qruAsked } from "@/test/fixtures";
import { sendOnList } from "@/test/sendon";

function make(given: Parameters<typeof fakeDaemon>[0] = {}) {
  const daemon = fakeDaemon(given);
  const wrapper = mount(ObjectsQru, { global: withDaemon(daemon) });
  return { wrapper, daemon };
}
const ask = (wrapper: ReturnType<typeof mount>) => wrapper.find("button.btn");
const pills = (wrapper: ReturnType<typeof mount>) => wrapper.findAll("button.qru-group");
const asked = (text: string) => ({ cmd: "qru_ask", text });
let told = 0;
/** The daemon tells the request it took, long enough ago to hold nothing back: the next press
 * sends. */
const answer = (daemon: ReturnType<typeof fakeDaemon>) =>
  tell(daemon, {
    qru: { ...(daemon.qru.value ?? qruState({ asked: null })), asked: qruAsked("INFO", ago(100 + ++told)) },
  });
const row = (wrapper: ReturnType<typeof mount>) => wrapper.find(".qrustatus");
const line = (wrapper: ReturnType<typeof mount>) => row(wrapper).find(".tncstatus").text();

describe("Local info in the Objects tab", () => {
  it("is a group box with an (i) in its legend that opens what it does, with the picture, and has no status row before something was asked", async () => {
    const { wrapper } = make();
    expect(wrapper.find("fieldset > legend").text().replace(/ ?i$/, "")).toBe("Local info");
    const shown = await readExplain(wrapper.find(".qru-head button.info-toggle"));
    expect(shown.title).toBe("Ask what is around");
    expect(shown.picture).toContain("INFO");
    expect(shown.lines).toHaveLength(2);
    expect(ask(wrapper).text()).toBe("Ask");
    expect(row(wrapper).exists()).toBe(false);
    expect(wrapper.find(".qru-servers").exists()).toBe(false);
  });

  it("starts the distance at the map's radius, asks for INFO with it, and keeps what is typed (empty is the servers' own); the radius moves the field only until something is typed", async () => {
    const config = shallowRef(configValues());
    const { wrapper, daemon } = make({ config });
    const field = () => (wrapper.find("input.qru-km").element as HTMLInputElement).value;
    expect(field()).toBe("150");
    await ask(wrapper).trigger("click");
    await answer(daemon);
    await tell(daemon, { config: configValues({ "map/radius_km": "200" }) });
    expect(field()).toBe("200");
    await wrapper.find("input.qru-km").setValue("120");
    await tell(daemon, { config: configValues({ "map/radius_km": "300" }) });
    expect(field()).toBe("120");
    await ask(wrapper).trigger("click");
    await answer(daemon);
    await wrapper.find("input.qru-km").trigger("keydown", { key: "Enter" });
    await answer(daemon);
    await wrapper.find("input.qru-km").setValue("");
    await ask(wrapper).trigger("click");
    expect(daemon.send.mock.calls.map(([command]) => command)).toEqual([
      asked("INFO 150"),
      asked("INFO 120"),
      asked("INFO 120"),
      asked("INFO"),
    ]);
  });

  it("has an (i) on the distance field, and a wrong distance is orange and keeps the button and the tags off", async () => {
    const { wrapper } = make({ qru: qruState({ asked: null }) });
    expect(wrapper.find("input.qru-km").attributes("aria-label")).toBe("Distance in km");
    await wrapper.find(".qru-ask button.info-toggle").trigger("click");
    expect(wrapper.find(".qru-ask .info-text").text()).toBe(
      "How far to look; it starts at the map radius. Empty: the servers' own, usually 50 km.",
    );
    for (const wrong of ["0", "20001", "ten", "5 km", "-3"]) {
      await wrapper.find("input.qru-km").setValue(wrong);
      expect(wrapper.find("input.qru-km").classes(), wrong).toContain("invalid");
      expect(ask(wrapper).attributes("disabled"), wrong).toBeDefined();
      expect(pills(wrapper).every((p) => p.attributes("disabled") !== undefined)).toBe(true);
    }
    await wrapper.find("input.qru-km").setValue("20000");
    expect(wrapper.find("input.qru-km").classes()).not.toContain("invalid");
    expect(ask(wrapper).attributes("disabled")).toBeUndefined();
  });

  it("says in the status row of the groups when the request was sent and that it waits for answers, for the minute Ask is held", async () => {
    const { wrapper, daemon } = make({ qru: qruState({ asked: qruAsked("INFO 150", ago(5)), servers: [] }) });
    expect(row(wrapper).classes()).toContain("statusfold");
    expect(row(wrapper).find(".statetext").text()).toBe("Asked");
    expect(row(wrapper).find(".statetext").classes()).toContain("tnc-waiting");
    expect(line(wrapper)).toMatch(/^\d\d:\d\d · waiting for answers…$/);
    await tell(daemon, { qru: qruState({ asked: qruAsked("INFO 150", ago(30)) }) });
    expect(line(wrapper)).toMatch(/waiting for answers…$/);
    expect(wrapper.text()).not.toContain("No answer yet");
  });

  it("says after the minute how many servers answered the request, or that none did (a server of an earlier request does not count)", async () => {
    const { wrapper, daemon } = make({ qru: qruState({ asked: qruAsked("INFO", ago(90)) }) });
    expect(line(wrapper)).toMatch(/^\d\d:\d\d · 1 server answered$/);
    expect(row(wrapper).find(".statetext").classes()).toContain("tnc-connected");
    const other = { ...qruState().servers[0], call: "W1AW", at: ago(40) };
    await tell(daemon, {
      qru: qruState({ asked: qruAsked("INFO", ago(90)), servers: [...qruState().servers, other] }),
    });
    expect(line(wrapper)).toMatch(/2 servers answered$/);
    await tell(daemon, {
      qru: qruState({
        asked: qruAsked("INFO", ago(30)),
        servers: qruState().servers.map((s) => ({ ...s, at: ago(600) })),
      }),
    });
    await tell(daemon, {
      qru: qruState({
        asked: qruAsked("INFO", ago(61)),
        servers: qruState().servers.map((s) => ({ ...s, at: ago(600) })),
      }),
    });
    expect(line(wrapper)).toMatch(/^\d\d:\d\d · no answer$/);
    expect(row(wrapper).find(".statetext").classes()).not.toContain("tnc-connected");
  });

  it("opens the row on the request that was sent; holds that same request for the minute with the time left in its title, and any other for ten seconds", async () => {
    const { wrapper, daemon } = make({ qru: qruState({ asked: qruAsked("RP70 150", ago(5)) }) });
    await row(wrapper).find("summary").trigger("click");
    expect(row(wrapper).text()).toContain("Last request: RP70 150");
    expect(ask(wrapper).attributes("title")).toBe("Next request in 5 s");
    expect(pills(wrapper).map((p) => p.attributes("title"))).toEqual(["Next request in 55 s", "Next request in 5 s"]);
    await pills(wrapper)[1]?.trigger("click");
    expect(daemon.send).not.toHaveBeenCalled();
    await tell(daemon, { now: NOW + 6_000 });
    expect(ask(wrapper).attributes("disabled")).toBeUndefined();
    expect(pills(wrapper)[1]?.attributes("disabled")).toBeUndefined(); // (a group right after the list came)
    expect(pills(wrapper)[0]?.attributes("disabled")).toBeDefined(); // (the same request, not yet)
    await pills(wrapper)[1]?.trigger("click");
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "qru_ask", text: "RP2M 150" });
  });

  it("asks for a group ten seconds after the INFO that listed it, though INFO itself is held for its minute", async () => {
    const { wrapper, daemon } = make({ qru: qruState({ asked: qruAsked("INFO 150", ago(12)) }) });
    expect(ask(wrapper).attributes("disabled")).toBeDefined();
    expect(pills(wrapper)[0]?.attributes("disabled")).toBeUndefined();
    await pills(wrapper)[0]?.trigger("click");
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "qru_ask", text: "RP70 150" });
  });

  it("shows the daemon's refusal of a request in the row, in the words of its code, and takes it away when the next request has been sent", async () => {
    const { wrapper, daemon } = make();
    await tell(daemon, {
      lastError: toastOf("qru_ask: the same request was sent a moment ago: wait 12 s", "qru.too_soon", { seconds: 12 }),
    });
    expect(row(wrapper).find(".statetext").text()).toBe("Not sent");
    expect(line(wrapper)).toBe("too soon for another request for local info: wait 12 s");
    await tell(daemon, { lastError: toastOf("qru_ask: RX only", "transmit.off") });
    expect(line(wrapper)).toContain("RX only");
    await tell(daemon, { qru: qruState({ asked: qruAsked("INFO", ago(1)) }) });
    expect(row(wrapper).find(".statetext").text()).toBe("Asked");
    await tell(daemon, { lastError: toastOf("send_message: no call", "other") });
    expect(row(wrapper).find(".statetext").text()).toBe("Asked");
  });

  it("lists each server that answered: its call, its groups as tags with the number of objects, and how many it sent and how many arrived, quietly", () => {
    const { wrapper } = make({
      qru: qruState({
        servers: [
          ...qruState().servers,
          {
            call: "W1AW",
            groups: [{ name: "FOOD", count: 2 }],
            max_objects: 5,
            range: 30,
            unit: "mi",
            at: ago(5),
            sent: "",
            sent_at: null,
            sent_objects: null,
            request: "",
            received: [],
            settles_at: null,
            radio: 1,
          },
        ],
      }),
    });
    expect(
      wrapper
        .findAll("legend > span:not(.infotip)")
        .map((part) => part.text())
        .join(" "),
    ).toBe("Local info 2");
    const rows = wrapper.findAll("li.qru-server");
    expect(rows.map((r) => r.find(".qru-call").text())).toEqual(["DF8LS-10", "W1AW"]);
    expect(rows[0]?.findAll("button.qru-group").map((b) => b.text())).toEqual(["70 cm repeater 10", "2 m repeater 3"]);
    expect(rows[0]?.findAll("button.btn.small").length).toBe(2); // (real buttons in the server's row)
    expect(rows[0]?.find(".qru-sent").text()).toContain("sent 5 · 5 arrived");
    expect(rows[0]?.find(".qru-sent").attributes("title")).toBe("Sent 5 RP70 Objects Max 5@50km de DF8LS-10");
    expect(rows[1]?.find(".qru-sent").exists()).toBe(false);
  });

  it("asks for a group when its tag is pressed, with the distance of the field", async () => {
    const { wrapper, daemon } = make({ qru: qruState({ asked: qruAsked("INFO", ago(90)) }) });
    await pills(wrapper)[1]?.trigger("click");
    await answer(daemon);
    await wrapper.find("input.qru-km").setValue("200");
    await pills(wrapper)[0]?.trigger("click");
    expect(pills(wrapper)[0]?.attributes("title")).toBe("Ask DF8LS-10 for 70 cm repeater (RP70)");
    expect(daemon.send.mock.calls.map(([command]) => command)).toEqual([asked("RP2M 150"), asked("RP70 200")]);
  });

  it("shows a group that has no plain name as its code, and asks for it by it", async () => {
    const { wrapper, daemon } = make({
      qru: qruState({
        asked: qruAsked("INFO", ago(90)),
        servers: [
          {
            call: "W1AW",
            groups: [{ name: "MYNET", count: 4 }],
            max_objects: 5,
            range: 50,
            unit: "km",
            at: ago(5),
            sent: "",
            sent_at: null,
            sent_objects: null,
            request: "",
            received: [],
            settles_at: null,
            radio: 1,
          },
        ],
      }),
    });
    expect(pills(wrapper).map((b) => b.text())).toEqual(["MYNET 4"]);
    expect(pills(wrapper)[0]?.attributes("title")).toBe("Ask W1AW for MYNET");
    await pills(wrapper)[0]?.trigger("click");
    expect(daemon.send.mock.calls.map(([command]) => command)).toEqual([asked("MYNET 150")]);
  });

  it("is off in RX only, with the reason on hover, and sends nothing", async () => {
    const { wrapper, daemon } = make({ qru: qruState(), config: configValues({ "station/transmit": "false" }) });
    for (const button of [ask(wrapper), ...pills(wrapper)]) {
      expect(button.attributes("disabled")).toBeDefined();
      expect(button.attributes("title")).toBe("RX only: nothing is sent");
      await button.trigger("click");
    }
    await wrapper.find("input.qru-km").trigger("keydown", { key: "Enter" });
    expect(daemon.send).not.toHaveBeenCalled();
  });
});

describe("Local info in flight", () => {
  it("sends one request for two presses before the daemon tells it, from Ask and from a group alike", async () => {
    const { wrapper, daemon } = make({ qru: qruState({ asked: qruAsked("INFO", ago(90)) }) });
    await pills(wrapper)[0]?.trigger("click");
    expect(pills(wrapper)[0]?.attributes("disabled")).toBeDefined();
    await pills(wrapper)[1]?.trigger("click");
    expect(daemon.send.mock.calls).toHaveLength(1);
    await answer(daemon);
    await pills(wrapper)[1]?.trigger("click");
    expect(daemon.send.mock.calls).toHaveLength(2);
  });
});

describe("Send on of Local info", () => {
  const withChoice = (id: number, type: string, on: boolean, extra: Partial<RadioRow> = {}) => {
    const row = radioRow(id, type, extra);
    return { ...row, choices: { ...row.choices, local_info: on } };
  };
  const station = (...rows: RadioRow[]) => make({ ...ofRadios(...rows), qru: qruState({ asked: null }) });

  it("is one row: the distance, the list of the radios with All radios, and Ask right after it", () => {
    const { wrapper } = station(withChoice(1, "kenwood-tnc2", true), withChoice(2, "mercury", false));
    const row = wrapper.find(".sendon-row");
    expect(row.findAll("input, select, button:not(.info-toggle)").map((one) => one.element.tagName)).toEqual([
      "INPUT",
      "SELECT",
      "BUTTON",
    ]);
    expect(sendOnList(wrapper).names()).toEqual(["Packet", "Mercury", "All radios"]);
    expect(sendOnList(wrapper).chosen()).toBe("Packet");
    expect(sendOnList(wrapper).list().element.nextElementSibling?.textContent?.trim()).toBe("Ask");
    expect(wrapper.find("input[type='checkbox']").exists()).toBe(false);
  });

  it("has no list with one radio that can send", () => {
    const { wrapper } = station(withChoice(1, "kenwood-tnc2", false));
    expect(sendOnList(wrapper).shown()).toBe(false);
    expect(wrapper.find(".sendon-pair").element.firstElementChild?.textContent?.trim()).toBe("Ask");
  });

  it("applies a pick at once as every radio's own setting: the one chosen on and the others off, or all on", async () => {
    const { wrapper, daemon } = station(withChoice(1, "kenwood-tnc2", true), withChoice(2, "mercury", false));
    await sendOnList(wrapper).pick("Mercury");
    expect(daemon.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "radio/1/local_info": "false", "radio/2/local_info": "true" },
    });
    expect(sendOnList(wrapper).chosen()).toBe("Mercury");
    const other = station(withChoice(1, "kenwood-tnc2", true), withChoice(2, "mercury", false));
    await sendOnList(other.wrapper).pick("All radios");
    expect(other.daemon.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "radio/1/local_info": "true", "radio/2/local_info": "true" },
    });
  });

  it("writes every radio that is there and can send on a pick, a switched-off one too, so none keeps a choice not made", async () => {
    const rows = () => [
      withChoice(1, "kenwood-tnc2", false),
      withChoice(2, "mercury", true),
      withChoice(3, "kiss", true, { number: 2, enabled: false, state: "stopped" }),
      withChoice(4, "tnc-text", true, { name: "FTM" }),
    ];
    const one = station(...rows());
    expect(sendOnList(one.wrapper).names()).toEqual(["Packet", "Mercury", "All radios"]);
    await sendOnList(one.wrapper).pick("Packet");
    expect(one.daemon.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "radio/1/local_info": "true", "radio/2/local_info": "false", "radio/3/local_info": "false" },
    });
    const all = station(...rows());
    expect(sendOnList(all.wrapper).chosen()).toBe("Mercury");
    await sendOnList(all.wrapper).pick("All radios");
    expect(all.daemon.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "radio/1/local_info": "true", "radio/2/local_info": "true", "radio/3/local_info": "true" },
    });
  });

  it("says Choose with no radio chosen (as out of the box), and Ask is off until one is picked", async () => {
    const { wrapper, daemon } = station(withChoice(1, "kenwood-tnc2", false), withChoice(2, "mercury", false));
    expect(sendOnList(wrapper).chosen()).toBe("Choose");
    expect(wrapper.find(".sendon-pair > button.btn").attributes("disabled")).toBeDefined();
    await sendOnList(wrapper).pick("Mercury");
    expect(daemon.send).toHaveBeenLastCalledWith({
      cmd: "set_config",
      values: { "radio/1/local_info": "false", "radio/2/local_info": "true" },
    });
    expect(wrapper.find(".sendon-pair > button.btn").attributes("disabled")).toBeUndefined();
  });

  it("shows ticks of before on some radios but not all as an entry named by them, and shows the ticks of all as All radios", () => {
    const three = station(
      withChoice(1, "kenwood-tnc2", true),
      withChoice(2, "mercury", false),
      withChoice(3, "kiss", true, { number: 2 }),
    );
    expect(sendOnList(three.wrapper).chosen()).toBe("Packet and Packet 2");
    const both = station(withChoice(1, "kenwood-tnc2", true), withChoice(2, "mercury", true));
    expect(sendOnList(both.wrapper).chosen()).toBe("All radios");
  });
});
