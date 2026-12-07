<script setup lang="ts">
// The form for an object or item of ours, the first group box of the Objects tab (ComposeBar); the slot `legend`
// goes beside its title (the tab's (i)).
// With an object selected it changes that object and the button reads Save; otherwise it adds
// one and reads Add. Esc clears the form and the selection (useFormEsc.ts); Add is off until there
// is a place. Course and speed are behind the fold Moving; the category and "sent only when asked"
// behind Advanced; the object goes by the path of each radio it goes out on. The last row is Send
// on, the button and the counter (SendOnRow.vue): while several sending radios are on, the list
// (bound to the draft, applied by Save) chooses one radio or all, and starts as the last object
// saved (`status.new_object_radios`). Save is on with a name, a place and a symbol and nothing
// wrong; the daemon checks again.
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { useDraftSendOn } from "@/composables/useSendOn";
import { useReceiveOnly } from "@/composables/useReceiveOnly";
import { rxOnlyReason } from "@/lib/compose";
import { computed, inject, ref, useId, watch } from "vue";
import ComposeBar from "@/components/ComposeBar.vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import InfoTip from "@/components/InfoTip.vue";
import LocationField from "@/components/LocationField.vue";
import LeftCounter from "@/components/LeftCounter.vue";
import SendOnRow from "@/components/SendOnRow.vue";
import SymbolField from "@/components/SymbolField.vue";
import TabInfo from "@/components/TabInfo.vue";
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import type { OwnObjectsView } from "@/composables/useOwnObjects";
import { leftTitle } from "@/lib/compose";
import { placeOfText } from "@/lib/locator";
import { CATEGORY_CODES, categoryMessage, isStandardCategory } from "@/lib/qrucategories";
import { commentLimit, draftProblems, draftReady, NAME_MAX, steppedCourse, steppedSpeed } from "@/lib/ownobjects";
import type { RadioId } from "@/lib/radios";
import { inForce } from "@/lib/sendon";
import { leftOf, type TextLimit, trimmedCharacters, typedInto } from "@/lib/textlimit";
import { LIMITS } from "@/protocol/lists";

const props = defineProps<{ form: OwnObjectsView }>();
const id = useId();
const qruMax = LIMITS.object.qruGroupMax;
const draft = props.form.draft; // the form's state, kept for the life of the page
const problems = computed(() => draftProblems(draft));
const rxOnly = useReceiveOnly();
const page = inject(DAEMON_KEY, null);
/** Send on shows while several sending radios are on (a form mounted without the page's context
 * has one). */
const radios = useRadios();
const { senders, all } = radios;
/** The radios a new object starts with: the only sending radio, else those of the object saved
 * last (none if the station has none). */
const start = computed<readonly RadioId[]>(() =>
  senders.value.length === 1
    ? senders.value.map((radio) => radio.id)
    : (page?.status.value?.new_object_radios ?? []).filter((id) =>
        all.value.some((radio) => radio.id === id && !radio.removed),
      ),
);
/** The object's radios in the draft: a new one not yet chosen starts as the object saved last. */
const ownRadios = (): readonly RadioId[] => (draft.radios.length > 0 ? draft.radios : start.value);
/** Send on, bound to the draft. */
const { choices, value, pick } = useDraftSendOn(ownRadios, (ids) => (draft.radios = ids), radios);
/** The radios a set of the draft puts in force (an empty one: those a new object starts with). */
const inForceOf = (ids: readonly RadioId[]): string =>
  inForce(
    ids.length > 0 ? ids : start.value,
    senders.value.map((radio) => radio.id),
  ).join();
