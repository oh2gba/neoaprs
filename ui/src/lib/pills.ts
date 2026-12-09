// The marks at the top right of the header, before the message count. Each has a short hover title
// and the place where it is set; Update opens the update window. They stand in one order, whatever their states: Update, Daemon
// (browser only), radios, Beacon off, GPS, Internet, Map. On a narrow screen the header hides the
// ones that do not fit (`foldAway`). The RX only switch after the count is lib/rxswitch.ts. They
// are plain functions of the settings, the radios and the states the daemon has reported. A radio
// whose frequency is chosen here (lib/dial.ts) has a frequency part on its mark and opens a menu.
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import type { Params } from "@/i18n/message";
import { beaconOff } from "@/lib/beaconoff";
import { mhzText, radioMenu, type RadioDial } from "@/lib/dial";
import { isMoving } from "@/lib/gpsstatus";
import { silentText } from "@/lib/format";
import type { Connection } from "@/lib/hub";
import { enabledRadios, problemText, type PageRadio, type RadioId } from "@/lib/radios";
import { enableId } from "@/lib/settingsradio";
import type { GpsState, IgateState, MapState, RadioRow, FrequencyRow, UpdateInfo } from "@/protocol/protocol";
import type { TagTone } from "@/components/TagMark.vue";

/** A tab a mark leads to: Settings (Radio, Internet) or My station (beacon, GPS). */
export type SettingTarget = "settings" | "beacon";
/** Where a mark leads: a tab, or the update window (the Update mark). */
export type PillTarget = SettingTarget | "update";

export interface HeaderPill {
  id: "update" | "daemon" | "radio" | `radio-${RadioId}` | "radios" | "beacon_off" | "internet" | "gps" | "map";
  text: MessageId;
  textValues?: Params;
  /** The whole sentence a screen reader says where the text is cut short, with the text's values. */
  label?: MessageId;
  title: MessageId;
  /** Values for the title text (the newer version). */
  titleValues?: Params;
  tone: TagTone;
  /** Where a click leads; null for a mark that only informs (the Daemon mark). */
  target: PillTarget | null;
  /**
   * Id of the control the mark leads to; its group is brought into view and flashed
   * (lib/attention.ts).
   */
  focus: string;
  /** The radios of the mark's menu (DialMenu); none for a mark without a menu. */
  dials?: readonly RadioDial[];
  /** The frequency part of a radio's mark: in every state, in the room of "000.000"; muted while stale. */
  freq?: FreqPart;
}

/** A radio's frequency on its mark: to the kHz, to the 10 kHz in the narrowest form, "" while unknown. */
interface FreqPart {
  text: string;
  tiny: string;
  muted: boolean;
  /** The mark's whole name for a reader: "{radio} {freq}" and the mode as the radio reports it. */
  label: string;
}

/**
 * What the page knows of the link to the daemon and the radios: the socket, the radios (useRadios
 * `all`), whether the daemon has reported them (`told`; a station with no radio has none to wait
 * for), the time now, and whether this is the desktop app (no Daemon mark).
 */
export interface Link {
  connection: Connection;
  now: number;
  inApp: boolean;
  radios: readonly PageRadio[];
  told: boolean;
  /** The suggested frequencies a radio's menu offers when its modem has none. */
  frequencies?: readonly FrequencyRow[];
  /** RX only: nothing is sent, so a menu's Beacon now and Send status now are off. */
  receiveOnly?: boolean;
}

/**
 * Daemon mark words per socket state; a radio's mark says the same while the socket is not open.
 */
export const DAEMON_STATES = {
  open: { text: "pill.daemon", title: "pill.daemon_title", tone: "ok" },
  connecting: { text: "pill.daemon_connecting", title: "pill.daemon_connecting_title", tone: "warn" },
  closed: { text: "pill.daemon_offline", title: "pill.daemon_offline_title", tone: "bad" },
} as const;

/** The Daemon mark: the state of the page's socket. */
function daemonPill(connection: Connection): HeaderPill {
  return { id: "daemon", ...DAEMON_STATES[connection], target: null, focus: "" };
}

