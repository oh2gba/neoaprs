import { mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import StationsFilters from "@/components/StationsFilters.vue";
import { fakeDaemon, withDaemon } from "@/test/context";

let wrapper: VueWrapper;
function filters(): HTMLInputElement {
  wrapper = mount(StationsFilters, {
    props: { filter: "", hideTimedOut: false, directOnly: false, rfOnly: false },
    global: withDaemon(fakeDaemon({ connected: true })),
    attachTo: document.body,
  });
  return wrapper.find<HTMLInputElement>(".filterbox").element;
}
const key = (target: EventTarget, init: KeyboardEventInit): boolean =>
  target.dispatchEvent(new KeyboardEvent("keydown", { bubbles: true, cancelable: true, ...init }));

describe("typing on the Stations tab", () => {
  afterEach(() => {
    wrapper.unmount();
    document.body.innerHTML = "";
  });

  it("goes to the filter box without a click on it", () => {
    const box = filters();
    expect(document.activeElement).not.toBe(box);
    key(document.body, { key: "o" });
    expect(document.activeElement).toBe(box);
  });

  it("leaves a shortcut, a named key and a space where they are", () => {
    const box = filters();
    for (const init of [{ key: "c", ctrlKey: true }, { key: "f", metaKey: true }, { key: "Enter" }, { key: " " }])
      key(document.body, init);
    expect(document.activeElement).not.toBe(box);
  });

  it("leaves a key typed in another field, in a dialog or while a dialog is open", () => {
    const box = filters();
    document.body.insertAdjacentHTML(
      "beforeend",
      '<input id="other" /><div role="dialog"><button id="in"></button></div>',
    );
    key(document.getElementById("other")!, { key: "o" });
    key(document.getElementById("in")!, { key: "o" });
    expect(document.activeElement).not.toBe(box);
    document.querySelector('[role="dialog"]')!.setAttribute("aria-modal", "true");
    key(document.body, { key: "o" });
    expect(document.activeElement).not.toBe(box);
  });

  it("is off while the tab is not in sight, and gone with the box", () => {
    const box = filters();
    box.checkVisibility = () => false;
    key(document.body, { key: "o" });
    expect(document.activeElement).not.toBe(box);
    box.checkVisibility = () => true;
    wrapper.unmount();
    key(document.body, { key: "o" });
    expect(document.activeElement).not.toBe(box);
    filters();
  });
});
