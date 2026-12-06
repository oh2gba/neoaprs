// The digipeater field of each radio (`radio/<id>/digipeat`) and what counts as repeating.
import { t } from "@/i18n";
import { lazyText } from "@/lib/lazytext";
import type { FieldSpec } from "@/lib/settings";

/** What a radio's digipeater repeats (`radio/<id>/digipeat`), each with its words. */
const DIGIPEAT_CHOICES: readonly { value: "off" | "fillin" | "wide"; readonly label: string }[] = [
  lazyText({ value: "off" as const }, { label: () => t("settings.digipeater.off") }),
  lazyText({ value: "fillin" as const }, { label: () => t("settings.digipeater.fillin") }),
  lazyText({ value: "wide" as const }, { label: () => t("settings.digipeater.wide") }),
];

/** The field of each radio's digipeater (`radio/<id>/digipeat` takes its words from `digi/enabled`). */
export const DIGIPEAT_SPECS: Record<string, FieldSpec> = {
  "digi/enabled": {
    name: "settings.digipeater.name",
    label: "settings.digipeater.name",
    kind: "choice",
    choices: () => DIGIPEAT_CHOICES,
    tipLabel: "settings.digipeater.tip_label",
    tip: ["settings.digipeater.tip1", "settings.digipeater.tip2"],
    picture: "digipeater",
  },
};

/** Whether a stored `radio/<id>/digipeat` repeats anything (Fill-in or Wide). */
export const digipeats = (value: string | undefined | null): boolean => value === "fillin" || value === "wide";
