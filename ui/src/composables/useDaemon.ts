// The daemon as the page sees it: the topics as reactive state, the status, the latest answers,
// the connection state and `send`. Opens the socket on mount and closes it on unmount.
import { onBeforeUnmount, onMounted, ref, shallowReactive, shallowRef, type Ref } from "vue";
import type {
  BulletinRow,
  ChatFreshMessage,
  ChatLineRow,
  ChatState,
  SkedsState,
  NeoState,
  DigiLogRow,
  ConfigValues,
  ErrorMessage,
  GeneralState,
  FrequenciesState,
  GpsState,
  HelloMessage,
  IgateSentLine,
  IgateState,
  PskReporterState,
  InstallInfo,
  MapState,
  MessageRow,
  PacketRow,
  QruState,
  RadioAddedMessage,
  RadioRow,
  RigModelsMessage,
  RigTestMessage,
  StationAlertMessage,
  StationRow,
  StatusMessage,
  UpdateState,
} from "@/protocol/protocol";
import { useAnswers } from "@/composables/useAnswers";
import { useLayerTables } from "@/composables/useLayerThings";
import { useSatelliteStore } from "@/composables/useSatellites";
import { useOwnTables } from "@/composables/useOwnTables";
import { useScopeRows } from "@/composables/useScopeRows";
import { useStationTables } from "@/composables/useStationTables";
import { usePageErrorReport } from "@/composables/usePageErrorReport";
import { reloadIfShutOut } from "@/lib/access";
import { sentAfter } from "@/lib/igatesent";
import { fillTable, Hub, type Connection, type Store } from "@/lib/hub";
import {
  APP_RENEW_WAIT_MS,
  appStartsAgain,
  describeMismatch,
  matches,
  reloadForDaemon,
  type Mismatch,
} from "@/lib/reload";
import { takeClock } from "@/lib/format";
import { keepStationTime, stationNow } from "@/lib/pageclock";
import { takeUnits } from "@/lib/units";

export function socketUrl(): string {
  const url = new URL("ws", document.baseURI);
  url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
  return url.toString();
}

/** An `error` of the daemon or of the page itself (`cmd` empty, `code` `not_connected`). */
export interface Toast extends Omit<ErrorMessage, "type"> {
  /** Counts up, so that the same text twice is two toasts. */
  n: number;
}

/** The answer of a radio's control to Test, with when it came by the page's clock. */
export interface RigTestAnswer extends RigTestMessage {
  at: number;
}

function fill<T>(into: Map<string, T>, rows: Record<string, T>, done?: Ref<boolean>): void {
  fillTable(into, rows);
  if (done) done.value = true;
}

