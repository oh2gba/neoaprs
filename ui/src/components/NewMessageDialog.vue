<script setup lang="ts">
// New conversation, the dialog of the + of Messages, in the frame of Plan a test: the call and,
// where more than one radio sends, the radio. For a station a radio heard the radio is the one its
// row says messages go on; for a call never heard it is to be chosen. Write opens the conversation,
// and stores the radio for the call (`station_radio`) only for a call never heard or a radio other
// than the row's, so that otherwise the daemon's rule goes on deciding. Write is on while the call is
// one the daemon takes and not ours, and a radio is chosen; a pick for a call is forgotten when it changes. Cancel, the cross, Esc and a press
// beside it close it.
import { computed, ref, useId } from "vue";
import IconButton from "@/components/IconButton.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { useRadios } from "@/composables/useRadios";
import { useViewport } from "@/composables/useViewport";
import { t } from "@/i18n";
import { boardKind } from "@/lib/bulletins";
import { normalizeCall, validName } from "@/lib/calls";
import { isAlias } from "@/lib/chain";
import { openTip } from "@/lib/infotip";
import { internetCarries, isGateway, isInternetService } from "@/lib/messages";
import type { RadioId } from "@/lib/radios";

const props = defineProps<{
  /** our own call, which no conversation is with */
  ours: string | null;
  /** the button that opened the dialog, which gets the focus back */
  opener: HTMLElement | null;
}>();
const emit = defineEmits<{ write: [call: string]; close: [] }>();

const { stations, callRoutes, igate, send } = useDaemonContext();
const radios = useRadios();
const { size } = useViewport();

const typed = ref("");
const call = computed(() => normalizeCall(typed.value));
/** Whether the typed call is one a message may go to: a station's name, not our own call, not a
 * name of the board (BLN1, QST) or of a path (WIDE1-1). */
const writable = computed(
  () =>
    validName(call.value) &&
    call.value !== normalizeCall(props.ours ?? "") &&
    boardKind(call.value) === null &&
    !isAlias(call.value),
);
const invalid = computed(() => typed.value.trim() !== "" && !writable.value);

const row = computed(() => stations.value.get(call.value) ?? null);
const heard = computed(() => row.value !== null && Object.keys(row.value.heard).length > 0);
const senders = radios.senders;
/** The radio cannot be chosen here: the Internet connection or the email radio carries the call. */
const internet = computed(() => isInternetService(call.value) && internetCarries(igate.value));
const fixed = computed(() => internet.value || isGateway(call.value));
const offered = (id: RadioId | null | undefined): RadioId | null =>
  id != null && senders.value.some((radio) => radio.id === id) ? id : null;
/** The radio the daemon would take: the row's for a station heard, the one kept for a call never heard. */
const ruled = computed<RadioId | null>(() => {
  if (senders.value.length === 1) return senders.value[0]?.id ?? null;
  if (isGateway(call.value)) return radios.email.value?.id ?? null;
  if (heard.value) return offered(row.value?.radio_choice ?? row.value?.radio_now);
  return offered(callRoutes.value.get(call.value)?.radio_choice);
});
/** The radio picked in the list and the call it was picked for; a pick made before a call was typed
 * holds for the call typed after it, one made for a call is forgotten when the call changes. */
const picked = ref<{ radio: RadioId | null; call: string } | null>(null);
const pickHolds = computed(() =>
  picked.value !== null && (picked.value.call === "" || picked.value.call === call.value) ? picked.value : null,
);
const radio = computed(() => (fixed.value ? null : pickHolds.value === null ? ruled.value : pickHolds.value.radio));
/** What the list shows: the radio chosen, or the one the email gateway goes by. */
const shownRadio = computed(() => (isGateway(call.value) ? ruled.value : radio.value));
const listed = computed(() => senders.value.length > 1);
const ready = computed(() => writable.value && (!listed.value || fixed.value || radio.value !== null));

function pick(event: Event): void {
  const value = (event.target as HTMLSelectElement).value;
  picked.value = { radio: value === "" ? null : Number(value), call: call.value };
}

function write(): void {
  if (!ready.value) return;
  const chosen = offered(radio.value);
  if (listed.value && chosen !== null && (!heard.value || chosen !== ruled.value))
    send({ cmd: "station_radio", call: call.value, radio: chosen });
  emit("write", call.value);
}

const titleId = useId();
const dialog = ref<HTMLElement | null>(null);
const keys = useDialogFocus(dialog, () => emit("close"), {
  first: () => dialog.value?.querySelector<HTMLElement>("#msg-new-call") ?? null,
  back: () => props.opener,
});
openTip.value = null;

/** A press on the dimmed page beside the dialog closes it; no press inside goes further. */
function press(event: PointerEvent): void {
  event.stopPropagation();
  if (event.target === event.currentTarget) emit("close");
}
</script>

<template>
  <div
    class="skeddialog-backdrop"
    :class="`size-${size}`"
    title=""
    @pointerdown="press"
    @focusin.stop
    @keydown="keys.onKey"
  >
    <section
      ref="dialog"
      class="skeddialog newmsg"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      tabindex="-1"
    >
      <header class="updatedialog-head">
        <h2 :id="titleId" class="logsdialog-title">{{ t("messages.new_label") }}</h2>
        <IconButton kind="close" :label="t('settings.explain.close')" title="" @click="emit('close')" />
      </header>
      <form class="newmsg-form" :aria-labelledby="titleId" @submit.prevent="write">
        <div class="field" :class="{ invalid }">
          <label for="msg-new-call">{{ t("messages.new_call") }}</label>
          <div class="field-control">
            <input
              id="msg-new-call"
              v-model="typed"
              class="input"
              :class="{ invalid }"
              :aria-invalid="invalid"
              type="text"
              autocomplete="off"
              spellcheck="false"
            />
          </div>
        </div>
        <div v-if="listed" class="field" :class="{ disabled: fixed }">
          <label for="msg-new-radio">{{ t("messages.new_radio") }}</label>
          <div class="field-control">
            <select
              id="msg-new-radio"
              class="input"
              :value="internet ? 'internet' : shownRadio === null ? '' : String(shownRadio)"
              :disabled="fixed"
              @change="pick"
            >
              <option v-if="internet" value="internet">{{ t("channel.is") }}</option>
              <option v-else value="" disabled>{{ t("messages.new_radio_none") }}</option>
              <option v-for="r in senders" :key="r.id" :value="String(r.id)">{{ r.name }}</option>
            </select>
          </div>
        </div>
        <footer class="logsdialog-foot">
          <button type="submit" class="btn primary" :disabled="!ready">{{ t("messages.service_write") }}</button>
          <button type="button" class="btn" @click="emit('close')">{{ t("messages.new_cancel") }}</button>
        </footer>
      </form>
    </section>
  </div>
</template>
