// Settings, at the top: the station's two switches of how every page writes what it shows, in rows
// of their own under the language and above the groups (components/SettingsForm.vue), in this order.
import type { FieldSpec } from "@/lib/settings";
import { UTC_KEY } from "@/lib/format";
import { UNITS_KEY } from "@/lib/units";

export const ABOVE_THE_GROUPS: readonly string[] = [UNITS_KEY, UTC_KEY];

export const TOP_SPECS: Record<string, FieldSpec> = {
  [UNITS_KEY]: {
    name: "settings.units.name",
    label: "settings.units.label",
    kind: "bool",
    tip: ["settings.units.tip1", "settings.units.tip2"],
  },
  [UTC_KEY]: {
    name: "settings.utc.name",
    label: "settings.utc.label",
    kind: "bool",
    tip: ["settings.utc.tip1", "settings.utc.tip2"],
  },
};
