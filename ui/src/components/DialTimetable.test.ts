// The line Timetable of a radio's menu in the top bar (DialMenu.vue): under the frequencies and above Other while
// the radio has a timetable, with the tick while it is followed; a frequency then has none, and ticking Timetable
// asks the page to follow it again.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import { nextTick } from "vue";
import AppHeader from "@/components/AppHeader.vue";
import { headerPills, type Link } from "@/lib/pills";
import { pageRadios } from "@/lib/radios";
import { NOW, hfRow, radiosTopic, rigRow } from "@/test/fixtures";

const header = (own: Record<string, string>) => {
  const link: Link = {
    connection: "open",
    radios: pageRadios(radiosTopic(hfRow({ rig: rigRow({ hz: 7_054_100 }) })), {
      radio_values: Object.fromEntries(Object.entries(own).map(([key, value]) => [`radio/2/${key}`, value])),
    }),
    now: NOW,
    inApp: true,
    told: true,
  };
  return mount(AppHeader, {
    props: { call: "OH2GBA", unread: 0, pills: headerPills({}, null, null, null, link) },
    attachTo: document.body,
  });
};
const items = () => [...document.querySelectorAll<HTMLElement>(".dialmenu [role^='menuitem']")];
const line = () => document.querySelector<HTMLElement>(".dialmenu [data-item='timetable']");
const checked = () =>
  items()
    .filter((item) => item.getAttribute("aria-checked") === "true")
    .map((item) => item.dataset["hz"] ?? item.dataset["item"]);
async function opened(own: Record<string, string>) {
  const wrapper = header(own);
  await wrapper.find(".dialmark").trigger("click");
  await nextTick();
  return wrapper;
}

afterEach(() => {
  document.body.innerHTML = "";
});

describe("Timetable in a radio's menu", () => {
  it("is not there while the timetable has no rows", async () => {
    const wrapper = await opened({ timetable: "", timetable_on: "true" });
    expect(line()).toBeNull();
    expect(checked()).toEqual(["7054100"]);
    wrapper.unmount();
  });

  it("stands under the frequencies and above Other, ticked while followed, and no frequency is then ticked", async () => {
    const wrapper = await opened({ timetable: "06:00=7054100,18:00=3585000", timetable_on: "true" });
    const lines = [...document.querySelectorAll<HTMLElement>(".dialmenu > li")];
    const at = (element: Element | null) => lines.findIndex((li) => li.contains(element));
    expect(line()?.getAttribute("role")).toBe("menuitemradio");
    expect(line()?.textContent?.trim()).toBe("✓Timetable");
    expect(at(line())).toBe(5);
    expect(at(document.querySelector(".dialother input"))).toBe(6);
    expect(checked()).toEqual(["timetable"]);
    expect(document.querySelector(".dialother")?.classList.contains("checked")).toBe(false);
    wrapper.unmount();
  });

  it("is unticked after a frequency picked by hand, which has the tick; ticking it asks to follow the timetable", async () => {
    const wrapper = await opened({ timetable: "06:00=7054100", timetable_on: "false" });
    expect(checked()).toEqual(["7054100"]);
    expect(line()?.getAttribute("aria-checked")).toBe("false");
    line()?.click();
    await nextTick();
    expect(wrapper.emitted("timetable")).toEqual([[2]]);
    expect(document.querySelector(".dialmenu")).toBeNull();
    wrapper.unmount();
  });

  it("is reached by the arrow keys between the last frequency and Other", async () => {
    const wrapper = await opened({ timetable: "06:00=7054100", timetable_on: "false" });
    const menu = document.querySelector<HTMLElement>(".dialmenu");
    items()[4]?.focus();
    menu?.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true }));
    expect(document.activeElement).toBe(line());
    menu?.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true }));
    expect(document.activeElement).toBe(document.querySelector(".dialother input"));
    wrapper.unmount();
  });
});