/** The topics held as one value each: those told whole, the radios and the layer tables. */
function useWholeTopics() {
  const radios = useRadioTopic();
  const layers = useLayerTables();
  const satellites = useSatelliteStore();
  const refs = {
    layerTables: { told: layers.told, forget: layers.forget },
    satelliteStore: { told: satellites.told, forget: satellites.forget },
    radios: radios.radios,
    radioAdded: radios.radioAdded,
    radioLevels: radios.radioLevels,
    rigModels: radios.rigModels,
    rigTests: radios.rigTests,
    config: shallowRef<ConfigValues | null>(null),
    map: shallowRef<MapState | null>(null),
    selfUpdate: shallowRef<UpdateState | null>(null),
    gps: shallowRef<GpsState | null>(null),
    igate: shallowRef<IgateState | null>(null),
    pskReporter: shallowRef<PskReporterState | null>(null),
    igateSent: shallowRef<readonly IgateSentLine[]>([]),
    qru: shallowRef<QruState | null>(null),
    general: shallowRef<GeneralState | null>(null),
    frequencies: shallowRef<FrequenciesState | null>(null),
    chatState: shallowRef<ChatState | null>(null),
    skeds: shallowRef<SkedsState | null>(null),
    neoState: shallowRef<NeoState | null>(null),
  };
  const handlers: Pick<
    Store,
    | "replaceConfig"
    | "replaceMap"
    | "replaceUpdate"
    | "replaceGps"
    | "replaceIgate"
    | "replacePskReporter"
    | "replaceQru"
    | "replaceGeneral"
    | "replaceFrequencies"
    | "replaceChat"
    | "replaceSkeds"
    | "replaceNeo"
    | "replaceRadios"
    | "setRadio"
    | "delRadio"
    | "radioAdded"
    | "radioLevel"
    | "rigModels"
    | "rigTest"
    | "layerThings"
    | "satellites"
    | "igateSent"
  > = {
    replaceConfig: (value) => {
      refs.config.value = value;
      takeUnits(value.values);
      takeClock(value.values);
    },
    replaceMap: (value) => (refs.map.value = value),
    replaceUpdate: (value) => (refs.selfUpdate.value = value),
    replaceGps: (value) => (refs.gps.value = value),
    replaceIgate: (value) => (refs.igate.value = value),
    replacePskReporter: (value) => (refs.pskReporter.value = value),
    replaceQru: (value) => (refs.qru.value = value),
    replaceGeneral: (value) => (refs.general.value = value),
    replaceFrequencies: (value) => (refs.frequencies.value = value),
    replaceChat: (value) => (refs.chatState.value = value),
    replaceSkeds: (value) => (refs.skeds.value = value),
    replaceNeo: (value) => (refs.neoState.value = value),
    ...radios.handlers,
    ...layers.handlers,
    ...satellites.handlers,
    igateSent: (message) => (refs.igateSent.value = sentAfter(refs.igateSent.value, message)),
  };
  return { refs, handlers };
}

/**
 * The topic `radios` by radio id as text, null until the daemon has sent it; a change makes a new
 * map. Also the id from `radio_add` and the receive level of each Sound card radio (`radio_level`).
 */
function useRadioTopic() {
  const radios = shallowRef<ReadonlyMap<string, RadioRow> | null>(null);
  const radioAdded = shallowRef<RadioAddedMessage | null>(null);
  const radioLevels = shallowRef<ReadonlyMap<number, number | null>>(new Map());
  const rigModels = shallowRef<RigModelsMessage | null>(null);
  const rigTests = shallowRef<ReadonlyMap<number, RigTestAnswer>>(new Map());
  const handlers: Pick<
    Store,
    "replaceRadios" | "setRadio" | "delRadio" | "radioAdded" | "radioLevel" | "rigModels" | "rigTest"
  > = {
    replaceRadios: (rows) => (radios.value = new Map(Object.entries(rows))),
    setRadio: (key, row) => (radios.value = new Map(radios.value ?? []).set(key, row)),
    delRadio: (key) => (radios.value = new Map([...(radios.value ?? [])].filter(([id]) => id !== key))),
    radioAdded: (message) => (radioAdded.value = message),
    radioLevel: (message) => (radioLevels.value = new Map(radioLevels.value).set(message.radio, message.level)),
    rigModels: (message) => (rigModels.value = message),
    rigTest: (message) =>
      (rigTests.value = new Map(rigTests.value).set(message.radio, { ...message, at: stationNow() })),
  };
  return { radios, radioAdded, radioLevels, rigModels, rigTests, handlers };
}

/**
 * A hello of a daemon the page does not go with, after the reload: set the notice and close the
 * socket for good. While the app starts again as the new version (`renews`), the socket is closed and
 * the page keeps what it shows; the reload comes only if the window is still there after the wait.
 */
function refuseMismatch(
  hello: HelloMessage,
  mismatch: Ref<Mismatch | null>,
  close: () => void,
  renews: boolean = false,
): void {
  if (renews) {
    close();
    setTimeout(() => refuseMismatch(hello, mismatch, close), APP_RENEW_WAIT_MS);
    return;
  }
  if (reloadForDaemon(hello) !== "stale") return;
  mismatch.value = describeMismatch(hello);
  close();
}

