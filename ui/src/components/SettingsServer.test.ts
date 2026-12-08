// The switch of the project's server in the Update check group (lib/projectserver.ts): on by default, off asks
// once and says what is lost and where to write, on asks nothing; while it is off Check now is not offered, and
// the Help group gives the project's address and Download logs in place of Neo.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import SettingsForm from "@/components/SettingsForm.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { configValues } from "@/test/fixtures";
import { confirmMessage } from "@/lib/settinglinks";
import { groupKeys } from "@/lib/settings";
import { PROJECT_MAIL, SERVER_KEY, serverOff } from "@/lib/projectserver";

function make(extra: Record<string, string> = {}) {
  const daemon = fakeDaemon({ config: configValues(extra) });
  return { wrapper: mount(SettingsForm, { global: withDaemon(daemon), attachTo: document.body }), send: daemon.send };
}

const tick = (wrapper: ReturnType<typeof make>["wrapper"]) => wrapper.find<HTMLInputElement>("#set-update-server");

afterEach(() => {
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});

describe("the switch of the project's server", () => {
  it("is a tick in the Update check group, before Check now, on by default and in no other group", () => {
    const { wrapper } = make();
    const group = wrapper.get(".update-check");
    expect(group.find("label[for='set-update-server']").text()).toBe("Connect to the NeoAPRS server");
    expect(tick(wrapper).attributes("type")).toBe("checkbox");
    expect(tick(wrapper).element.checked).toBe(true);
    const fields = group.findAll(".field").map((field) => field.find("input, button").attributes("id"));
    expect(fields).toEqual(["set-update-server", "set-update-now"]);
    expect(wrapper.findAll("#set-update-server")).toHaveLength(1);
    expect(groupKeys(Object.keys(configValues().values)).flatMap((g) => g.keys)).not.toContain(SERVER_KEY);
  });

  it("asks once before it goes off, saying what is lost and the address to write to, and sends it on Yes", async () => {
    const { wrapper, send } = make();
    await tick(wrapper).setValue(false);
    expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "set_config" }));
    const question = wrapper.get(".update-check .confirm-row");
    expect(question.text()).toContain(
      "Sked, Neo and update notices will be gone. When in trouble, write an e-mail to neo@oh2gba.eu. Turn off?",
    );
    await question.findAll("button")[0]?.trigger("click");
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { [SERVER_KEY]: "false" } });
    expect(wrapper.find(".update-check .confirm-row").exists()).toBe(false);
  });

  it("stays on when the question is cancelled", async () => {
    const { wrapper, send } = make();
    await tick(wrapper).setValue(false);
    await wrapper.get(".update-check .confirm-row").findAll("button")[1]?.trigger("click");
    expect(send).not.toHaveBeenCalledWith(expect.objectContaining({ cmd: "set_config" }));
    expect(tick(wrapper).element.checked).toBe(true);
  });

  it("goes on without a question, on this computer and on another device alike", async () => {
    const { wrapper, send } = make({ [SERVER_KEY]: "false" });
    expect(tick(wrapper).element.checked).toBe(false);
    await tick(wrapper).setValue(true);
    expect(wrapper.find(".confirm-row").exists()).toBe(false);
    expect(send).toHaveBeenCalledWith({ cmd: "set_config", values: { [SERVER_KEY]: "true" } });
    expect(confirmMessage(SERVER_KEY, "true", true)).toBeNull();
    expect(confirmMessage(SERVER_KEY, "false", false)).toContain(PROJECT_MAIL);
  });

  it("leaves out Check now and its version line while off, so the update check is offered once", () => {
    expect(make().wrapper.find("#set-update-now").exists()).toBe(true);
    const { wrapper } = make({ [SERVER_KEY]: "false" });
    expect(wrapper.find("#set-update-now").exists()).toBe(false);
    expect(wrapper.find(".updateline").exists()).toBe(false);
    expect(tick(wrapper).exists()).toBe(true);
  });

  it("puts the address as a mail link and Download logs where Check now was while off, and neither while on", () => {
    expect(make().wrapper.find(".update-check a[href^='mailto:']").exists()).toBe(false);
    expect(make().wrapper.find(".update-check #set-help-logs").exists()).toBe(false);
    const { wrapper } = make({ [SERVER_KEY]: "false" });
    const mail = wrapper.get(".update-check a[href^='mailto:']");
    expect(mail.attributes("href")).toBe("mailto:neo@oh2gba.eu");
    expect(mail.text()).toBe("neo@oh2gba.eu");
    expect(wrapper.get(".update-check #set-help-logs").text()).toContain("Download logs");
  });

  it("is on until the settings say otherwise", () => {
    expect(serverOff(null)).toBe(false);
    expect(serverOff(configValues())).toBe(false);
    expect(serverOff(configValues({ [SERVER_KEY]: "false" }))).toBe(true);
  });
});

describe("the About group's feedback line while contact with the project's server is off", () => {
  it("gives the project's address as a mail link in place of Help & feedback", () => {
    const { wrapper } = make({ [SERVER_KEY]: "false" });
    const line = wrapper.get(".about p:last-child");
    expect(line.text()).toBe("Ideas, questions and bug reports: write an e-mail to neo@oh2gba.eu.");
    expect(line.get("a").attributes("href")).toBe("mailto:neo@oh2gba.eu");
  });
});
