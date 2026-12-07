// The pictures of the (i) notes: each draws, describes what it shows for a screen reader, has no
// words of a language in it, and is made of the page's own colours (classes of helppictures.css
// that are variables of tokens.css, defined for light and dark), so that it follows the theme.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import HelpCloud from "@/help/HelpCloud.vue";
import { PICTURE_NAMES } from "@/help/names";
import { PICTURES } from "@/help/pictures";
import { setLocale, t } from "@/i18n";
import { en } from "@/i18n/en";
import { LOCALES } from "@/i18n/locales";

const HERE = dirname(fileURLToPath(import.meta.url));
const STYLES = join(HERE, "..", "styles");
const css = readFileSync(join(STYLES, "helppictures.css"), "utf-8");
const tokens = readFileSync(join(STYLES, "tokens.css"), "utf-8");
const sources = readdirSync(HERE)
  .filter((f) => f.endsWith(".vue") || f === "draw.ts")
  .map((f) => ({ name: f, text: readFileSync(join(HERE, f), "utf-8") }));

/** The part of tokens.css for the dark theme (the media query) and the rest for the light one. */
const DARK_AT = tokens.indexOf("prefers-color-scheme: dark");
const light = tokens.slice(0, DARK_AT);
const dark = tokens.slice(DARK_AT);
const defines = (block: string, token: string): boolean => new RegExp(`${token}\\s*:`).test(block);

