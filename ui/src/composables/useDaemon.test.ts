import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, onTestFinished, vi } from "vitest";
import { defineComponent } from "vue";
import { socketUrl, useDaemon } from "@/composables/useDaemon";
import { FakeFetch } from "@/test/fakefetch";
import { FakeSocket } from "@/test/fakesocket";
import { setStationTime, stationNow } from "@/lib/pageclock";
import { pageErrors } from "@/lib/pageerrors";
import { APP_RENEW_WAIT_MS } from "@/lib/reload";
import { PROTOCOL } from "@/protocol/lists";
import {
  DAEMON_VERSION,
  bulletin,
  configValues,
  errorOf,
  gpsState,
  hello,
  igateState,
  qruState,
  message,
  ownBulletin,
  ownObject,
  packet,
  portRow,
  radioRow,
  station,
  status,
} from "@/test/fixtures";

function setUp() {
  let daemon: ReturnType<typeof useDaemon> | undefined;
  const wrapper = mount(
    defineComponent({
      setup() {
        daemon = useDaemon(() => "ws://host/ws");
        return () => null;
      },
    }),
  );
  if (!daemon) throw new Error("not set up");
  return { daemon, wrapper, socket: FakeSocket.last() };
}

beforeEach(() => {
  FakeSocket.all = [];
  vi.stubGlobal("WebSocket", FakeSocket);
});
afterEach(() => vi.unstubAllGlobals());

describe("useDaemon and the errors of the page", () => {
  it("sends an error of the page as page_error once the connection is open, and holds it until then", () => {
    const { socket, wrapper } = setUp();
    pageErrors.record(new Error("before the daemon spoke"), "window");
    expect(socket.sent).toEqual([]);
    socket.say(hello());
    expect(socket.sent).toEqual([
      expect.objectContaining({ cmd: "page_error", message: "before the daemon spoke", source: "window" }),
    ]);
    pageErrors.record(new Error("after"), "window");
    expect(socket.sent).toHaveLength(2);
    wrapper.unmount();
    pageErrors.record(new Error("after the page is gone"), "window");
    expect(socket.sent).toHaveLength(2);
  });

  it("shows nothing when the daemon refuses or fails a page_error: it is a report, not the operator's doing", () => {
    const { daemon, socket, wrapper } = setUp();
    socket.say(hello());
    socket.say(errorOf("page_error: at: is not in the expected form", "invalid"));
    socket.say(errorOf("page_error: that did not work", "failed"));
    expect(daemon.lastError.value).toBeNull();
    socket.say(errorOf("nope"));
    expect(daemon.lastError.value?.text).toBe("nope");
    wrapper.unmount();
  });
});

