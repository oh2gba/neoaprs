<script setup lang="ts">
// The dialog of the path builder (opened by PathBuilder), over the dimmed page with useDialogFocus
// keys. Top to bottom: the picture (PathDrawing), the PATH field with one line of fixed room for
// what is wrong with it and the hop count, the digipeaters heard (PathChoices), the buttons that
// write the PATH, the Radio only tick, then Use and Cancel. Use is off only for a PATH that cannot be sent; a PATH that is not recommended is
// drawn and said, never refused. Default puts the field back to what NeoAPRS sends by itself: Use
// then gives the field "" (`usual` is that path, shown while it stands).
import { computed, ref, useId } from "vue";
import IconButton from "@/components/IconButton.vue";
import InfoTip from "@/components/InfoTip.vue";
import PathChoices from "@/components/PathChoices.vue";
import PathDrawing from "@/components/PathDrawing.vue";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { locale, t } from "@/i18n";
import { confirms } from "@/lib/ime";
import { openTip } from "@/lib/infotip";
import { masterclassPathUrl } from "@/lib/masterclass";
import { firstHops, nextHops, reversedRoute } from "@/lib/pathbuilder";
import {
  FILL_IN,
  WIDE,
  direct,
  fillInOpen,
  hopTotal,
  judge,
  namedLead,
  pathElements,
  radioOnly,
  wideOpen,
  withCall,
  withFillIn,
  withoutHop,
  withRadioOnly,
  withWide,
} from "@/lib/pathreach";
import { LIMITS } from "@/protocol/lists";
import type { StationRow } from "@/protocol/protocol";

const props = defineProps<{
  start: readonly string[];
  /** whether the field stands at Default */
  startsDefault: boolean;
  /** the path Default stands for */
  usual: readonly string[];
  /** whether the tick leaves the PATH at Default (a station's) or makes it a path of its own with RFONLY */
  ticksDefault: boolean;
  /** the radio whose path it is: the digipeaters offered are those it heard; null for any that sends */
  radio: number | null;
  /** how many elements the PATH may have */
  most: number;
  /** our own call */
  own: string;
  station: string | undefined;
  stations: ReadonlyMap<string, StationRow>;
  now: number;
  /** the button that opened the dialog, which gets the focus back */
  opener: HTMLElement | null;
}>();
const emit = defineEmits<{ use: [hops: string[], isDefault: boolean]; close: [] }>();

const titleId = useId();
const fieldId = useId();
const tipLabel = computed(() => t("settings.about", { label: "PATH" }));
const dialog = ref<HTMLElement | null>(null);
const keys = useDialogFocus(dialog, () => emit("close"), { back: () => props.opener });
const path = ref<string[]>([...props.start]);
const text = ref(props.start.join(","));
const atDefault = ref(props.startsDefault);
const judgement = computed(() => judge(path.value, props.most, props.own));
const hops = computed(() => hopTotal(path.value));
const named = computed(() => namedLead(path.value));
const after = computed(() => named.value[named.value.length - 1] ?? null);
const choices = computed(() => {
  const rows = props.stations.values();
  const found =
    after.value === null
      ? firstHops(rows, props.radio, props.now)
      : nextHops(rows, after.value, named.value, props.radio);
  return found.filter((choice) => !named.value.includes(choice.call));
});
const reversed = computed(() => (props.station === undefined ? null : reversedRoute(props.stations, props.station)));
const usable = computed(() => judgement.value.level !== "bad");

function set(next: readonly string[]): void {
  path.value = [...next];
  text.value = next.join(",");
  atDefault.value = false;
}

function typed(event: Event): void {
  if (!(event.target instanceof HTMLInputElement)) return;
  text.value = event.target.value;
  path.value = pathElements(event.target.value);
  atDefault.value = false;
}

function toDefault(): void {
  set(props.ticksDefault ? withRadioOnly(props.usual, radioOnly(path.value)) : props.usual);
  atDefault.value = true;
}

function tick(event: Event): void {
  if (!(event.target instanceof HTMLInputElement)) return;
  const next = withRadioOnly(path.value, event.target.checked);
  const stays = props.ticksDefault && atDefault.value;
  set(next);
  atDefault.value = stays;
}

function use(): void {
  if (usable.value) emit("use", path.value, atDefault.value);
}

function enter(event: KeyboardEvent): void {
  if (!confirms(event)) return;
  event.preventDefault();
  use();
}

