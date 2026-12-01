import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { buildMarkerDom, paintMarker } from "@/lib/markerdom";
import { takeUnits } from "@/lib/units";
import { cssRule } from "@/test/css";
import { station, weatherStation } from "@/test/fixtures";

describe("the marker of a station", () => {
  it("shows the call as text and the symbol as sprite layers", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("<b>OH2PU-9</b>"), { fade: 0, selected: false, direct: false });
    expect(dom.label.textContent).toBe("<b>OH2PU-9</b>");
    expect(dom.label.children).toHaveLength(0);
    expect(dom.icon.querySelectorAll(".stn-layer")).toHaveLength(1);
  });
  it("stacks the overlay character over the alternate symbol", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("OH2RDG", { symbol_table: "N", symbol_code: "#" }), {
      fade: 0,
      selected: false,
      direct: false,
    });
    expect(dom.icon.querySelectorAll(".stn-layer")).toHaveLength(2);
  });
  it("is a plain dot without a symbol", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("X", { symbol_table: "", symbol_code: "" }), { fade: 0, selected: false, direct: false });
    expect(dom.icon.classList.contains("stn-plain")).toBe(true);
  });
  it("tells our own station, the selected one and how faded it is by classes", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("ME", { is_me: true }), { fade: 0, selected: true, direct: false });
    expect([...dom.root.classList]).toEqual(expect.arrayContaining(["stn--me", "stn--selected"]));
    expect([...dom.root.classList].some((c) => c.startsWith("stn--fade"))).toBe(false);
    paintMarker(dom, station("A"), { fade: 1, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--fade-1")).toBe(true);
    expect(dom.root.classList.contains("stn--me")).toBe(false);
    paintMarker(dom, station("A"), { fade: 3, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--fade-3")).toBe(true);
    expect(dom.root.classList.contains("stn--fade-1")).toBe(false);
    paintMarker(dom, station("A"), { fade: 0, selected: false, direct: false });
    expect([...dom.root.classList].some((c) => c.startsWith("stn--fade"))).toBe(false);
  });
  it("marks an object of ours by a class and says so in its name", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("LEADER", { kind: "object", own: true }), { fade: 0, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--own")).toBe(true);
    expect(dom.root.classList.contains("stn--me")).toBe(false);
    expect(dom.root.getAttribute("aria-label")).toBe("LEADER: Car (ours)");
    paintMarker(dom, station("LEADER", { kind: "object", own: false }), { fade: 0, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--own")).toBe(false);
  });
  it("puts a ring on a station heard direct and says so in its name", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("OH2PU-9"), { fade: 0, selected: false, direct: true });
    expect(dom.root.classList.contains("stn--direct")).toBe(true);
    expect(dom.root.getAttribute("aria-label")).toBe("OH2PU-9: Car, heard direct");
    paintMarker(dom, station("OH2PU-9"), { fade: 0, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--direct")).toBe(false);
    expect(dom.root.getAttribute("aria-label")).toBe("OH2PU-9: Car");
  });
  it("draws a station known from the internet alone with its own class, and says so in its name; one also heard on the radio is drawn as any other", () => {
    const dom = buildMarkerDom();
    const net = station("OH2NET", { heard_rf: 0, heard_is: 3, last_rf_at: null, last_is_at: "2026-10-21T11:59:00Z" });
    paintMarker(dom, net, { fade: 0, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--net")).toBe(true);
    expect(dom.root.getAttribute("aria-label")).toBe("OH2NET: Car, heard over the internet");
    paintMarker(dom, { ...net, heard_rf: 1 }, { fade: 0, selected: false, direct: false });
    expect(dom.root.classList.contains("stn--net")).toBe(false);
    expect(dom.root.getAttribute("aria-label")).toBe("OH2NET: Car");
    paintMarker(
      dom,
      { ...net, heard_rf: 0, heard_rf_gated: 1, heard_is: 0 },
      { fade: 0, selected: false, direct: false },
    );
    expect(dom.root.classList.contains("stn--net")).toBe(false);
  });
  it("has a dotted outline and an italic call for the class of the internet, in colours of both themes, and lets the selected marker be drawn as any other", () => {
    const icon = cssRule(".stn--net .stn-icon");
    expect(icon).toMatch(/outline:\s*2px dotted var\(--map-net\)/);
    expect(icon).toMatch(/background:\s*var\(--map-halo\)/);
    expect(cssRule(".stn--net .stn-label")).toMatch(/font-style:\s*italic/);
    expect(cssRule(".stn--selected .stn-icon")).toMatch(/outline:\s*2px solid var\(--map-select\)/);
    const tokens = readFileSync(resolve(__dirname, "../styles/tokens.css"), "utf8");
    const dark = tokens.slice(tokens.indexOf("prefers-color-scheme: dark"));
    expect(tokens.slice(0, tokens.indexOf("prefers-color-scheme: dark"))).toMatch(/--map-net:/);
    expect(dark).toMatch(/--map-net:/);
    expect(dark).toMatch(/--map-halo:/);
  });
  it("shows the characters of a signpost over its symbol, as text, and nothing for a station that is none", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("I91 3N", { kind: "item", symbol_table: "\\", symbol_code: "m", sign: "<55>" }), {
      fade: 0,
      selected: false,
      direct: false,
    });
    expect(dom.sign.textContent).toBe("<55>");
    expect(dom.sign.children).toHaveLength(0);
    expect(dom.root.classList.contains("stn--sign")).toBe(true);
    paintMarker(dom, station("OH2PU-9"), { fade: 0, selected: false, direct: false });
    expect(dom.sign.textContent).toBe("");
    expect(dom.root.classList.contains("stn--sign")).toBe(false);
  });
  it("keeps the weather symbol of a weather station and puts its temperature in its name", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, weatherStation("OH2MUI"), { fade: 0, selected: false, direct: false });
    expect(dom.icon.querySelectorAll(".stn-layer")).toHaveLength(1);
    expect(dom.root.getAttribute("aria-label")).toBe("OH2MUI: Weather station, 10.0 °C");
  });
  it("makes the layers again only when the symbol changes", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, station("A"), { fade: 0, selected: false, direct: false });
    const first = dom.icon.firstElementChild;
    paintMarker(dom, station("A", { lat: 61 }), { fade: 0, selected: false, direct: false });
    expect(dom.icon.firstElementChild).toBe(first);
    paintMarker(dom, station("A", { symbol_code: "-" }), { fade: 0, selected: false, direct: false });
    expect(dom.icon.firstElementChild).not.toBe(first);
  });
});

