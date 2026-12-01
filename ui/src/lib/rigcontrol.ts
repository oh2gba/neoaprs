// A radio's control as its box shows it (components/RadioControlFields.vue): Radio control as one list
// (None, the operator's rigctld or flrig, then the models of the carried rigctld by maker), the CAT
// port's speeds of the model, the mode a frequency choice sets, and the keyings the control adds. `radio/<id>/rig` is written as the
// daemon reads it (neoaprs/rigsetting.py): "" none, `hamlib:<model>`, `rigctld[:HOST:PORT]`,
// `flrig[:HOST:PORT]`. A choice the daemon would refuse is not offered where the page can know it.
import { t } from "@/i18n";
import type { Choice } from "@/lib/settingchoices";
import type { RigModelRow } from "@/protocol/protocol";

/** What answers for the radio: none, a model of the carried rigctld, or a program the operator runs. */
export type RigKind = "" | "hamlib" | "rigctld" | "flrig";
const PROGRAMS = ["rigctld", "flrig"] as const;
const MODEL = "hamlib";

/** The kind of control a `rig` setting names; "" for none and for a text that is none. */
export function rigKind(setting: string): RigKind {
  const kind = (setting.split(":", 1)[0] ?? "").trim().toLowerCase();
  return kind === MODEL || (PROGRAMS as readonly string[]).includes(kind) ? (kind as RigKind) : "";
}

/** The model a `rig` setting names, null for any other control. */
export function rigModel(setting: string): number | null {
  const found = /^\s*hamlib:(\d+)\s*$/i.exec(setting);
  return found === null ? null : Number(found[1]);
}

/** The address after a program's name, "" for the program's own on this computer. */
export function rigAddress(setting: string): string {
  const at = setting.indexOf(":");
  return !(PROGRAMS as readonly string[]).includes(rigKind(setting)) || at < 0 ? "" : setting.slice(at + 1).trim();
}

/** Where a program listens when its address is left empty (neoaprs/mercury.py RIG_ADDRESS). */
const USUAL_PORT = { rigctld: 4532, flrig: 12345 } as const;

/** The address a program is reached at with none typed, "" for a control that is no program. */
export const usualAddress = (kind: RigKind): string =>
  kind === "rigctld" || kind === "flrig" ? `localhost:${USUAL_PORT[kind]}` : "";

/** The setting of a program with the address typed; an empty one, or the usual one, leaves the program's own. */
export const withAddress = (kind: RigKind, address: string): string => {
  const typed = address.trim();
  return typed === "" || typed.toLowerCase() === usualAddress(kind) ? kind : `${kind}:${typed}`;
};

/**
 * Radio control's list: None, rigctld and flrig, then each maker's models under its name, a model not
 * yet tried with those words. `models` is the carried rigctld's (null until asked, empty for an
 * installation without one). The program in force keeps its address as its value.
 */
export function rigChoices(models: readonly RigModelRow[] | null, current: string): Choice[] {
  const kind = rigKind(current);
  const programs = PROGRAMS.map((program) => ({
    value: kind === program ? current : program,
    label: t(`settings.rig.${program}`),
  }));
  const listed = (models ?? []).map((model) => ({
    value: `${MODEL}:${model.id}`,
    label: model.untested ? t("settings.rig.untested", { model: model.model }) : model.model,
    group: model.maker,
  }));
  return [{ value: "", label: t("settings.rig.none") }, ...programs, ...listed];
}

/** The speeds of the model's CAT port, after the default (the model's own), which is the empty value. */
export const speedChoices = (model: RigModelRow | null): Choice[] => [
  { value: "", label: t("settings.default_placeholder") },
  ...(model?.speeds ?? []).map((speed) => ({ value: String(speed), label: String(speed) })),
];

/** The modes a frequency choice may also set (neoaprs/rigsetting.py RIG_MODES), each plain one before its data form. */
const MODES = ["USB", "LSB", "FM"] as const;

/** Mode's list: Leave as it is (the empty value, the default), then each mode and its data form ("USB data"). */
export const modeChoices = (): Choice[] => [
  { value: "", label: t("settings.rig.mode_leave") },
  ...MODES.flatMap((mode) => [
    { value: mode, label: mode },
    { value: `PKT${mode}`, label: t("settings.rig.mode_data", { mode }) },
  ]),
];

/** The radio's control as the keying depends on it: its kind, its CAT port and its model. */
export interface KeyingControl {
  kind: RigKind;
  catPort: string;
  model: RigModelRow | null;
}

/**
 * The keyings the control adds (neoaprs/rigchecks.py): by its own commands where the model can be
 * keyed so (always for a program), and by RTS or DTR of a model's CAT port, RTS not where it is the
 * port's handshake line.
 */
export function controlKeyings(control: KeyingControl | null): Choice[] {
  if (control === null || control.kind === "") return [];
  const own = { value: "rig", label: t("settings.keying.rig") };
  if (control.kind !== MODEL) return [own];
  return [
    ...(control.model?.ptt === false ? [] : [own]),
    ...(control.model?.rts === false ? [] : [{ value: "rig:rts", label: t("settings.keying.rig_rts") }]),
    { value: "rig:dtr", label: t("settings.keying.rig_dtr") },
  ];
}
