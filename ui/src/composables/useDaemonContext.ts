// What the panes of the page share, provided once by App.vue (useAppShell) and injected where
// needed: the daemon's state and `send`, the clock, settings, the first-run guide, the panel, the
// operator's choices per station, what the page knows of the heard stations, and this browser's
// alert. A pane takes page-wide state from here and its own rows as props.
import type { ChatModel } from "@/composables/useChat";
import type { NeoModel } from "@/composables/useNeo";
import { inject, provide, type InjectionKey, type Ref } from "vue";
import type { RigTestAnswer, Toast } from "@/composables/useDaemon";
import type { BrowserAlerts } from "@/composables/useBrowserAlerts";
import type { FindRadio } from "@/composables/useFindRadio";
import type { IgateLook } from "@/composables/useIgateLook";
import type { LayerTraffic } from "@/composables/useLayerThings";
import type { Panel } from "@/composables/usePanel";
import type { RadioAsks } from "@/composables/useRadioAsks";
import type { SatelliteLayer } from "@/composables/useSatellites";
import type { ScopeLooks } from "@/composables/useScopeLooks";
import type { Settings } from "@/composables/useSettings";
import type { SetupGuide } from "@/composables/useSetupGuide";
import type { StationKeys } from "@/composables/useStationKeys";
import type { StationPrefs } from "@/composables/useStationPrefs";
import type { Aging } from "@/lib/aging";
import type { Home } from "@/lib/mapview";
import type { RadioId } from "@/lib/radios";
import type { Connection } from "@/lib/hub";
import type { ScopeMemory } from "@/lib/scopememory";
import type {
  AlertResultMessage,
  DoctorResultMessage,
  Command,
  CallRoute,
  ConfigValues,
  DigiLogRow,
  GeneralState,
  GpsState,
  InstallInfo,
  IgateSentLine,
  IgateState,
  PskReporterState,
  MapState,
  PacketHistoryMessage,
  PacketStatsMessage,
  PacketRow,
  PortsMessage,
  PositionHistoryMessage,
  QruState,
  RadioAddedMessage,
  RadioRow,
  ReleaseNotesMessage,
  RigModelsMessage,
  FrequenciesState,
  ChatFreshMessage,
  NeoState,
  ChatLineRow,
  ChatState,
  SkedsState,
  SignalSeriesMessage,
  SpeedSeriesMessage,
  StationTrafficMessage,
  StationRow,
  StatusMessage,
  UpdateResultMessage,
  UpdateState,
  WeatherSeriesMessage,
} from "@/protocol/protocol";

type Read<T> = Readonly<Ref<T>>;