describe("the marker of a station in the non-metric units", () => {
  it("puts a weather station's temperature in °F in its name", () => {
    takeUnits({ "units/non_metric": "true" });
    const dom = buildMarkerDom();
    paintMarker(dom, weatherStation("OH2MUI"), { fade: 0, selected: false, direct: false });
    expect(dom.root.getAttribute("aria-label")).toBe("OH2MUI: Weather station, 50 °F");
  });
});

describe("the NeoAPRS mark on the map", () => {
  const quiet = { fade: 0, selected: false, direct: false };
  const neo = (on: boolean | undefined, extra = {}) => ({
    ...station("OH2NEO", extra),
    ...(on === undefined ? {} : { neo: on }),
  });

  it("is at the symbol's corner of a station that runs NeoAPRS, says so to a screen reader, and keeps the call where it was", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, neo(true), quiet);
    expect(dom.neo.hidden).toBe(false);
    expect(dom.neo.parentElement).toBe(dom.icon);
    expect(dom.root.getAttribute("aria-label")).toContain("NeoAPRS");
    expect(dom.label.parentElement).toBe(dom.root);
    expect(cssRule(".stn-neo")).toMatch(/position:\s*absolute/);
    expect(cssRule(".stn-neo")).toMatch(/pointer-events:\s*none/);
    expect(cssRule(".stn-neo")).toMatch(/width:\s*13px/);
    expect(cssRule(".stn-neo")).toMatch(/height:\s*13px/);
    expect(cssRule(".stn-icon")).toMatch(/width:\s*26px/);
  });

  it("is not there for a station that does not run it or of a daemon that does not tell, and goes when the row says so", () => {
    for (const on of [false, undefined]) {
      const dom = buildMarkerDom();
      paintMarker(dom, neo(on), quiet);
      expect(dom.neo.hidden).toBe(true);
      expect(dom.root.getAttribute("aria-label")).not.toContain("NeoAPRS");
    }
    const dom = buildMarkerDom();
    paintMarker(dom, neo(true), quiet);
    paintMarker(dom, neo(false), quiet);
    expect(dom.neo.hidden).toBe(true);
  });

  it("stays when the symbol changes, also on a plain dot, and our own station has it too", () => {
    const dom = buildMarkerDom();
    paintMarker(dom, neo(true, { is_me: true }), quiet);
    paintMarker(dom, neo(true, { is_me: true, symbol_table: "", symbol_code: "" }), quiet);
    expect(dom.icon.classList.contains("stn-plain")).toBe(true);
    expect(dom.neo.parentElement).toBe(dom.icon);
    expect(dom.neo.hidden).toBe(false);
  });
});
