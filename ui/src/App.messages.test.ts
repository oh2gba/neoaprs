import "@/test/mockmap";
import { describe, expect, it } from "vitest";
import { flushPromises, type VueWrapper } from "@vue/test-utils";
import { incoming, message } from "@/test/fixtures";
import { open, tabButton, useAppHarness } from "@/test/app";

const { setPanelWidth } = useAppHarness();

describe("App: messages", () => {
  it("has the message settings in the conversation the card's Message button opens, none on the card; RF only is sent and follows the daemon", async () => {
    const { wrapper, socket } = await open();
    await wrapper
      .findAll("#pane-stations tbody tr")
      .find((r) => r.text().includes("OH2PU-9"))
      ?.trigger("click");
    expect(wrapper.find(".card .rfonly").exists()).toBe(false);
    expect(wrapper.find(".card .use-suggested").exists()).toBe(false);
    await wrapper
      .findAll(".card .btn")
      .find((b) => b.text() === "Message")
      ?.trigger("click");
    await wrapper.find("#pane-messages .convo-head .route-button").trigger("click");
    const header = wrapper.find<HTMLInputElement>("#pane-messages .route-box .pathbox input[type='text']");
    expect(wrapper.findAll("#pane-messages .route-box label").map((l) => l.text())).toEqual(["Path"]);
    await header.setValue("RFONLY");
    expect(socket.sent).toContainEqual({ cmd: "set_station_rf_only", call: "OH2PU-9", on: true, radio: 1 });
    socket.say({
      type: "patch",
      topic: "station_prefs",
      rev: 1,
      ops: [{ op: "set", key: "OH2PU-9", value: { path: null, rf_only: [1], alert: null } }],
    });
    await flushPromises();
    const field = wrapper.find<HTMLInputElement>("#pane-messages .route-box .pathbox input[type='text']");
    expect(field.element.value).toBe("DEFAULT,RFONLY");
    await field.setValue("");
    expect(socket.sent).toContainEqual({ cmd: "set_station_rf_only", call: "OH2PU-9", on: false, radio: 1 });
  });

  it("has the CQ chat of the radio pinned on top: a line heard to CQ counts as unseen until it is opened, and a line written goes to CQ on that radio", async () => {
    const { wrapper, socket } = await open();
    socket.say({
      type: "patch",
      topic: "messages",
      rev: 1,
      ops: [
        {
          op: "set",
          key: "40",
          value: incoming(40, "OH2AAA", {
            to_call: "CQ",
            state: "overheard",
            msg_id: null,
            text: "CQ 2m",
            radio_id: 1,
          }),
        },
      ],
    });
    await flushPromises();
    expect(tabButton(wrapper, "Messages")?.find(".badge").text()).toBe("3");
    await tabButton(wrapper, "Messages")?.trigger("click");
    const row = wrapper.find('#pane-messages .conv[data-call="CQ:1"]');
    expect(wrapper.findAll("#pane-messages .conv").at(0)?.attributes("data-call")).toBe("CQ:1");
    expect(row.find(".badge").text()).toBe("1");
    await row.trigger("click");
    expect(tabButton(wrapper, "Messages")?.find(".badge").text()).toBe("2");
    expect(wrapper.find("#pane-messages .cqconvo .chat-text").text()).toBe("CQ 2m");
    await wrapper.find("#cq-text").setValue("QRV");
    await wrapper.find("#pane-messages .cqconvo form").trigger("submit");
    expect(socket.sent).toContainEqual({ cmd: "send_message", to: "CQ", text: "QRV", radio: 1 });
    expect(wrapper.findAll("#pane-messages .conv:not(.chatrow)").map((c) => c.attributes("data-call"))).not.toContain(
      "OH2AAA>CQ",
    );
  });

  it("makes a conversation dragged from the list onto the map a card there, seen while it shows, and takes it back into the tab when opened there", async () => {
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "Messages")?.trigger("click");
    const map = wrapper.find(".mapwrap").element;
    const before = document.elementFromPoint;
    document.elementFromPoint = (x: number) => (x > 500 ? map : document.body);
    const at = (type: string, x: number) => {
      const event = new MouseEvent(type, { bubbles: true, clientX: x, clientY: 40, button: 0 });
      Object.defineProperties(event, { pointerId: { value: 1 }, pointerType: { value: "mouse" } });
      return event;
    };
    const row = wrapper.find('#pane-messages .conv[data-call="CQ:1"]').element;
    row.dispatchEvent(at("pointerdown", 20));
    window.dispatchEvent(at("pointermove", 700));
    window.dispatchEvent(at("pointerup", 700));
    await flushPromises();
    document.elementFromPoint = before;
    expect(wrapper.find('.mapwrap .chatcard[data-call="CQ:1"]').exists()).toBe(true);
    expect(wrapper.find(".chatcard .card-call").text()).toBe("CQ");
    expect(wrapper.find(".chatcard #cq-text-card").exists()).toBe(true);
    socket.say({
      type: "patch",
      topic: "messages",
      rev: 1,
      ops: [
        {
          op: "set",
          key: "41",
          value: incoming(41, "OH2AAA", { to_call: "CQ", state: "overheard", msg_id: null, text: "CQ", radio_id: 1 }),
        },
      ],
    });
    await flushPromises();
    expect(tabButton(wrapper, "Messages")?.find(".badge").text()).toBe("2");
    expect(wrapper.find(".chatcard .chat-text").text()).toBe("CQ");
    await wrapper.find('#pane-messages .conv[data-call="CQ:1"]').trigger("click");
    expect(wrapper.find(".chatcard").exists()).toBe(false);
    expect(wrapper.find("#pane-messages .cqconvo").exists()).toBe(true);
  });

  it("holds several conversations as cards at once; opening one in the tab takes only its card, Esc in a card closes only that one", async () => {
    localStorage.setItem("NeoAPRS.chatcard", "0=sked 1=OH2RDG 2=CQ:1");
    const { wrapper } = await open();
    const cards = () => wrapper.findAll(".mapwrap .chatcard").map((card) => card.attributes("data-call"));
    expect(cards()).toEqual(["sked", "OH2RDG", "CQ:1"]);
    await tabButton(wrapper, "Messages")?.trigger("click");
    await wrapper.find('#pane-messages .conv[data-call="OH2RDG"]').trigger("click");
    expect(cards()).toEqual(["sked", "CQ:1"]);
    expect(wrapper.find("#pane-messages .conv.active").attributes("data-call")).toBe("OH2RDG");
    await wrapper.find('.chatcard[data-call="CQ:1"]').trigger("keydown", { key: "Escape" });
    expect(cards()).toEqual(["sked"]);
    expect(localStorage.getItem("NeoAPRS.chatcard")).toBe("0=sked");
  });

  it("stands a conversation's card left of the map's cards that are open, in their row", async () => {
    localStorage.setItem("NeoAPRS.chatcard", "sked");
    localStorage.setItem("NeoAPRS.packets", "open");
    const { wrapper } = await open();
    const card = wrapper.find<HTMLElement>(".mapwrap .chatcard");
    expect(wrapper.find(".mapwrap .packetscard").exists()).toBe(true);
    expect(card.element.style.right).toBe("580px");
    await wrapper.find(".packetscard .card-close").trigger("click");
    expect(card.element.style.right).toBe("10px");
  });

  describe("messages not seen", () => {
    const show = (state: "visible" | "hidden") => {
      Object.defineProperty(document, "visibilityState", { configurable: true, get: () => state });
      document.dispatchEvent(new Event("visibilitychange"));
    };

    it("counts them in the title of the browser tab, in the header and on the Messages tab", async () => {
      const { wrapper } = await open();
      expect(document.title).toBe("(2) NeoAPRS");
      expect(wrapper.find(".headmail").text()).toContain("2");
      expect(tabButton(wrapper, "Messages")?.find(".badge").text()).toBe("2");
    });

    it("shows the count on the handle of the folded panel, and on no other", async () => {
      const { wrapper } = await open();
      expect(wrapper.find(".fold-badge").exists()).toBe(false);
      await wrapper.find(".panel-fold").trigger("click");
      expect(wrapper.find(".fold-badge").text()).toBe("2");
      await wrapper.find(".panel-fold").trigger("click");
      expect(wrapper.find(".fold-badge").exists()).toBe(false);
    });

    it("opens the Messages tab on the newest conversation with something new from the header, and the title counts down", async () => {
      const { wrapper } = await open();
      await wrapper.find(".panel-fold").trigger("click");
      await wrapper.find(".headmail").trigger("click");
      expect(wrapper.find(".panel").classes()).not.toContain("collapsed");
      expect(wrapper.find("[aria-selected='true']").text()).toContain("Messages");
      expect(wrapper.find(".conv.active:not(.chatrow) .conv-call").text()).toBe("OH2PU-9");
      expect(document.title).toBe("(1) NeoAPRS");
      expect(wrapper.find(".conv.fresh:not(.chatrow) .conv-call").text()).toBe("OH2RDG");
    });

    it("keeps counting a message in the open conversation while the page is hidden, and has seen it when the page is back", async () => {
      localStorage.setItem("NeoAPRS.alert.sound.on", "off");
      const { wrapper, socket } = await open();
      await tabButton(wrapper, "Messages")?.trigger("click");
      await wrapper.find("#pane-messages .conv:not(.chatrow)").trigger("click");
      expect(document.title).toBe("(1) NeoAPRS");
      show("hidden");
      socket.say({
        type: "patch",
        topic: "messages",
        rev: 1,
        ops: [{ op: "set", key: "4", value: incoming(4, "OH2PU-9", { text: "Hello again" }) }],
      });
      await flushPromises();
      expect(document.title).toBe("(2) NeoAPRS");
      show("visible");
      await flushPromises();
      expect(document.title).toBe("(1) NeoAPRS");
    });

    it("keeps counting while the panel is folded or another tab is on show, with the conversation open", async () => {
      const { wrapper, socket } = await open();
      await tabButton(wrapper, "Messages")?.trigger("click");
      await wrapper.find("#pane-messages .conv:not(.chatrow)").trigger("click");
      await tabButton(wrapper, "Packets")?.trigger("click");
      socket.say({
        type: "patch",
        topic: "messages",
        rev: 1,
        ops: [{ op: "set", key: "4", value: incoming(4, "OH2PU-9") }],
      });
      await flushPromises();
      expect(document.title).toBe("(2) NeoAPRS");
      await tabButton(wrapper, "Messages")?.trigger("click");
      expect(document.title).toBe("(1) NeoAPRS");
      await wrapper.find(".panel-fold").trigger("click");
      socket.say({
        type: "patch",
        topic: "messages",
        rev: 2,
        ops: [{ op: "set", key: "5", value: incoming(5, "OH2PU-9") }],
      });
      await flushPromises();
      expect(document.title).toBe("(2) NeoAPRS");
    });

    it("has no Delete button on a message, and the daemon is not asked to delete one", async () => {
      const { wrapper, socket } = await open();
      await tabButton(wrapper, "Messages")?.trigger("click");
      await wrapper.find("#pane-messages .conv:not(.chatrow)").trigger("click");
      expect(wrapper.findAll("#pane-messages .bubble").length).toBeGreaterThan(0);
      expect(wrapper.find("#pane-messages .bubble-delete").exists()).toBe(false);
      expect(JSON.stringify(socket.sent)).not.toContain("message_delete");
    });
  });

  describe("a conversation", () => {
    const conv = (wrapper: VueWrapper, call: string) =>
      wrapper.findAll("#pane-messages .conv:not(.chatrow)").find((c) => c.find(".conv-call").text() === call);
    const x = (wrapper: VueWrapper, call: string) =>
      wrapper
        .findAll("#pane-messages .conv-item:not(.chat-item)")
        .find((c) => c.find(".conv-call").text() === call)
        ?.find(".conv-delete");

    it("is opened by a click on its row, and another row opens that one; the open one is the highlighted row, and a click on it keeps it open", async () => {
      const { wrapper } = await open();
      await tabButton(wrapper, "Messages")?.trigger("click");
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow)").exists()).toBe(false);
      expect(wrapper.find("#pane-messages .convo-empty").text()).toContain("Choose a conversation");
      await conv(wrapper, "OH2RDG")?.trigger("click");
      expect(wrapper.findAll("#pane-messages .bubble")).toHaveLength(2);
      expect(wrapper.find("#pane-messages .convo-title").text()).toBe("OH2RDG");
      await conv(wrapper, "OH2PU-9")?.trigger("click");
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow) .conv-call").text()).toBe("OH2PU-9");
      expect(wrapper.find("#pane-messages .convo-title").text()).toBe("OH2PU-9");
      await conv(wrapper, "OH2PU-9")?.trigger("click");
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow) .conv-call").text()).toBe("OH2PU-9");
      expect(wrapper.findAll("#pane-messages .conv:not(.chatrow)")).toHaveLength(2);
    });

    it("is opened by the Message button of the station's card, again and again, also for a station with no conversation yet, which it creates", async () => {
      const { wrapper, socket } = await open();
      await wrapper
        .findAll("#pane-stations tbody tr")
        .find((r) => r.text().includes("OH2PU-9"))
        ?.trigger("click");
      const message = () => wrapper.findAll(".card .btn").find((b) => b.text() === "Message");
      await message()?.trigger("click");
      expect(wrapper.find("[aria-selected='true']").text()).toContain("Messages");
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow) .conv-call").text()).toBe("OH2PU-9");
      await message()?.trigger("click");
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow) .conv-call").text()).toBe("OH2PU-9");
      expect(wrapper.find("#pane-messages .new-message").exists()).toBe(false);
      expect(wrapper.find("#msg-to").exists()).toBe(false);
      await wrapper
        .findAll("#pane-stations tbody tr")
        .find((r) => r.text().includes("OH2NOPOS"))
        ?.trigger("click");
      await message()?.trigger("click");
      expect(wrapper.find("#pane-messages .convo-title").text()).toBe("OH2NOPOS");
      expect(wrapper.find("#pane-messages .bubbles").text()).toContain("No message with OH2NOPOS yet");
      await wrapper.find("#msg-text").setValue("Moi");
      await wrapper.find("#pane-messages form").trigger("submit");
      expect(socket.sent).toContainEqual({ cmd: "send_message", to: "OH2NOPOS", text: "Moi" });
    });

    it("is opened straight, without the list, by the Message button of the station's card on a narrow panel, and Esc is back to the list", async () => {
      setPanelWidth(400);
      const { wrapper } = await open();
      await wrapper
        .findAll("#pane-stations tbody tr")
        .find((r) => r.text().includes("OH2PU-9"))
        ?.trigger("click");
      await wrapper
        .findAll(".card .btn")
        .find((b) => b.text() === "Message")
        ?.trigger("click");
      expect(wrapper.find("#pane-messages .convlist").exists()).toBe(false);
      expect(wrapper.find("#pane-messages .convo-title").text()).toBe("OH2PU-9");
      expect(wrapper.find("#msg-to").exists()).toBe(false);
      await wrapper.find("#pane-messages .convo").trigger("keydown", { key: "Escape" });
      expect(wrapper.find("#pane-messages .convo").exists()).toBe(false);
      expect(wrapper.findAll("#pane-messages .conv:not(.chatrow)")).toHaveLength(2);
    });

    it("is deleted after two clicks on its x, with one command, and its thread closes if it was the open one", async () => {
      const { wrapper, socket } = await open();
      await tabButton(wrapper, "Messages")?.trigger("click");
      await conv(wrapper, "OH2RDG")?.trigger("click");
      await x(wrapper, "OH2RDG")?.trigger("click");
      expect(x(wrapper, "OH2RDG")?.text()).toBe("sure?");
      expect(JSON.stringify(socket.sent)).not.toContain("conversation_delete");
      await x(wrapper, "OH2RDG")?.trigger("click");
      expect(socket.sent).toContainEqual({ cmd: "conversation_delete", call: "OH2RDG" });
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow)").exists()).toBe(false);
      expect(wrapper.find("#pane-messages .convo").exists()).toBe(false);
      socket.say({
        type: "patch",
        topic: "messages",
        rev: 1,
        ops: [
          { op: "del", key: "1" },
          { op: "del", key: "2" },
        ],
      });
      await flushPromises();
      expect(wrapper.findAll("#pane-messages .conv:not(.chatrow) .conv-call").map((c) => c.text())).toEqual([
        "OH2PU-9",
      ]);
    });

    it("keeps the open thread when another conversation is deleted", async () => {
      const { wrapper, socket } = await open();
      await tabButton(wrapper, "Messages")?.trigger("click");
      await conv(wrapper, "OH2RDG")?.trigger("click");
      await x(wrapper, "OH2PU-9")?.trigger("click");
      await x(wrapper, "OH2PU-9")?.trigger("click");
      expect(socket.sent).toContainEqual({ cmd: "conversation_delete", call: "OH2PU-9" });
      expect(wrapper.find("#pane-messages .conv.active:not(.chatrow) .conv-call").text()).toBe("OH2RDG");
    });

    it("has an overheard pair deleted after two clicks on its x with one command, when the overheard rows are listed", async () => {
      const { wrapper, socket } = await open();
      const heard = message(20, {
        direction: "in",
        state: "overheard",
        from_call: "OH2AAA",
        to_call: "OH2BBB",
        text: "chatter",
        attempts: 0,
      });
      socket.say({ type: "patch", topic: "messages", rev: 1, ops: [{ op: "set", key: "20", value: heard }] });
      await flushPromises();
      await tabButton(wrapper, "Messages")?.trigger("click");
      expect(x(wrapper, "OH2AAA > OH2BBB")).toBeUndefined();
      await wrapper.find<HTMLInputElement>("#pane-messages .convlist-overheard input").setValue(true);
      await x(wrapper, "OH2AAA > OH2BBB")?.trigger("click");
      expect(x(wrapper, "OH2AAA > OH2BBB")?.text()).toBe("sure?");
      expect(JSON.stringify(socket.sent)).not.toContain("overheard_delete");
      await x(wrapper, "OH2AAA > OH2BBB")?.trigger("click");
      expect(socket.sent).toContainEqual({ cmd: "overheard_delete", from_call: "OH2AAA", to_call: "OH2BBB" });
      expect(JSON.stringify(socket.sent)).not.toContain("conversation_delete");
    });
  });
});

