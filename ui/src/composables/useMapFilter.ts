// What the map's Layers box lets through: the radios (and the Internet) the stations were heard on and
// the kinds, per browser. What is switched OFF is kept (`map.hidden`, a list), so that a radio added
// later is on. `filtered` is true while any tick is off.
import { computed, effectScope, ref, watch, type ComputedRef, type EffectScope, type Ref } from "vue";
import { useRadios } from "@/composables/useRadios";
import { KINDS, type Kind } from "@/lib/layers/kinds";
import { INTERNET, shown, type Hidden } from "@/lib/layers/stationfilter";
import { readStored, writeStored } from "@/lib/storage";
import type { StationRow } from "@/protocol/protocol";

const KEY = "map.hidden";
const KIND_PREFIX = "kind.";

let scope: EffectScope | null = null;
let off: Ref<string[]> | null = null;

function offList(): Ref<string[]> {
  if (off) return off;
  scope = effectScope(true);
  off =
    scope.run(() => {
      const list = ref<string[]>((readStored(KEY) ?? "").split(",").filter((id) => id !== ""));
      watch(list, (now) => writeStored(KEY, now.join(",")), { deep: true });
      return list;
    }) ?? null;
  if (!off) throw new Error("the map's filter was not made");
  return off;
}

/** Forget the ticks so that they are read from storage again (for the tests). */
export function forgetMapFilter(): void {
  scope?.stop();
  scope = null;
  off = null;
}

export interface MapFilter {
  /** the radios that have a tick, in the box's order */
  radios: ComputedRef<{ id: string; name: string }[]>;
  kinds: readonly Kind[];
  sourceOn: (id: string) => boolean;
  kindOn: (kind: Kind) => boolean;
  setSource: (id: string, on: boolean) => void;
  setKind: (kind: Kind, on: boolean) => void;
  /** some tick is off */
  filtered: ComputedRef<boolean>;
  show: (row: StationRow) => boolean;
  /** changes with every tick */
  key: ComputedRef<string>;
}

export function useMapFilter(): MapFilter {
  const list = offList();
  const radios = useRadios();
  const rows = computed(() =>
    radios.all.value.filter((radio) => !radio.removed).map((radio) => ({ id: String(radio.id), name: radio.name })),
  );
  const ticks = computed(() => new Set([...rows.value.map((r) => r.id), INTERNET]));
  const hidden = computed<Hidden>(() => ({
    sources: new Set(list.value.filter((id) => !id.startsWith(KIND_PREFIX))),
    kinds: new Set(
      list.value.filter((id) => id.startsWith(KIND_PREFIX)).map((id) => id.slice(KIND_PREFIX.length) as Kind),
    ),
  }));
  const set = (id: string, on: boolean): void => {
    const rest = list.value.filter((one) => one !== id);
    list.value = on ? rest : [...rest, id];
  };
  return {
    radios: rows,
    kinds: KINDS,
    sourceOn: (id) => !list.value.includes(id),
    kindOn: (kind) => !list.value.includes(KIND_PREFIX + kind),
    setSource: set,
    setKind: (kind, on) => set(KIND_PREFIX + kind, on),
    filtered: computed(
      () => hidden.value.kinds.size > 0 || [...hidden.value.sources].some((id) => ticks.value.has(id)),
    ),
    key: computed(() => list.value.join(",") + "|" + rows.value.map((r) => r.id).join(",")),
    show: (row) => shown(row, hidden.value, ticks.value),
  };
}
