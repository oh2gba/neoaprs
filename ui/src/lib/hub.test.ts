import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  FIRST_DELAY_MS,
  Hub,
  MAX_DELAY_MS,
  QUIET_MS,
  nextDelay,
  parseMessage,
  type Connection,
  type Store,
} from "@/lib/hub";
import { PROTOCOL } from "@/protocol/lists";
import type { ScopeHistory, ScopeRow } from "@/lib/scoperow";
import { aircraft, layerThings } from "@/test/layerfixtures";
import type {
  LayerThingsMessage,
  AlertResultMessage,
  DoctorResultMessage,
  ErrorMessage,
  GpsState,
  IgateState,
  QruState,
  HelloMessage,
  BulletinRow,
  MessageRow,
  OwnBulletinRow,
  OwnObjectRow,
  PacketRow,
  PortsMessage,
  RadioRow,
  RadioAddedMessage,
  RadioLevelMessage,
  RigModelsMessage,
  RigTestMessage,
  RadioSearchMessage,
  StationAlertMessage,
  StationKey,
  StationPref,
  StationRow,
  ReleaseNotesMessage,
  UpdateResultMessage,
  WeatherSeriesMessage,
} from "@/protocol/protocol";
import { FakeSocket } from "@/test/fakesocket";
import {
  bulletin,
  configValues,
  errorOf,
  gpsState,
  igateState,
  qruState,
  hello,
  mapFile,
  mapState,
  message,
  ownBulletin,
  ownObject,
  packet,
  radioRow,
  radioSearch,
  station,
} from "@/test/fixtures";