export interface DaemonContext {
  send: (command: Command) => boolean;
  config: Read<ConfigValues | null>;
  status: Read<StatusMessage | null>;
  radios: Read<ReadonlyMap<string, RadioRow> | null>;
  radioAdded: Read<RadioAddedMessage | null>;
  scopeOf: (radio: RadioId) => ScopeMemory;
  scope: ScopeLooks;
  level: RadioAsks;
  radioLevels: Read<ReadonlyMap<RadioId, number | null>>;
  /** The radio models of the carried rigctld (`rig_models`), null until asked and answered. */
  rigModels: Read<RigModelsMessage | null>;
  /** The latest answer of each radio's control to Test, with when it came (the page's clock). */
  rigTests: Read<ReadonlyMap<RadioId, RigTestAnswer>>;
  traffic: LayerTraffic;
  satellites: SatelliteLayer;
  gps: Read<GpsState | null>;
  igate: Read<IgateState | null>;
  /** What each Mercury radio's reports to PSK Reporter are doing. */
  pskReporter: Read<PskReporterState | null>;
  /** The lines put on APRS-IS, oldest first, while the page looks (`igate`'s box is open). */
  igateSent: Read<readonly IgateSentLine[]>;
  igateLook: IgateLook;
  qru: Read<QruState | null>;
  general: Read<GeneralState | null>;
  frequencies: Read<FrequenciesState | null>;
  chatState: Read<ChatState | null>;
  skeds: Read<SkedsState | null>;
  chatLines: Read<ReadonlyMap<string, ChatLineRow> | null>;
  chatFresh: Read<ChatFreshMessage | null>;
  /** What the station repeated or passed lately (topic `digi_log`), by running number as text. */
  digiLog: Read<ReadonlyMap<string, DigiLogRow> | null>;
  /** Sked, the Internet chat, held by the shell so that a line being written survives a change of tab. */
  chat: ChatModel;
  neoState: Read<NeoState | null>;
  /** Neo, the help and feedback conversation, held by the shell as Sked is. */
  neo: NeoModel;
  /** Open Neo's conversation in Messages (the top bar's Feedback and Help). */
  openNeo: () => void;
  map: Read<MapState | null>;
  selfUpdate: Read<UpdateState | null>;
  ports: Read<PortsMessage | null>;
  portsByRadio: Read<ReadonlyMap<number, PortsMessage>>;
  findRadio: FindRadio;
  alertResult: Read<AlertResultMessage | null>;
  doctorResult: Read<DoctorResultMessage | null>;
  updateResult: Read<UpdateResultMessage | null>;
  releaseNotes: Read<ReleaseNotesMessage | null>;
  lastError: Read<Toast | null>;
  connection: Read<Connection>;
  version: Read<string>;
  install: Read<InstallInfo | null>;
  /**
   * The page is on the daemon's computer: only then are settings shown that name a program it runs.
   */
  local: Read<boolean>;
  weatherSeries: Read<ReadonlyMap<string, WeatherSeriesMessage>>;
  packetHistory: Read<PacketHistoryMessage | null>;
  packetStats: Read<PacketStatsMessage | null>;
  packetHistoryByCall: Read<ReadonlyMap<string, PacketHistoryMessage>>;
  speedSeriesByCall: Read<ReadonlyMap<string, SpeedSeriesMessage>>;
  signalSeriesByCall: Read<ReadonlyMap<string, SignalSeriesMessage>>;
  stationTrafficByCall: Read<ReadonlyMap<string, StationTrafficMessage>>;
  /** The latest 200 packets (topic `packets`), by id. */
  packets: ReadonlyMap<string, PacketRow>;
  positionHistory: Read<PositionHistoryMessage | null>;
  connected: Read<boolean>;
  receiveOnly: Read<boolean>;
  now: Read<number>;
  dark: Read<boolean>;
  call: Read<string | null>;
  home: Read<Home | null>;
  fallbackPath: Read<string>;
  stations: Read<ReadonlyMap<string, StationRow>>;
  /** How many times the daemon has told the stations whole (the first time, and after each reconnect). */
  stationsTold: Read<number>;
  /** How messages go to each call the stations do not hold (topic `call_routes`), by call. */
  callRoutes: Read<ReadonlyMap<string, CallRoute>>;
  aging: Read<Aging>;
  heardPaths: Read<ReadonlyMap<string, string | null>>;
  heardDirect: Read<ReadonlySet<string>>;
  prefs: StationPrefs;
  keys: StationKeys;
  settings: Settings;
  guide: SetupGuide;
  panel: Panel;
  alerts: BrowserAlerts;
  /**
   * A toast word that is no error ("Sound played"); the result of a button goes there so nothing
   * moves.
   */
  say: (text: string) => void;
}

const KEY: InjectionKey<DaemonContext> = Symbol("daemon");

export function provideDaemon(context: DaemonContext): void {
  provide(KEY, context);
}

/** What the page shares; a pane mounted without it is an error. */
export function useDaemonContext(): DaemonContext {
  const context = inject(KEY, null);
  if (context === null) throw new Error("the page's context is not provided (provideDaemon)");
  return context;
}

export { KEY as DAEMON_KEY };
