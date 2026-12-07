<script setup lang="ts">
// In place of a conversation's line to write (Sked, Neo) while the project's server takes lines only from
// installations its owner approved: Register CALL (`register`) where Send is, or where this installation
// stands as a quiet tag. The three share one cell sized to the longest, the others unseen, so that nothing
// moves as the state changes. While it waits for the owner it asks the daemon every minute
// (`registration_look`), so that an approval brings the line to write back.
import { getCurrentScope, onScopeDispose, watch } from "vue";
import TagMark from "@/components/TagMark.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCommandInFlight, useSocketOpen } from "@/composables/useInFlight";
import { t } from "@/i18n";
import { mayPostAs } from "@/lib/chat";

type RegistrationState = "none" | "asked" | "refused";

const LOOK_EVERY_MS = 60_000;

const props = defineProps<{ state: RegistrationState; label: string }>();
const { call, send } = useDaemonContext();
const socketOpen = useSocketOpen();
const asking = useCommandInFlight("register", () => props.state);

let timer: ReturnType<typeof setInterval> | undefined;
watch(
  () => props.state === "asked" && socketOpen.value,
  (waiting) => {
    clearInterval(timer);
    if (!waiting) return;
    send({ cmd: "registration_look" });
    timer = setInterval(() => void send({ cmd: "registration_look" }), LOOK_EVERY_MS);
  },
  { immediate: true },
);
if (getCurrentScope()) onScopeDispose(() => clearInterval(timer));
</script>

<template>
  <div class="composebar register-line" role="group" :aria-label="label">
    <div class="composebar-foot">
      <span class="register-cell">
        <button
          type="button"
          class="btn primary"
          :class="{ unseen: state !== 'none' }"
          :disabled="state !== 'none' || !socketOpen || asking.busy.value || !mayPostAs(call)"
          @click="asking.run(() => send({ cmd: 'register' }))"
        >
          {{ t("messages.register", { call: call ?? "" }) }}
        </button>
        <TagMark tone="neutral" :class="{ unseen: state !== 'asked' }">{{ t("messages.register_asked") }}</TagMark>
        <TagMark tone="neutral" :class="{ unseen: state !== 'refused' }">{{ t("messages.register_refused") }}</TagMark>
      </span>
    </div>
  </div>
</template>
