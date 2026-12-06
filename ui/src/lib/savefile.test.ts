import { afterEach, describe, expect, it, vi } from "vitest";
import { neoApp } from "@/lib/neoapp";
import { saveFile } from "@/lib/savefile";

describe("saveFile", () => {
  afterEach(() => vi.useRealTimers());

  it("clicks a link that downloads the file, takes it away, and gives the object URL back after a moment", () => {
    vi.useFakeTimers();
    const urls = { createObjectURL: vi.fn(() => "blob:abc"), revokeObjectURL: vi.fn() };
    const clicked: { href: string; download: string; inDocument: boolean }[] = [];
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
      clicked.push({ href: this.href, download: this.download, inDocument: document.body.contains(this) });
    });
    saveFile(new Blob(["PK"]), "f.zip", document, urls);
    expect(clicked).toEqual([{ href: "blob:abc", download: "f.zip", inDocument: true }]);
    expect(document.querySelector("a[download]")).toBeNull();
    expect(urls.revokeObjectURL).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1000);
    expect(urls.revokeObjectURL).toHaveBeenCalledWith("blob:abc");
    click.mockRestore();
  });

  it("hands the file to the Android app's bridge in base64, with its name and type, and clicks no link", async () => {
    const save = vi.fn();
    const urls = { createObjectURL: vi.fn(() => "blob:abc"), revokeObjectURL: vi.fn() };
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click");
    saveFile(new Blob(["PK\u0001"], { type: "application/zip" }), "f.zip", document, urls, { save });
    await vi.waitFor(() => expect(save).toHaveBeenCalled());
    expect(save).toHaveBeenCalledExactlyOnceWith("f.zip", "application/zip", btoa("PK\u0001"));
    expect(click).not.toHaveBeenCalled();
    expect(urls.createObjectURL).not.toHaveBeenCalled();
    click.mockRestore();
  });

  it("finds the bridge only where the app put one with a save", () => {
    expect(neoApp()).toBeUndefined();
    const save = vi.fn();
    vi.stubGlobal("NeoApp", { save });
    try {
      expect(neoApp()?.save).toBe(save);
      vi.stubGlobal("NeoApp", {});
      expect(neoApp()).toBeUndefined();
    } finally {
      vi.unstubAllGlobals();
    }
  });
});
