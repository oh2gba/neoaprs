// The rule of the Settings tab: an action button that is a row of its own (Download map, Check now,
// Check) sits in the control column of a labelled row, first, with its (i) after it where it has
// one, and the quiet lines of its outcome under it.
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ActionRow from "@/components/ActionRow.vue";
import SettingsForm from "@/components/SettingsForm.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { mapState } from "@/test/fixtures";
import { shown } from "@/test/shown";

describe("ActionRow", () => {
  it("is a labelled row of the form's grid: the label for the button, the slot, the (i), and the notes in their own cell", () => {
    const wrapper = mount(ActionRow, {
      props: { id: "go", label: "Go", tipLabel: "About go" },
      slots: {
        default: '<button id="go" class="btn">Go now</button>',
        tip: "<span>what it does</span>",
        notes: "<p>done</p>",
      },
    });
    const row = wrapper.get(".field.action-row");
    expect(row.get("label").attributes("for")).toBe("go");
    expect(row.get(".field-control").element.firstElementChild?.id).toBe("go");
    expect(row.get(".field-control").element.lastElementChild?.classList.contains("infotip")).toBe(true);
    expect(row.get(".action-notes").text()).toBe("done");
    expect(row.element.children[2]).toBe(row.get(".action-notes").element);
  });
});

describe("the action rows of the Settings tab", () => {
  const form = () =>
    mount(SettingsForm, { props: { scope: "settings" }, global: withDaemon(fakeDaemon({ map: mapState() })) });

  it.each([
    ["Detailed map", "Download map", true],
    ["New version", "Check now", false],
  ])("%s has its button, %s, first in the control column of its own row (with an (i): %s)", (label, button, tip) => {
    const row = form()
      .findAll(".field.action-row")
      .find((r) => r.get("label").text() === label);
    expect(row, label).toBeDefined();
    const control = row?.get(".field-control").element;
    expect(shown(control?.firstElementChild ? { element: control.firstElementChild } : undefined)).toBe(button);
    expect(control?.querySelector(".infotip") !== null).toBe(tip);
    expect(row?.get("label").attributes("for")).toBe(control?.firstElementChild?.id);
  });

  it("has no other button of a row of its own: the rest sit beside the field they belong to (the Test of the command, Refresh of the port)", () => {
    const rows = form().findAll(".field.action-row");
    expect(rows.map((r) => r.get("label").text())).toEqual([
      "Filter",
      "Detailed map",
      "New version",
      "Check this computer",
    ]);
  });

  it("has Check of Check this computer first in its row, with no (i): the button says what it does", () => {
    const row = form()
      .findAll(".field.action-row")
      .find((r) => r.get("label").text() === "Check this computer");
    const control = row?.get(".field-control").element;
    expect(shown(control?.firstElementChild ? { element: control.firstElementChild } : undefined)).toBe("Check");
    expect(control?.children).toHaveLength(1);
    expect(row?.get("label").attributes("for")).toBe("set-help-check");
  });

  it("draws no (i) for a row given no tip label", () => {
    const wrapper = mount(ActionRow, {
      props: { id: "go", label: "Go" },
      slots: { default: '<button id="go">Go</button>' },
    });
    expect(wrapper.find(".infotip").exists()).toBe(false);
  });
});