describe("App: messages on a phone", () => {
  it("does not count a message as seen while the map hides the Messages tab", async () => {
    window.innerWidth = 390;
    window.innerHeight = 844;
    window.dispatchEvent(new Event("resize"));
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "Messages")?.trigger("click");
    await wrapper.find("#pane-messages .conv:not(.chatrow)").trigger("click");
    expect(document.title).toBe("(1) NeoAPRS");
    await wrapper.find(".tab-map").trigger("click");
    expect(wrapper.find(".app").classes()).toContain("view-map");
    socket.say({
      type: "patch",
      topic: "messages",
      rev: 1,
      ops: [{ op: "set", key: "4", value: incoming(4, "OH2PU-9", { text: "Hello?" }) }],
    });
    await flushPromises();
    expect(document.title).toBe("(2) NeoAPRS");
  });
});

describe("App: a message while the socket is closed", () => {
  it("keeps the typed text and Send off until the page is connected again", async () => {
    const { wrapper, socket } = await open();
    await tabButton(wrapper, "Messages")?.trigger("click");
    await wrapper.find("#pane-messages .conv:not(.chatrow)").trigger("click");
    const input = wrapper.find<HTMLInputElement>("#msg-text");
    await input.setValue("QSY to 145.500 please");
    socket.hangUp();
    await flushPromises();
    const before = socket.sent.length;
    expect(wrapper.find<HTMLButtonElement>("#pane-messages button[type=submit]").element.disabled).toBe(true);
    await wrapper.find("#pane-messages form").trigger("submit");
    await flushPromises();
    expect(socket.sent.length).toBe(before);
    expect(wrapper.find<HTMLInputElement>("#msg-text").element.value).toBe("QSY to 145.500 please");
  });
});

describe("App: unsent texts and the folded panel", () => {
  it("keeps a message, a bulletin and an email being written when the panel is folded and opened again", async () => {
    const { wrapper } = await open();
    await wrapper
      .findAll("#pane-stations tbody tr")
      .find((r) => r.text().includes("OH2PU-9"))
      ?.trigger("click");
    await wrapper
      .findAll(".card .btn")
      .find((b) => b.text() === "Message")
      ?.trigger("click");
    await wrapper.find("#msg-text").setValue("half a message");
    await wrapper.find("#post-text").setValue("half a bulletin");
    await wrapper.find("#mail-to").setValue("jane@example.com");
    await wrapper.find("#mail-text").setValue("half a mail");
    await wrapper.find(".panel-fold").trigger("click");
    expect(wrapper.find("#msg-text").exists()).toBe(false);
    await wrapper.find(".panel-fold").trigger("click");
    const value = (id: string) => wrapper.find<HTMLInputElement>(id).element.value;
    expect([value("#msg-text"), value("#post-text"), value("#mail-to"), value("#mail-text")]).toEqual([
      "half a message",
      "half a bulletin",
      "jane@example.com",
      "half a mail",
    ]);
    wrapper.unmount();
  });
});
