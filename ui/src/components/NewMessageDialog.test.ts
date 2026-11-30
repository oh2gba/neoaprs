// The + of Messages opens New conversation: the call and, where more than one radio sends, the
// radio. A station a radio heard has its radio filled in as its row says, and nothing is stored
// unless another is picked; a call never heard has the radio to choose, and the choice is stored.
import { mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { nextTick, shallowRef } from "vue";
import ConversationList from "@/components/ConversationList.vue";
import NewMessageDialog from "@/components/NewMessageDialog.vue";
import type { CallRoute, RadioRow, StationRow } from "@/protocol/protocol";
import { fakeDaemon, withDaemon, type FakeDaemon, type Given } from "@/test/context";
import { heardBy, radioRow, radiosTopic, station, status } from "@/test/fixtures";

beforeEach(() => localStorage.clear());
afterEach(() => document.body.replaceChildren());

const PACKET = radioRow(1, "kenwood-tnc2");
const MERCURY = radioRow(2, "mercury");
let daemon: FakeDaemon;
const sent = (cmd: string) => daemon.send.mock.calls.map(([c]) => c).filter((c) => c.cmd === cmd);

function list(radios: RadioRow[] = [PACKET, MERCURY], given: Given = {}) {
  daemon = fakeDaemon({ radios: radiosTopic(...radios), status: status({ unheard_radio: 1 }), ...given });
  return mount(ConversationList, {
    props: { conversations: [], selected: null, now: 0, showOverheard: false, ours: "OH2GBA" },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
}
const heardOn = (row: StationRow) => ({ stations: shallowRef(new Map([[row.call, row]])) });

async function opened(wrapper: VueWrapper, call = "") {
  await wrapper.find("button.convlist-add").trigger("click");
  const dialog = wrapper.findComponent(NewMessageDialog);
  if (call !== "") await dialog.find("#msg-new-call").setValue(call);
  return dialog;
}
const write = (dialog: VueWrapper) => dialog.find<HTMLButtonElement>("button[type='submit']");
const pick = (dialog: VueWrapper) => dialog.find<HTMLSelectElement>("#msg-new-radio");

describe("New conversation", () => {
  it("is a dialog named New conversation with the call, the radio, Write and Cancel, the focus in the call", async () => {
    const dialog = await opened(list());
    await nextTick();
    expect(dialog.find("[role='dialog']").attributes("aria-modal")).toBe("true");
    expect(dialog.find("h2").text()).toBe("New conversation");
    expect(dialog.findAll("label").map((l) => l.text())).toEqual(["Call", "Radio"]);
    expect(dialog.findAll(".logsdialog-foot button").map((b) => b.text())).toEqual(["Write", "Cancel"]);
    expect(document.activeElement?.id).toBe("msg-new-call");
  });

  it("fills in the radio a station heard goes on, as its row says, and stores nothing on Write", async () => {
    const row = station("OH2CUB", { heard: heardBy([1, 4], [2, 1]), radio_now: 2 });
    const wrapper = list(undefined, heardOn(row));
    const dialog = await opened(wrapper, "oh2cub");
    expect([pick(dialog).element.value, pick(dialog).element.selectedOptions[0]?.text]).toEqual(["2", "Mercury"]);
    expect(write(dialog).element.disabled).toBe(false);
    await dialog.find("form").trigger("submit");
    expect(sent("station_radio")).toEqual([]);
    expect(wrapper.emitted("write")).toEqual([["OH2CUB", ""]]);
    expect(wrapper.findComponent(NewMessageDialog).exists()).toBe(false);
  });

  it("stores the radio picked for a station heard when it is another than its row's", async () => {
    const row = station("OH2CUB", { heard: heardBy([1, 4], [2, 1]), radio_now: 2 });
    const wrapper = list(undefined, heardOn(row));
    const dialog = await opened(wrapper, "OH2CUB");
    await pick(dialog).setValue("1");
    await dialog.find("form").trigger("submit");
    expect(sent("station_radio")).toEqual([{ cmd: "station_radio", call: "OH2CUB", radio: 1 }]);
    expect(wrapper.emitted("write")).toEqual([["OH2CUB", ""]]);
  });

  it("asks the radio of a call never heard, Write off until one is chosen, and stores the choice", async () => {
    const wrapper = list();
    const dialog = await opened(wrapper, "hg7whd");
    expect([pick(dialog).element.value, pick(dialog).element.selectedOptions[0]?.text]).toEqual(["", "Choose"]);
    expect(write(dialog).element.disabled).toBe(true);
    await dialog.find("form").trigger("submit");
    expect(wrapper.emitted("write")).toBeUndefined();
    await pick(dialog).setValue("2");
    expect(write(dialog).element.disabled).toBe(false);
    await dialog.find("form").trigger("submit");
    expect(sent("station_radio")).toEqual([{ cmd: "station_radio", call: "HG7WHD", radio: 2 }]);
    expect(wrapper.emitted("write")).toEqual([["HG7WHD", ""]]);
  });

  it("fills in the radio kept for a call never heard, and a station known only from the Internet is never heard", async () => {
    const kept: CallRoute = { radio_choice: 2, radio_now: 2, paths: {}, text_max: null, text_room: null };
    const internet = station("OH2NET", { heard: {}, heard_rf: 0, heard_is: 3, can_message: false });
    const wrapper = list(undefined, {
      callRoutes: shallowRef(new Map([["HG7WHD", kept]])),
      stations: shallowRef(new Map([[internet.call, internet]])),
    });
    const dialog = await opened(wrapper, "HG7WHD");
    expect(pick(dialog).element.value).toBe("2");
    await dialog.find("#msg-new-call").setValue("OH2NET");
    expect([pick(dialog).element.value, write(dialog).element.disabled]).toEqual(["", true]);
  });

  it("forgets the radio picked when the call changes", async () => {
    const one = station("OH2AAA", { heard: heardBy([2, 1]), radio_now: 2 });
    const two = station("OH2BBB", { heard: heardBy([2, 1]), radio_now: 2 });
    const wrapper = list(undefined, {
      stations: shallowRef(
        new Map([
          [one.call, one],
          [two.call, two],
        ]),
      ),
    });
    const dialog = await opened(wrapper, "OH2AAA");
    await pick(dialog).setValue("1");
    await dialog.find("#msg-new-call").setValue("OH2BBB");
    expect(pick(dialog).element.value).toBe("2");
    await dialog.find("form").trigger("submit");
    expect(sent("station_radio")).toEqual([]);
  });

  it("shows the email radio the email gateway goes by, not Choose", async () => {
    const dialog = await opened(list(), "EMAIL-2");
    expect(pick(dialog).element.disabled).toBe(true);
    expect(pick(dialog).element.selectedOptions[0]?.text).toBe("Packet");
  });

  it("names its cross Close, as a label and with no title", async () => {
    const cross = (await opened(list())).find("header button");
    expect([cross.attributes("aria-label"), cross.attributes("title")]).toEqual(["Close", undefined]);
  });

  it("offers only the radios that are on and send, by their names, and asks nothing where one radio sends", async () => {
    const off = radioRow(3, "kiss", { name: "Mobile", enabled: false });
    const listens = radioRow(4, "lora-console", { name: "Listener" });
    const named = { ...PACKET, name: "VHF" };
    const dialog = await opened(list([named, MERCURY, off, listens]), "OH2DPN");
    expect(
      pick(dialog)
        .findAll("option:not([disabled])")
        .map((o) => o.text()),
    ).toEqual(["VHF", "Mercury"]);
    document.body.replaceChildren();
    const wrapper = list([PACKET, off, listens]);
    const alone = await opened(wrapper, "OH2DPN");
    expect([alone.find("#msg-new-radio").exists(), write(alone).element.disabled]).toEqual([false, false]);
    await alone.find("form").trigger("submit");
    expect(sent("station_radio")).toEqual([]);
    expect(wrapper.emitted("write")).toEqual([["OH2DPN", ""]]);
  });

  it("closes on Cancel, the cross and Esc, writing nothing, the focus back on the +", async () => {
    const wrapper = list();
    for (const close of ["cancel", "cross", "esc"]) {
      const dialog = await opened(wrapper, "OH2DPN");
      if (close === "cancel") await dialog.find(".logsdialog-foot button[type='button']").trigger("click");
      if (close === "cross") await dialog.find("header button").trigger("click");
      if (close === "esc") await dialog.find("#msg-new-call").trigger("keydown", { key: "Escape" });
      await nextTick();
      expect([close, wrapper.findComponent(NewMessageDialog).exists()]).toEqual([close, false]);
      expect(document.activeElement?.classList.contains("convlist-add")).toBe(true);
    }
    expect(wrapper.emitted("write")).toBeUndefined();
    expect(sent("station_radio")).toEqual([]);
  });
});
