// The (i) of the box headings and of some fields: each opens its pop-up (a title, one picture with its description and
// two lines) and gives the focus back on close; a press in a fold's summary does not fold it; every place uses it and
// not the small note; every scene's words stay inside the picture and apart, in every language; Neo's package moves.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import TabInfo from "@/components/TabInfo.vue";
import { setLocale } from "@/i18n";
import { en } from "@/i18n/en";
import { LOCALES } from "@/i18n/locales";
import { FRAME_WIDTH, PILL_HEIGHT, SCENES, guessWidth, sceneOf, type SceneName, type Shape } from "@/lib/scenes";
import { fakeDaemon, withDaemon } from "@/test/context";

const mounted: { unmount(): void }[] = [];
function info(scene: SceneName, call: string | null = "OH2GBA-15") {
  const wrapper = mount(TabInfo, {
    props: { scene },
    global: withDaemon(fakeDaemon({ call })),
    attachTo: document.body,
  });
  mounted.push(wrapper);
  return wrapper;
}
const dialog = () => document.querySelector<HTMLElement>("[role='dialog']");
afterEach(() => {
  mounted.splice(0).forEach((w) => w.unmount());
  document.body.innerHTML = "";
});

const english = en as Record<string, unknown>;
const text = (id: string): string => String(english[id]);
/** The English texts of a scene, with the values the page puts in. */
/** The catalogue part of a scene's tab, where it is not the tab's own name. */
const PART: Record<string, string> = { mystation: "beacon", repeating: "digipeater" };
const idOf = (scene: SceneName, part: string): string => {
  const [tab = "", name] = scene.split(".");
  return `${PART[tab] ?? tab}.explain.${name}.${part}`;
};
function words(scene: SceneName, part: string, call = "OH2GBA-15"): string {
  return text(idOf(scene, part))
    .replace("{call}", call)
    .replace("{unconfirmed}", text("email.state.unconfirmed"))
    .replace("{check}", text("email.check"))
    .replace("{copy}", text("email.people.copy"))
    .replace("{stations}", text("tab.stations"));
}
const HEADINGS: Record<SceneName, string> = {
  "email.write": "Write an email",
  "email.mail": "Mail",
  "email.people": "Who may email you",
  "nearby.ask": "Ask around",
  "nearby.digipeaters": "Digipeaters",
  "nearby.voice": "Voice frequencies",
  "nearby.igates": "iGates",
  "nearby.direct": "Heard direct",
  "bulletins.board": "Bulletins",
  "bulletins.kind": "Kind",
  "bulletins.sent_for": "Sent for",
  "bulletins.group": "Group",
  "objects.add": "Add an object",
  "objects.qru": "Local info",
  "objects.request": "Send only when asked",
  "mystation.station": "Station",
  "mystation.beacon": "Beacon",
  "mystation.status": "Status",
  "repeating.digipeater": "Digipeater",
  "settings.path": "Path",
  "settings.timetable": "Timetable",
  "messages.neo": "Neo",
};

