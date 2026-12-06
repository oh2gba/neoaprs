// The base map's look, one of lib/maplooks.ts, kept per browser (`map.look`); one choice for the page.
import { effectScope, type EffectScope, type Ref } from "vue";
import { usePersisted } from "@/composables/usePersisted";
import { LOOKS, type LookName } from "@/lib/maplooks";

let scope: EffectScope | null = null;
let look: Ref<LookName> | null = null;

export function useMapLook(): Ref<LookName> {
  if (look) return look;
  scope = effectScope(true);
  look = scope.run(() => usePersisted<LookName>("map.look", "standard", LOOKS)) ?? null;
  if (!look) throw new Error("the map's look was not made");
  return look;
}

/** Forget the choice so that it is read from storage again (for the tests). */
export function forgetMapLook(): void {
  scope?.stop();
  scope = null;
  look = null;
}
