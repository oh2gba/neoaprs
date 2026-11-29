// The page brings its own fonts (fonts.css, made by scripts/make-fonts); behind each is the system's stack, so a
// font that fails to load leaves the page as it would be without it. A font named in the system's stack must not
// be one a desktop has only in two weights (Roboto on a Linux desktop, whose 600 is then a synthetic bold).
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const tokens = readFileSync(join(__dirname, "tokens.css"), "utf-8");
const fontsCss = readFileSync(join(__dirname, "fonts.css"), "utf-8");
const main = readFileSync(join(__dirname, "..", "main.ts"), "utf-8");

function stack(name: string): string[] {
  return (new RegExp(`--${name}:\\s*([^;]+);`).exec(tokens)?.[1] ?? "").split(",").map((f) => f.trim());
}

const faces = [...fontsCss.matchAll(/@font-face\s*{([^}]*)}/g)].map(([, body]) => body ?? "");

function descriptor(body: string, name: string): string {
  return new RegExp(`${name}:\\s*([^;]+);`).exec(body)?.[1]?.trim() ?? "";
}

describe("the font stacks", () => {
  it("start with the page's own font, then the system's", () => {
    expect(stack("font")).toEqual(['"Atkinson Hyperlegible Next"', "var(--font-system)"]);
    expect(stack("mono")).toEqual(['"Atkinson Hyperlegible Mono"', "var(--mono-system)"]);
  });

  it("are today's system stacks behind it, Japanese from the system's faces, the generic last", () => {
    const system = stack("font-system");
    expect(system.slice(0, 7)).toEqual([
      "system-ui",
      "-apple-system",
      '"Segoe UI"',
      '"Helvetica Neue"',
      '"Noto Sans"',
      "Ubuntu",
      "Cantarell",
    ]);
    expect(system.slice(7, -1)).toEqual([
      '"Hiragino Sans"',
      '"Yu Gothic UI"',
      "Meiryo",
      '"Noto Sans CJK JP"',
      '"Noto Sans JP"',
    ]);
    expect(system.at(-1)).toBe("sans-serif");
    expect(stack("mono-system").at(-1)).toBe("monospace");
  });

  it("name no Roboto", () => {
    expect([...stack("font-system"), ...stack("mono-system")]).not.toContain("Roboto");
  });
});

describe("fonts.css", () => {
  it("declares each family once, from a WOFF2 file of assets/fonts, shown only once it is there", () => {
    expect(faces.map((body) => descriptor(body, "font-family"))).toEqual([
      '"Atkinson Hyperlegible Next"',
      '"Atkinson Hyperlegible Mono"',
    ]);
    for (const body of faces) {
      expect(descriptor(body, "font-display")).toBe("block");
      const file = /url\("\.\.\/assets\/fonts\/([\w-]+\.woff2)"\) format\("woff2"\)/.exec(body)?.[1] ?? "";
      expect(existsSync(join(__dirname, "..", "assets", "fonts", file))).toBe(true);
    }
  });

  it("gives the weights the files hold, so 600 is the font's own and not a synthetic bold", () => {
    expect(faces.map((body) => descriptor(body, "font-weight"))).toEqual(["300 800", "400 700"]);
  });

  it("puts the system's stacks in place when the fonts came late", () => {
    expect(fontsCss).toMatch(
      /:root\.fonts-late\s*{\s*--font: var\(--font-system\);\s*--mono: var\(--mono-system\);\s*}/,
    );
  });

  it("is read before every other style sheet of the page", () => {
    expect(main.indexOf('import "./styles/fonts.css";')).toBe(0);
  });
});
