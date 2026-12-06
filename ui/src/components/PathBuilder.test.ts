// The path builder on its own (PathBuilder.vue with its dialog), the Masterclass's PATH as a
// window: the picture plays the PATH station by station, the PATH field is typed in, its one line
// says what is wrong without moving anything, the digipeaters heard are picked from a list, the
// buttons write the PATH, and Use gives it to the field (Default as the empty field).
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import PathBuilder from "@/components/PathBuilder.vue";
import { takeUnits } from "@/lib/units";
import type { StationRow } from "@/protocol/protocol";
import { fakeDaemon, withDaemon } from "@/test/context";
import { ago, configValues, radioRow, radiosTopic, station } from "@/test/fixtures";

const quiet = (call: string, extra: Partial<StationRow> = {}): StationRow =>
  station(call, { heard_via: [], last_route: "", best_route: "", route_marks: [], suggested_path: null, ...extra });
/**
 * OH2RDK-7 is heard direct (it repeated OH2DPN's packets for us), and OH2DPN's packets came by
 * OH2RCH-2 then OH2RDK-7.
 */
const STATIONS = new Map(
  [
    quiet("OH2DPN", {
      heard_via: [["OH2RDK-7", 12]],
      best_route: "via OH2RCH-2 → OH2RDK-7",
      suggested_path: "OH2RDK-7,OH2RCH-2",
    }),
    quiet("OH2RDK-7", { symbol_code: "#", heard_direct: 4, last_direct_at: ago(120), distance_km: 3.2 }),
    quiet("OH2RCH-2", { symbol_code: "#", distance_km: 14 }),
    quiet("OH2NEW"),
  ].map((row) => [row.call, row]),
);

type Props = { value?: string; usual?: string; station?: string; radio?: number | null; most?: number };

