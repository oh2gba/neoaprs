import "@/test/mockmap";
import { describe, expect, it } from "vitest";
import { flushPromises } from "@vue/test-utils";
import { ago, configValues, status } from "@/test/fixtures";
import { open, tabButton, useAppHarness } from "@/test/app";

useAppHarness();

describe("App: the My station tab", () => {
  it("shows on the My station tab when the last beacon went out, and has no button there that sends now", async () => {
    const { wrapper, socket } = await open();
    socket.say(
      status({
        beacon_interval_min: 15,
        beacon_last_sent: ago(60),
        beacon_next_due: new Date(Date.now() + 840_000).toISOString(),
      }),
    );
    await flushPromises();
    await tabButton(wrapper, "My station")?.trigger("click");
    expect(wrapper.find("#pane-beacon .beaconstatus .tncstatus").text()).toBe(
      "Last beacon 1 min ago · next in 14 min (every 15 min)",
    );
    expect(wrapper.find("#pane-beacon #beacon-now").exists()).toBe(false);
  });

  it("shows the status report on the My station tab once there is a status, and no button there that sends it", async () => {
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "My station")?.trigger("click");
    const report = () => wrapper.findAll("#pane-beacon .beaconstatus").length;
    expect(report()).toBe(1);
    socket.say({
      type: "state",
      topic: "config",
      rev: 1,
      value: configValues({ "status/source": "text", "station/status": "QRV 145.500" }),
    });
    await flushPromises();
    expect(report()).toBe(2);
    expect(wrapper.find("#pane-beacon #status-now").exists()).toBe(false);
  });

  it("applies the beacon's settings from the My station tab when each field is left", async () => {
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "My station")?.trigger("click");
    await wrapper.find("#pane-beacon #set-station-comment").setValue("hello");
    expect(wrapper.find("#pane-beacon #set-radio-1-path").exists()).toBe(false);
    expect(socket.sent.filter((c) => (c as { cmd: string }).cmd === "set_config")).toEqual([]);
    await wrapper.find("#pane-beacon #set-station-comment").trigger("blur");
    expect(socket.sent).toContainEqual({ cmd: "set_config", values: { "station/comment": "hello" } });
    expect(wrapper.find("#pane-settings #set-station-comment").exists()).toBe(false);
  });
});