/**
 * What the daemon's hello says: its version, the version it was updated from ("" when not known), how
 * it was installed, and whether this page is on its computer.
 */
function useHello(selfUpdate: Ref<UpdateState | null>) {
  const version = ref("");
  const updatedFrom = ref("");
  const install = shallowRef<InstallInfo | null>(null);
  const local = ref(false);
  // The window of an app that starts again as the new version keeps what it shows of the old daemon.
  const renews = (message: HelloMessage): boolean =>
    appStartsAgain(message.install, selfUpdate.value) && !matches(message);
  const hello = (message: HelloMessage): void => {
    if (renews(message)) return;
    version.value = message.version;
    updatedFrom.value = message.updated_from ?? "";
    install.value = message.install;
    local.value = message.local;
  };
  return { hello, renews, refs: { version, updatedFrom, install, local } };
}

/**
 * The topic `chat_lines` by id as text, null until the daemon has sent it; a change makes a new map,
 * and the message `chat_fresh`.
 */
function useChatTopic() {
  const chatLines = shallowRef<ReadonlyMap<string, ChatLineRow> | null>(null);
  const chatFresh = shallowRef<ChatFreshMessage | null>(null);
  const handlers: Pick<Store, "replaceChatLines" | "setChatLine" | "delChatLine" | "chatFresh"> = {
    replaceChatLines: (rows) => (chatLines.value = new Map(Object.entries(rows))),
    setChatLine: (key, row) => (chatLines.value = new Map(chatLines.value ?? []).set(key, row)),
    delChatLine: (key) => (chatLines.value = new Map([...(chatLines.value ?? [])].filter(([id]) => id !== key))),
    chatFresh: (message) => (chatFresh.value = message),
  };
  return { refs: { chatLines, chatFresh }, handlers };
}

/** The topic `digi_log` by running number as text, null until the daemon has sent it; a change makes a new map. */
function useDigiLogTopic() {
  const digiLog = shallowRef<ReadonlyMap<string, DigiLogRow> | null>(null);
  const handlers: Pick<Store, "replaceDigiLog" | "setDigiLog" | "delDigiLog"> = {
    replaceDigiLog: (rows) => (digiLog.value = new Map(Object.entries(rows))),
    setDigiLog: (key, row) => (digiLog.value = new Map(digiLog.value ?? []).set(key, row)),
    delDigiLog: (key) => (digiLog.value = new Map([...(digiLog.value ?? [])].filter(([id]) => id !== key))),
  };
  return { refs: { digiLog }, handlers };
}

function useBulletinTable() {
  return { bulletins: shallowReactive(new Map<string, BulletinRow>()), bulletinsLoaded: ref(false) };
}

/** The topic `stations` by call, and how many times it was told whole (the first, and after each reconnect). */
function useStationTable() {
  const stations = shallowReactive(new Map<string, StationRow>());
  const stationsLoaded = ref(false);
  const stationsTold = ref(0);
  const replaceStations = (rows: Record<string, StationRow>): void => {
    fill(stations, rows, stationsLoaded);
    stationsTold.value += 1;
  };
  return { stations, stationsLoaded, stationsTold, replaceStations };
}

