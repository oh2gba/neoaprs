import { afterEach, describe, expect, it, vi } from "vitest";
import { copyText } from "@/lib/clipboard";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  document.body.replaceChildren();
});

describe("copyText without the browser's clipboard (a page over plain http)", () => {
  it("copies through a text field and gives the focus back to the button pressed", async () => {
    vi.stubGlobal("navigator", { ...navigator, clipboard: undefined });
    const copy = vi.fn(() => true);
    Object.defineProperty(document, "execCommand", { value: copy, configurable: true });
    // as the browsers do: selecting the field's text puts the focus in it
    vi.spyOn(HTMLTextAreaElement.prototype, "select").mockImplementation(function (this: HTMLTextAreaElement) {
      this.focus();
    });
    const button = document.createElement("button");
    document.body.append(button);
    button.focus();
    expect(await copyText("OH2GBA")).toBe(true);
    expect(copy).toHaveBeenCalledWith("copy");
    expect(document.activeElement).toBe(button);
    expect(document.querySelector("textarea")).toBeNull();
  });
});
