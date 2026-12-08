import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import SettingsAbout from "@/components/SettingsAbout.vue";
import SettingsForm from "@/components/SettingsForm.vue";
import { en } from "@/i18n/en";
import { LOCALES } from "@/i18n/locales";
import { LIMITS } from "@/protocol/lists";
import { fakeDaemon, withDaemon } from "@/test/context";
import { status } from "@/test/fixtures";

function make(version = "0.9.1") {
  return makeWith({ version });
}

function makeWith(over = {}) {
  return mount(SettingsAbout, { global: withDaemon(fakeDaemon({ version: "0.9.1", call: "OH2GBA", ...over })) });
}

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("the About group", () => {
  it("says what NeoAPRS is with the daemon's version and who made it, and has no control: Download logs is with Neo", () => {
    const wrapper = make();
    expect(wrapper.find("legend").text()).toBe("About");
    expect(wrapper.findAll("p")[0]?.text()).toBe(
      "NeoAPRS 0.9.1, an APRS client for your radios: Packet, Mercury and LoRa. Made by OH2GBA, 2026.",
    );
    expect(wrapper.findAll("button:not(.groupfold), input, select")).toHaveLength(0);
    expect(wrapper.find("#set-help-logs").exists()).toBe(false);
  });

  it("shows the version the daemon reports", () => {
    expect(make("1.2.3").text()).toContain("NeoAPRS 1.2.3,");
  });

  it("says the year the project began, 2026, whatever year it is now", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2031-06-01T12:00:00Z"));
    expect(make().findAll("p")[0]?.text()).toContain("Made by OH2GBA, 2026.");
  });

  it("has the licence and the source as links that open in a new tab, the source at the end of the licence's line", () => {
    const wrapper = make();
    expect(wrapper.findAll("p")[1]?.text()).toBe(
      "Free software under the GNU General Public License, version 3 or later. Source code",
    );
    const [license, source] = wrapper.findAll("a");
    expect(license?.text()).toBe("GNU General Public License");
    expect(license?.attributes("href")).toBe("https://www.gnu.org/licenses/gpl-3.0.html");
    expect(source?.text()).toBe("Source code");
    expect(source?.attributes("href")).toBe("https://github.com/oh2gba/neoaprs");
    expect(wrapper.findAll("a")).toHaveLength(3); // (the licence, the source and the modem)
    for (const link of [license, source]) {
      expect(link?.attributes("target")).toBe("_blank");
      expect(link?.attributes("rel")).toContain("noopener");
    }
  });

  it("names the Mercury modem and the version of it that is built in, its name a link to its source that opens in a new tab", () => {
    const wrapper = make();
    const line = wrapper.findAll("p")[2];
    expect(line?.text()).toBe(`The modem of a Mercury radio is Mercury ${LIMITS.mercury.version} by Rhizomatica.`);
    expect(LIMITS.mercury.version).toMatch(/^\d+\.\d+\.\d+$/);
    const link = line?.get("a");
    expect(link?.text()).toBe(`Mercury ${LIMITS.mercury.version}`);
    expect(link?.attributes("href")).toBe("https://github.com/Rhizomatica/mercury");
    expect(link?.attributes("target")).toBe("_blank");
    expect(link?.attributes("rel")).toContain("noopener");
  });

  it("names the modem of a Sound card radio and its pinned version on its own line after the Mercury modem's, where this installation carries it: the one place the page names Dire Wolf; its name a link to its source", () => {
    const wrapper = makeWith({ status: status({ unavailable_types: [] }) });
    const line = wrapper.findAll("p")[3];
    expect(line?.text()).toBe(
      `The modem of a Sound card radio is Dire Wolf ${LIMITS.soundCard.version} by John Langner, WB2OSZ.`,
    );
    expect(LIMITS.soundCard.version).toMatch(/^\d+\.\d+\.\d+$/);
    const link = line?.get("a");
    expect(link?.text()).toBe(`Dire Wolf ${LIMITS.soundCard.version}`);
    expect(link?.attributes("href")).toBe("https://github.com/wb2osz/direwolf");
    expect(link?.attributes("target")).toBe("_blank");
    expect(link?.attributes("rel")).toContain("noopener");
    expect(wrapper.findAll("p")[2]?.text()).toContain("The modem of a Mercury radio is Mercury");
    expect(wrapper.findAll("a")).toHaveLength(4);
  });

  it("names the radio control and its version after the modems where this installation carries rigctld, from the status and whether or not a radio's box asked for the models, a link to its source", () => {
    const wrapper = makeWith({ status: status({ unavailable_types: [], hamlib: "4.7.2" }), rigModels: null });
    const line = wrapper.findAll("p")[4];
    expect(line?.text()).toBe("Radio control uses Hamlib 4.7.2.");
    expect(line?.get("a").attributes("href")).toBe("https://github.com/Hamlib/Hamlib");
    expect(makeWith({ status: status({ unavailable_types: [], hamlib: "" }) }).text()).not.toContain("Hamlib");
  });

  it("does not name the sound card modem where this installation does not carry it, nor before the status has said", () => {
    for (const wrapper of [makeWith({ status: status({ unavailable_types: ["direwolf"] }) }), make()]) {
      expect(wrapper.text()).not.toContain("Dire Wolf");
      expect(wrapper.text()).not.toContain("WB2OSZ");
      expect(wrapper.findAll("p")[3]?.classes()).toContain("muted");
      expect(wrapper.findAll("a")).toHaveLength(3);
    }
  });

  it("thanks everyone who tried it and sent feedback, and names no one", () => {
    const wrapper = make();
    expect(wrapper.get("p.muted").text()).toBe("Thanks to everyone who tried it and sent feedback.");
    expect(wrapper.text()).not.toMatch(/OH2GAX|OH2DPN|OH7NFC/);
    expect(wrapper.findAll(".mono")).toHaveLength(0);
  });
});