/**
 * A radio's line as a mark shows it: state, Dummy or not, silence time, reason; null while unknown.
 */
interface Line {
  state: RadioRow["state"];
  dummy: boolean;
  since: string | null;
  why: string;
  /** The line is open and the radio carries a problem (a deaf modem, a board sending text lines). */
  trouble: boolean;
}

/** The line is open and nothing is wrong with the radio. */
const up = (line: Line | null): boolean => line?.state === "connected" && !line.trouble;

/**
 * Why a radio is not connected: its coded problem (lib/radios.ts `problemText`), searching while
 * its line opens, else its state. Never the daemon's own text, which names ports and devices.
 */
function whyOf(state: RadioRow["state"], radio: PageRadio | undefined, radios: readonly PageRadio[] = []): string {
  const problem = radio?.problem ?? null;
  if (state === "connecting" && (problem === null || problem.code === "radio.not_connected"))
    return t("settings.tnc.searching");
  return problem === null
    ? t(`settings.tnc.state.${state}`)
    : problemText(problem, t, { byId: (id) => radios.find((one) => one.id === id) });
}

/** The line of a radio from its row of the topic `radios`. */
function lineOfRow(radio: PageRadio, radios: readonly PageRadio[]): Line {
  const since = radio.problem?.code === "radio.silent" ? String(radio.problem.params["since"] ?? "") : "";
  return {
    state: radio.state,
    dummy: radio.dummy,
    since: since === "" ? null : since,
    why: whyOf(radio.state, radio, radios),
    trouble: radio.state === "connected" && !radio.dummy && radio.problem !== null,
  };
}

/**
 * The line of a radio from its row; unknown (waiting) while the socket is not open, and for no
 * radio.
 */
function lineOf(link: Link, radio: PageRadio | undefined): Line | null {
  return link.connection !== "open" || radio === undefined ? null : lineOfRow(radio, link.radios);
}

/**
 * The control a radio's mark leads to in its Settings → Radio box: its Enable, or Add radio when
 * none.
 */
export function radioFocus(radio: Pick<PageRadio, "id"> | undefined): string {
  return radio === undefined ? "set-radio-add" : enableId(radio);
}

/** The title "{why}. Settings → Radio"; the reason has no stop of its own. */
const whyTitle = (text: string) =>
  ({ title: "pill.radio_why_title", titleValues: { why: text.replace(/[.…。]+$/u, "") } }) as const;

/** The menu entry of a radio that is on, while the page is connected. */
const dialOf = (link: Link, radio: PageRadio | undefined): RadioDial | null =>
  radio === undefined || link.connection !== "open"
    ? null
    : radioMenu(radio, link.frequencies ?? [], link.receiveOnly === true);

/** A mark with a radio's frequency part and menu; a mode that warns gives an ok mark the warn tone. */
function withDial(mark: HeaderPill, dial: RadioDial | null): HeaderPill {
  if (dial === null) return mark;
  if (!dial.tunes) return { ...mark, dials: [dial] };
  const freq = dial.hz === null ? "" : mhzText(dial.hz);
  const said = [t(mark.text, mark.textValues), freq].filter((part) => part !== "").join(" ");
  const label = dial.mode === "" ? said : `${said} ${dial.mode}`;
  const warns = dial.warns && (mark.tone === "ok" || mark.tone === "dummy");
  return {
    ...mark,
    ...(warns ? { tone: "warn" as const } : {}),
    dials: [dial],
    freq: { text: freq, tiny: dial.hz === null ? "" : mhzText(dial.hz, 2), muted: dial.muted, label },
  };
}

/** The words of a mark that names its radio; `name` also fills the shared words ("{name}: not connected"). */
const named = (text: MessageId, name: string) => ({ text, textValues: { radio: name, name } }) as const;

/**
 * The mark of a radio in the state of its line, under its name; `name` is null only while the page
 * knows of no radio yet.
 */
