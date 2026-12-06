// The packets filter text, Show raw and the columns, one for the page so that the Packets tab and card show
// the same list; Show raw, the hidden columns and the widths set are remembered on this device.
import { effectScope, ref, watch, type Ref, type WritableComputedRef } from "vue";
import { usePersistedFlag } from "@/composables/usePersisted";
import { formatWidths, parseHidden, parseWidths, type ColumnWidths, type PacketColumn } from "@/lib/packetcolumns";
import { readStored, writeStored } from "@/lib/storage";

const filter = ref("");
let raw: WritableComputedRef<boolean> | null = null;

export const usePacketFilter = (): Ref<string> => filter;

export function usePacketsRaw(): WritableComputedRef<boolean> {
  // made outside the first component's scope, which would stop its storing when it unmounts
  raw ??= effectScope(true).run(() => usePersistedFlag("packetsraw", ["raw", "parts"], false)) ?? null;
  if (raw === null) throw new Error("the scope did not run");
  return raw;
}

export interface PacketColumns {
  hidden: Ref<PacketColumn[]>;
  widths: Ref<ColumnWidths>;
}

let columns: PacketColumns | null = null;

export function usePacketColumns(): PacketColumns {
  columns ??=
    effectScope(true).run(() => {
      const hidden = ref(parseHidden(readStored("packetshidden")));
      const widths = ref(parseWidths(readStored("packetswidths")));
      watch(hidden, (now) => writeStored("packetshidden", now.join(",")), { deep: true });
      watch(widths, (now) => writeStored("packetswidths", formatWidths(now)), { deep: true });
      return { hidden, widths };
    }) ?? null;
  if (columns === null) throw new Error("the scope did not run");
  return columns;
}

/** Forget the columns so that they are read from storage again (for the tests). */
export function forgetPacketColumns(): void {
  columns = null;
}
