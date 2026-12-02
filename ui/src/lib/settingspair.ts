// The setting of a pair of radios, the station's gateway in the Repeating tab (neoaprs/pairsetting.py):
// `pair/<low>/<high>/enabled`, true for the one pair that is the gateway.
import { t } from "@/i18n";
import type { FieldInfo } from "@/lib/settings";

/** Split `pair/1/2/enabled` into radios 1 and 2 and its field; null for other keys or radios not in order. */
export function pairFieldOf(key: string): { low: number; high: number; field: "enabled" } | null {
  const found = /^pair\/([1-9][0-9]*)\/([1-9][0-9]*)\/enabled$/.exec(key);
  if (found === null) return null;
  const [low, high] = [Number(found[1]), Number(found[2])];
  return low < high ? { low, high, field: "enabled" } : null;
}

/** A pair's description: a tickbox (the two lists of the Gateway group set it); undefined for other keys. */
export function pairField(key: string): FieldInfo | undefined {
  if (pairFieldOf(key) === null) return undefined;
  return { label: t("settings.enable.label"), name: t("settings.pair.name"), kind: "bool" };
}