function radioPill(
  link: Link,
  line: Line | null,
  id: HeaderPill["id"],
  focus: string,
  name: string | null,
): HeaderPill {
  const base = { id, target: "settings", focus } as const;
  if (line === null || name === null) {
    // socket away: use the Daemon mark's words
    const title =
      link.connection === "open"
        ? whyTitle(t("pill.radio_waiting_why"))
        : { title: DAEMON_STATES[link.connection].title };
    const text = name === null ? ({ text: "pill.radio_waiting" } as const) : named("pill.radio_named_waiting", name);
    return { ...base, ...text, tone: "warn", ...title };
  }
  if (line.state === "connected" && !line.trouble) {
    if (line.dummy)
      return { ...base, ...named("pill.radio_named", name), title: "pill.radio_dummy_title", tone: "dummy" };
    return {
      ...base,
      ...named("pill.radio_named", name),
      tone: "ok",
      ...whyTitle(t("radio.line", { name, line: t("settings.tnc.state.connected") })),
    };
  }
  if (line.state === "silent")
    return {
      ...base,
      ...named("pill.radio_named_silent", name),
      tone: "warn",
      ...whyTitle(silentText(line.since, link.now)),
    };
  if (line.state === "connecting")
    return { ...base, ...named("pill.radio_named_searching", name), tone: "warn", ...whyTitle(line.why) };
  return { ...base, ...named("radio.not_connected", name), tone: "warn", ...whyTitle(line.why) };
}

/**
 * The one mark for three or more radios: "Radios" while all are connected (dashed when all are
 * Dummies), else the radio in trouble ("20 m: not connected") or the count ("Radios: 2 offline",
 * its label "Radios: 2 not connected"). Its title lists each radio's state; it leads to the first
 * radio in trouble, else the first box.
 */
function radiosPill(link: Link, on: readonly PageRadio[], first: PageRadio | undefined): HeaderPill {
  const dials = on.map((radio) => dialOf(link, radio)).filter((dial): dial is RadioDial => dial !== null);
  const mark = radiosMark(link, on, first);
  return dials.length === 0 ? mark : { ...mark, dials };
}

/** A radio's mode that warns, as the Radios mark says it ("20 m: USB"). */
const warning = (radio: PageRadio, link: Link): string | null => {
  const dial = dialOf(link, radio);
  return dial !== null && dial.warns && dial.mode !== "" ? dial.mode : null;
};

function radiosMark(link: Link, on: readonly PageRadio[], first: PageRadio | undefined): HeaderPill {
  const lines = on.map((radio) => ({ radio, line: lineOf(link, radio) }));
  const said = lines.map(({ radio, line }) => {
    const mode = warning(radio, link);
    if (up(line) && mode !== null) return t("pill.radio_named_mode", { radio: radio.name, mode });
    if (up(line)) return t("radio.line", { name: radio.name, line: t("settings.tnc.state.connected") });
    // the words its own mark would use: "Portable: searching…"
    const mark = radioPill(link, line, "radios", "", radio.name);
    return t(mark.text, mark.textValues);
  });
  const title = whyTitle(said.reduce((all, one) => t("channel.title_join", { first: all, second: one })));
  const trouble = lines.filter(({ radio, line }) => !up(line) || warning(radio, link) !== null);
  const base = { id: "radios", target: "settings" } as const;
  if (link.connection !== "open")
    return {
      ...base,
      text: "pill.radios_waiting",
      tone: "warn",
      title: DAEMON_STATES[link.connection].title,
      focus: radioFocus(first),
    };
  const [one] = trouble;
  if (one === undefined)
    return {
      ...base,
      text: "pill.radios",
      tone: on.every((radio) => radio.dummy) ? "dummy" : "ok",
      ...title,
      focus: radioFocus(first),
    };
  const mode = warning(one.radio, link);
  if (trouble.length === 1 && up(one.line) && mode !== null)
    return {
      ...base,
      text: "pill.radio_named_mode",
      textValues: { radio: one.radio.name, mode },
      tone: "warn",
      ...title,
      focus: radioFocus(one.radio),
    };
  if (trouble.length === 1)
    return { ...radioPill(link, one.line, "radios", radioFocus(one.radio), one.radio.name), ...title };
  return {
    ...base,
    text: "pill.radios_trouble_short",
    textValues: { n: trouble.length },
    label: "pill.radios_trouble",
    tone: "warn",
    ...title,
    focus: radioFocus(one.radio),
  };
}

