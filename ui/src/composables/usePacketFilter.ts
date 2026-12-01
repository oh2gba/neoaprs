// The packets filter text and Show raw, one for the page so that the Packets tab and card show the
// same list; Show raw is remembered on this device.
import { effectScope, ref, type Ref, type WritableComputedRef } from "vue";
import { usePersistedFlag } from "@/composables/usePersisted";

const filter = ref("");
let raw: WritableComputedRef<boolean> | null = null;

export const usePacketFilter = (): Ref<string> => filter;

export function usePacketsRaw(): WritableComputedRef<boolean> {
  // made outside the first component's scope, which would stop its storing when it unmounts
  raw ??= effectScope(true).run(() => usePersistedFlag("packetsraw", ["raw", "parts"], false)) ?? null;
  if (raw === null) throw new Error("the scope did not run");
  return raw;
}
