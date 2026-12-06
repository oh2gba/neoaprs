import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { defineComponent, h, ref } from "vue";
import { useDialogFocus } from "@/composables/useDialogFocus";

const Dialog = defineComponent({
  setup() {
    const dialog = ref<HTMLElement | null>(null);
    const keys = useDialogFocus(dialog, () => undefined);
    return () =>
      h("section", { ref: dialog, role: "dialog", onKeydown: keys.onKey }, [
        h("textarea", { id: "first" }),
        h("button", { type: "button" }, "OK"),
        h("select", { id: "last" }, [h("option", "one")]),
      ]);
  },
});

describe("useDialogFocus", () => {
  it("counts a select and a text area among the controls Tab goes round", () => {
    const wrapper = mount(Dialog, { attachTo: document.body });
    const first = wrapper.find<HTMLElement>("#first").element;
    const last = wrapper.find<HTMLElement>("#last").element;
    last.focus();
    last.dispatchEvent(new KeyboardEvent("keydown", { key: "Tab", bubbles: true, cancelable: true }));
    expect(document.activeElement).toBe(first);
    first.dispatchEvent(new KeyboardEvent("keydown", { key: "Tab", shiftKey: true, bubbles: true, cancelable: true }));
    expect(document.activeElement).toBe(last);
    wrapper.unmount();
  });
});
