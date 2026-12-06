import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { nextTick, ref } from "vue";
import type { Connection } from "@/lib/hub";
import UpdateDialog from "@/components/UpdateDialog.vue";
import type { InstallInfo, UpdateState } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type Given } from "@/test/context";
import { status } from "@/test/fixtures";
import { setLocale, t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import { LOCALES } from "@/i18n/locales";
import { cssRule } from "@/test/css";

afterEach(() => {
  vi.restoreAllMocks();
  document.body.innerHTML = "";
});

const install = (kind: InstallInfo["kind"], extra: Partial<InstallInfo> = {}): InstallInfo => ({
  kind,
  appimage: "",
  service: false,
  arch: "",
  ...extra,
});
const job = (over: Partial<UpdateState> = {}): UpdateState => ({
  supported: true,
  state: "idle",
  version: "",
  percent: null,
  downloaded: 0,
  total: null,
  problem: "",
  ...over,
});
const dialog = (given: Given = {}, version = "0.4.0") => {
  const daemon = fakeDaemon({ install: install("pip"), version: "0.3.0", ...given });
  const wrapper = mount(UpdateDialog, { props: { version }, global: withDaemon(daemon), attachTo: document.body });
  return { wrapper, daemon };
};
const copyButtons = (wrapper: ReturnType<typeof dialog>["wrapper"]) =>
  wrapper.findAll("button").filter((b) => b.text().startsWith("Copy") || b.text() === "Copied");

describe("UpdateDialog", () => {
  it("is a modal dialog headed with the new version, the installed one small, and what is new: the note, and the release notes it asks the daemon for as it opens", () => {
    const { wrapper, daemon } = dialog({
      status: status({ update: { version: "0.4.0", url: "", message: "Fixes the map download" } }),
    });
    const box = wrapper.find("[role=dialog]");
    expect(box.attributes("aria-modal")).toBe("true");
    expect(box.attributes("aria-labelledby")).toBe("updatedialog-title");
    expect(wrapper.find("#updatedialog-title").text()).toBe("NeoAPRS 0.4.0 is available");
    expect(wrapper.find(".updatedialog-installed").text()).toBe("You have NeoAPRS 0.3.0");
    expect(wrapper.find(".updatedialog-news h3").text()).toBe("What's new");
    expect(wrapper.find(".updatedialog-news p").text()).toBe("Fixes the map download");
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "release_notes", version: "0.4.0" });
    expect(wrapper.find(".updatedialog-news [role=status]").text()).toBe("Fetching what is new…");
    expect(wrapper.find(".updatedialog-news a.btn").exists()).toBe(false);
    // The steps end the dialog: no line under them.
    expect(box.element.lastElementChild?.classList.contains("updatedialog-hand")).toBe(true);
    expect(wrapper.find(".updatedialog-backdrop").exists()).toBe(true);
  });

  it("has no note when the version page sent none", () => {
    expect(dialog().wrapper.find(".updatedialog-news p:not(.muted)").exists()).toBe(false);
  });

  it("shows the release notes the daemon answers with, in a box: each version a heading when there are several, the bullets, bold and code of the markdown drawn, and asks again only for another version", () => {
    const notes = {
      type: "release_notes" as const,
      version: "0.4.0",
      since: "",
      sections: [
        { version: "0.4.0", text: "Bug fixes.\n\n- **Fixed:** the map download.\n- The `neoaprs map` command." },
        { version: "0.3.1", text: "A small release." },
      ],
      problem: "" as const,
    };
    const { wrapper, daemon } = dialog({ releaseNotes: notes });
    expect(daemon.send).not.toHaveBeenCalledWith({ cmd: "release_notes", version: "0.4.0" });
    const box = wrapper.find(".updatedialog-notes");
    expect(box.findAll("h4").map((h) => h.text())).toEqual(["0.4.0", "0.3.1"]);
    expect(box.findAll("li").map((li) => li.text())).toEqual(["Fixed: the map download.", "The neoaprs map command."]);
    expect(box.find("li strong").text()).toBe("Fixed:");
    expect(box.find("li code").text()).toBe("neoaprs map");
    expect(box.findAll("p").map((p) => p.text())).toEqual(["Bug fixes.", "A small release."]);
    expect(wrapper.find(".updatedialog-news a.btn").exists()).toBe(false);
    wrapper.unmount();
    const one = dialog({ releaseNotes: { ...notes, sections: notes.sections.slice(0, 1) } });
    expect(one.wrapper.find(".updatedialog-notes h4").exists()).toBe(false);
    one.wrapper.unmount();
    const other = dialog({ releaseNotes: { ...notes, version: "0.3.9" } });
    expect(other.daemon.send).toHaveBeenCalledWith({ cmd: "release_notes", version: "0.4.0" });
    expect(other.wrapper.find(".updatedialog-notes").exists()).toBe(false);
  });

  it("offers the release page when the notes could not be fetched", () => {
    const failed = {
      type: "release_notes" as const,
      version: "0.4.0",
      since: "",
      sections: [],
      problem: "unreachable" as const,
    };
    const { wrapper } = dialog({ releaseNotes: failed });
    expect(wrapper.find(".updatedialog-news .muted").text()).toBe(
      "What is new could not be fetched; the release page has it:",
    );
    const news = wrapper.find(".updatedialog-news a.btn");
    expect(news.text()).toBe("What's new in 0.4.0");
    expect(news.attributes("href")).toBe("https://github.com/oh2gba/neoaprs/releases/tag/v0.4.0");
    expect(news.attributes("rel")).toContain("noopener");
  });

  it("moves the focus into itself: onto Update now where there is one, else onto the dialog", async () => {
    const { wrapper } = dialog({ install: install("appimage"), selfUpdate: job() });
    await vi.waitFor(() => expect(document.activeElement).toBe(wrapper.find(".updatedialog-go").element));
    wrapper.unmount();
    const plain = dialog().wrapper;
    await vi.waitFor(() => expect(document.activeElement).toBe(plain.find("[role=dialog]").element));
  });

  it("gives the focus back to what had it when it closes", async () => {
    const opener = document.createElement("button");
    document.body.appendChild(opener);
    opener.focus();
    const { wrapper } = dialog();
    await vi.waitFor(() => expect(document.activeElement).not.toBe(opener));
    wrapper.unmount();
    expect(document.activeElement).toBe(opener);
  });

  it("keeps Tab and Shift+Tab inside", () => {
    const { wrapper } = dialog({ install: install("source") });
    const items = wrapper.findAll("a[href], button");
    const first = items[0]?.element as HTMLElement;
    const last = items.at(-1)?.element as HTMLElement;
    last.focus();
    const forward = new KeyboardEvent("keydown", { key: "Tab", cancelable: true, bubbles: true });
    last.dispatchEvent(forward);
    expect(forward.defaultPrevented).toBe(true);
    expect(document.activeElement).toBe(first);
    const back = new KeyboardEvent("keydown", { key: "Tab", shiftKey: true, cancelable: true, bubbles: true });
    first.dispatchEvent(back);
    expect(document.activeElement).toBe(last);
  });

  it("closes with the cross, with Escape and with a press beside it, not with one inside", async () => {
    const { wrapper } = dialog();
    expect(wrapper.find("button[aria-label=Close]").classes()).toContain("xbtn");
    await wrapper.find("button[aria-label=Close]").trigger("click");
    await wrapper.find("button[aria-label=Close]").trigger("keydown", { key: "Escape" });
    await wrapper.find(".updatedialog-backdrop").trigger("pointerdown");
    await wrapper.find(".updatedialog").trigger("pointerdown");
    await wrapper.find(".updatedialog h2").trigger("pointerdown");
    expect(wrapper.emitted("close")).toHaveLength(3);
  });

  it("offers Update now where the daemon can update itself, with the steps by hand folded under it", async () => {
    const { wrapper, daemon } = dialog({ install: install("windows-installer"), selfUpdate: job() });
    const go = wrapper.find("button.updatedialog-go");
    expect(go.text()).toBe("Update now");
    expect(go.classes()).toContain("primary");
    const hand = wrapper.find("details.updatedialog-hand");
    expect(hand.find("summary").text()).toBe("Or update by hand");
    expect(hand.attributes("open")).toBeUndefined();
    expect(hand.find("a.updatesteps-file").attributes("href")).toBe(
      "https://github.com/oh2gba/neoaprs/releases/download/v0.4.0/NeoAPRS-Setup-0.4.0.exe",
    );
    await go.trigger("click");
    await go.trigger("click");
    expect(daemon.send).toHaveBeenLastCalledWith({ cmd: "update_now", version: "0.4.0" });
    expect(daemon.send.mock.calls.filter(([command]) => command.cmd === "update_now")).toHaveLength(1);
  });

  it("asks for the notes when the connection opens, if it was closed when the dialog opened", async () => {
    const connection = ref<Connection>("closed");
    const { daemon } = dialog({ connection });
    expect(daemon.send).not.toHaveBeenCalledWith({ cmd: "release_notes", version: "0.4.0" });
    connection.value = "open";
    await nextTick();
    expect(daemon.send.mock.calls.filter(([command]) => command.cmd === "release_notes")).toHaveLength(1);
  });

  it("has no Update now where the daemon cannot update itself, and the steps are the dialog's", () => {
    for (const given of [
      { install: install("deb", { arch: "arm64" }), selfUpdate: job({ supported: false }) },
      { install: install("appimage"), selfUpdate: null },
    ]) {
      const { wrapper } = dialog(given);
      expect(wrapper.find(".updatedialog-go").exists()).toBe(false);
      expect(wrapper.find(".updatedialog-now").exists()).toBe(false);
      expect(wrapper.find("details").exists()).toBe(false);
      expect(wrapper.find("section.updatedialog-hand h3").text()).toBe("How to update");
      wrapper.unmount();
    }
  });

  it("shows the download with its percent and a Cancel, then each step, and the restart", async () => {
    const { wrapper, daemon } = dialog({
      install: install("windows-installer"),
      selfUpdate: job({ state: "downloading", version: "0.4.0", percent: 42, downloaded: 42, total: 100 }),
    });
    expect(wrapper.find(".updatedialog-state").text()).toBe("Downloading… 42 %");
    expect(wrapper.find(".updatedialog-state").attributes("role")).toBe("status");
    expect((wrapper.find("progress").element as HTMLProgressElement).value).toBe(42);
    expect(wrapper.find(".updatedialog-go").exists()).toBe(false);
    const cancel = wrapper.findAll(".updatedialog-now button").find((b) => b.text() === "Cancel");
    await cancel?.trigger("click");
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "update_cancel" });
    await tell(daemon, { selfUpdate: job({ state: "verifying", version: "0.4.0" }) });
    expect(wrapper.find(".updatedialog-state").text()).toBe("Checking the download…");
    expect(wrapper.find("progress").exists()).toBe(false);
    await tell(daemon, { selfUpdate: job({ state: "installing", version: "0.4.0" }) });
    expect(wrapper.find(".updatedialog-state").text()).toBe("Installing…");
    expect(wrapper.findAll(".updatedialog-now button")).toHaveLength(0);
    await tell(daemon, { selfUpdate: job({ state: "restarting", version: "0.4.0" }) });
    expect(wrapper.find(".updatedialog-state").text()).toBe("Installing… NeoAPRS restarts in a moment");
    await tell(daemon, { connection: "closed" });
    expect(wrapper.find(".updatedialog-state").text()).toBe("NeoAPRS is restarting");
  });

  it("keeps the progress while the topic says the copy can no longer update itself (the restart is on its way)", () => {
    const { wrapper } = dialog({
      install: install("appimage"),
      selfUpdate: job({ supported: false, state: "restarting", version: "0.4.0" }),
    });
    expect(wrapper.find(".updatedialog-state").text()).toBe("NeoAPRS restarts in a moment");
  });

  it("says a failure in plain words, without the daemon's detail (that is for the log, and is not on the wire), offers Try again, and leaves the steps by hand folded (opening by themselves they would move the dialog)", async () => {
    const { wrapper, daemon } = dialog({
      install: install("appimage"),
      selfUpdate: job({ state: "error", version: "0.4.0", problem: "checksum" }),
    });
    const problem = wrapper.find(".updatedialog-problem");
    expect(problem.text()).toBe(
      "The download is not the release's file, so it was deleted and nothing was installed. Try again.",
    );
    expect(problem.attributes("role")).toBe("alert");
    expect(problem.attributes("title")).toBeUndefined();
    expect(wrapper.html()).not.toContain("SHA-256 is ab");
    expect(wrapper.find("details.updatedialog-hand").attributes("open")).toBeUndefined();
    await wrapper.find(".updatedialog-go").trigger("click");
    expect(wrapper.find(".updatedialog-go").text()).toBe("Try again");
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "update_now", version: "0.4.0" });
  });

  it("draws the steps for each way of install: files as buttons, commands with Copy", () => {
    const win = dialog({ install: install("windows-installer"), selfUpdate: job({ supported: false }) }).wrapper;
    expect(win.find("a.updatesteps-file").classes()).toContain("btn");
    expect(copyButtons(win)).toHaveLength(0);
    win.unmount();
    const image = dialog({
      install: install("appimage", { appimage: "/home/ham/NeoAPRS-0.3.0-x86_64.AppImage", service: true }),
    }).wrapper;
    expect(image.findAll("code").map((c) => c.text())).toEqual([
      "chmod +x NeoAPRS-x86_64.AppImage",
      "./NeoAPRS-x86_64.AppImage",
      "./NeoAPRS-x86_64.AppImage service install",
    ]);
    expect(image.text()).toContain("Then delete the old file, NeoAPRS-0.3.0-x86_64.AppImage");
    image.unmount();
    const deb = dialog({ install: install("deb", { arch: "arm64", service: true }) }).wrapper;
    expect(deb.find("a[href$='neoaprs_0.4.0_arm64.deb']").exists()).toBe(true);
    expect(deb.findAll("code").map((c) => c.text())).toEqual([
      "sudo apt install ./neoaprs_0.4.0_arm64.deb",
      "systemctl --user restart neoaprs",
    ]);
    deb.unmount();
    const wheel = dialog({ install: install("uv-tool", { service: true }) }).wrapper;
    expect(wheel.findAll("code")).toHaveLength(0);
    expect(wheel.find("a[href$='/releases/tag/v0.4.0']").exists()).toBe(true);
    const clone = dialog({ install: install("source", { service: true }) }).wrapper;
    expect(clone.findAll("code").map((c) => c.text())).toEqual([
      "git pull",
      "uv sync",
      "systemctl --user restart neoaprs",
    ]);
    expect(copyButtons(clone)).toHaveLength(3);
  });

  it("has only the release page while the install kind is not known", () => {
    const { wrapper } = dialog({ install: null });
    expect(wrapper.find("a.updatesteps-file").attributes("href")).toBe(
      "https://github.com/oh2gba/neoaprs/releases/tag/v0.4.0",
    );
    expect(wrapper.find("code").exists()).toBe(false);
  });

  it("copies the command of a button to the clipboard and says Copied for a moment", async () => {
    vi.useFakeTimers();
    const writeText = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText } });
    const { wrapper } = dialog({ install: install("source", { service: true }) });
    const buttons = copyButtons(wrapper);
    await buttons[1]?.trigger("click");
    await vi.advanceTimersByTimeAsync(0);
    expect(writeText).toHaveBeenCalledExactlyOnceWith("uv sync");
    expect(copyButtons(wrapper).map((b) => b.text())).toEqual(["Copy", "Copied", "Copy"]);
    await vi.advanceTimersByTimeAsync(2000);
    expect(copyButtons(wrapper).map((b) => b.text())).toEqual(["Copy", "Copy", "Copy"]);
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it("copies through a text field where the page has no clipboard of its own, and says Not copied when that is refused", async () => {
    vi.stubGlobal("navigator", { ...navigator, clipboard: undefined });
    const exec = vi.fn(() => true);
    Object.defineProperty(document, "execCommand", { value: exec, configurable: true });
    const { wrapper } = dialog({ install: install("source") });
    await copyButtons(wrapper)[0]?.trigger("click");
    await vi.waitFor(() => expect(exec).toHaveBeenCalledWith("copy"));
    await vi.waitFor(() => expect(copyButtons(wrapper)[0]?.text()).toBe("Copied"));
    Object.defineProperty(document, "execCommand", { value: () => false, configurable: true });
    await copyButtons(wrapper)[1]?.trigger("click");
    await vi.waitFor(() => expect(wrapper.text()).toContain("Not copied"));
    vi.unstubAllGlobals();
  });
});