props.form.compareRadios((a, b) => inForceOf(a) === inForceOf(b));
const ready = computed(() => draftReady(draft));
/** The draft's place in words (the text beside the button); null while there is none. */
const place = computed(() => placeOfText(draft.lat, draft.lon));
/** The Moving fold is open while the draft has a course or speed. */
const moving = computed(() => draft.course.trim() !== "" || draft.speed.trim() !== "");
/** The Advanced fold is open while the draft has any of its content. */
const advanced = computed(() => draft.qru.trim() !== "" || draft.onRequest);
/** The Category choice that stands for "Other...": a code of our own, with its own field. */
const OTHER = "other";
const own = ref(false); // "Other..." chosen, no code typed yet
const choice = computed(() =>
  isStandardCategory(draft.qru) ? draft.qru.trim().toUpperCase() : draft.qru.trim() !== "" || own.value ? OTHER : "",
);
watch(
  () => [props.form.editing, props.form.clears],
  () => (own.value = false),
);

/** A Category choice: the standard code, none (which also drops "Send only when asked"), or a
 * code to type. */
function choose(value: string): void {
  own.value = value === OTHER;
  draft.qru = value === OTHER ? (isStandardCategory(draft.qru) ? "" : draft.qru) : value;
  if (value === "") draft.onRequest = false;
}
/** The name of an (i) for a screen reader: "About Category". */
const about = (field: MessageId) => t("settings.about", { label: t(field) });
/** The comment's character limit, lower behind a course or speed (lib/textlimit.ts). */
const limit = computed<TextLimit>(() => ({ max: commentLimit(draft), measure: trimmedCharacters, kind: "comment" }));
const left = computed(() => leftOf(draft.comment, limit.value));
</script>

