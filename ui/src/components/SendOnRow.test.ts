import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import SendOnRow from "@/components/SendOnRow.vue";
import { cssRule } from "@/test/css";
import { sendOnList } from "@/test/sendon";

const TWO = [
  { value: "1", name: "Packet" },
  { value: "2", name: "Mercury" },
  { value: "all", name: "All radios" },
];

function row(props: Record<string, unknown> = {}) {
  return mount(SendOnRow, {
    props: { choices: TWO, modelValue: "2", ...props },
    slots: {
      lead: '<input id="lead" class="input" />',
      default: '<button type="button" id="go" class="btn">Ask</button>',
      end: '<span class="compose-left" id="left">5 left</span>',
    },
  });
}

describe("the row that sends", () => {
  it("has what is asked, the list of radios with its real label, the button right after it, and the counter last", () => {
    const wrapper = row();
    const act = wrapper.find(".sendon-act").element;
    const order = [...act.querySelectorAll("input, select, button, #left")].map((el) => el.id || el.tagName);
    const list = wrapper.find("select");
    expect(order).toEqual(["lead", list.attributes("id"), "go", "left"]);
    expect(list.element.nextElementSibling?.id).toBe("go");
    const label = wrapper.find(`label[for='${list.attributes("id")}']`);
    expect(label.text()).toBe("Send on");
    expect(label.classes()).toContain("sr-only");
    expect(sendOnList(wrapper).names()).toEqual(["Packet", "Mercury", "All radios"]);
    expect(sendOnList(wrapper).chosen()).toBe("Mercury");
  });

  it("is a form row with Send on in the label column, and the button alone at the start of the control column with one radio", async () => {
    const wrapper = row({ field: true });
    expect(wrapper.classes()).toContain("field");
    expect(wrapper.find(".field-label").text()).toBe("Send on");
    expect(wrapper.find(".field-label").element.tagName).toBe("LABEL");
    await wrapper.setProps({ choices: [{ value: "1", name: "Packet" }], modelValue: "1" });
    expect(wrapper.find("select").exists()).toBe(false);
    expect(wrapper.find("label").exists()).toBe(false);
    expect((wrapper.element as HTMLElement).children).toHaveLength(2); // (the empty label column, then the controls)
    expect(wrapper.find(".sendon-pair").element.firstElementChild?.id).toBe("go");
  });

  it("reports a pick, and shows an empty choice while the value is none of the entries", async () => {
    const wrapper = row({ modelValue: "" });
    expect(sendOnList(wrapper).chosen()).toBe("Choose");
    await sendOnList(wrapper).pick("All radios");
    expect(wrapper.emitted("update:modelValue")).toEqual([["all"]]);
  });

  it("says Choose in a first entry that cannot be picked while no radio is chosen, never an empty list", () => {
    const wrapper = row({ modelValue: "" });
    const first = wrapper.find<HTMLOptionElement>("select option");
    expect([first.text(), first.element.disabled, first.element.hidden]).toEqual(["Choose", true, false]);
    expect(sendOnList(wrapper).names()).toEqual(["Packet", "Mercury", "All radios"]);
  });

  it("never gets narrower while it is on the page: its widest width so far is its least", async () => {
    let width = 120;
    const measured = vi
      .spyOn(HTMLSelectElement.prototype, "getBoundingClientRect")
      .mockImplementation(() => ({ width }) as DOMRect);
    const wrapper = row();
    const list = () => wrapper.find<HTMLSelectElement>("select").element;
    await wrapper.vm.$nextTick();
    expect(list().style.minWidth).toBe("120px");
    width = 190; // (an entry "Packet and Mercury" came)
    await wrapper.setProps({ choices: [...TWO, { value: "some", name: "Packet and Mercury" }], modelValue: "some" });
    expect(list().style.minWidth).toBe("190px");
    width = 120; // (it went: the list would be narrower)
    await wrapper.setProps({ choices: TWO, modelValue: "1" });
    expect(list().style.minWidth).toBe("190px");
    measured.mockRestore();
  });

  it("says the daemon's refusal in one line under the row", () => {
    const wrapper = row({ error: "Refused" });
    expect(wrapper.find("[role='alert']").text()).toBe("Refused");
    expect(wrapper.classes()).toContain("invalid");
  });

  it("keeps the list as wide as its longest entry and the button on its line, the counter at the right end", () => {
    expect(cssRule(".sendon-act .sendon-pair > .sendon-list")).toMatch(/flex:\s*0 1 auto/);
    expect(cssRule(".sendon-pair")).not.toMatch(/flex-wrap:\s*wrap/);
    expect(cssRule(".sendon-act")).toMatch(/flex-wrap:\s*wrap/);
    expect(cssRule(".compose-left")).toMatch(/margin-left:\s*auto/);
  });
});