/**
 * A press on the dimmed page closes the dialog and also closes the (i) note; no press inside goes
 * further.
 */
function press(event: PointerEvent): void {
  event.stopPropagation();
  if (!(event.target instanceof Element && event.target.closest(".infotip"))) openTip.value = null;
  if (event.target === event.currentTarget) emit("close");
}

/** Esc with the (i) note open closes the note only. */
function escapeNote(event: KeyboardEvent): void {
  if (event.key !== "Escape" || openTip.value === null) return;
  event.stopPropagation();
  openTip.value = null;
}
</script>

<template>
  <div
    class="pathbuild-backdrop"
    title=""
    @pointerdown="press"
    @focusin.stop
    @keydown.capture="escapeNote"
    @keydown="keys.onKey"
  >
    <section ref="dialog" class="pathbuild" role="dialog" aria-modal="true" :aria-labelledby="titleId" tabindex="-1">
      <header class="updatedialog-head">
        <h2 :id="titleId" class="pathbuild-title">{{ t("pathbuilder.title") }}</h2>
        <InfoTip class="pathbuild-tip" :label="tipLabel">
          <span class="info-line">{{ t("pathbuilder.tip1") }}</span>
          <span class="info-line">{{ t("pathbuilder.tip2") }}</span>
          <span class="info-line">{{ t("pathbuilder.tip3") }}</span>
          <span class="info-line">{{ t("pathbuilder.tip4") }}</span>
          <a class="info-line" :href="masterclassPathUrl(locale)" target="_blank" rel="noopener noreferrer">{{
            t("pathbuilder.masterclass")
          }}</a>
        </InfoTip>
        <IconButton kind="close" :label="t('pathbuilder.cancel')" @click="emit('close')" />
      </header>
      <PathDrawing :path="path" @remove="set(withoutHop(path, $event))" />
      <label class="pathbuild-label-path" :for="fieldId">{{ t("pathbuilder.path") }}</label>
      <input
        :id="fieldId"
        class="input mono pathbuild-field"
        :class="{ invalid: judgement.level === 'bad' }"
        type="text"
        :value="text"
        autocomplete="off"
        spellcheck="false"
        @input="typed"
        @keydown.enter="enter"
      />
      <p class="pathbuild-under">
        <span class="pathbuild-judgement" :class="judgement.level" role="status">{{ judgement.text }}</span>
        <span class="pathbuild-count">{{
          hops === 0 ? t("pathbuilder.direct") : t("pathbuilder.count", { n: hops })
        }}</span>
      </p>
      <PathChoices
        :choices="choices"
        :after="after"
        :now="now"
        :off="named.length >= 2"
        @pick="set(withCall(path, $event))"
      />
      <div class="pathbuild-add">
        <button type="button" class="btn" :disabled="!fillInOpen(path)" @click="set(withFillIn(path))">
          {{ t("pathbuilder.fill") }}<span class="pathbuild-alias mono">{{ FILL_IN }}</span>
        </button>
        <button type="button" class="btn" :disabled="!wideOpen(path)" @click="set(withWide(path))">
          {{ t("pathbuilder.wide") }}<span class="pathbuild-alias mono">{{ WIDE }}</span>
        </button>
        <button type="button" class="btn" @click="set(direct(path))">
          {{ t("pathbuilder.direct") }}<span class="pathbuild-alias" aria-hidden="true">&nbsp;</span>
        </button>
        <button type="button" class="btn" :disabled="atDefault" @click="toDefault">
          {{ t("pathbuilder.default") }}<span class="pathbuild-alias" aria-hidden="true">&nbsp;</span>
        </button>
        <button
          v-if="station !== undefined"
          type="button"
          class="btn"
          :disabled="reversed === null"
          @click="set(reversed ?? [])"
        >
          {{ t("pathbuilder.as_it_comes") }}<span class="pathbuild-alias" aria-hidden="true">&nbsp;</span>
        </button>
      </div>
      <label class="check pathbuild-rfonly">
        <input type="checkbox" :checked="radioOnly(path)" @change="tick" />
        {{ t("route.rf_only") }} <span class="pathbuild-alias mono">{{ LIMITS.path.rfOnly }}</span>
      </label>
      <footer class="pathbuild-foot">
        <button type="button" class="btn primary" :disabled="!usable" @click="use">
          {{ t("pathbuilder.use") }}
        </button>
        <button type="button" class="btn" @click="emit('close')">{{ t("pathbuilder.cancel") }}</button>
      </footer>
    </section>
  </div>
</template>