describe("the (i) of a box heading (TabInfo)", () => {
  it.each(SCENES)("%s: the notes' (i), named for a screen reader and with no hover text", (scene) => {
    const button = info(scene).find("button.info-toggle");
    expect(button.text()).toBe("i");
    expect(button.attributes("aria-label")).toBe(`About ${HEADINGS[scene]}`);
    expect(button.attributes("title")).toBeUndefined();
    expect(dialog()).toBeNull();
  });

  it.each(SCENES)("%s: opens its title, one described picture and two lines", async (scene) => {
    await info(scene).find("button").trigger("click");
    const shown = dialog() as HTMLElement;
    expect(document.getElementById(shown.getAttribute("aria-labelledby") ?? "")?.textContent).toBe(
      words(scene, "title"),
    );
    const parts = [...shown.querySelectorAll("svg.explainpic, p")].map((e) =>
      e.tagName === "P" ? e.textContent : `${e.getAttribute("role")}: ${e.getAttribute("aria-label")}`,
    );
    expect(parts).toEqual([`img: ${words(scene, "picture")}`, words(scene, "line1"), words(scene, "line2")]);
  });

  it("draws the station's own call, or the pictures' stand-in while it has none", async () => {
    await info("email.write").find("button").trigger("click");
    expect(dialog()?.querySelector("svg.explainpic")?.textContent).toContain("OH2GBA-15");
    mounted.splice(0).forEach((w) => w.unmount());
    await info("email.write", null).find("button").trigger("click");
    expect(dialog()?.querySelector("svg.explainpic")?.getAttribute("aria-label")).toBe(
      words("email.write", "picture", "YOURCALL"),
    );
  });

  it("closes on Esc and on the cross, and gives the focus back to the (i)", async () => {
    const button = info("nearby.ask").find("button");
    await button.trigger("click");
    await flushPromises();
    expect(document.activeElement).toBe(dialog());
    dialog()?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await flushPromises();
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(button.element);
    await button.trigger("click");
    await flushPromises();
    document.querySelector<HTMLButtonElement>("[role='dialog'] .xbtn")?.click();
    await flushPromises();
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(button.element);
  });
});