/**
 * The radio marks: one or two radios give a mark each with its name; three or more give one Radios
 * mark. None when the daemon has reported that the station has no radio.
 */
function radioPills(link: Link): HeaderPill[] {
  const radios = link.radios;
  if (link.told && radios.length === 0) return [];
  const on = enabledRadios(radios);
  if (on.length >= 3)
    return [
      radiosPill(
        link,
        on,
        radios.find((radio) => !radio.removed),
      ),
    ];
  if (on.length === 2)
    return on.map((radio) =>
      withDial(
        radioPill(link, lineOf(link, radio), `radio-${radio.id}`, radioFocus(radio), radio.name),
        dialOf(link, radio),
      ),
    );
  const one = on[0] ?? radios[0];
  return [withDial(radioPill(link, lineOf(link, one), "radio", radioFocus(one), one?.name ?? null), dialOf(link, one))];
}

/** The Update mark, while a newer version is known. */
const updatePill = (update: UpdateInfo): HeaderPill => ({
  id: "update",
  text: "pill.update",
  title: "pill.update_title",
  titleValues: { version: update.version },
  tone: "accent",
  target: "update",
  focus: "",
});

/** Beacon off while the beacon is, whatever RX only is. */
function beaconPill(values: Readonly<Record<string, string>>): HeaderPill | null {
  if (!beaconOff(values)) return null;
  return {
    id: "beacon_off",
    text: "pill.beacon_off",
    title: "pill.beacon_off_title",
    tone: "neutral",
    target: "beacon",
    focus: "set-beacon-interval_min",
  };
}

/** GPS, only when a GPS is the position source: ok with a fix, warn without. */
function gpsPill(values: Readonly<Record<string, string>>, gps: GpsState | null): HeaderPill | null {
  if (!(gps === null ? isMoving(values) : gps.mobile)) return null;
  const fix = gps?.state === "fix";
  return {
    id: "gps",
    text: "pill.gps",
    title: fix ? "pill.gps_fix_title" : "pill.gps_nofix_title",
    tone: fix ? "ok" : "warn",
    target: "beacon",
    focus: "set-gps-source",
  };
}

/**
 * Internet, while APRS-IS is logged in to; its title says which of the two ticks it serves, and a
 * login that may not send what the radios hear is a warning.
 */
function internetPill(igate: IgateState | null): HeaderPill | null {
  const up =
    igate !== null &&
    (igate.enabled || igate.gate) &&
    (igate.state === "connected" || igate.state === "listening" || igate.state === "unverified");
  if (!up) return null;
  const refused = igate.gate && igate.state === "unverified";
  return {
    id: "internet",
    text: "pill.internet",
    title: refused
      ? "pill.internet_refused_title"
      : igate.gate
        ? igate.enabled
          ? "pill.internet_both_title"
          : "pill.internet_gate_title"
        : "pill.internet_title",
    tone: refused ? "warn" : "info",
    target: "settings",
    focus: igate.enabled ? "set-igate-enabled" : "set-igate-gate",
  };
}

/**
 * The Map mark while the detailed map downloads (Settings → Map or after the setup): percent when
 * known.
 */
function mapPill(map: MapState | null): HeaderPill | null {
  if (map === null || map.state !== "downloading") return null;
  const base = {
    id: "map",
    title: "pill.map_title",
    tone: "info",
    target: "settings",
    focus: "set-map-fetch",
  } as const;
  return map.percent === null
    ? { ...base, text: "pill.map_working" }
    : { ...base, text: "pill.map", textValues: { percent: map.percent } };
}

/**
 * The marks for these settings (key to text) and states, null until the daemon has reported. `link`
 * is the page's standing to daemon and radios (null: no Daemon or Radio mark).
 */