<template>
  <ComposeBar
    class="objform"
    :label="form.editing === null ? t('objects.form.new') : t('objects.edit_label', { name: form.editing })"
    @submit="form.save(start)"
  >
    <template #legend><slot name="legend" /></template>
    <div class="field" :class="{ invalid: problems.name }" :title="problems.name">
      <label :for="`${id}-name`">{{ t("objects.field.name") }}</label>
      <div class="field-control">
        <input
          :id="`${id}-name`"
          v-model="draft.name"
          class="input mono"
          type="text"
          :maxlength="NAME_MAX"
          :readonly="form.editing !== null"
          autocomplete="off"
          spellcheck="false"
        />
        <InfoTip :label="about('objects.field.name')"
          ><span class="info-line">{{ t("objects.tip.name", { max: NAME_MAX }) }}</span></InfoTip
        >
      </div>
    </div>
    <SymbolField :id="`${id}-symbol`" v-model:symbol="draft.symbol" />
    <LocationField
      :id="`${id}-place`"
      :place="place"
      :picking="form.placing"
      :lat="draft.lat"
      :lon="draft.lon"
      :errors="{ lat: problems.lat, lon: problems.lon }"
      @pick="form.togglePlacing()"
      @update:lat="draft.lat = $event"
      @update:lon="draft.lon = $event"
    />
    <div class="field" :class="{ invalid: problems.comment }" :title="problems.comment">
      <label :for="`${id}-comment`">{{ t("objects.field.comment") }}</label>
      <div class="field-control">
        <input
          :id="`${id}-comment`"
          :value="draft.comment"
          class="input"
          type="text"
          autocomplete="off"
          @input="draft.comment = typedInto($event, draft.comment, limit)"
          @compositionend="draft.comment = typedInto($event, draft.comment, limit)"
        />
        <InfoTip :label="about('objects.field.comment')"
          ><span class="info-line">{{ t("objects.tip.comment") }}</span></InfoTip
        >
      </div>
    </div>
    <DisclosureBox
      :key="`${form.editing ?? ''}-moving`"
      class="settings-fold"
      :title="t('objects.field.moving')"
      :open="moving"
    >
      <div class="field" :class="{ invalid: problems.course }" :title="problems.course">
        <label :for="`${id}-course`">{{ t("objects.field.course") }}</label>
        <div class="field-control">
          <input
            :id="`${id}-course`"
            v-model="draft.course"
            class="input mono"
            type="text"
            inputmode="numeric"
            autocomplete="off"
            @keydown.up.prevent="draft.course = steppedCourse(draft.course, $event.shiftKey ? 10 : 1)"
            @keydown.down.prevent="draft.course = steppedCourse(draft.course, $event.shiftKey ? -10 : -1)"
          />
          <span class="unit muted">{{ t("objects.unit.deg") }}</span>
          <InfoTip :label="about('objects.field.course')"
            ><span class="info-line">{{ t("objects.tip.course") }}</span></InfoTip
          >
        </div>
      </div>
      <div class="field" :class="{ invalid: problems.speed }" :title="problems.speed">
        <label :for="`${id}-speed`">{{ t("objects.field.speed") }}</label>
        <div class="field-control">
          <input
            :id="`${id}-speed`"
            v-model="draft.speed"
            class="input mono"
            type="text"
            inputmode="decimal"
            autocomplete="off"
            @keydown.up.prevent="draft.speed = steppedSpeed(draft.speed, $event.shiftKey ? 10 : 1)"
            @keydown.down.prevent="draft.speed = steppedSpeed(draft.speed, $event.shiftKey ? -10 : -1)"
          />
          <span class="unit muted">km/h</span>
          <InfoTip :label="about('objects.field.speed')"
            ><span class="info-line">{{ t("objects.tip.speed") }}</span></InfoTip
          >
        </div>
      </div>
    </DisclosureBox>
    <DisclosureBox
      :key="`${form.editing ?? ''}-advanced`"
      class="settings-fold"
      :title="t('settings.fold.advanced')"
      :open="advanced"
    >
      <div class="field">
        <label :for="`${id}-category`">{{ t("objects.field.category") }}</label>
        <div class="field-control">
          <select
            :id="`${id}-category`"
            class="input"
            :value="choice"
            @change="choose(($event.target as HTMLSelectElement).value)"
          >
            <option value="">{{ t("objects.category.none") }}</option>
            <option v-for="code in CATEGORY_CODES" :key="code" :value="code">{{ t(categoryMessage(code)) }}</option>
            <option :value="OTHER">{{ t("objects.category.other") }}</option>
          </select>
          <InfoTip :label="about('objects.field.category')">
            <span class="info-line">{{ t("objects.tip.category") }}</span>
          </InfoTip>
        </div>
      </div>
      <div v-if="choice === OTHER" class="field" :class="{ invalid: problems.qru }" :title="problems.qru">
        <label :for="`${id}-qru`">{{ t("objects.field.category_code") }}</label>
        <div class="field-control">
          <input
            :id="`${id}-qru`"
            v-model="draft.qru"
            class="input mono qru-code"
            type="text"
            :maxlength="qruMax"
            autocomplete="off"
            spellcheck="false"
          />
          <InfoTip :label="about('objects.field.category_code')">
            <span class="info-line">{{ t("objects.tip.category_code", { max: qruMax }) }}</span>
          </InfoTip>
        </div>
      </div>
      <div v-if="choice !== '' || draft.onRequest" class="field">
        <label :for="`${id}-asked`">{{ t("objects.field.on_request") }}</label>
        <div class="field-control">
          <input :id="`${id}-asked`" v-model="draft.onRequest" class="check" type="checkbox" />
          <TabInfo scene="objects.request" />
        </div>
      </div>
    </DisclosureBox>
    <SendOnRow :id="`${id}-sendon`" :choices="choices" :model-value="value" field @update:model-value="pick">
      <button
        type="submit"
        class="btn primary"
        :disabled="!ready || (rxOnly && !form.pausedEdit)"
        :title="rxOnly && !form.pausedEdit ? rxOnlyReason() : place === null ? t('objects.form.need_place') : undefined"
      >
        {{ form.editing === null ? t("objects.form.add") : t("objects.form.save") }}
      </button>
      <template #end>
        <LeftCounter :left="left" :max="LIMITS.object.commentMax" :title="leftTitle(left, 'comment')" />
      </template>
    </SendOnRow>
  </ComposeBar>
</template>
