import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import AccessGate from "@/AccessGate.vue";
import { askWindow } from "@/lib/access";
import { FakeFetch } from "@/test/fakefetch";

afterEach(() => {
  vi.unstubAllGlobals();
  delete (window as { pywebview?: unknown }).pywebview;
  window.dispatchEvent(new Event("pywebviewready")); // (ends what a page left waiting for a window's bridge)
  history.replaceState(null, "", "/");
  sessionStorage.clear(); // (the window's mark, kept by lib/shell.ts)
  vi.restoreAllMocks();
});

function open(status: number) {
  const daemon = new FakeFetch(status);
  vi.stubGlobal("fetch", daemon.fetch);
  return {
    wrapper: mount(AccessGate, { global: { stubs: { App: { template: "<p class='page'>the page</p>" } } } }),
    daemon,
  };
}

describe("AccessGate", () => {
  it("shows nothing while it asks, then the page for a device that is let in", async () => {
    const { wrapper } = open(204);
    expect(wrapper.find(".page").exists()).toBe(false);
    expect(wrapper.find(".keyscreen").exists()).toBe(false);
    await flushPromises();
    expect(wrapper.find(".page").exists()).toBe(true);
    expect(wrapper.find(".keyscreen").exists()).toBe(false);
  });

  it("shows the key screen, and not the page, to a device that is not, until the right key is typed", async () => {
    const { wrapper, daemon } = open(401);
    await flushPromises();
    expect(wrapper.find(".keyscreen").exists()).toBe(true);
    expect(wrapper.find(".page").exists()).toBe(false);
    daemon.status = 204;
    await wrapper.find("input").setValue("k7m2-x9pq-4hrt");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(wrapper.find(".keyscreen").exists()).toBe(false);
    expect(wrapper.find(".page").exists()).toBe(true);
  });

  it("tells a page of this computer that was not opened from NeoAPRS to open it from there, with no field", async () => {
    const daemon = new FakeFetch(401, '{"key": false}');
    vi.stubGlobal("fetch", daemon.fetch);
    const wrapper = mount(AccessGate, { global: { stubs: { App: { template: "<p class='page'>the page</p>" } } } });
    await flushPromises();
    expect(wrapper.find(".keyscreen").text()).toBe("Open this page from NeoAPRS on this computer.");
    expect(wrapper.find("input").exists()).toBe(false);
    expect(wrapper.find(".page").exists()).toBe(false);
  });

  it("in NeoAPRS's own window, a page that is not let in asks the window to open it again, now or once its bridge is there", async () => {
    const reopen = vi.fn();
    (window as { pywebview?: unknown }).pywebview = { api: { reopen } };
    open(401);
    await flushPromises();
    expect(reopen).toHaveBeenCalledTimes(1);
    delete (window as { pywebview?: unknown }).pywebview;
    const daemon = new FakeFetch(401, '{"key": false}');
    vi.stubGlobal("fetch", daemon.fetch);
    mount(AccessGate, { global: { stubs: { App: true } } });
    await flushPromises();
    expect(reopen).toHaveBeenCalledTimes(1);
    (window as { pywebview?: unknown }).pywebview = { api: { reopen } };
    window.dispatchEvent(new Event("pywebviewready"));
    expect(reopen).toHaveBeenCalledTimes(2);
    window.dispatchEvent(new Event("pywebviewready"));
    expect(reopen).toHaveBeenCalledTimes(2);
  });

  it("asks no window when the page is let in", async () => {
    const reopen = vi.fn();
    (window as { pywebview?: unknown }).pywebview = { api: { reopen } };
    open(204);
    await flushPromises();
    expect(reopen).not.toHaveBeenCalled();
  });

  it("asks the Linux and Mac window, which has no bridge, by going to open; a browser and Windows never go there", () => {
    const go = vi.fn();
    askWindow(true, "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/605.1.15", go);
    expect(go).toHaveBeenCalledWith(new URL("open", document.baseURI).toString());
    askWindow(true, "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15", go);
    expect(go).toHaveBeenCalledTimes(2);
    askWindow(false, "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/605.1.15", go);
    askWindow(true, "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edg/141.0", go);
    expect(go).toHaveBeenCalledTimes(2);
  });

  describe("a phone that came by the code, with the key in the address", () => {
    /**
     * The daemon answers each request with the next status; the address fragment at each request is
     * kept.
     */
    function scanned(address: string, ...statuses: number[]) {
      history.replaceState(null, "", address);
      const daemon = new FakeFetch();
      const fragments: string[] = [];
      vi.stubGlobal("fetch", ((input, init) => {
        fragments.push(location.hash);
        daemon.status = statuses.shift() ?? 0;
        return daemon.fetch(input, init);
      }) satisfies typeof fetch);
      const wrapper = mount(AccessGate, { global: { stubs: { App: { template: "<p class='page'>the page</p>" } } } });
      return { wrapper, daemon, fragments };
    }
    const posted = (daemon: FakeFetch) =>
      daemon.calls.filter((c) => c.method === "POST").map((c) => JSON.parse(c.body) as unknown);

    it("takes the key out of the address and the history before it asks anything, and opens the page with no key screen when the daemon takes it", async () => {
      const before = history.length;
      const { wrapper, daemon, fragments } = scanned("/?lang=fi#key=k7m2-x9pq-4hrt", 401, 204);
      await flushPromises();
      expect(fragments).toEqual(["", ""]);
      expect(location.href).toBe("http://127.0.0.1:7303/?lang=fi");
      expect(history.length).toBe(before);
      expect(posted(daemon)).toEqual([{ key: "k7m2-x9pq-4hrt" }]);
      expect(wrapper.find(".page").exists()).toBe(true);
      expect(wrapper.find(".keyscreen").exists()).toBe(false);
    });

    it.each([
      [403, "a wrong key"],
      [429, "an address shut out"],
      [0, "no answer"],
    ])("shows the key screen as it always is, empty and with no error line, for %s (%s)", async (status) => {
      const { wrapper, daemon } = scanned("/#key=k7m2-x9pq-4hrt", 401, status);
      await flushPromises();
      expect(posted(daemon)).toHaveLength(1);
      expect(wrapper.find(".keyscreen").exists()).toBe(true);
      expect(wrapper.find<HTMLInputElement>("#access-key").element.value).toBe("");
      expect(wrapper.find(".field-error").exists()).toBe(false);
      expect(wrapper.find(".page").exists()).toBe(false);
      expect(location.hash).toBe("");
    });

    it("opens a page that is let in already with the key taken out of the address, and sends no key", async () => {
      const { wrapper, daemon } = scanned("/#key=k7m2-x9pq-4hrt", 204);
      await flushPromises();
      expect(daemon.calls.map((c) => c.method)).toEqual(["GET"]);
      expect(location.hash).toBe("");
      expect(wrapper.find(".page").exists()).toBe(true);
    });

    it("leaves the app window's #app in the address, and sends no key", async () => {
      const asked = vi.spyOn(location, "assign").mockImplementation(() => undefined);
      const { wrapper, daemon } = scanned("/#app", 401);
      await flushPromises();
      expect(location.hash).toBe("#app");
      expect(asked).toHaveBeenCalledWith(new URL("open", document.baseURI).toString());
      expect(posted(daemon)).toEqual([]);
      expect(wrapper.find(".keyscreen").exists()).toBe(true);
    });

    it("sends at most the 64 characters the daemon reads of a key, so a long one is a wrong key and not a refused request", async () => {
      const { daemon } = scanned(`/#key=${"k".repeat(200)}`, 401, 403);
      await flushPromises();
      expect(posted(daemon)).toEqual([{ key: "k".repeat(64) }]);
    });
  });
});
