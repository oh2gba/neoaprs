<script setup lang="ts">
// Plan a test, the dialog of the Skeds tab (opened by its button) over the dimmed
// page, with useDialogFocus keys: Day (the next 30 days), time From and To in half hours (on the
// station's clock, its zone in the label; a To not after From is the next day), Frequency (DialSelect and DialNumber: a suggested dial, or Other and the number
// alone) and a one-line Note with a counter. The values and the post in flight are the pane's
// (`form`, useSkedForm). Post is on when there is a call, the board
// can be reached and the form is valid (lib/skeds.ts); RX only does not matter. A sked that has
// ended, or would last over 24 hours, marks the To. When the daemon has the sked the note clears and the dialog closes; a refused
// post leaves it open. Opening it asks for a fresh list of dials (useSkedForm `refresh`). The
// cross, Cancel, Esc and a press beside it close it. On a phone it is the whole screen.
import { computed, ref, useId, watch } from "vue";
import DialNumber from "@/components/DialNumber.vue";
import DialSelect from "@/components/DialSelect.vue";
import IconButton from "@/components/IconButton.vue";
import LeftCounter from "@/components/LeftCounter.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { useViewport } from "@/composables/useViewport";
import { useSkedForm, type SkedForm } from "@/composables/useSkedForm";
import { t } from "@/i18n";
import { leftTitle } from "@/lib/compose";
import { openTip } from "@/lib/infotip";
import {
  NOTE_MAX,
  OTHER_DIAL,
  dialAtLeast,
  draftOk,
  ended,
  mayPostAs,
  numberOfDial,
  timeChoices,
  timeLabel,
  tooLong,
} from "@/lib/skeds";
import { leftOf, type TextLimit, trimmedCharacters, typedInto } from "@/lib/textlimit";

const props = withDefaults(
  defineProps<{
    /** what the pane holds for the form; a dialog of its own without one */
    form?: SkedForm | null;
    /** the button that opened the dialog, which gets the focus back */
    opener?: HTMLElement | null;
  }>(),
  { form: null, opener: null },
);
const emit = defineEmits<{ close: [] }>();

const { skeds, call, now } = useDaemonContext();
const { draft, days, frequencies, choose, touch, refresh, post, busy, posted } = props.form ?? useSkedForm();
/** The characters of the note; the field takes no more (lib/textlimit.ts). */
const limit: TextLimit = { max: NOTE_MAX, measure: trimmedCharacters, kind: "characters" };
const left = computed(() => leftOf(draft.note, limit));
const over = computed(() => ended(draft, now.value) || tooLong(draft));
const ready = computed(() => skeds.value?.state === "ok" && mayPostAs(call.value) && draftOk(draft, now.value));
const times = computed(() => timeChoices(draft));
/** The page's size class, which the dialog put at the end of the page is outside of. */
const { size } = useViewport();
refresh();

const titleId = useId();
const dialog = ref<HTMLElement | null>(null);
const keys = useDialogFocus(dialog, () => emit("close"), {
  first: () => dialog.value?.querySelector<HTMLElement>("#sked-day") ?? null,
  back: () => props.opener,
});
openTip.value = null;

/** A press on the dimmed page beside the dialog closes it; no press inside goes further. */
function press(event: PointerEvent): void {
  event.stopPropagation();
  if (event.target === event.currentTarget) emit("close");
}

/** Wait for the on-screen keyboard, then scroll the focused field into view (as ComposeBar does). */
function seen(event: FocusEvent): void {
  const field = event.target;
  if (field instanceof HTMLElement) window.setTimeout(() => field.scrollIntoView?.({ block: "nearest" }), 300);
}

watch(posted, () => emit("close"));

function submit(): void {
  // Post turns off while it waits: the focus stays in the dialog.
  if (post(ready.value) && dialog.value?.contains(document.activeElement)) dialog.value.focus();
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
    <section ref="dialog" class="skeddialog" role="dialog" aria-modal="true" :aria-labelledby="titleId" tabindex="-1">
      <header class="updatedialog-head">
        <h2 :id="titleId" class="logsdialog-title">{{ t("skeds.post_label") }}</h2>
        <IconButton kind="close" :label="t('skeds.cancel')" @click="emit('close')" />
      </header>
      <form
        class="sked-compose"
        :aria-labelledby="titleId"
        @submit.prevent="submit"
        @focusin="seen"
        @input="touch"
        @change="touch"
      >
        <div class="field">
          <label for="sked-day">{{ t("skeds.day") }}</label>
          <div class="field-control">
            <select id="sked-day" v-model="draft.day" class="input">
              <option v-for="d in days" :key="d.value" :value="d.value">{{ d.label }}</option>
            </select>
          </div>
        </div>
        <div class="field">
          <label for="sked-from">{{ timeLabel(draft, now) }}</label>
          <div class="field-control">
            <select id="sked-from" v-model="draft.from" class="input mono" :aria-label="t('skeds.from')">
              <option v-for="time in times" :key="time" :value="time">{{ time }}</option>
            </select>
            <span class="muted">{{ t("skeds.until") }}</span>
            <select
              id="sked-to"
              v-model="draft.to"
              class="input mono"
              :class="{ invalid: over }"
              :aria-label="t('skeds.to')"
            >
              <option v-for="time in times" :key="time" :value="time">{{ time }}</option>
            </select>
          </div>
        </div>
        <DialSelect
          id="sked-frequency"
          :frequencies="frequencies"
          :choice="draft.typed ? OTHER_DIAL : draft.dial"
          @choose="choose"
        />
        <DialNumber
          id="sked-dial"
          :number="draft.typed ? draft.dial : numberOfDial(draft.dial)"
          :typed="draft.typed"
          :wrong="draft.typed && draft.dial.trim() !== '' && dialAtLeast(draft.dial, 0) === null"
          @update:number="draft.dial = $event"
        />
        <div class="field">
          <label for="sked-note">{{ t("skeds.note") }}</label>
          <div class="field-control">
            <input
              id="sked-note"
              :value="draft.note"
              class="input"
              type="text"
              autocomplete="off"
              @input="draft.note = typedInto($event, draft.note, limit)"
              @compositionend="draft.note = typedInto($event, draft.note, limit)"
            />
          </div>
        </div>
        <footer class="logsdialog-foot">
          <LeftCounter :left="left" :max="NOTE_MAX" :title="leftTitle(left, 'characters', NOTE_MAX)" />
          <button type="submit" class="btn primary" :disabled="!ready || busy">
            {{ t("skeds.post") }}
          </button>
          <button type="button" class="btn" @click="emit('close')">{{ t("skeds.cancel") }}</button>
        </footer>
      </form>
    </section>
  </div>
</template>