describe("the box of Update now keeps its shape", () => {
  const STATES: Partial<UpdateState>[] = [
    {},
    { state: "downloading", version: "0.4.0", percent: 42, downloaded: 42, total: 100 },
    { state: "downloading", version: "0.4.0", downloaded: 42e6 },
    { state: "verifying", version: "0.4.0" },
    { state: "installing", version: "0.4.0" },
    { state: "restarting", version: "0.4.0" },
    { state: "error", version: "0.4.0", problem: "download" },
  ];
  /** The box as it stands: its parts, in order. */
  const parts = (wrapper: ReturnType<typeof dialog>["wrapper"]) =>
    [...(wrapper.find(".updatedialog-now").element.children ?? [])].map(
      (part) => `${part.tagName}.${[...part.classList].filter((name) => name !== "updatedialog-problem").join(".")}`,
    );

  it("has the line of what is going on and the row under it in every state, the line there (empty) before Update now is pressed", async () => {
    const { wrapper, daemon } = dialog({ install: install("appimage"), selfUpdate: job() });
    const idle = parts(wrapper);
    expect(idle).toEqual(["P.updatedialog-state", "DIV.updatedialog-act"]);
    expect(wrapper.find(".updatedialog-state").text()).toBe("");
    for (const over of STATES) {
      await tell(daemon, { selfUpdate: job(over) });
      expect(parts(wrapper), JSON.stringify(over)).toEqual(idle);
    }
    expect(wrapper.find(".updatedialog-state").text()).not.toBe("");
  });

  it("keeps the room by its style: two lines for the line, three on a phone, a button's height for the row, which never wraps", () => {
    expect(cssRule(".updatedialog-state")).toMatch(/min-height:\s*2\.8em/);
    expect(cssRule(".updatedialog-state")).toMatch(/line-height:\s*1\.4/);
    expect(cssRule(".updatedialog-state")).toMatch(/margin:\s*0/);
    expect(cssRule(".size-phone .updatedialog-state")).toMatch(/min-height:\s*4\.2em/);
    expect(cssRule(".updatedialog-act")).toMatch(/min-height:\s*var\(--control-h\)/);
    expect(cssRule(".updatedialog-act")).toMatch(/flex-wrap:\s*nowrap/);
    expect(cssRule(".updatedialog-act progress")).toMatch(/min-width:\s*0/);
    expect(cssRule(".updatedialog-act .btn")).toMatch(/flex:\s*none/);
    expect(cssRule(".updatedialog-now")).toMatch(/flex-direction:\s*column/);
    // A failure only colours the line.
    expect(cssRule(".updatedialog-problem")).not.toMatch(
      /(^|;)\s*(min-height|height|margin|padding|font[a-z-]*|line-height)\s*:/,
    );
    expect(cssRule(".updatedialog")).toMatch(/width:\s*min\(540px, 100%\)/);
  });

  // The room was measured with the widest of the usual fonts (DejaVu Sans, 14 px): in the dialog's
  // box (480 px) every text below takes at most two lines, at 375 px (317 px) at most three.
  // A longer text needs a new measurement: these are the lengths the room was made for.
  const TEXTS: MessageId[] = [
    "help.update.downloading",
    "help.update.downloading_size",
    "help.update.verifying",
    "help.update.installing",
    "help.update.restarting",
    "help.update.restarting_installer",
    "help.update.reconnecting",
    "help.update.problem.download",
    "help.update.problem.unverified",
    "help.update.problem.checksum",
    "help.update.problem.install",
    "help.update.problem.no_restart",
  ];
  for (const locale of LOCALES) {
    it(`${locale.name}: the longest text of a state fits the room`, () => {
      setLocale(locale.code);
      try {
        const longest = Math.max(...TEXTS.map((id) => t(id, { percent: 100, mb: 120 }).length));
        expect(longest).toBeLessThanOrEqual(locale.code === "ja" ? 63 : 128);
      } finally {
        setLocale("en");
      }
    });
  }
});