describe("the places", () => {
  const source = (file: string): string => readFileSync(resolve(__dirname, file), "utf8");
  /** Where each scene's (i) stands: the file and the piece of it that holds the heading or the field. */
  const PLACES: Record<SceneName, [file: string, holder: RegExp]> = {
    "email.write": ["EmailPane.vue", /<template #legend>[\s\S]*?<\/template>/],
    "email.mail": ["EmailPane.vue", /<legend[\s\S]*?<\/legend>/],
    "email.people": ["EmailPane.vue", /<span class="peoplebox-info">[\s\S]*?<\/span>/],
    "nearby.ask": ["NearbyAsk.vue", /<legend[\s\S]*?<\/legend>/],
    "nearby.digipeaters": ["NearbyPane.vue", /<legend[\s\S]*?<\/legend>/],
    "nearby.voice": ["NearbyPane.vue", /<legend[\s\S]*?<\/legend>/],
    "nearby.igates": ["NearbyPane.vue", /<legend[\s\S]*?<\/legend>/],
    "nearby.direct": ["NearbyPane.vue", /<legend[\s\S]*?<\/legend>/],
    "bulletins.board": ["BulletinsPane.vue", /<legend[\s\S]*?<\/legend>/],
    "bulletins.kind": ["BulletinCompose.vue", /<label for="post-kind">[\s\S]*?<\/div>\s*<\/div>/],
    "objects.add": ["ObjectsPane.vue", /<template #legend>[\s\S]*?<\/template>/],
    "objects.qru": ["ObjectsQru.vue", /<legend[\s\S]*?<\/legend>/],
    "objects.request": ["ObjectForm.vue", /<label :for="`\$\{id\}-asked`">[\s\S]*?<\/div>\s*<\/div>/],
    "bulletins.sent_for": ["BulletinCompose.vue", /<label for="post-sent-for">[\s\S]*?<\/div>\s*<\/div>/],
    "bulletins.group": ["BulletinCompose.vue", /<label for="post-group">[\s\S]*?<\/div>\s*<\/div>/],
    "mystation.station": ["BeaconPane.vue", /<template #legend[\s\S]*?<\/template>/],
    "mystation.beacon": ["BeaconPane.vue", /<template #legend[\s\S]*?<\/template>/],
    "mystation.status": ["BeaconPane.vue", /<template #legend[\s\S]*?<\/template>/],
    "repeating.digipeater": ["DigiRadios.vue", /<template #legend>[\s\S]*?<\/template>/],
    "settings.path": ["SettingsPath.vue", /<template #after>[\s\S]*?<\/template>/],
    "settings.timetable": ["TimetableFold.vue", /<div class="timetable-day">[\s\S]*?<TabInfo [^>]*\/>/],
    "messages.neo": ["NeoBox.vue", /<header class="convo-head">[\s\S]*?<\/header>/],
  };

  it.each(SCENES)("%s: its (i) is the pop-up, not the small note", (scene) => {
    const [file, holder] = PLACES[scene];
    const held = holder.exec(source(file))?.[0] ?? "";
    expect(held.includes("<TabInfo") && !held.includes("<InfoTip"), file).toBe(true);
    const listed = (scene.startsWith("nearby.") && file === "NearbyPane.vue") || file === "BeaconPane.vue";
    const named = listed ? source(file) : held;
    expect(named.includes(`"${scene}"`), file).toBe(true);
  });
});

describe("the pictures of the scenes", () => {
  interface Area {
    text: string;
    left: number;
    right: number;
    top: number;
    bottom: number;
  }
  /** The room a text or a pill takes: its width as guessed, never more than its room (a wider one is squeezed). */
  function areas(shapes: Shape[]): Area[] {
    return shapes.flatMap((shape): Area[] => {
      if (shape.kind === "pill") {
        const width = Math.min(guessWidth(shape.text, "label"), shape.max) + 10;
        return [
          { text: shape.text, left: shape.x, right: shape.x + width, top: shape.y, bottom: shape.y + PILL_HEIGHT },
        ];
      }
      if (shape.kind !== "text") return [];
      const width = Math.min(guessWidth(shape.text, shape.font), shape.max);
      const left = shape.start ? shape.x : shape.x - width / 2;
      return [{ text: shape.text, left, right: left + width, top: shape.y - 10, bottom: shape.y + 3 }];
    });
  }

  it("keep every word and box inside the frame and the words apart, with a long call, in every language", () => {
    try {
      for (const { code } of LOCALES) {
        setLocale(code);
        for (const scene of SCENES) {
          const { height, shapes } = sceneOf(scene, "OH2GBA-15");
          const placed = areas(shapes);
          for (const a of placed)
            expect([
              code,
              scene,
              a.text,
              a.left >= 0 && a.right <= FRAME_WIDTH && a.top >= 0 && a.bottom <= height,
            ]).toEqual([code, scene, a.text, true]);
          for (const box of shapes.filter((s) => s.kind === "box"))
            expect([
              scene,
              box.x >= 0 && box.y >= 0 && box.x + box.w <= FRAME_WIDTH && box.y + box.h <= height,
            ]).toEqual([scene, true]);
          const apart = (a: Area, b: Area): boolean =>
            a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top;
          const clashes = placed.flatMap((a, i) =>
            placed
              .slice(i + 1)
              .filter((b) => !apart(a, b))
              .map((b) => `${a.text}|${b.text}`),
          );
          expect([code, scene, clashes]).toEqual([code, scene, []]);
        }
      }
    } finally {
      setLocale("en");
    }
  });

  it("squeeze a text drawn wider than its room to it, and size a pill by its text as drawn", async () => {
    const proto = window.SVGTextElement.prototype as unknown as Record<string, unknown>;
    const kept = proto["getComputedTextLength"];
    proto["getComputedTextLength"] = () => 500;
    try {
      await info("bulletins.kind").find("button").trigger("click");
      const svg = dialog()?.querySelector("svg.explainpic") as SVGSVGElement;
      await flushPromises();
      const room = sceneOf("bulletins.kind", "OH2GBA-15").shapes.flatMap((s) =>
        s.kind === "text" || s.kind === "pill" ? [String(s.max)] : [],
      );
      expect([...svg.querySelectorAll("text")].map((t) => t.getAttribute("textLength"))).toEqual(room);
      expect([...svg.querySelectorAll("rect.hp-solid")].map((r) => r.getAttribute("width"))).toEqual([
        "80",
        "80",
        "80",
      ]);
    } finally {
      proto["getComputedTextLength"] = kept;
    }
  });

  it("send Neo's package in one loop: five orange chips out, one answer back in the accent, the owner's card lit at the server", async () => {
    await info("messages.neo").find("button").trigger("click");
    const svg = dialog()?.querySelector("svg.explainpic") as SVGSVGElement;
    const chips = [...svg.querySelectorAll("rect.hp-chip")].map((rect) => {
      const text = rect.nextElementSibling as SVGTextElement;
      return [
        text.textContent?.trim(),
        rect.getAttribute("class"),
        text
          .getAttribute("class")
          ?.split(" ")
          .find((name) => name.startsWith("hp-on-")),
      ];
    });
    expect(chips).toEqual([
      ["Manual", "hp-chip hp-travel hp-motion hp-motion-added", "hp-on-travel"],
      ["Source", "hp-chip hp-travel hp-motion hp-motion-added", "hp-on-travel"],
      ["Your line", "hp-chip hp-travel hp-motion hp-motion-asked", "hp-on-travel"],
      ["Settings", "hp-chip hp-travel hp-motion hp-motion-asked", "hp-on-travel"],
      ["Logs", "hp-chip hp-travel hp-motion hp-motion-asked", "hp-on-travel"],
      ["The answer", "hp-chip hp-motion hp-motion-answer", "hp-on-accent"],
    ]);
    const css = readFileSync(resolve(__dirname, "../styles/helppictures.css"), "utf8");
    expect(css).toMatch(/\.explainpic \.hp-travel \{\s*fill: var\(--travel-bg\);\s*\}/);
    expect(css).toMatch(/\.explainpic text\.hp-on-travel \{\s*fill: var\(--travel-fg\);\s*\}/);
    expect(svg.querySelectorAll("rect.hp-glow.hp-motion-reads")).toHaveLength(1);
    expect(svg.textContent).toContain("neo.oh2gba.eu");
    expect(svg.textContent).toContain("OH2GBA reads along");
  });

  it("move Neo's package with one eased move from stop to stop, and keep it still when less motion is asked for", () => {
    const css = readFileSync(resolve(__dirname, "../styles/helppictures.css"), "utf8");
    expect(css).toMatch(/\.explainpic \.hp-motion \{[^}]*animation-timing-function: ease-in-out;[^}]*\}/);
    for (const name of ["neo-asked", "neo-added", "neo-answer", "neo-reads"])
      expect(css).toContain(`@keyframes ${name} {`);
    expect(css).toMatch(
      /@media \(prefers-reduced-motion: reduce\) \{\s*\.explainpic \.hp-motion \{\s*animation: none;\s*\}\s*\}/,
    );
    // the stops: the server 110 to the right of your NeoAPRS, the AI 98 further; the answer comes back the same way
    const at = (name: string): string[] =>
      [
        ...(new RegExp(`@keyframes ${name} \\{([\\s\\S]*?)\\n\\}`).exec(css)?.[1] ?? "").matchAll(
          /translateX\(([-\d]+)/g,
        ),
      ].map((m) => m[1] ?? "");
    expect(at("neo-asked")).toEqual(["0", "0", "110", "110", "208", "208"]);
    expect(at("neo-added")).toEqual(["0", "0", "98", "98"]);
    expect(at("neo-answer")).toEqual(["0", "0", "-98", "-98", "-208", "-208"]);
  });

  it("draw the path's picture with a path every radio kind starts from: one hop, one digipeater", async () => {
    await info("settings.path").find("button").trigger("click");
    const svg = dialog()?.querySelector("svg.explainpic") as SVGSVGElement;
    expect(svg.querySelector("rect.hp-solid + text")?.textContent?.trim()).toBe("WIDE1-1");
    expect(svg.textContent).not.toContain("WIDE2-2");
    expect(svg.querySelectorAll("path.hp-dim")).toHaveLength(1);
  });

  it("are each said in short sentences, and their two lines are short, in every language", () => {
    for (const locale of LOCALES) {
      const messages = locale.messages as Record<string, unknown>;
      for (const scene of SCENES) {
        for (const part of ["line1", "line2", "picture"]) {
          const said = String(messages[idOf(scene, part)]);
          expect([locale.code, scene, part, said.length <= 150]).toEqual([locale.code, scene, part, true]);
        }
      }
    }
  });
});