function memory() {
  const seen = {
    connection: [] as Connection[],
    errors: [] as ErrorMessage[],
    series: [] as WeatherSeriesMessage[],
    alerts: [] as AlertResultMessage[],
    doctors: [] as DoctorResultMessage[],
    ports: [] as PortsMessage[],
    searches: [] as RadioSearchMessage[],
    added: [] as RadioAddedMessage[],
    levels: [] as RadioLevelMessage[],
    rigs: [] as (RigModelsMessage | RigTestMessage)[],
    layerThings: [] as LayerThingsMessage[],
    stationAlerts: [] as StationAlertMessage[],
    rows: [] as ScopeRow[],
    histories: [] as ScopeHistory[],
    updates: [] as UpdateResultMessage[],
    notes: [] as ReleaseNotesMessage[],
    stations: new Map<string, StationRow>(),
    packets: new Map<string, PacketRow>(),
    radios: new Map<string, RadioRow>(),
    messages: new Map<string, MessageRow>(),
    bulletins: new Map<string, BulletinRow>(),
    prefs: new Map<string, StationPref>(),
    keys: new Map<string, StationKey>(),
    ownObjects: new Map<string, OwnObjectRow>(),
    ownBulletins: new Map<string, OwnBulletinRow>(),
    config: null as unknown,
    map: null as unknown,
    update: null as unknown,
    gps: null as unknown,
    igate: null as unknown,
    qru: null as unknown,
    general: null as unknown,
    frequencies: null as unknown,
    hello: 0,
    statuses: 0,
    stale: 0,
  };
  const store: Store = {
    connection: (c) => seen.connection.push(c),
    hello: () => seen.hello++,
    saved: () => undefined,
    status: () => seen.statuses++,
    error: (e) => seen.errors.push(e),
    packetHistory: () => undefined,
    packetStats: () => undefined,
    speedSeries: () => undefined,
    signalSeries: () => undefined,
    stationTraffic: () => undefined,
    positionHistory: () => undefined,
    weatherSeries: (m) => seen.series.push(m),
    alertResult: (m) => seen.alerts.push(m),
    doctorResult: (m) => seen.doctors.push(m),
    ports: (m) => seen.ports.push(m),
    radioSearch: (m) => seen.searches.push(m),
    radioAdded: (m) => seen.added.push(m),
    radioLevel: (m) => seen.levels.push(m),
    rigModels: (m) => seen.rigs.push(m),
    rigTest: (m) => seen.rigs.push(m),
    layerThings: (m) => seen.layerThings.push(m),
    satellites: () => undefined,
    igateSent: () => undefined,
    stationAlert: (m) => seen.stationAlerts.push(m),
    hfScopeRow: (r) => seen.rows.push(r),
    hfScopeHistory: (history) => seen.histories.push(history),
    updateResult: (m) => seen.updates.push(m),
    releaseNotes: (m) => seen.notes.push(m),
    replaceStations: (rows) => (seen.stations = new Map(Object.entries(rows))),
    replacePackets: (rows) => (seen.packets = new Map(Object.entries(rows))),
    replaceRadios: (rows) => (seen.radios = new Map(Object.entries(rows))),
    replaceMessages: (rows) => (seen.messages = new Map(Object.entries(rows))),
    replaceBulletins: (rows) => (seen.bulletins = new Map(Object.entries(rows))),
    replaceStationPrefs: (rows) => (seen.prefs = new Map(Object.entries(rows))),
    replaceStationKeys: (rows) => (seen.keys = new Map(Object.entries(rows))),
    replaceOwnObjects: (rows) => (seen.ownObjects = new Map(Object.entries(rows))),
    replaceOwnBulletins: (rows) => (seen.ownBulletins = new Map(Object.entries(rows))),
    replaceConfig: (v) => (seen.config = v),
    replaceMap: (v) => (seen.map = v),
    replaceUpdate: (v) => (seen.update = v),
    replaceGps: (v) => (seen.gps = v),
    replaceIgate: (v) => (seen.igate = v),
    replacePskReporter: () => undefined,
    replaceQru: (v) => (seen.qru = v),
    replaceGeneral: (v) => (seen.general = v),
    replaceFrequencies: (v) => (seen.frequencies = v),
    replaceChat: () => undefined,
    replaceSkeds: () => undefined,
    replaceChatLines: () => undefined,
    replaceNeo: () => undefined,
    setChatLine: () => undefined,
    delChatLine: () => undefined,
    replaceDigiLog: () => undefined,
    setDigiLog: () => undefined,
    delDigiLog: () => undefined,
    chatFresh: () => undefined,
    setStation: (k, r) => void seen.stations.set(k, r),
    setPacket: (k, r) => void seen.packets.set(k, r),
    setRadio: (k, r) => void seen.radios.set(k, r),
    setMessage: (k, r) => void seen.messages.set(k, r),
    setBulletin: (k, r) => void seen.bulletins.set(k, r),
    setStationPref: (k, p) => void seen.prefs.set(k, p),
    setStationKey: (k, v) => void seen.keys.set(k, v),
    setOwnObject: (k, r) => void seen.ownObjects.set(k, r),
    setOwnBulletin: (k, r) => void seen.ownBulletins.set(k, r),
    delStation: (k) => void seen.stations.delete(k),
    delPacket: (k) => void seen.packets.delete(k),
    delRadio: (k) => void seen.radios.delete(k),
    delMessage: (k) => void seen.messages.delete(k),
    delBulletin: (k) => void seen.bulletins.delete(k),
    delStationPref: (k) => void seen.prefs.delete(k),
    delStationKey: (k) => void seen.keys.delete(k),
    delOwnObject: (k) => void seen.ownObjects.delete(k),
    delOwnBulletin: (k) => void seen.ownBulletins.delete(k),
    replaceCallRoutes: () => undefined,
    setCallRoute: () => undefined,
    delCallRoute: () => undefined,
    replaceEmailPeople: () => undefined,
    setEmailPerson: () => undefined,
    delEmailPerson: () => undefined,
  };
  return { seen, store };
}

const state = (topic: string, rev: number, value: unknown) => ({ type: "state", topic, rev, value });
const patch = (topic: string, rev: number, ops: object[]) => ({ type: "patch", topic, rev, ops });

