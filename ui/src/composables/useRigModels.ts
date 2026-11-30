// The radio models of the carried rigctld (Radio control's list, the About group's Hamlib), asked of
// the daemon once per connection by the first part of the page that needs them (`rig_models`): a
// radio's box with Radio control. `ask` false only reads what was told.
import { computed, watch } from "vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import type { RigModelRow } from "@/protocol/protocol";

/** The pages (their contexts) that asked during the connection that is open now. */
const asked = new WeakSet<object>();

export function useRigModels(ask = true) {
  const context = useDaemonContext();
  const { send, connection, rigModels } = context;
  if (ask)
    watch(
      connection,
      (state) => {
        if (state !== "open") return void asked.delete(context);
        if (asked.has(context)) return;
        asked.add(context);
        send({ cmd: "rig_models" });
      },
      { immediate: true },
    );
  /** The models, null until the daemon has answered; empty where no rigctld is carried. */
  const models = computed<readonly RigModelRow[] | null>(() => rigModels.value?.models ?? null);
  return { models, version: computed(() => rigModels.value?.hamlib ?? "") };
}