describe("the feedback line", () => {
  it("sends the reader to the Help & feedback button at the top or in More, as plain text with the button's own label and no link or address, the last line, under the thanks line", () => {
    const wrapper = make();
    const paragraphs = wrapper.findAll("p");
    const line = paragraphs[paragraphs.length - 1];
    expect(line?.text()).toBe("Ideas, questions and bug reports: Help & feedback at the top, or in More on a phone.");
    expect(Object.keys(en)).not.toContain("settings.about.feedback");
    expect(line?.findAll("a, button")).toHaveLength(0);
    expect(wrapper.html()).not.toMatch(/oh2gba\.eu|mailto:|github\.com\/oh2gba\/neoaprs\/issues/);
    expect(wrapper.get("p.muted").element.nextElementSibling).toBe(line?.element);
  });
});

describe("the About group in the Settings tab", () => {
  it("is the last group, after Help, and the My station tab has none", () => {
    const settings = mount(SettingsForm, { props: { scope: "settings" }, global: withDaemon() });
    const titles = settings.findAll("form > fieldset").map((f) => f.find("legend").text());
    expect(titles.slice(-2)).toEqual(["Help", "About"]);
    const beacon = mount(SettingsForm, { props: { scope: "beacon" }, global: withDaemon() });
    expect(beacon.find(".about").exists()).toBe(false);
  });
});

describe("the words of the group in every language", () => {
  const english = en as Record<string, unknown>;
  const ids = Object.keys(english).filter((id) => id.startsWith("settings.about."));

  it("has the eleven ids of the group in English", () => {
    expect(ids).toHaveLength(11);
  });

  for (const locale of LOCALES.filter((l) => l.code !== "en")) {
    it(`${locale.name} has every one, translated, with the values and the places where English has them`, () => {
      const messages = locale.messages as Record<string, unknown>;
      for (const id of ids) {
        const text = String(messages[id]);
        const source = String(english[id]);
        expect(text, id).not.toBe("undefined");
        // the name of the licence is kept in German and Dutch as it is written there
        if (!(["de", "nl"].includes(locale.code) && id === "settings.about.license_link"))
          expect(text, id).not.toBe(source);
        for (const name of source.match(/\{\w+\}/g) ?? []) expect(text, id).toContain(name);
      }
    });
  }
});

describe("the typography of the group in French and Italian", () => {
  const texts = (code: string): string[] => {
    const messages = LOCALES.find((l) => l.code === code)?.messages as Record<string, string>;
    return Object.keys(messages)
      .filter((id) => id.startsWith("settings.about."))
      .map((id) => messages[id]);
  };

  it("French has a no-break space before : ; ? ! and %, never a plain one", () => {
    for (const text of texts("fr")) expect(text).not.toMatch(/ [:;?!%]/);
    const fr = LOCALES.find((l) => l.code === "fr")?.messages as Record<string, string>;
    expect(fr["settings.about.feedback_bar"]).toContain("bogue\u00a0: ");
  });

  it("Italian writes its apostrophe curly", () => {
    for (const text of texts("it")) expect(text).not.toContain("'");
    expect(texts("it").join(" ")).toContain("l\u2019hanno");
  });
});