function make(props: Props = {}, daemon = fakeDaemon({ stations: STATIONS })) {
  return mount(PathBuilder, {
    props: { value: "", usual: "WIDE2-2", ...props },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
}

const dialog = (): HTMLElement | null => document.body.querySelector<HTMLElement>(".pathbuild");
const all = (selector: string): HTMLElement[] => [...(dialog()?.querySelectorAll<HTMLElement>(selector) ?? [])];
const text = (element: Element | null | undefined): string => (element?.textContent ?? "").trim();
const button = (label: string): HTMLButtonElement | undefined =>
  all("button").find((b) => text(b).startsWith(label)) as HTMLButtonElement | undefined;
const field = (): HTMLInputElement | null => dialog()?.querySelector<HTMLInputElement>(".pathbuild-field") ?? null;
const said = (): string => text(dialog()?.querySelector(".pathbuild-judgement"));
const tone = (): string =>
  dialog()?.querySelector(".pathbuild-judgement")?.className.replace("pathbuild-judgement", "").trim() ?? "";
const count = (): string => text(dialog()?.querySelector(".pathbuild-count"));
/** The labels under the picture's stations: you, one per hop, the other station. */
const labels = (): string[] => all(".pathbuild-picture .pathbuild-label").map(text);
const kinds = (): string[] =>
  all(".pathbuild-picture .pathbuild-ink").map(
    (g) => g.getAttribute("class")?.replace("pathbuild-ink pathbuild-", "") ?? "",
  );
const choices = (): string[] => all(".pathbuild-choice .pathbuild-call").map(text);
const heading = (): string => text(dialog()?.querySelector(".pathbuild-heading"));
const radioOnly = (): HTMLInputElement | null =>
  dialog()?.querySelector<HTMLInputElement>(".pathbuild-rfonly input") ?? null;
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

async function open(wrapper: ReturnType<typeof make>): Promise<void> {
  await wrapper.find("button.pathbuild-open").trigger("click");
  await flush();
}

async function click(target: HTMLElement | null | undefined): Promise<void> {
  target?.click();
  await flush();
}

async function type(typed: string): Promise<void> {
  const input = field();
  if (!input) throw new Error("no PATH field");
  input.value = typed;
  input.dispatchEvent(new Event("input"));
  await flush();
}

afterEach(() => {
  vi.useRealTimers();
  document.body.innerHTML = "";
});

describe("the path builder", () => {
  it("is a button beside the field that opens a window over the page, in the agreed order, starting from the field's path", async () => {
    const wrapper = make({ value: "OH2RDK-7,OH2RCH-2" });
    expect(wrapper.find("button.pathbuild-open").attributes("aria-label")).toBe("Build the path");
    expect(dialog()).toBeNull();
    await open(wrapper);
    expect(dialog()?.getAttribute("aria-modal")).toBe("true");
    expect(dialog()?.parentElement?.parentElement).toBe(document.body);
    expect(document.activeElement).toBe(dialog());
    expect(field()?.value).toBe("OH2RDK-7,OH2RCH-2");
    expect(count()).toBe("2 hops");
    const order = [
      ".pathbuild-picture",
      ".pathbuild-field",
      ".pathbuild-under",
      ".pathbuild-list",
      ".pathbuild-add",
      ".pathbuild-rfonly",
      ".pathbuild-foot",
    ].map((selector) => all(selector)[0]);
    expect(order.every((element) => element !== undefined)).toBe(true);
    for (let i = 1; i < order.length; i++)
      expect(order[i - 1]?.compareDocumentPosition(order[i] as Node) ?? 0, `${i}`).toBe(
        Node.DOCUMENT_POSITION_FOLLOWING,
      );
    expect(
      all("[title]").filter((element) => element.title !== "" && !element.matches(".xbtn")),
      "nothing is said only on hover",
    ).toEqual([]);
  });

  it("starts at Default from the path the field sends while empty, and Use keeps the field empty", async () => {
    const wrapper = make({ value: "", usual: "WIDE2-2" });
    await open(wrapper);
    expect(field()?.value).toBe("WIDE2-2");
    expect(button("Default")?.disabled).toBe(true);
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([[""]]);
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(wrapper.find("button.pathbuild-open").element);
  });

  it("puts the field back to Default with the Default button, from any path", async () => {
    const wrapper = make({ value: "OH2RDK-7", usual: "WIDE2-2" });
    await open(wrapper);
    expect(button("Default")?.disabled).toBe(false);
    await click(button("Default"));
    expect(field()?.value).toBe("WIDE2-2");
    expect(button("Default")?.disabled).toBe(true);
    await click(button("Direct"));
    expect(button("Default")?.disabled, "a change leaves Default").toBe(false);
    await click(button("Default"));
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([[""]]);
  });

  it("draws one station per hop between you and the other station, labelled as the element reads when the packet reaches it", async () => {
    const wrapper = make({ value: "WIDE1-1,WIDE2-1" });
    await open(wrapper);
    expect(labels()).toEqual(["you", "WIDE1-1", "WIDE2-1", "station"]);
    expect(kinds()).toEqual(["car", "fill", "wide", "house"]);
    await type("wide2-2");
    expect(labels(), "typing changes the picture at once").toEqual(["you", "WIDE2-2", "WIDE2-1", "station"]);
    await type("OH2RDK-7,WIDE2-1");
    expect(labels()).toEqual(["you", "OH2RDK-7", "WIDE2-1", "station"]);
    expect(kinds()).toEqual(["car", "named", "wide", "house"]);
    await type("WIDE2-1,RFONLY");
    expect(labels()).toEqual(["you", "WIDE2-1", "station"]);
    await type("");
    expect(labels()).toEqual(["you", "station"]);
    expect(count()).toBe("Direct");
    await type("WIDE3-3");
    expect(labels(), "an odd path is drawn with all its hops").toEqual([
      "you",
      "WIDE3-3",
      "WIDE3-2",
      "WIDE3-1",
      "station",
    ]);
    await type("OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H");
    expect(labels()).toHaveLength(10);
  });

  it("plays the PATH in a loop: the reach and the waves of whoever sends, station after station, then the tick", async () => {
    vi.useFakeTimers();
    const wrapper = make({ value: "WIDE1-1,WIDE2-1" });
    await wrapper.find("button.pathbuild-open").trigger("click");
    const on = (): string[] =>
      [
        ...all(".pathbuild-wave").map((wave, i) => (wave.classList.contains("on") ? `wave ${i}` : "")),
        ...all(".pathbuild-reach").map((reach, i) => (reach.classList.contains("on") ? `reach ${i}` : "")),
        ...all(".pathbuild-heard").map((tick) => (tick.classList.contains("on") ? "tick" : "")),
      ].filter((one) => one !== "");
    const later = async (ms: number) => {
      vi.advanceTimersByTime(ms);
      await wrapper.vm.$nextTick();
    };
    expect(on()).toEqual(["wave 0", "reach 0"]);
    await later(1700);
    expect(on()).toEqual(["wave 1", "reach 1"]);
    await later(1700);
    expect(on()).toEqual(["wave 2", "reach 2"]);
    await later(1700);
    expect(on()).toEqual(["tick"]);
    await later(2200);
    expect(on()).toEqual(["wave 0", "reach 0"]);
  });

  it("removes a hop with its ×, by pointer or keyboard: one off a generic alias, the element otherwise", async () => {
    const wrapper = make({ value: "OH2RDK-7,WIDE2-2" });
    await open(wrapper);
    const xs = () => all(".pathbuild-picture .pathbuild-x");
    expect(xs().map((x) => [x.getAttribute("aria-label"), x.getAttribute("tabindex")])).toEqual([
      ["Remove OH2RDK-7", "0"],
      ["Remove WIDE2-2", "0"],
      ["Remove WIDE2-1", "0"],
    ]);
    xs()[2]?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    await flush();
    expect(field()?.value).toBe("OH2RDK-7,WIDE2-1");
    xs()[0]?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await flush();
    expect(field()?.value).toBe("WIDE2-1");
  });

  it("says under the PATH, in one line of fixed room, what is not recommended and keeps Use on", async () => {
    const wrapper = make({ value: "WIDE2-2" });
    await open(wrapper);
    expect([said(), tone(), button("Use")?.disabled]).toEqual(["", "", false]);
    await type("WIDE3-3");
    expect([said(), tone(), button("Use")?.disabled]).toEqual(["WIDE3-3 is not recommended", "warn", false]);
    await type("WIDE1-1,WIDE2-2");
    expect([said(), count()]).toEqual(["3 hops are not recommended", "3 hops"]);
    await type("RELAY");
    expect(said()).toBe("RELAY is not recommended");
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([["RELAY"]]);
  });

  it("turns Use off only for a PATH that cannot be sent, in the error colour", async () => {
    const wrapper = make({ value: "WIDE2-2" });
    await open(wrapper);
    for (const [typed, line] of [
      ["WIDE2-1,TCPIP", "TCPIP never goes on the air"],
      ["WIDE2-1,qAR", "QAR never goes on the air"],
      ["OH2 RDK", "OH2 RDK is no call or alias"],
      ["OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H,OH2I", "A PATH has 8 elements at most"],
    ]) {
      await type(typed);
      expect([said(), tone(), button("Use")?.disabled], typed).toEqual([line, "bad", true]);
    }
  });

  it("has the Radio only tick in every builder, a station's too", async () => {
    for (const props of [{ value: "WIDE2-2" }, { value: "WIDE2-2", station: "OH2DPN" }]) {
      const wrapper = make(props);
      await open(wrapper);
      expect(radioOnly(), JSON.stringify(props)).not.toBeNull();
      wrapper.unmount();
      document.body.innerHTML = "";
    }
  });

  it("holds a station's Default and the tick together: Use then gives DEFAULT,RFONLY, and unticked it gives Default again", async () => {
    const wrapper = make({ value: "", usual: "WIDE2-2", station: "OH2DPN" });
    await open(wrapper);
    await click(radioOnly());
    expect(field()?.value).toBe("WIDE2-2,RFONLY");
    expect(button("Default")?.disabled, "still at Default").toBe(true);
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([["DEFAULT,RFONLY"]]);
    await wrapper.setProps({ value: "DEFAULT,RFONLY" });
    await open(wrapper);
    expect(radioOnly()?.checked).toBe(true);
    await click(radioOnly());
    await click(button("Use"));
    expect(wrapper.emitted("use")?.[1]).toEqual([""]);
  });

  it("starts a station at DEFAULT,RFONLY on Default with the tick set, and a change of the path leaves Default and keeps it", async () => {
    const wrapper = make({ value: "DEFAULT,RFONLY", usual: "WIDE2-2", station: "OH2DPN" });
    await open(wrapper);
    expect(field()?.value).toBe("WIDE2-2,RFONLY");
    expect(radioOnly()?.checked).toBe(true);
    await click(button("Direct"));
    expect(field()?.value).toBe("RFONLY");
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([["DIRECT,RFONLY"]]);
  });

  it("gives a station's own path with RFONLY last, and Direct without a hop as DIRECT", async () => {
    const wrapper = make({ value: "OH2RDK-7,RFONLY", station: "OH2DPN" });
    await open(wrapper);
    expect(radioOnly()?.checked).toBe(true);
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([["OH2RDK-7,RFONLY"]]);
    await open(wrapper);
    await click(radioOnly());
    await click(button("Direct"));
    await click(button("Use"));
    expect(wrapper.emitted("use")?.[1]).toEqual(["DIRECT"]);
  });

  it("lists the digipeaters the radio heard, most recent first, and none that only another radio heard", async () => {
    const heard = (radio: number, minutes: number) => ({ [String(radio)]: { count: 5, last_at: ago(minutes) } });
    const stations = new Map(
      [
        quiet("OH2DPN", {
          heard_via: [
            ["OH2RDK-7", 12],
            ["OH2OLD-1", 3],
            ["OH2OTH-2", 9],
          ],
        }),
        quiet("OH2RDK-7", { symbol_code: "#", heard: heard(3, 4 * 3600) }),
        quiet("OH2OLD-1", { symbol_code: "#", heard: heard(3, 300) }),
        quiet("OH2OTH-2", { symbol_code: "#", heard: heard(4, 300) }),
      ].map((row) => [row.call, row]),
    );
    const wrapper = make({ value: "", radio: 3 }, fakeDaemon({ stations }));
    await open(wrapper);
    expect(choices(), "heard within the hour first; the other radio's digipeater is not offered").toEqual([
      "OH2OLD-1",
      "OH2RDK-7",
    ]);
  });

  it("warns of our own call in the PATH", async () => {
    const wrapper = make(
      { value: "" },
      fakeDaemon({ stations: STATIONS, config: configValues({ "station/call": "OH2GBA" }) }),
    );
    await open(wrapper);
    await type("OH2GBA,WIDE2-1");
    expect(said()).toBe("OH2GBA is your own call");
  });

  it("has Fill-in digipeater only while the PATH has no hop, and Wide-area digipeater up to two hops", async () => {
    const wrapper = make({ value: "DIRECT" });
    await open(wrapper);
    expect(all(".pathbuild-add button").map((b) => text(b))).toEqual([
      "Fill-in digipeaterWIDE1-1",
      "Wide-area digipeaterWIDE2",
      "Direct",
      "Default",
    ]);
    expect([button("Fill-in digipeater")?.disabled, button("Wide-area digipeater")?.disabled]).toEqual([false, false]);
    await click(button("Fill-in digipeater"));
    expect(field()?.value).toBe("WIDE1-1");
    expect(button("Fill-in digipeater")?.disabled).toBe(true);
    await click(button("Wide-area digipeater"));
    expect(field()?.value).toBe("WIDE1-1,WIDE2-1");
    expect(button("Wide-area digipeater")?.disabled).toBe(true);
    await click(button("Direct"));
    expect(field()?.value).toBe("");
    await click(button("Wide-area digipeater"));
    await click(button("Wide-area digipeater"));
    expect(field()?.value).toBe("WIDE2-2");
    expect(button("Wide-area digipeater")?.disabled).toBe(true);
    expect(said()).toBe("");
  });

  it("puts RFONLY last with Radio only, takes it away, and shows NOGATE ticked too", async () => {
    const wrapper = make({ value: "WIDE2-2" });
    await open(wrapper);
    expect(radioOnly()?.checked).toBe(false);
    await click(radioOnly());
    expect(field()?.value).toBe("WIDE2-2,RFONLY");
    expect(count()).toBe("2 hops");
    await click(button("Direct"));
    expect(field()?.value).toBe("RFONLY");
    await type("WIDE2-1,NOGATE");
    expect(radioOnly()?.checked).toBe(true);
    await click(radioOnly());
    expect(field()?.value).toBe("WIDE2-1");
  });

  it("puts a digipeater heard in place of the generic hops, then one seen after it in the routes, and is off at two named", async () => {
    const wrapper = make({ value: "WIDE1-1,WIDE2-1" });
    await open(wrapper);
    expect(heading()).toBe("Digipeaters heard");
    expect(choices()).toEqual(["OH2RDK-7"]);
    expect(all(".pathbuild-choice .pathbuild-facts").map(text)).toEqual(["12 · 2 min · 3.2 km"]);
    await click(all(".pathbuild-choice")[0]);
    expect(field()?.value).toBe("OH2RDK-7,WIDE2-1");
    expect(heading()).toBe("Next to OH2RDK-7");
    expect(choices()).toEqual(["OH2RCH-2"]);
    await click(all(".pathbuild-choice")[0]);
    expect(field()?.value).toBe("OH2RDK-7,OH2RCH-2");
    expect(heading()).toBe("Next to OH2RCH-2");
    expect(all(".pathbuild-choice").every((b) => (b as HTMLButtonElement).disabled)).toBe(true);
    await click(button("Use"));
    expect(wrapper.emitted("use")).toEqual([["OH2RDK-7,OH2RCH-2"]]);
  });

  it("offers only the digipeaters a radio that may carry a path heard: one heard direct by a text monitor alone is none, one heard on Packet too is", async () => {
    // OH2HFD has a digipeater's symbol and was heard direct, 400 km away, by the text monitor only;
    // OH2BTH by both radios
    const rows = new Map(STATIONS);
    rows.set(
      "OH2HFD",
      quiet("OH2HFD", {
        symbol_code: "#",
        heard_direct: 9,
        last_direct_at: ago(30),
        distance_km: 400,
        heard: { "2": { count: 9, last_at: ago(30) } },
      }),
    );
    rows.set(
      "OH2BTH",
      quiet("OH2BTH", {
        symbol_code: "#",
        heard_direct: 2,
        last_direct_at: ago(60),
        distance_km: 8,
        heard: { "1": { count: 1, last_at: ago(90) }, "2": { count: 1, last_at: ago(60) } },
      }),
    );
    const both = fakeDaemon({
      stations: rows,
      radios: radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "tnc-text")),
    });
    const wrapper = mount(PathBuilder, {
      props: { value: "DIRECT", usual: "WIDE2-2" },
      global: withDaemon(both),
      attachTo: document.body,
    });
    await open(wrapper);
    expect(choices()).toEqual(["OH2RDK-7", "OH2BTH"]);
    wrapper.unmount();
    document.body.innerHTML = "";
    const alone = mount(PathBuilder, {
      props: { value: "DIRECT", usual: "WIDE2-2" },
      global: withDaemon(
        fakeDaemon({
          stations: rows,
          radios: radiosTopic(
            radioRow(1, "kenwood-tnc2"),
            radioRow(2, "tnc-text", { enabled: false, state: "stopped" }),
          ),
        }),
      ),
      attachTo: document.body,
    });
    await open(alone);
    expect(choices()).toEqual(["OH2RDK-7", "OH2BTH"]);
  });

  it("offers a station's route its packets come by, turned round, for its Path only, off when none is known", async () => {
    const plain = make();
    await open(plain);
    expect(button("As its packets come")).toBeUndefined();
    plain.unmount();
    document.body.innerHTML = "";
    const route = make({ station: "OH2DPN" });
    await open(route);
    await click(button("As its packets come"));
    expect(field()?.value).toBe("OH2RDK-7,OH2RCH-2");
    route.unmount();
    document.body.innerHTML = "";
    const none = make({ station: "OH2NEW" });
    await open(none);
    expect(button("As its packets come")?.disabled).toBe(true);
  });

  it("uses the PATH on Enter in its field, unless it cannot be sent", async () => {
    const wrapper = make({ value: "WIDE2-2" });
    await open(wrapper);
    await type("OH2 RDK");
    field()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await flush();
    expect(wrapper.emitted("use")).toBeUndefined();
    await type("wide2-1");
    field()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await flush();
    expect(wrapper.emitted("use")).toEqual([["WIDE2-1"]]);
  });

  it("leaves the field as it is on Cancel, the cross, Esc and a press beside it", async () => {
    const wrapper = make({ value: "OH2RDK-7" });
    for (const close of [
      () => click(button("Cancel")),
      () => click(all(".updatedialog-head .xbtn")[0]),
      async () => {
        dialog()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
        await flush();
      },
      async () => {
        document.body.querySelector(".pathbuild-backdrop")?.dispatchEvent(new Event("pointerdown", { bubbles: true }));
        await flush();
      },
    ]) {
      await open(wrapper);
      await click(button("Direct"));
      await close();
      expect(dialog()).toBeNull();
    }
    expect(wrapper.emitted("use")).toBeUndefined();
  });

  it("keeps the Esc it takes from what it was opened from, and a press in it from the page", async () => {
    const wrapper = make();
    const heard: string[] = [];
    const listen = (event: Event) => heard.push(event.type);
    document.addEventListener("keydown", listen);
    document.addEventListener("pointerdown", listen);
    await open(wrapper);
    dialog()?.dispatchEvent(new Event("pointerdown", { bubbles: true }));
    dialog()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await flush();
    document.removeEventListener("keydown", listen);
    document.removeEventListener("pointerdown", listen);
    expect(heard).toEqual([]);
    expect(dialog()).toBeNull();
  });

  it("has one (i) in its header, with an aria-label and no title, the PATH in the deck's words and the Masterclass's PATH", async () => {
    const wrapper = make();
    await open(wrapper);
    expect(all(".info-toggle")).toHaveLength(1);
    const toggle = dialog()?.querySelector<HTMLButtonElement>(".updatedialog-head .info-toggle");
    expect([toggle?.getAttribute("aria-label"), toggle?.hasAttribute("title")]).toEqual(["About PATH", false]);
    await click(toggle);
    expect(all(".info-line")).toHaveLength(5);
    const link = all("a.info-line")[0] as HTMLAnchorElement | undefined;
    expect([text(link), link?.getAttribute("href")]).toEqual([
      "Masterclass: the PATH",
      "https://neo.oh2gba.eu/masterclass/path/?lang=en",
    ]);
    toggle?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await flush();
    expect(all(".info-line")).toHaveLength(0);
    expect(dialog()).not.toBeNull();
  });
});

describe("the path builder in the non-metric units", () => {
  it("gives the distance of a choice in miles", async () => {
    takeUnits({ "units/non_metric": "true" });
    const wrapper = make({ value: "DIRECT" });
    await open(wrapper);
    expect(all(".pathbuild-choice .pathbuild-facts").map(text)).toEqual(["12 · 2 min · 2.0 mi"]);
    wrapper.unmount();
  });
});