describe("the pictures of the (i) notes", () => {
  it("are one for each name, every name has a description for a screen reader, and every picture is drawn in the same frame", () => {
    expect(Object.keys(PICTURES).sort()).toEqual([...PICTURE_NAMES].sort());
    for (const name of PICTURE_NAMES) {
      expect(en).toHaveProperty(`help.picture.${name}`);
      const svg = mount(PICTURES[name]).find("svg.hp");
      expect(svg.attributes("viewBox")).toBe("0 0 280 150");
      expect(svg.attributes("role")).toBe("img");
      expect(svg.attributes("aria-label")).toBe((en as Record<string, unknown>)[`help.picture.${name}`]);
      expect(svg.attributes("data-picture")).toBe(name);
    }
  });

  it("draw the symbols of the map from the sheets of the page, and have lines and shapes besides", () => {
    for (const name of PICTURE_NAMES) {
      const svg = mount(PICTURES[name]).find("svg.hp");
      const sheets = svg.findAll("image").map((image) => image.attributes("href"));
      expect(sheets.length > 0 || name === "accesskey" || name === "logs", name).toBe(true);
      expect(sheets.every((href) => /^symbols\/(primary|alternate|overlay)\.png$/.test(href ?? ""))).toBe(true);
      expect(svg.findAll("path, rect, circle").length).toBeGreaterThan(2);
    }
  });

  it("keep every label inside the frame and apart from the others, in every language", () => {
    // A label is 10 px of the monospace font: 6 px a character, 10 px a wide one (CJK), from 8 px
    // over its baseline to 2 under.
    const width = (text: string): number => [...text].reduce((sum, c) => sum + (c.charCodeAt(0) > 0x2e80 ? 10 : 6), 0);
    try {
      for (const { code } of LOCALES) {
        setLocale(code);
        for (const name of PICTURE_NAMES) {
          const boxes = mount(PICTURES[name])
            .findAll("text.hp-label")
            .map((label) => {
              const x = Number(label.attributes("x"));
              const y = Number(label.attributes("y"));
              const w = width(label.text());
              const left = label.classes("hp-label-start") ? x : x - w / 2;
              return { text: label.text(), left, right: left + w, top: y - 8, bottom: y + 2 };
            });
          for (const b of boxes) {
            const inside = b.left >= 0 && b.right <= 280 && b.top >= 0 && b.bottom <= 150;
            expect([code, name, b.text, inside]).toEqual([code, name, b.text, true]);
          }
          const apart = (a: (typeof boxes)[number], b: (typeof boxes)[number]): boolean =>
            a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top;
          const clashes = boxes.flatMap((a, i) =>
            boxes
              .slice(i + 1)
              .filter((b) => !apart(a, b))
              .map((b) => `${a.text}|${b.text}`),
          );
          expect([code, name, clashes]).toEqual([code, name, []]);
        }
      }
    } finally {
      setLocale("en");
    }
  });

  it("keep every box and every cloud inside the frame", () => {
    for (const name of PICTURE_NAMES) {
      const picture = mount(PICTURES[name]);
      for (const rect of picture.findAll("svg.hp > rect, svg.hp > g > rect")) {
        const n = (attribute: string): number => Number(rect.attributes(attribute));
        const inside = n("x") >= 0 && n("y") >= 0 && n("x") + n("width") <= 280 && n("y") + n("height") <= 150;
        expect([name, inside]).toEqual([name, true]);
      }
      // a cloud is 68 by 40 round its (x, y)
      for (const cloud of picture.findAllComponents(HelpCloud)) {
        const { x, y } = cloud.props();
        expect([name, x - 34 >= 0 && x + 34 <= 280 && y - 22 >= 0 && y + 20 <= 150]).toEqual([name, true]);
      }
    }
  });

  it("are each said in one or two short sentences, in every language", () => {
    for (const locale of LOCALES) {
      const messages = locale.messages as Record<string, unknown>;
      for (const name of PICTURE_NAMES) {
        const text = String(messages[`help.picture.${name}`]);
        const sentences = text.match(/[.!?。](\s|$)/g)?.length ?? 0;
        expect([locale.code, name, sentences <= 2 && text.length <= 145]).toEqual([locale.code, name, true]);
      }
    }
  });

  it("are each drawn in the shared frame under their own name", () => {
    const files = sources.filter((s) => s.name.endsWith("Picture.vue"));
    expect(files.length).toBe(PICTURE_NAMES.length);
    for (const { name, text } of files) {
      const own = /<HelpFrame name="([a-z]+)">/.exec(text)?.[1];
      expect([name, own !== undefined && (PICTURE_NAMES as readonly string[]).includes(own)]).toEqual([name, true]);
      expect([name, own]).toEqual([name, name.replace("Picture.vue", "").toLowerCase()]);
    }
  });

  it("have no words but calls, frequencies and codes that are the same in every language", () => {
    for (const name of PICTURE_NAMES) {
      const words = mount(PICTURES[name])
        .findAll("text")
        .map((text) => text.text());
      // The words are what our own station is called, in the page's language, the tag of a radio of a kind, and
      // the text of the message in the notifications picture, which is as the station sent it.
      const own = [t("help.me"), t("channel.fm"), ...(name === "notifications" ? ["Hello"] : [])];
      expect(words.filter((word) => !own.includes(word) && !/^[A-Z0-9][A-Z0-9 .,*-]*$/.test(word))).toEqual([]);
    }
  });

  it("are made of the style sheet's classes only, with no colour of their own", () => {
    const defined = new Set([...css.matchAll(/\.([a-z][\w-]*)/g)].map((m) => m[1]));
    for (const name of PICTURE_NAMES) {
      const html = mount(PICTURES[name]).html();
      const used = [...html.matchAll(/class="([^"]*)"/g)].flatMap((m) => (m[1] ?? "").split(/\s+/)).filter(Boolean);
      expect(used.filter((c) => !defined.has(c))).toEqual([]);
      expect(html).not.toMatch(/(fill|stroke|stop-color|color)="(?!none|currentColor)/);
      expect(html).not.toContain("style=");
    }
    for (const { name, text } of sources)
      expect({ name, colours: text.match(/#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(/g) }).toEqual({ name, colours: null });
  });

  it("take every colour from a variable of the page that has a value for light and another for dark", () => {
    const colours = css
      .split("}")
      .flatMap((rule) => rule.split("{").slice(1).join("{").split(";"))
      .filter((d) => /^\s*(fill|stroke|color)\s*:/.test(d));
    const tokensUsed = new Set(colours.flatMap((d) => [...d.matchAll(/var\((--[\w-]+)\)/g)].map((m) => m[1] ?? "")));
    expect(tokensUsed.size).toBeGreaterThan(4);
    for (const token of tokensUsed) {
      expect({ token, light: defines(light, token) }).toEqual({ token, light: true });
      expect({ token, dark: defines(dark, token) }).toEqual({ token, dark: true });
    }
    expect(colours.filter((d) => !/var\(--|currentColor|none/.test(d))).toEqual([]);
  });
});