export function headerPills(
  values: Readonly<Record<string, string>>,
  gps: GpsState | null,
  igate: IgateState | null,
  update: UpdateInfo | null = null,
  link: Link | null = null,
  map: MapState | null = null,
): HeaderPill[] {
  const linked = link === null ? [] : [...(link.inApp ? [] : [daemonPill(link.connection)]), ...radioPills(link)];
  const marks = [
    update === null ? null : updatePill(update),
    ...linked,
    beaconPill(values),
    gpsPill(values, gps),
    internetPill(igate),
    mapPill(map),
  ];
  return marks.filter((mark): mark is HeaderPill => mark !== null);
}

const TROUBLE: ReadonlySet<TagTone> = new Set(["warn", "bad"]);

/**
 * How long a mark stays on a narrow screen: the connected Daemon mark goes first, a mark in trouble
 * late, and a mark that chooses a frequency last (it is the one place where it is chosen).
 */
const keep = (mark: Pick<HeaderPill, "id" | "tone" | "dials">): number =>
  (mark.dials?.length ?? 0) > 0 ? 3 : mark.id === "daemon" && mark.tone === "ok" ? 0 : TROUBLE.has(mark.tone) ? 2 : 1;

/** What a narrow row draws: the marks it hides, and the form of each other mark (0 the full one). */
export interface Folded {
  hidden: Set<HeaderPill["id"]>;
  forms: Map<HeaderPill["id"], number>;
}

/**
 * How the marks fit in `room` px (`widths`: each mark's width in each of its forms, the full one
 * first; `gap` between two): the marks with several forms (a radio's mark with its frequency) are
 * shortened first, the rightmost first and a step at a time; then marks are hidden, the connected
 * Daemon mark first, the marks in trouble late and a mark with a menu of frequencies last, among
 * equals the last in the row first; then a shortened mark takes back the longest form that fits.
 * One mark always stays; it is shortened if it is still too wide.
 */
export function foldAway(
  marks: readonly Pick<HeaderPill, "id" | "tone" | "dials">[],
  widths: readonly (readonly number[])[],
  room: number,
  gap: number,
): Folded {
  const row = new Row(widths, gap);
  row.shorten(room);
  const order = marks.map((mark, at) => ({ mark, at })).sort((a, b) => keep(a.mark) - keep(b.mark) || b.at - a.at);
  for (const { at } of order.slice(0, -1)) {
    if (row.used() <= room) break;
    row.shown[at] = false;
  }
  row.lengthen(room);
  return {
    hidden: new Set(marks.filter((_, at) => !row.shown[at]).map((mark) => mark.id)),
    forms: new Map(marks.map((mark, at) => [mark.id, row.forms[at] ?? 0])),
  };
}

/** The marks of a row as foldAway draws them: each one's form and whether it is shown. */
class Row {
  readonly forms: number[];
  readonly shown: boolean[];

  constructor(
    private readonly widths: readonly (readonly number[])[],
    private readonly gap: number,
  ) {
    this.forms = widths.map(() => 0);
    this.shown = widths.map(() => true);
  }

  private width(at: number): number {
    return this.widths[at]?.[this.forms[at] ?? 0] ?? 0;
  }

  used(): number {
    const drawn = this.widths.map((_, at) => at).filter((at) => this.shown[at]);
    return drawn.reduce((sum, at) => sum + this.width(at), 0) + this.gap * Math.max(0, drawn.length - 1);
  }

  /** Shorten the marks with several forms a step at a time, the rightmost first, until the row fits. */
  shorten(room: number): void {
    const steps = Math.max(0, ...this.widths.map((one) => one.length - 1));
    for (let step = 1; step <= steps && this.used() > room; step++)
      for (let at = this.widths.length - 1; at >= 0 && this.used() > room; at--)
        if ((this.widths[at]?.length ?? 1) > step) this.forms[at] = step;
  }

  /** Give each shown mark back the longest form that still fits, the leftmost first. */
  lengthen(room: number): void {
    for (let at = 0; at < this.widths.length; at++)
      while (this.shown[at] && (this.forms[at] ?? 0) > 0) {
        this.forms[at] = (this.forms[at] ?? 0) - 1;
        if (this.used() <= room) continue;
        this.forms[at] = (this.forms[at] ?? 0) + 1;
        break;
      }
  }
}
