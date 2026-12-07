<script setup lang="ts">
// The form of the box Tests, opened by its +: Day (the next 30 days), From and To in half hours on the page's
// clock (its zone in their labels; a To not after From is the next day), Frequency (DialSelect and DialNumber: a
// suggested dial, or Other and the number alone), a one-line Note, and Post with the note's counter. The values
// and the post in flight are the box's (`form`, useSkedForm). Post is on when there is a call, the board can be
// reached and the form is valid (lib/skeds.ts); a sked that has ended, or would last over 24 hours, marks the To.
// Esc closes it.
import { computed, onMounted, ref } from "vue";
import DialNumber from "@/components/DialNumber.vue";
import DialSelect from "@/components/DialSelect.vue";
import LeftCounter from "@/components/LeftCounter.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useFieldId } from "@/composables/useFieldId";
import type { SkedForm } from "@/composables/useSkedForm";
import { t } from "@/i18n";
import { mayPostAs } from "@/lib/chat";
import { leftTitle } from "@/lib/compose";
import { OTHER_DIAL, dialAtLeast, numberOfDial } from "@/lib/dials";
import { NOTE_MAX, draftOk, draftZone, ended, timeChoices, tooLong } from "@/lib/skeds";
import { leftOf, type TextLimit, trimmedCharacters, typedInto } from "@/lib/textlimit";

const props = defineProps<{ form: SkedForm }>();
const emit = defineEmits<{ close: [] }>();

const { skeds, call, now } = useDaemonContext();
const idOf = useFieldId();
const { draft, days, frequencies, choose, touch, post, busy } = props.form;
const limit: TextLimit = { max: NOTE_MAX, measure: trimmedCharacters, kind: "characters" };
const left = computed(() => leftOf(draft.note, limit));
const over = computed(() => ended(draft, now.value) || tooLong(draft));
const ready = computed(() => skeds.value?.state === "ok" && mayPostAs(call.value) && draftOk(draft, now.value));
const times = computed(() => timeChoices(draft));
const zone = computed(() => draftZone(draft, now.value));
const root = ref<HTMLFormElement | null>(null);

onMounted(() => root.value?.querySelector<HTMLElement>("select")?.focus());

function escape(event: KeyboardEvent): void {
  if (event.key !== "Escape" || event.defaultPrevented) return;
  event.preventDefault();
  emit("close");
}

function submit(): void {
  post(ready.value);
}
</script>

<template>
  <form
    ref="root"
    class="sked-form"
    :aria-label="t('skeds.plan_label')"
    @submit.prevent="submit"
    @input="touch"
    @change="touch"
    @keydown="escape"
  >
    <div class="field">
      <label :for="idOf('sked-day')">{{ t("skeds.day") }}</label>
      <div class="field-control">
        <select :id="idOf('sked-day')" v-model="draft.day" class="input">
          <option v-for="d in days" :key="d.value" :value="d.value">{{ d.label }}</option>
        </select>
      </div>
    </div>
    <div class="field">
      <label :for="idOf('sked-from')">{{ t("skeds.from", { zone }) }}</label>
      <div class="field-control">
        <select :id="idOf('sked-from')" v-model="draft.from" class="input mono">
          <option v-for="time in times" :key="time" :value="time">{{ time }}</option>
        </select>
      </div>
    </div>
    <div class="field" :class="{ invalid: over }">
      <label :for="idOf('sked-to')">{{ t("skeds.to", { zone }) }}</label>
      <div class="field-control">
        <select :id="idOf('sked-to')" v-model="draft.to" class="input mono" :class="{ invalid: over }">
          <option v-for="time in times" :key="time" :value="time">{{ time }}</option>
        </select>
      </div>
    </div>
    <DialSelect
      :id="idOf('sked-frequency')"
      :frequencies="frequencies"
      :choice="draft.typed ? OTHER_DIAL : draft.dial"
      @choose="choose"
    />
    <DialNumber
      :id="idOf('sked-dial')"
      :number="draft.typed ? draft.dial : numberOfDial(draft.dial)"
      :typed="draft.typed"
      :wrong="draft.typed && draft.dial.trim() !== '' && dialAtLeast(draft.dial, 0) === null"
      @update:number="draft.dial = $event"
    />
    <div class="field">
      <label :for="idOf('sked-note')">{{ t("skeds.note") }}</label>
      <div class="field-control">
        <input
          :id="idOf('sked-note')"
          :value="draft.note"
          class="input"
          type="text"
          autocomplete="off"
          @input="draft.note = typedInto($event, draft.note, limit)"
          @compositionend="draft.note = typedInto($event, draft.note, limit)"
        />
      </div>
    </div>
    <div class="sked-form-foot">
      <LeftCounter :left="left" :max="NOTE_MAX" :title="leftTitle(left, 'characters', NOTE_MAX)" />
      <button type="submit" class="btn primary" :disabled="!ready || busy">{{ t("skeds.post") }}</button>
    </div>
  </form>
</template>
