// The CQ chat's line to write: Send follows RX only as a conversation's does.
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import CqChat from "@/components/CqChat.vue";
import { rxOnlyReason } from "@/lib/compose";
import { fakeDaemon, withDaemon } from "@/test/context";

function chat(receiveOnly: boolean, text = "anyone?") {
  return mount(CqChat, {
    props: { lines: [], radio: null, text },
    global: withDaemon(fakeDaemon({ receiveOnly })),
  });
}

describe("CqChat", () => {
  it("sends a typed line while the station may transmit", async () => {
    const wrapper = chat(false);
    const send = wrapper.find("button[type=submit]");
    expect(send.attributes("disabled")).toBeUndefined();
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toEqual([["anyone?"]]);
  });

  it("keeps Send off, with the reason, while the station is RX only", async () => {
    const wrapper = chat(true);
    const send = wrapper.find("button[type=submit]");
    expect(send.attributes("disabled")).toBeDefined();
    expect(send.attributes("title")).toBe(rxOnlyReason());
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toBeUndefined();
  });

  it("marks a line with a character a message does not carry, keeps Send off and keeps the line", async () => {
    const wrapper = chat(false, "Hyvää iltaa");
    const field = wrapper.find("input");
    expect(field.classes()).toContain("invalid");
    expect(field.attributes("title")).toBeTruthy();
    expect(wrapper.find("button[type=submit]").attributes("disabled")).toBeDefined();
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("send")).toBeUndefined();
    expect(wrapper.emitted("update:text")).toBeUndefined();
  });
});