describe("useDaemon", () => {
  it("opens the socket when mounted and closes it when unmounted", () => {
    const { wrapper, socket, daemon } = setUp();
    expect(socket.url).toBe("ws://host/ws");
    expect(daemon.connection.value).toBe("connecting");
    wrapper.unmount();
    expect(socket.closed).toBe(true);
    expect(daemon.connection.value).toBe("closed");
  });

  it("holds the topics as reactive state", () => {
    const { daemon, socket } = setUp();
    socket.say(hello());
    socket.say({ type: "state", topic: "stations", rev: 0, value: { A: station("A") } });
    socket.say({ type: "state", topic: "packets", rev: 0, value: { "1": packet(1) } });
    socket.say({ type: "state", topic: "radios", rev: 0, value: { "1": radioRow(1, "kenwood-tnc2") } });
    socket.say({ type: "state", topic: "config", rev: 0, value: configValues() });
    socket.say({ type: "state", topic: "gps", rev: 0, value: gpsState({ mobile: true }) });
    socket.say({ type: "state", topic: "igate", rev: 0, value: igateState() });
    socket.say({ type: "state", topic: "qru", rev: 0, value: qruState() });
    socket.say({ type: "state", topic: "messages", rev: 0, value: { "1": message(1) } });
    socket.say({ type: "state", topic: "station_prefs", rev: 0, value: { OH2RDG: { path: "WIDE2-1" } } });
    socket.say({ type: "state", topic: "bulletins", rev: 0, value: { "OH2XYZ/BLN1": bulletin("BLN1") } });
    expect(daemon.connection.value).toBe("open");
    expect(daemon.bulletins.get("OH2XYZ/BLN1")?.text).toBe("text of BLN1");
    expect(daemon.messages.get("1")?.text).toBe("message 1");
    expect(daemon.stationPrefs.get("OH2RDG")).toEqual({ path: "WIDE2-1" });
    expect(daemon.version.value).toBe(DAEMON_VERSION);
    expect(daemon.install.value).toEqual({ kind: "pip", appimage: "", service: false, arch: "" });
    expect([...daemon.stations.keys()]).toEqual(["A"]);
    expect(daemon.packets.get("1")?.id).toBe(1);
    expect(daemon.radios.value?.get("1")?.state).toBe("connected");
    expect(daemon.config.value?.values["station/call"]).toBe("OH2GBA");
    expect(daemon.gps.value).toEqual(gpsState({ mobile: true }));
    expect(daemon.igate.value).toEqual(igateState());
    expect(daemon.qru.value).toEqual(qruState());
    socket.say({
      type: "patch",
      topic: "stations",
      rev: 1,
      ops: [
        { op: "set", key: "B", value: station("B") },
        { op: "del", key: "A" },
      ],
    });
    expect([...daemon.stations.keys()]).toEqual(["B"]);
  });

  it("holds the radios by their ids, none until the daemon has told them, and a new table at each change so that what reads them follows", () => {
    const { daemon, socket } = setUp();
    socket.say(hello());
    expect(daemon.radios.value).toBeNull();
    socket.say({
      type: "state",
      topic: "radios",
      rev: 0,
      value: { "1": radioRow(1, "kenwood-tnc2"), "2": radioRow(2, "mercury") },
    });
    const first = daemon.radios.value;
    expect([...(first?.keys() ?? [])]).toEqual(["1", "2"]);
    socket.say({
      type: "patch",
      topic: "radios",
      rev: 1,
      ops: [{ op: "set", key: "2", value: radioRow(2, "mercury", { state: "waiting" }) }],
    });
    expect(daemon.radios.value).not.toBe(first);
    expect(daemon.radios.value?.get("2")?.state).toBe("waiting");
    expect(first?.get("2")?.state).toBe("connected");
    socket.say({
      type: "patch",
      topic: "radios",
      rev: 2,
      ops: [
        { op: "set", key: "3", value: radioRow(3, "dummy", { number: 2 }) },
        { op: "del", key: "1" },
      ],
    });
    expect([...(daemon.radios.value?.keys() ?? [])]).toEqual(["2", "3"]);
  });

  it("knows from the hello whether the page is on the computer the daemon runs on, and is not until it has been told", () => {
    const { daemon, socket } = setUp();
    expect(daemon.local.value).toBe(false);
    socket.say(hello({ local: true }));
    expect(daemon.local.value).toBe(true);
    socket.say(hello({ local: false }));
    expect(daemon.local.value).toBe(false);
  });

  it("holds our own objects by name and our own bulletins by slot, whole and by patch", () => {
    const { daemon, socket } = setUp();
    socket.say(hello());
    socket.say({
      type: "state",
      topic: "own_objects",
      rev: 0,
      value: { LEADER: ownObject("LEADER"), AID: ownObject("AID", { kind: "item" }) },
    });
    socket.say({ type: "state", topic: "own_bulletins", rev: 0, value: { BLN1: ownBulletin("BLN1") } });
    expect([...daemon.ownObjects.keys()]).toEqual(["LEADER", "AID"]);
    expect(daemon.ownBulletins.get("BLN1")?.text).toBe("ours in BLN1");
    socket.say({
      type: "patch",
      topic: "own_objects",
      rev: 1,
      ops: [
        { op: "set", key: "LEADER", value: ownObject("LEADER", { sent: 5 }) },
        { op: "del", key: "AID" },
      ],
    });
    socket.say({ type: "patch", topic: "own_bulletins", rev: 1, ops: [{ op: "del", key: "BLN1" }] });
    expect([...daemon.ownObjects.keys()]).toEqual(["LEADER"]);
    expect(daemon.ownObjects.get("LEADER")?.sent).toBe(5);
    expect(daemon.ownBulletins.size).toBe(0);
    expect(daemon.config.value).toBeNull();
  });

  it("keeps the latest packet_history", () => {
    const { daemon, socket } = setUp();
    expect(daemon.packetHistory.value).toBeNull();
    socket.say({ type: "packet_history", hours: 24, call: null, start: "2026-10-20T13:00:00Z", counts: [1, 2] });
    expect(daemon.packetHistory.value?.counts).toEqual([1, 2]);
  });

  it("keeps the answer to packet_history of each station apart from the whole one", () => {
    const { daemon, socket } = setUp();
    socket.say({ type: "packet_history", hours: 24, call: null, start: "2026-10-20T13:00:00Z", counts: [9, 9] });
    socket.say({ type: "packet_history", hours: 24, call: "OH2RDG", start: "2026-10-20T13:00:00Z", counts: [1, 2] });
    socket.say({ type: "packet_history", hours: 24, call: "OH2XYZ", start: "2026-10-20T13:00:00Z", counts: [3, 0] });
    expect(daemon.packetHistory.value?.counts).toEqual([9, 9]);
    expect([...daemon.packetHistoryByCall.value.keys()]).toEqual(["OH2RDG", "OH2XYZ"]);
    expect(daemon.packetHistoryByCall.value.get("OH2RDG")?.counts).toEqual([1, 2]);
  });

  it("keeps the latest answer to signal_series of each station", () => {
    const { daemon, socket } = setUp();
    socket.say({ type: "signal_series", call: "OH2HF", hours: 24, points: [["2026-10-21T11:00:00Z", -3, null]] });
    socket.say({ type: "signal_series", call: "OH2XYZ", hours: 24, points: [] });
    expect([...daemon.signalSeriesByCall.value.keys()]).toEqual(["OH2HF", "OH2XYZ"]);
    expect(daemon.signalSeriesByCall.value.get("OH2HF")?.points).toEqual([["2026-10-21T11:00:00Z", -3, null]]);
  });

  it("keeps the latest answer to speed_series of each station", () => {
    const { daemon, socket } = setUp();
    socket.say({ type: "speed_series", call: "OH2ZMA-9", hours: 24, points: [["2026-10-21T11:00:00Z", 66.7]] });
    socket.say({ type: "speed_series", call: "OH2XYZ", hours: 24, points: [] });
    expect([...daemon.speedSeriesByCall.value.keys()]).toEqual(["OH2ZMA-9", "OH2XYZ"]);
    expect(daemon.speedSeriesByCall.value.get("OH2ZMA-9")?.points).toEqual([["2026-10-21T11:00:00Z", 66.7]]);
  });

  it("keeps the latest position_history", () => {
    const { daemon, socket } = setUp();
    expect(daemon.positionHistory.value).toBeNull();
    socket.say({
      type: "position_history",
      hours: 3,
      start: "2026-10-20T13:00:00Z",
      stations: { OH2RDG: [["2026-10-20T13:05:00Z", 60.1, 24.9]] },
    });
    expect(daemon.positionHistory.value?.stations.OH2RDG).toEqual([["2026-10-20T13:05:00Z", 60.1, 24.9]]);
  });

  it("keeps the latest answer to weather_series of each station", () => {
    const { daemon, socket } = setUp();
    expect(daemon.weatherSeriesByCall.value.size).toBe(0);
    socket.say({ type: "weather_series", call: "OH2MUI", hours: 24, points: [] });
    socket.say({
      type: "weather_series",
      call: "OH2NJR",
      hours: 168,
      points: [["2026-10-21T12:00:00Z", 10, null, null, null, null, null]],
    });
    expect([...daemon.weatherSeriesByCall.value.keys()]).toEqual(["OH2MUI", "OH2NJR"]);
    expect(daemon.weatherSeriesByCall.value.get("OH2NJR")?.points).toHaveLength(1);
  });

  it("keeps the latest answer to alert_test", () => {
    const { daemon, socket } = setUp();
    expect(daemon.alertResult.value).toBeNull();
    socket.say({ type: "alert_result", ok: true, text: "ran" });
    socket.say({ type: "alert_result", ok: true, text: "ran" });
    expect(daemon.alertResult.value).toEqual({ type: "alert_result", ok: true, text: "ran" });
  });

  it("keeps the number of a saved request, and of the request an error answers", () => {
    const { daemon, socket } = setUp();
    socket.say({ type: "saved", id: 4 });
    expect(daemon.saved.value).toEqual({ type: "saved", id: 4 });
    socket.say({ type: "error", cmd: "set_config", key: null, code: "failed", params: {}, text: "x", id: 5 });
    expect(daemon.lastError.value?.id).toBe(5);
  });

  it("keeps the latest answer to radio_add, the id of the radio this page made", () => {
    const { daemon, socket } = setUp();
    expect(daemon.radioAdded.value).toBeNull();
    socket.say({ type: "radio_added", id: 3 });
    socket.say({ type: "radio_added", id: 4 });
    expect(daemon.radioAdded.value).toEqual({ type: "radio_added", id: 4 });
  });

  it("keeps the latest answer to list_ports", () => {
    const { daemon, socket } = setUp();
    expect(daemon.ports.value).toBeNull();
    socket.say({ type: "ports", sound_cards: [], keying: "", ports: [], search: false, find: true, radio: null });
    socket.say({
      type: "ports",
      sound_cards: [],
      keying: "",
      ports: [portRow("COM3", "USB Serial Port (COM3)")],
      search: false,
      find: true,
      radio: null,
    });
    expect(daemon.ports.value?.ports.map((p) => p.device)).toEqual(["COM3"]);
  });

  it("keeps the status and the last error", () => {
    const { daemon, socket } = setUp();
    socket.say({
      type: "status",
      version: "0.1.0",
      started_at: "2026-10-21T00:00:00Z",
      packets: 5,
      stations: 2,
      call: "OH2GBA",
      lat: 60,
      lon: 24,
    });
    expect(daemon.status.value?.packets).toBe(5);
    socket.say(errorOf("nope"));
    socket.say(errorOf("nope"));
    expect(daemon.lastError.value).toEqual({ cmd: "", key: null, code: "other", params: {}, text: "nope", n: 2 });
    socket.say(errorOf("set_config: station/lat: 95 is out", "setting.range", { value: 95 }));
    expect(daemon.lastError.value).toMatchObject({
      cmd: "set_config",
      key: "station/lat",
      code: "setting.range",
      params: { value: 95 },
      n: 3,
    });
  });

  it("takes the station's clock from the status, for every age on the page", () => {
    const { socket } = setUp();
    const device = Date.now();
    socket.say(status({ started_at: new Date(device - 7200_000).toISOString(), uptime_sec: 3600 }));
    expect(Math.abs(stationNow() - (device - 3600_000))).toBeLessThan(1000);
    setStationTime(Date.now());
  });

  it("sends a command, and says so in the toast when it cannot", () => {
    const { daemon, socket } = setUp();
    expect(daemon.send({ cmd: "ping" })).toBe(false);
    expect(daemon.lastError.value).toMatchObject({
      cmd: "",
      key: null,
      code: "not_connected",
      text: "Not sent: there is no connection to NeoAPRS",
    });
    socket.say(hello());
    expect(daemon.send({ cmd: "list_ports" })).toBe(true);
    expect(socket.sent).toEqual([{ cmd: "list_ports" }]);
  });

  it("shows the connection as closed when the socket drops", () => {
    const { daemon, socket } = setUp();
    socket.say(hello());
    socket.hangUp();
    expect(daemon.connection.value).toBe("closed");
  });

  it("loads the page again, to show the key screen, when a socket that never spoke was refused for want of a login", async () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    const daemon = new FakeFetch(401);
    vi.stubGlobal("fetch", daemon.fetch);
    const { socket } = setUp();
    socket.hangUp();
    await vi.waitFor(() => expect(reload).toHaveBeenCalledTimes(1));
    expect(daemon.calls.map((c) => c.url)).toEqual(["http://127.0.0.1:7303/access"]);
    reload.mockRestore();
  });

  it("loads the page again when a socket was refused while no key is taken, so that the window opens it anew", async () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    vi.stubGlobal("fetch", new FakeFetch(401, '{"key": false}').fetch);
    const { socket } = setUp();
    socket.hangUp();
    await vi.waitFor(() => expect(reload).toHaveBeenCalledTimes(1));
    reload.mockRestore();
  });

  it("does not load the page again when the daemon is only not there", async () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    const { socket } = setUp();
    socket.hangUp();
    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(reload).not.toHaveBeenCalled();
    reload.mockRestore();
  });

  it("loads the page again when the daemon it meets speaks another protocol, once, and again for a later update after a match", () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    sessionStorage.clear();
    const { socket } = setUp();
    socket.say(hello({ protocol: PROTOCOL + 1 }));
    expect(reload).toHaveBeenCalledTimes(1);
    socket.say(hello());
    socket.say(hello({ protocol: PROTOCOL + 1 }));
    expect(reload).toHaveBeenCalledTimes(2);
    sessionStorage.clear();
    reload.mockRestore();
  });

  describe("after Update now of an AppImage", () => {
    const restarting = {
      type: "state",
      topic: "update",
      rev: 0,
      value: {
        supported: true,
        state: "restarting",
        version: "0.34.0",
        percent: null,
        downloaded: 0,
        total: null,
        problem: "",
      },
    };
    const appImage = {
      kind: "appimage" as const,
      appimage: "/home/ham/NeoAPRS-x86_64.AppImage",
      service: false,
      arch: "",
    };
    const newDaemon = hello({ version: "0.34.0", protocol: PROTOCOL + 1, install: appImage });

    function restartedIn(hash: string) {
      vi.useFakeTimers();
      onTestFinished(() => {
        vi.useRealTimers();
        sessionStorage.clear();
        window.location.hash = "";
      });
      sessionStorage.clear();
      window.location.hash = hash;
      const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
      onTestFinished(() => reload.mockRestore());
      const { daemon, socket } = setUp();
      socket.say(hello({ install: appImage }));
      socket.say(restarting);
      socket.hangUp();
      vi.advanceTimersByTime(1000);
      const again = FakeSocket.last();
      again.say(newDaemon);
      return { daemon, socket: again, reload };
    }

    it("the app's window keeps what it shows for the new daemon and does not reload: the app starts again and loads the new page", () => {
      const { daemon, socket, reload } = restartedIn("#app");
      expect(reload).not.toHaveBeenCalled();
      expect(socket.closed).toBe(true);
      expect(daemon.selfUpdate.value?.state).toBe("restarting");
      expect(daemon.version.value).toBe(DAEMON_VERSION);
      expect(daemon.mismatch.value).toBeNull();
      vi.advanceTimersByTime(APP_RENEW_WAIT_MS - 1);
      expect(reload).not.toHaveBeenCalled();
    });

    it("the app's window reloads after all when the app has not started again in the wait", () => {
      const { reload } = restartedIn("#app");
      vi.advanceTimersByTime(APP_RENEW_WAIT_MS);
      expect(reload).toHaveBeenCalledTimes(1);
    });

    it("a browser reloads at the new daemon's hello, as always", () => {
      const { reload } = restartedIn("");
      expect(reload).toHaveBeenCalledTimes(1);
    });

    it("the app's window goes on with a new daemon that has the page's protocol and build", () => {
      vi.useFakeTimers();
      onTestFinished(() => {
        vi.useRealTimers();
        sessionStorage.clear();
        window.location.hash = "";
      });
      window.location.hash = "#app";
      const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
      onTestFinished(() => reload.mockRestore());
      const { daemon, socket } = setUp();
      socket.say(hello({ install: appImage }));
      socket.say(restarting);
      socket.say(hello({ version: "0.34.0", install: appImage }));
      expect(socket.closed).toBe(false);
      expect(daemon.version.value).toBe("0.34.0");
      vi.advanceTimersByTime(APP_RENEW_WAIT_MS);
      expect(reload).not.toHaveBeenCalled();
    });
  });

  it("takes from the hello the version the daemon was updated from, none from a daemon that does not say it", () => {
    const { daemon, socket } = setUp();
    socket.say(hello({ version: "0.44.0", updated_from: "0.42.2" }));
    expect([daemon.version.value, daemon.updatedFrom.value]).toEqual(["0.44.0", "0.42.2"]);
    socket.say(hello({ version: "0.44.0" }));
    expect(daemon.updatedFrom.value).toBe("");
  });

  it("does not load the page again, nor refuse it, for a daemon of another version of NeoAPRS with the protocol and the build of the page", () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    const { daemon, socket } = setUp();
    socket.say(hello({ version: "99.0.0" }));
    expect(reload).not.toHaveBeenCalled();
    expect(daemon.mismatch.value).toBeNull();
    expect(daemon.version.value).toBe("99.0.0");
    reload.mockRestore();
  });

  it("does not run against a daemon that still does not match after the load: it says so, closes the socket for good, and takes nothing the daemon sends", () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    sessionStorage.clear();
    const wrong = { version: "9.9.9", protocol: PROTOCOL + 1, page: "index-Daemon01.js" };
    const { daemon, socket } = setUp();
    socket.say(hello(wrong));
    expect(reload).toHaveBeenCalledTimes(1);
    expect(daemon.mismatch.value).toBeNull();
    FakeSocket.all = [];
    // The page after the load: the guard in the session storage is what the first load was made
    // for.
    const { daemon: second, socket: again } = setUp();
    again.say(hello(wrong));
    expect(reload).toHaveBeenCalledTimes(1);
    expect(second.mismatch.value).toEqual({
      page: `-/${PROTOCOL}`,
      neoaprs: `9.9.9, index-Daemon01.js/${PROTOCOL + 1}`,
    });
    expect(again.closed).toBe(true);
    expect(second.connection.value).toBe("closed");
    again.say({ type: "state", topic: "stations", rev: 0, value: { A: station("A") } });
    expect(second.stations.size).toBe(0);
    expect(FakeSocket.all).toHaveLength(1); // and it is not opened again
    sessionStorage.clear();
    reload.mockRestore();
  });

  it("does not load the page again for a daemon of its own protocol and build", () => {
    const reload = vi.spyOn(location, "reload").mockImplementation(() => undefined);
    const { socket } = setUp();
    socket.say(hello());
    expect(reload).not.toHaveBeenCalled();
    reload.mockRestore();
  });

  it("keeps the latest answer to update_check", () => {
    const { daemon, socket } = setUp();
    expect(daemon.updateResult.value).toBeNull();
    socket.say({ type: "update_result", outcome: "current", version: "0.3.0", text: "" });
    expect(daemon.updateResult.value).toEqual({
      type: "update_result",
      outcome: "current",
      version: "0.3.0",
      text: "",
    });
  });

  it("finds the socket beside the page", () => {
    expect(socketUrl()).toBe("ws://127.0.0.1:7303/ws");
  });
});
