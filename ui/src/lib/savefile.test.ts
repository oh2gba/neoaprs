import { afterEach, describe, expect, it, vi } from "vitest";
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
});
