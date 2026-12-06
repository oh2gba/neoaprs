// The page mounted as the App.*.test.ts files need it: the daemon's state as a socket tells it, the
// way to the tab buttons, and the page's globals (a desktop window, the clock at the fixtures'
// time, no storage) put in place and removed around each test.
import "@/test/mockmap";
import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, beforeEach, vi } from "vitest";
import App from "@/App.vue";
import { resetFakes } from "@/test/fakemap";
import { FakeSocket } from "@/test/fakesocket";
import { stubWidth } from "@/test/width";
import { openedAt } from "@/test/fakealert";
import { ago, configValues, hello, incoming, message, NOW, packet, radiosOf, station, status } from "@/test/fixtures";

export const stations = {
  OH2GBA: station("OH2GBA", {
    is_me: true,
    lat: 60.17,
    lon: 24.94,
    symbol_table: "",
    symbol_code: "",
    distance_km: null,
    bearing_deg: null,
  }),
  "OH2PU-9": station("OH2PU-9", { lat: 60.2, lon: 24.65, distance_km: 16, bearing_deg: 282, last_heard: ago(30) }),
  OH2RDG: station("OH2RDG", { symbol_table: "N", symbol_code: "#", lat: 60.12, lon: 24.49, last_heard: ago(10) }),
  OH2NOPOS: station("OH2NOPOS", { lat: null, lon: null, last_heard: ago(90) }),
};

export const messages = {
  "1": message(1, { to_call: "OH2RDG", text: "Hello Pekka", state: "acked", attempts: 1, at: ago(500) }),
  "2": incoming(2, "OH2RDG", { text: "Moi!", at: ago(400) }),
  "3": incoming(3, "OH2PU-9", { text: "Are you there?", at: ago(300) }),
};

export function mountApp() {
  return mount(App, { attachTo: document.body });
}

/**
 * The page mounted, and the daemon's first words sent over the fake socket (stations, packets,
 * radio 1, settings, messages, status).
 */
export async function open(computer: { local?: boolean; popup?: boolean } = {}) {
  const wrapper = mountApp();
  await flushPromises();
  const socket = FakeSocket.last();
  socket.say(hello({ local: computer.local ?? true }));
  socket.say({ type: "state", topic: "stations", rev: 0, value: stations });
  socket.say({
    type: "state",
    topic: "packets",
    rev: 0,
    value: { "1": packet(1), "2": packet(2, { source: "OH2SEC", tnc2: "OH2SEC>APRS:!6007.20N/02429.40E-" }) },
  });
  socket.say({ type: "state", topic: "radios", rev: 0, value: Object.fromEntries(radiosOf()) });
  socket.say({ type: "state", topic: "config", rev: 0, value: configValues() });
  socket.say({ type: "state", topic: "messages", rev: 0, value: messages });
  socket.say({
    type: "state",
    topic: "station_prefs",
    rev: 0,
    value: { OH2RDG: { path: "OH2RCH-2", rf_only: false, alert: null } },
  });
  socket.say(status({ popup: computer.popup ?? true }));
  await flushPromises();
  return { wrapper, socket };
}

/** The words the RX only switch shows (its hidden faces are in the page too); "" while it is not there. */
export function switchFace(wrapper: VueWrapper): string {
  const button = wrapper.find("#rx-switch");
  if (!button.exists()) return "";
  return button
    .findAll(".twowords > span")
    .filter((span) => !span.find(".twowords").exists() && span.element.closest(".twowords-off") === null)
    .map((span) => span.text())
    .join("");
}

export const tabButton = (wrapper: VueWrapper, title: string) =>
  wrapper.findAll("[role='tab']").find((t) => t.text().startsWith(title));

/**
 * Around each test of the file: a 720 px wide panel, a desktop window, the fake socket and the
 * clock at the fixtures' time.
 */
export function useAppHarness(): { setPanelWidth: (px: number) => void } {
  let panelWidth: ReturnType<typeof stubWidth>;
  beforeEach(() => {
    panelWidth = stubWidth(720);
    window.innerWidth = 1400;
    window.innerHeight = 900;
    FakeSocket.all = [];
    resetFakes();
    localStorage.clear();
    sessionStorage.clear();
    vi.stubGlobal("WebSocket", FakeSocket);
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(NOW);
  });
  afterEach(() => {
    panelWidth.restore();
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    openedAt("127.0.0.1");
    Reflect.deleteProperty(document, "visibilityState");
    document.title = "NeoAPRS";
    document.body.replaceChildren();
  });
  return { setPanelWidth: (px) => panelWidth.set(px) };
}