export function useDaemon(url: () => string = socketUrl) {
  const { stations, stationsLoaded, stationsTold, replaceStations } = useStationTable();
  const packets = shallowReactive(new Map<string, PacketRow>());
  const messages = shallowReactive(new Map<string, MessageRow>());
  const messagesLoaded = ref(false);
  const board = useBulletinTable();
  const own = useOwnTables();
  const station = useStationTables();
  const answers = useAnswers();
  const whole = useWholeTopics();
  const chat = useChatTopic();
  const digi = useDigiLogTopic();
  const scope = useScopeRows(packets);
  const status = shallowRef<StatusMessage | null>(null);
  const connection = ref<Connection>("connecting");
  const lastError = shallowRef<Toast | null>(null);
  const said = useHello(whole.refs.selfUpdate);
  // The daemon speaks another protocol or serves another build and a reload did not help.
  const mismatch = shallowRef<Mismatch | null>(null);
  // Each alert is a message of its own, so the same words twice are two alerts.
  const stationAlert = shallowRef<StationAlertMessage | null>(null);
  let toasts = 0;

  const store: Store = {
    connection: (state) => (connection.value = state),
    hello: said.hello,
    status: (message) => (status.value = keepStationTime(message)),
    error: ({ cmd, key, code, params, text, id }) => {
      // a page error is a report, not the operator's doing: its refusal is nothing he can act on
      if (cmd !== "page_error") lastError.value = { cmd, key, code, params, text, id, n: ++toasts };
    },
    stationAlert: (message) => (stationAlert.value = message),
    replaceStations,
    replacePackets: (rows) => fill(packets, rows),
    replaceMessages: (rows) => fill(messages, rows, messagesLoaded),
    replaceBulletins: (rows) => fill(board.bulletins, rows, board.bulletinsLoaded),
    ...own.handlers,
    ...station.handlers,
    ...answers.handlers,
    ...whole.handlers,
    ...chat.handlers,
    ...digi.handlers,
    hfScopeRow: scope.hfScopeRow,
    hfScopeHistory: scope.hfScopeHistory,
    setStation: (key, row) => void stations.set(key, row),
    setPacket: (key, row) => void packets.set(key, row),
    setMessage: (key, row) => void messages.set(key, row),
    setBulletin: (key, row) => void board.bulletins.set(key, row),
    delStation: (key) => void stations.delete(key),
    delPacket: (key) => void packets.delete(key),
    delMessage: (key) => void messages.delete(key),
    delBulletin: (key) => void board.bulletins.delete(key),
  };
  // A socket that closes before hearing anything may have been refused for want of a login: if
  // the daemon says so, reload and let the access gate take it from there.
  const refused = (): void => void reloadIfShutOut();
  const hub = new Hub(store, {
    url,
    onHello: (hello) => refuseMismatch(hello, mismatch, () => hub.close(), said.renews(hello)),
    refused,
  });

  function send(command: Parameters<Hub["send"]>[0]): boolean {
    const sent = hub.send(command);
    if (!sent)
      store.error({
        type: "error",
        cmd: "",
        key: null,
        code: "not_connected",
        params: {},
        text: "Not sent: there is no connection to NeoAPRS",
      });
    return sent;
  }

  onMounted(() => hub.open());
  onBeforeUnmount(() => hub.close());
  wakeWithThePage(hub);
  usePageErrorReport(hub, connection);

  return {
    stations,
    stationsLoaded,
    stationsTold,
    packets,
    messages,
    messagesLoaded,
    ...board,
    stationPrefs: station.stationPrefs,
    stationKeys: station.stationKeys,
    emailPeople: station.emailPeople,
    callRoutes: station.callRoutes,
    ownObjects: own.ownObjects,
    ownBulletins: own.ownBulletins,
    ...whole.refs,
    ...chat.refs,
    ...digi.refs,
    scopeOf: scope.of,
    status,
    connection,
    lastError,
    ...said.refs,
    mismatch,
    stationAlert,
    ...answers.refs,
    send,
  };
}

/**
 * A phone that slept or a network that came back: check the socket at once when the page is in
 * front.
 */
function wakeWithThePage(hub: Hub): void {
  const wake = (): void => {
    if (document.visibilityState === "visible") hub.wake();
  };
  const events: [EventTarget, string][] = [
    [document, "visibilitychange"],
    [window, "online"],
    [window, "pageshow"],
  ];
  onMounted(() => events.forEach(([target, name]) => target.addEventListener(name, wake)));
  onBeforeUnmount(() => events.forEach(([target, name]) => target.removeEventListener(name, wake)));
}
