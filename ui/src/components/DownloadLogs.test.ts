// Download logs at the head of Neo's conversation: the support file from the daemon, saved as a download.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import DownloadLogs from "@/components/DownloadLogs.vue";
import NeoBox from "@/components/NeoBox.vue";
import { pageErrors } from "@/lib/pageerrors";
import { fakeDaemon, withDaemon } from "@/test/context";

function make() {
  return makeWith({});
}

function makeWith(over = {}) {
  return mount(DownloadLogs, { global: withDaemon(fakeDaemon({ version: "0.9.1", call: "OH2GBA", ...over })) });
}

/** The face of the button that is shown (both are drawn, the other keeps the room). */
const face = (wrapper: ReturnType<typeof make>): string =>
  wrapper.get("#set-help-logs .twowords > span:not(.twowords-off)").text();

const ZIP = {
  "Content-Type": "application/zip",
  "Content-Disposition": 'attachment; filename="neoaprs-support-OH2GBA-20261021-123456Z.zip"',
};

/**
 * The fetch of the page: `answer` is what the daemon says to the next request, kept with what was
 * asked.
 */
function daemonSays(answer: () => Promise<Response>) {
  const fetcher = vi.fn((_input: RequestInfo | URL, _init?: RequestInit) => answer());
  vi.stubGlobal("fetch", fetcher);
  return fetcher;
}

const downloads: { href: string; download: string }[] = [];

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("Download logs in Neo's conversation", () => {
  it("is a link at the end of the head, after what Neo is for, with nothing said under it yet", () => {
    const wrapper = mount(NeoBox, { global: withDaemon(fakeDaemon()) });
    const head = wrapper.get(".convo-head");
    const button = head.get("#set-help-logs");
    expect(button.classes()).toEqual(["linkbtn", "downloadlogs"]);
    expect(button.element.previousElementSibling?.classList.contains("convo-what")).toBe(true);
    expect(face(wrapper)).toBe("Download logs");
    expect(head.get(".downloadlogs-said").text()).toBe("");
    expect(head.get(".downloadlogs-said").attributes("role")).toBe("status");
  });

  it("keeps the room of both words, so that Collecting… moves nothing", () => {
    const words = make()
      .findAll("#set-help-logs .twowords > span")
      .map((word) => word.text());
    expect(words).toEqual(["Download logs", "Collecting…"]);
  });
});