describe("Hub", () => {
  beforeEach(() => {
    FakeSocket.all = [];
    vi.useFakeTimers();
  });
  afterEach(() => vi.useRealTimers());

  function opened(onHello?: (message: HelloMessage) => void) {
    const m = memory();
    const hub = new Hub(m.store, { url: () => "ws://host/ws", socket: (url) => new FakeSocket(url), onHello });
    hub.open();
    return { ...m, hub, socket: FakeSocket.last() };
  }

  it("connects to the url it is given and is open at the first message", () => {
    const { seen, socket } = opened();
    expect(socket.url).toBe("ws://host/ws");
    expect(seen.connection).toEqual(["connecting"]);
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    expect(seen.connection).toEqual(["connecting", "open"]);
    expect(seen.hello).toBe(1);
  });

  it("puts the state of every topic where it belongs", () => {
    const { seen, socket } = opened();
    socket.say(state("stations", 0, { A: station("A") }));
    socket.say(state("packets", 0, { "1": packet(1) }));
    socket.say(state("config", 0, configValues()));
    socket.say(state("map", 0, mapState({ state: "ready", detail: mapFile() })));
    socket.say(state("messages", 0, { "4": message(4) }));
    socket.say({
      type: "status",
      version: "0.1",
      started_at: "2026-10-21T00:00:00Z",
      packets: 1,
      stations: 1,
      call: "OH2GBA",
      lat: 60,
      lon: 24,
    });
    expect([...seen.messages.keys()]).toEqual(["4"]);
    expect([...seen.stations.keys()]).toEqual(["A"]);
    expect([...seen.packets.keys()]).toEqual(["1"]);
    expect(seen.config).toEqual(configValues());
    expect(seen.map).toEqual(mapState({ state: "ready", detail: mapFile() }));
    expect(seen.statuses).toBe(1);
  });

  it("replaces the map as a whole when the daemon patches it", () => {
    const { seen, socket } = opened();
    socket.say(state("map", 3, mapState()));
    socket.say(
      patch("map", 4, [{ op: "replace", value: mapState({ state: "downloading", step: "world", percent: 42 }) }]),
    );
    expect(seen.map).toEqual(mapState({ state: "downloading", step: "world", percent: 42 }));
  });

  it("puts the GPS topic in the store of the GPS, not in the settings", () => {
    const { seen, socket } = opened();
    socket.say(state("config", 0, configValues()));
    socket.say(state("gps", 0, gpsState()));
    socket.say(patch("gps", 1, [{ op: "replace", value: gpsState({ state: "stale" }) }]));
    expect((seen.gps as GpsState).state).toBe("stale");
    expect(seen.config).toEqual(configValues());
  });

  it("puts the iGate topic in the store of the iGate, told whole", () => {
    const { seen, socket } = opened();
    socket.say(state("igate", 0, igateState()));
    socket.say(patch("igate", 1, [{ op: "replace", value: igateState({ state: "unverified", gated: 0 }) }]));
    expect((seen.igate as IgateState).state).toBe("unverified");
    expect(seen.gps).toBeNull();
  });

  it("puts the QRU topic in its own store, told whole", () => {
    const { seen, socket } = opened();
    socket.say(state("qru", 0, qruState({ asked: null, servers: [] })));
    expect(seen.qru).toEqual(qruState({ asked: null, servers: [] }));
    socket.say(patch("qru", 1, [{ op: "replace", value: qruState() }]));
    expect((seen.qru as QruState).servers[0]?.call).toBe("DF8LS-10");
    expect(seen.igate).toBeNull();
  });

  it("applies set, del and replace ops in order", () => {
    const { seen, socket } = opened();
    socket.say(state("stations", 4, { A: station("A") }));
    socket.say(
      patch("stations", 5, [
        { op: "set", key: "B", value: station("B") },
        { op: "set", key: "A", value: station("A", { packets: 9 }) },
        { op: "del", key: "B" },
      ]),
    );
    expect([...seen.stations.keys()]).toEqual(["A"]);
    expect(seen.stations.get("A")?.packets).toBe(9);
    socket.say(state("map", 0, mapState()));
    socket.say(patch("map", 1, [{ op: "replace", value: mapState({ state: "downloading" }) }]));
    expect(seen.map).toEqual(mapState({ state: "downloading" }));
    socket.say(patch("stations", 6, [{ op: "replace", value: { Z: station("Z") } }]));
    expect([...seen.stations.keys()]).toEqual(["Z"]);
  });

  it("follows the messages by their ids: a message that changes is set again, one that is gone is deleted", () => {
    const { seen, socket } = opened();
    socket.say(state("messages", 0, { "1": message(1), "2": message(2) }));
    socket.say(
      patch("messages", 1, [
        { op: "set", key: "2", value: message(2, { state: "acked" }) },
        { op: "set", key: "3", value: message(3) },
        { op: "del", key: "1" },
      ]),
    );
    expect([...seen.messages.keys()]).toEqual(["2", "3"]);
    expect(seen.messages.get("2")?.state).toBe("acked");
  });

  it("follows the radios by their ids: a radio that changes is set again, a whole topic replaces the rest, and the radios are kept apart from the Packet radio's topic of before", () => {
    const { seen, socket } = opened();
    socket.say(
      state("radios", 0, {
        "1": radioRow(1, "kenwood-tnc2"),
        "2": radioRow(2, "mercury", { enabled: false, state: "stopped" }),
      }),
    );
    expect([...seen.radios.keys()]).toEqual(["1", "2"]);
    socket.say(
      patch("radios", 1, [
        { op: "set", key: "2", value: radioRow(2, "mercury") },
        { op: "set", key: "3", value: radioRow(3, "dummy", { number: 2 }) },
      ]),
    );
    expect([...seen.radios.keys()]).toEqual(["1", "2", "3"]);
    expect(seen.radios.get("2")?.enabled).toBe(true);
    socket.say(patch("radios", 2, [{ op: "del", key: "3" }]));
    expect([...seen.radios.keys()]).toEqual(["1", "2"]);
    socket.say(
      patch("radios", 3, [
        { op: "replace", value: { "1": radioRow(1, "kenwood-tnc2", { removed: true, enabled: false }) } },
      ]),
    );
    expect([...seen.radios.values()].map((row) => [row.id, row.removed])).toEqual([[1, true]]);
  });

  it("hands the answer to weather_series to the store as it is", () => {
    const { seen, socket } = opened();
    const answer = {
      type: "weather_series",
      call: "OH2MUI",
      hours: 24,
      points: [["2026-10-21T12:00:00Z", 10, 1028.4, 1.6, 1.6, 0.3, 85]],
    };
    socket.say(answer);
    expect(seen.series).toEqual([answer]);
  });

  it("hands the answer to alert_test to the store as it is", () => {
    const { seen, socket } = opened();
    const answer = { type: "alert_result", ok: false, text: "exit code 3: no display" };
    socket.say(answer);
    expect(seen.alerts).toEqual([answer]);
  });

  it("hands the answer to doctor_run to the store as it is", () => {
    const { seen, socket } = opened();
    const answer = { type: "doctor_result", header: "NeoAPRS 0.31.0 on Linux", lines: [], summary: "all is well" };
    socket.say(answer);
    expect(seen.doctors).toEqual([answer]);
  });

  it("hands the answer to list_ports to the store as it is", () => {
    const { seen, socket } = opened();
    const answer = {
      type: "ports",
      sound_cards: [],
      keying: "",
      ports: [
        {
          device: "/dev/ttyUSB0",
          description: "FT232R USB UART",
          hwid: "USB VID:PID=0403:6001",
          vid: 1027,
          pid: 24577,
        },
      ],
      search: true,
      find: true,
      radio: null,
    };
    socket.say(answer);
    expect(seen.ports).toEqual([answer]);
  });

  it("hands the steps and the end of find_radio to the store as they are", () => {
    const { seen, socket } = opened();
    const trying = radioSearch();
    const found = radioSearch({ state: "found", profile: "kenwood-tnc2", number: 0, total: 0 });
    socket.say(trying);
    socket.say(found);
    expect(seen.searches).toEqual([trying, found]);
  });

  it("hands the answer to radio_add, the id of the radio made, to the store", () => {
    const { seen, socket } = opened();
    socket.say({ type: "radio_added", id: 3 });
    expect(seen.added).toEqual([{ type: "radio_added", id: 3 }]);
  });

  it("hands each receive level of a radio asked for to the store, none while its Direwolf does not run", () => {
    const { seen, socket } = opened();
    socket.say({ type: "radio_level", radio: 3, level: 48 });
    socket.say({ type: "radio_level", radio: 3, level: null });
    expect(seen.levels).toEqual([
      { type: "radio_level", radio: 3, level: 48 },
      { type: "radio_level", radio: 3, level: null },
    ]);
  });

  it("hands the radio models and a control's answer to Test to the store", () => {
    const { seen, socket } = opened();
    socket.say({ type: "rig_models", hamlib: "4.7.2", models: [] });
    socket.say({ type: "rig_test", radio: 2, code: "radio.rig_answers", hz: 14_074_000, mode: "PKTUSB" });
    expect(seen.rigs).toEqual([
      { type: "rig_models", hamlib: "4.7.2", models: [] },
      { type: "rig_test", radio: 2, code: "radio.rig_answers", hz: 14_074_000, mode: "PKTUSB" },
    ]);
  });

  it("hands each table of a layer looked at to the store, whole", () => {
    const { seen, socket } = opened();
    const table = layerThings("aircraft", [aircraft()], { source: "adsbfi" });
    socket.say(table);
    expect(seen.layerThings).toEqual([table]);
  });

  it("hands each alert of a station to the store as it comes, the same words twice as two", () => {
    const { seen, socket } = opened();
    const fired = {
      type: "station_alert",
      call: "OH2XYZ",
      kind: "on_air",
      text: "OH2XYZ is on the air",
      at: "2026-10-21T12:00:00Z",
      km: null,
    };
    socket.say(fired);
    socket.say(fired);
    expect(seen.stationAlerts).toEqual([fired, fired]);
  });

  it("asks the socket for binary frames as buffers and hands the rows of the waterfall and the rows kept in them to the store, the frames of another kind or size and those that name no radio it lets go", () => {
    const { seen, socket } = opened();
    expect(socket.binaryType).toBe("arraybuffer");
    /** A frame of radio 2's scope, as the daemon sends it: the kind, the radio's id
     * (little-endian), then the frame whole. */
    const named = (inner: Uint8Array): Uint8Array => {
      const out = new Uint8Array(5 + inner.length);
      out[0] = 3;
      new DataView(out.buffer).setUint32(1, 2, true);
      out.set(inner, 5);
      return out;
    };
    const frame = new Uint8Array(3 + 307);
    frame.set([1, 1, 256 - 41, 0, 2, 255], 0);
    socket.sayBytes(named(frame));
    socket.sayBytes(frame); // A frame that names no radio
    socket.sayBytes(named(Uint8Array.of(9, 0, 0)));
    socket.sayBytes(named(frame.subarray(0, 300)));
    const kept = new Uint8Array(9 + 313);
    kept[0] = 2;
    new DataView(kept.buffer).setFloat64(1, 1_794_000_000_000, true);
    kept.set([0, 256 - 50, 120, 0, 0, 0], 9);
    socket.sayBytes(named(kept));
    socket.sayBytes(named(kept.subarray(0, 9)));
    socket.sayBytes(named(kept.subarray(0, 300)));
    expect(seen.histories.map(({ rows, clock }) => [clock, rows.map(({ row, age }) => [age, row.level])])).toEqual([
      [1_794_000_000_000, [[120, -50]]],
      [1_794_000_000_000, []],
    ]);
    expect(seen.rows).toHaveLength(1);
    expect(seen.rows[0].tx).toBe(true);
    expect(seen.rows[0].level).toBe(-41);
    expect(seen.rows[0].db[0]).toBe(-110);
    expect(seen.rows[0].db[1]).toBe(-109);
    expect(seen.rows[0].db[2]).toBe(17.5);
    expect(seen.errors).toEqual([]);
  });

  it("follows the message board by sender and slot: a bulletin heard again is set again, one that was deleted is gone", () => {
    const { seen, socket } = opened();
    socket.say(
      state("bulletins", 0, {
        "OH2XYZ/BLN1": bulletin("BLN1"),
        "OH2ABC/BLNA": bulletin("BLNA", { sender: "OH2ABC", kind: "announcement" }),
      }),
    );
    socket.say(
      patch("bulletins", 1, [
        { op: "set", key: "OH2XYZ/BLN1", value: bulletin("BLN1", { times_heard: 2 }) },
        { op: "del", key: "OH2ABC/BLNA" },
      ]),
    );
    expect([...seen.bulletins.keys()]).toEqual(["OH2XYZ/BLN1"]);
    expect(seen.bulletins.get("OH2XYZ/BLN1")?.times_heard).toBe(2);
    socket.say(
      patch("bulletins", 2, [
        { op: "replace", value: { "OH2DEF/QST": bulletin("QST", { sender: "OH2DEF", kind: "group" }) } },
      ]),
    );
    expect([...seen.bulletins.keys()]).toEqual(["OH2DEF/QST"]);
  });

  it("follows our own objects by name: one made or sent is set, one that is gone is deleted, and a whole table replaces the rest", () => {
    const { seen, socket } = opened();
    socket.say(state("own_objects", 0, { LEADER: ownObject("LEADER"), AID: ownObject("AID", { kind: "item" }) }));
    socket.say(
      patch("own_objects", 1, [
        { op: "set", key: "LEADER", value: ownObject("LEADER", { sent: 3, state: "killing" }) },
        { op: "del", key: "AID" },
      ]),
    );
    expect([...seen.ownObjects.keys()]).toEqual(["LEADER"]);
    expect(seen.ownObjects.get("LEADER")).toMatchObject({ sent: 3, state: "killing" });
    socket.say(patch("own_objects", 2, [{ op: "replace", value: { MARK: ownObject("MARK") } }]));
    expect([...seen.ownObjects.keys()]).toEqual(["MARK"]);
    expect(seen.config).toBeNull();
  });

  it("follows our own bulletins by slot: one posted or sent is set, one that is deleted is gone", () => {
    const { seen, socket } = opened();
    socket.say(
      state("own_bulletins", 0, { BLN1: ownBulletin("BLN1"), BLNA: ownBulletin("BLNA", { kind: "announcement" }) }),
    );
    socket.say(
      patch("own_bulletins", 1, [
        { op: "set", key: "BLN1", value: ownBulletin("BLN1", { sent: 3, next_at: null }) },
        { op: "del", key: "BLNA" },
      ]),
    );
    expect([...seen.ownBulletins.keys()]).toEqual(["BLN1"]);
    expect(seen.ownBulletins.get("BLN1")).toMatchObject({ sent: 3, next_at: null });
    expect(seen.config).toBeNull();
  });

  it("follows what is set for the stations: a path (an empty one is direct) and a timeout, each null where none is set", () => {
    const { seen, socket } = opened();
    socket.say(state("station_prefs", 0, { OH2RDG: { path: "WIDE2-1" } }));
    socket.say(
      patch("station_prefs", 1, [
        { op: "set", key: "OH2XYZ", value: { path: null } },
        { op: "set", key: "OH2RDG", value: { path: "OH2RCH-2,WIDE2-1" } },
      ]),
    );
    expect([...seen.prefs.entries()]).toEqual([
      ["OH2RDG", { path: "OH2RCH-2,WIDE2-1" }],
      ["OH2XYZ", { path: null }],
    ]);
    socket.say(patch("station_prefs", 2, [{ op: "del", key: "OH2RDG" }]));
    expect([...seen.prefs.keys()]).toEqual(["OH2XYZ"]);
  });

  it("asks for a topic again when a revision is skipped, and ignores one it has", () => {
    const { seen, socket } = opened();
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    socket.say(state("packets", 3, {}));
    socket.say(patch("packets", 5, [{ op: "set", key: "9", value: packet(9) }]));
    expect(seen.packets.size).toBe(0);
    expect(socket.sent).toEqual([{ cmd: "subscribe", topics: ["packets"] }]);
    socket.say(patch("packets", 3, [{ op: "set", key: "9", value: packet(9) }]));
    expect(seen.packets.size).toBe(0);
    expect(socket.sent).toHaveLength(1);
    socket.say(state("packets", 5, { "9": packet(9) }));
    socket.say(patch("packets", 6, [{ op: "del", key: "9" }]));
    expect(seen.packets.size).toBe(0);
  });

  it("asks once for a topic with a gap, however many patches follow before its state comes, and again for the next gap", () => {
    const { socket } = opened();
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    socket.say(state("packets", 5, {}));
    for (const rev of [8, 9, 10])
      socket.say(patch("packets", rev, [{ op: "set", key: String(rev), value: packet(rev) }]));
    expect(socket.sent).toEqual([{ cmd: "subscribe", topics: ["packets"] }]);
    socket.say(state("packets", 10, {}));
    socket.say(patch("packets", 13, [{ op: "set", key: "13", value: packet(13) }]));
    expect(socket.sent).toHaveLength(2);
  });

  it("asks again at the next patch when the ask for a topic was refused", () => {
    const { socket } = opened();
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    socket.say(state("packets", 3, {}));
    socket.say(patch("packets", 5, [{ op: "set", key: "5", value: packet(5) }]));
    socket.say({ type: "error", cmd: "subscribe", key: null, code: "other", params: {}, text: "busy" });
    socket.say(patch("packets", 7, [{ op: "set", key: "7", value: packet(7) }]));
    expect(socket.sent).toEqual([
      { cmd: "subscribe", topics: ["packets"] },
      { cmd: "subscribe", topics: ["packets"] },
    ]);
  });

  it("asks for a topic whose state it never had", () => {
    const { socket } = opened();
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    socket.say(patch("map", 1, [{ op: "replace", value: mapState() }]));
    expect(socket.sent).toEqual([{ cmd: "subscribe", topics: ["map"] }]);
  });

  it("hands an error to the store and ignores what it does not understand", () => {
    const { seen, socket } = opened();
    socket.say(
      errorOf("set_config: station/lat: 95 is not between -90 and 90", "setting.range", {
        value: 95,
        min: -90,
        max: 90,
      }),
    );
    socket.onmessage?.(new MessageEvent("message", { data: "not json" }));
    socket.onmessage?.(new MessageEvent("message", { data: JSON.stringify({ type: "unheard-of" }) }));
    socket.onmessage?.(new MessageEvent("message", { data: JSON.stringify([1, 2]) }));
    socket.say(state("nosuchtopic", 1, {}));
    socket.say(state("stations", 1, "not an object"));
    expect(seen.errors).toEqual([
      {
        type: "error",
        cmd: "set_config",
        key: "station/lat",
        code: "setting.range",
        params: { value: 95, min: -90, max: 90 },
        text: "set_config: station/lat: 95 is not between -90 and 90",
      },
    ]);
    expect(seen.stations.size).toBe(0);
  });

  it("hands every hello to the caller, which decides whether the page is out of date", () => {
    const onHello = vi.fn<(message: HelloMessage) => void>();
    const { socket } = opened(onHello);
    socket.say(hello({ protocol: PROTOCOL + 1, version: "9" }));
    socket.say(hello());
    expect(onHello.mock.calls.map(([m]) => [m.protocol, m.version])).toEqual([
      [PROTOCOL + 1, "9"],
      [PROTOCOL, hello().version],
    ]);
  });

  it("hands the answer to update_check to the store as it is", () => {
    const { seen, socket } = opened();
    const answer = { type: "update_result", outcome: "newer", version: "0.4.0", text: "" };
    socket.say(answer);
    expect(seen.updates).toEqual([answer]);
  });

  it("sends commands only while the socket is open", () => {
    const { hub, socket } = opened();
    expect(hub.send({ cmd: "ping" })).toBe(false);
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    expect(hub.send({ cmd: "forget_station", call: "A" })).toBe(true);
    expect(socket.sent).toEqual([{ cmd: "forget_station", call: "A" }]);
  });

  it("opens the socket again after a wait that doubles, and starts over once the daemon speaks", () => {
    const { seen, socket } = opened();
    socket.hangUp();
    expect(seen.connection.at(-1)).toBe("closed");
    expect(FakeSocket.all).toHaveLength(1);
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    expect(FakeSocket.all).toHaveLength(2);
    FakeSocket.last().hangUp();
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    expect(FakeSocket.all).toHaveLength(2);
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    expect(FakeSocket.all).toHaveLength(3);
    FakeSocket.last().say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    FakeSocket.last().hangUp();
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    expect(FakeSocket.all).toHaveLength(4);
  });

  it("starts from the whole state again after a reconnect", () => {
    const { seen, socket } = opened();
    socket.say(state("packets", 7, { "1": packet(1) }));
    socket.hangUp();
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    const second = FakeSocket.last();
    // A new run of the daemon counts from 0 again
    second.say(patch("packets", 1, [{ op: "set", key: "2", value: packet(2) }]));
    expect(second.sent).toEqual([{ cmd: "subscribe", topics: ["packets"] }]);
    second.say(state("packets", 0, { "2": packet(2) }));
    expect([...seen.packets.keys()]).toEqual(["2"]);
  });

  it("does not open again after close()", () => {
    const { hub, socket, seen } = opened();
    hub.close();
    expect(socket.closed).toBe(true);
    expect(seen.connection.at(-1)).toBe("closed");
    socket.hangUp();
    vi.advanceTimersByTime(MAX_DELAY_MS * 2);
    expect(FakeSocket.all).toHaveLength(1);
  });

  it("says so when a socket closes before the daemon has said anything (it may have been refused), and not when one that was open closes", () => {
    const m = memory();
    const refused = vi.fn();
    const hub = new Hub(m.store, { url: () => "ws://host/ws", socket: (url) => new FakeSocket(url), refused });
    hub.open();
    FakeSocket.last().hangUp();
    expect(refused).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    FakeSocket.last().say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    FakeSocket.last().hangUp();
    expect(refused).toHaveBeenCalledTimes(1);
  });

  it("opens the socket again at once when the daemon has said nothing on it for 25 s though no close came, and lets the old one go", () => {
    const { seen, socket } = opened();
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    vi.advanceTimersByTime(QUIET_MS - 5000);
    expect(FakeSocket.all).toHaveLength(1);
    vi.advanceTimersByTime(10000);
    expect(FakeSocket.all).toHaveLength(2);
    expect(socket.closed).toBe(true);
    expect(seen.connection.slice(-2)).toEqual(["closed", "connecting"]);
    socket.hangUp(); // Its late close changes nothing
    vi.advanceTimersByTime(FIRST_DELAY_MS * 4);
    expect(FakeSocket.all).toHaveLength(2);
  });

  it("keeps a socket the daemon tells its status on every 10 s", () => {
    const { socket } = opened();
    for (let i = 0; i < 12; i++) {
      socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
      vi.advanceTimersByTime(10000);
    }
    expect(FakeSocket.all).toHaveLength(1);
  });

  it("when woken, opens a quiet socket again at once and ends a wait for the next try, and leaves a live socket alone", () => {
    const { hub, socket } = opened();
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    hub.wake();
    expect(FakeSocket.all).toHaveLength(1);
    vi.setSystemTime(Date.now() + QUIET_MS); // The phone slept: no timer ran
    hub.wake();
    expect(FakeSocket.all).toHaveLength(2);
    for (let i = 0; i < 4; i++) {
      FakeSocket.last().hangUp();
      vi.advanceTimersByTime(MAX_DELAY_MS);
    }
    FakeSocket.last().hangUp();
    const before = FakeSocket.all.length;
    hub.wake();
    expect(FakeSocket.all).toHaveLength(before + 1);
  });

  it("hears nothing from a socket after close(): a frame that still comes (a hello among them) changes nothing and reaches no one", () => {
    const onHello = vi.fn();
    const { hub, socket, seen } = opened(onHello);
    hub.close();
    const before = structuredClone(seen.connection);
    socket.say({ type: "hello", protocol: PROTOCOL, version: "0.1", topics: [] });
    expect(onHello).not.toHaveBeenCalled();
    expect(seen.hello).toBe(0);
    expect(seen.connection).toEqual(before);
    expect(hub.send({ cmd: "subscribe", topics: ["packets"] })).toBe(false);
  });

  it("is not woken after close()", () => {
    const { hub } = opened();
    hub.close();
    hub.wake();
    vi.advanceTimersByTime(QUIET_MS * 2);
    expect(FakeSocket.all).toHaveLength(1);
  });

  it("waits no longer than 30 seconds", () => {
    let delay = FIRST_DELAY_MS;
    for (let i = 0; i < 10; i++) delay = nextDelay(delay);
    expect(delay).toBe(MAX_DELAY_MS);
  });

  it("tries again after the wait when a socket opened and never said anything", () => {
    const { seen, socket } = opened();
    vi.advanceTimersByTime(QUIET_MS);
    expect(socket.closed).toBe(true);
    expect(seen.connection.at(-1)).toBe("closed");
    vi.advanceTimersByTime(FIRST_DELAY_MS);
    expect(FakeSocket.all).toHaveLength(2);
    expect(seen.connection.at(-1)).toBe("connecting");
  });

  it("closes the first socket when it is opened twice", () => {
    const { hub, socket } = opened();
    hub.open();
    expect(FakeSocket.all).toHaveLength(2);
    expect(socket.closed).toBe(true);
    expect(FakeSocket.last().closed).toBe(false);
  });

  it("tells a frame that is a message from one that is not", () => {
    expect(parseMessage('{"type":"pong","now":"2026-10-21T00:00:00Z"}')?.type).toBe("pong");
    expect(parseMessage("{")).toBeNull();
    expect(parseMessage('{"type":5}')).toBeNull();
  });
});