describe("Download logs", () => {
  beforeEach(() => {
    downloads.length = 0;
    vi.stubGlobal(
      "URL",
      Object.assign(URL, { createObjectURL: vi.fn(() => "blob:support"), revokeObjectURL: vi.fn() }),
    );
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
      downloads.push({ href: this.href, download: this.download });
    });
  });

  it("reads Collecting… and is disabled while the file is made, and asks only once", async () => {
    let finish: (response: Response) => void = () => undefined;
    const fetcher = daemonSays(() => new Promise<Response>((resolve) => (finish = resolve)));
    const wrapper = make();
    await wrapper.get("#set-help-logs").trigger("click");
    expect(face(wrapper)).toBe("Collecting…");
    expect(wrapper.get("#set-help-logs").attributes("disabled")).toBeDefined();
    await wrapper.get("#set-help-logs").trigger("click");
    expect(fetcher).toHaveBeenCalledTimes(1);
    finish(new Response("PK", { status: 200, headers: ZIP }));
    await flushPromises();
    expect(face(wrapper)).toBe("Download logs");
    expect(wrapper.get("#set-help-logs").attributes("disabled")).toBeUndefined();
  });

  it("posts the page's info as {page: ...} beside the page, with the ring of errors in it", async () => {
    pageErrors.record(new Error("seen before the press"), "window");
    const fetcher = daemonSays(() => Promise.resolve(new Response("PK", { status: 200, headers: ZIP })));
    const wrapper = makeWith({ connection: "open" });
    await wrapper.get("#set-help-logs").trigger("click");
    await flushPromises();
    const [url, init] = fetcher.mock.calls[0] ?? [];
    expect(url).toBe("http://127.0.0.1:7303/support/bundle");
    expect(init).toMatchObject({ method: "POST", credentials: "same-origin" });
    const body = JSON.parse(typeof init?.body === "string" ? init.body : "") as { page: Record<string, unknown> };
    expect(Object.keys(body)).toEqual(["page"]);
    expect(Object.keys(body.page).sort()).toEqual(
      [
        "build",
        "connection",
        "daemonVersion",
        "darkScheme",
        "errors",
        "language",
        "panelWidth",
        "serviceWorkerControlled",
        "sizeClass",
        "standalone",
        "time",
        "timeMs",
        "timeZone",
        "userAgent",
        "viewport",
      ].sort(),
    );
    expect(body.page).toMatchObject({ daemonVersion: "0.9.1", connection: "open" });
    expect(JSON.stringify(body.page["errors"])).toContain("seen before the press");
    expect(typeof body.page["timeMs"]).toBe("number");
    expect(String(body.page["time"])).toMatch(/Z$/);
  });

  it("hands the zip to the browser's download under the daemon's name and names it quietly under the head, never as saved", async () => {
    daemonSays(() => Promise.resolve(new Response("PK", { status: 200, headers: ZIP })));
    const wrapper = make();
    await wrapper.get("#set-help-logs").trigger("click");
    await flushPromises();
    expect(downloads).toEqual([{ href: "blob:support", download: "neoaprs-support-OH2GBA-20261021-123456Z.zip" }]);
    expect(wrapper.get(".downloadlogs-said").text()).toBe("Ready: neoaprs-support-OH2GBA-20261021-123456Z.zip.");
    // (the browser's save dialog may still be cancelled, which the page cannot know)
    expect(wrapper.text()).not.toMatch(/saved/i);
    expect(wrapper.find(".downloadlogs-said .field-error").exists()).toBe(false);
  });

  it("makes a name from the call and the time when the daemon gave none", async () => {
    daemonSays(() => Promise.resolve(new Response("PK", { status: 200 })));
    const wrapper = make();
    await wrapper.get("#set-help-logs").trigger("click");
    await flushPromises();
    expect(downloads[0]?.download).toMatch(/^neoaprs-support-OH2GBA-\d{8}-\d{6}Z\.zip$/);
  });

  it.each([
    [403, "No access: reload the page, enter the access key and try again."],
    [401, "No access: reload the page, enter the access key and try again."],
    [429, "Another file is being made. Try again in a minute."],
    [500, "The file could not be made (error 500)."],
  ])("says in plain words what a %i means, and no file is named", async (status, text) => {
    daemonSays(() => Promise.resolve(new Response(null, { status })));
    const wrapper = make();
    await wrapper.get("#set-help-logs").trigger("click");
    await flushPromises();
    expect(wrapper.get(".downloadlogs-said .field-error").text()).toBe(text);
    expect(wrapper.get(".downloadlogs-said").text()).not.toContain("Saved");
    expect(downloads).toEqual([]);
    expect(wrapper.get("#set-help-logs").attributes("disabled")).toBeUndefined();
  });

  it("says the daemon cannot be reached when there is no answer, and takes the words back at the next try", async () => {
    daemonSays(() => Promise.reject(new TypeError("network")));
    const wrapper = make();
    await wrapper.get("#set-help-logs").trigger("click");
    await flushPromises();
    expect(wrapper.get(".downloadlogs-said").text()).toBe("NeoAPRS could not be reached.");
    daemonSays(() => Promise.resolve(new Response("PK", { status: 200, headers: ZIP })));
    await wrapper.get("#set-help-logs").trigger("click");
    await flushPromises();
    expect(wrapper.find(".field-error").exists()).toBe(false);
    expect(wrapper.get(".downloadlogs-said").text()).toContain("Ready:");
  });
});
