<script setup lang="ts">
// The menu of a radio's mark in the top bar (lib/dial.ts): the suggested frequencies, the skeds of now,
// the frequency the rig is on when it is none of them, Other (a number in MHz, chosen on Enter), and Radio
// settings. The line the rig is on is checked; a mode that warns is said on it as the radio reports it.
// With several radios (the Radios mark) it first lists each radio with its frequency, and a choice puts
// that radio's lines in their place. The lines are taken when it opens and stay while it is open; while a
// choice waits for the radio they are off. It opens under the mark (`x`, `y`) and behaves as every menu of
// the page (useContextMenu); `choose` is a frequency in Hz, `settings` the mark's own place in Settings.
import { computed, ref } from "vue";
import TagMark from "@/components/TagMark.vue";
import { useContextMenu } from "@/composables/useContextMenu";
import { t } from "@/i18n";
import { confirms } from "@/lib/ime";
import { hzOfMhz, mhzText, type RadioDial } from "@/lib/dial";
import type { RadioId } from "@/lib/radios";

const props = defineProps<{
  dials: readonly RadioDial[];
  x: number;
  y: number;
  trigger: HTMLElement | null;
  label: string;
}>();
const emit = defineEmits<{ close: []; choose: [radio: RadioId, hz: number]; settings: [] }>();

const list = ref<HTMLElement | null>(null);
const buttons = ref<HTMLElement[]>([]);
const menu = useContextMenu({
  x: () => props.x,
  y: () => props.y,
  trigger: () => props.trigger,
  list,
  buttons,
  close: () => emit("close"),
});

/** The radios and each one's lines as they were when the menu opened: nothing moves under the pointer. */
const taken: readonly RadioDial[] = [...props.dials];
/** A radio as it is now, its lines as taken; as taken when it has gone meanwhile. */
const now = (was: RadioDial): RadioDial => {
  const found = props.dials.find((one) => one.radio === was.radio);
  return found === undefined ? was : { ...found, lines: was.lines };
};
const radios = computed(() => taken.map(now));
/** The radio whose lines are shown: the only one, else the one picked from the list. */
const picked = ref<RadioId | null>(null);
const dial = computed<RadioDial | null>(() => {
  const was = taken.length === 1 ? taken[0] : taken.find((one) => one.radio === picked.value);
  return was === undefined ? null : now(was);
});
const other = ref("");
const otherWrong = ref(false);
const otherChosen = computed(() => dial.value !== null && dial.value.chosen === null && dial.value.hz !== null);
/** The places of the items among the menu's controls, for the arrow keys. */
const settingsAt = computed(() => (dial.value === null ? radios.value.length : dial.value.lines.length + 1));

function choose(hz: number): void {
  if (dial.value === null || dial.value.pending) return;
  menu.done();
  props.trigger?.focus();
  emit("choose", dial.value.radio, hz);
}
function pick(radio: RadioId): void {
  picked.value = radio;
  buttons.value = [];
  requestAnimationFrame(() => buttons.value[0]?.focus());
}
function typed(event: KeyboardEvent): void {
  if (event.key === "Enter") {
    if (!confirms(event)) return;
    event.preventDefault();
    if (dial.value?.pending) return;
    const hz = hzOfMhz(other.value);
    otherWrong.value = hz === null;
    if (hz !== null) choose(hz);
    return;
  }
  // the field's own keys stay its own
  if (["Home", "End", "ArrowLeft", "ArrowRight"].includes(event.key)) event.stopPropagation();
}
function settings(): void {
  menu.done();
  emit("settings");
}
</script>

<template>
  <ul
    ref="list"
    class="ctxmenu dialmenu"
    role="menu"
    :aria-label="label"
    :style="{ left: `${menu.at.value.left}px`, top: `${menu.at.value.top}px` }"
    @keydown="menu.onKey"
    @contextmenu.prevent
  >
    <template v-if="dial !== null">
      <li v-for="(line, i) in dial.lines" :key="line.hz" role="none">
        <button
          :ref="(el) => (buttons[i] = el as HTMLElement)"
          type="button"
          role="menuitemradio"
          class="ctxmenu-item"
          :aria-checked="line.hz === dial.chosen"
          :aria-disabled="dial.pending"
          tabindex="-1"
          :data-hz="line.hz"
          @click="choose(line.hz)"
        >
          <span class="ctxmenu-mark" aria-hidden="true">&#10003;</span><span class="mono">{{ line.text }}</span
          ><TagMark
            v-if="dial.warns && dial.mode !== '' && (line.rig || line.hz === dial.chosen)"
            tone="warn"
            class="dialmode"
            >{{ dial.mode }}</TagMark
          >
        </button>
      </li>
      <li role="none" class="dialother" :class="{ checked: otherChosen }">
        <span class="ctxmenu-mark" aria-hidden="true">&#10003;</span>
        <label :for="`dial-other-${dial.radio}`">{{ t("dial.other") }}</label>
        <input
          :id="`dial-other-${dial.radio}`"
          :ref="(el) => (buttons[dial?.lines.length ?? 0] = el as HTMLElement)"
          v-model="other"
          class="input mono"
          :class="{ invalid: otherWrong }"
          :aria-invalid="otherWrong"
          :aria-disabled="dial.pending"
          :readonly="dial.pending"
          type="text"
          inputmode="decimal"
          autocomplete="off"
          spellcheck="false"
          tabindex="-1"
          @input="otherWrong = false"
          @keydown="typed"
        />
        <span class="unit muted">{{ t("dial.unit") }}</span>
      </li>
    </template>
    <template v-else>
      <li v-for="(one, i) in radios" :key="one.radio" role="none">
        <button
          :ref="(el) => (buttons[i] = el as HTMLElement)"
          type="button"
          role="menuitem"
          class="ctxmenu-item"
          tabindex="-1"
          :data-radio="one.radio"
          @click="pick(one.radio)"
        >
          {{
            one.hz === null
              ? t("pill.radio_named", { radio: one.name })
              : t("pill.radio_named_dial", { radio: one.name, freq: mhzText(one.hz) })
          }}
        </button>
      </li>
    </template>
    <li class="ctxmenu-line" role="separator"></li>
    <li role="none">
      <button
        :ref="(el) => (buttons[settingsAt] = el as HTMLElement)"
        type="button"
        role="menuitem"
        class="ctxmenu-item"
        tabindex="-1"
        data-item="settings"
        @click="settings"
      >
        <span v-if="dial !== null" class="ctxmenu-mark" aria-hidden="true"></span>{{ t("dial.radio_settings") }}
      </button>
    </li>
  </ul>
</template>

<style scoped>
.dialmenu {
  min-width: 220px;
}
.ctxmenu-item > .mono {
  padding-right: 12px;
}
.dialmode {
  margin-left: auto;
}
.dialother {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 32px;
  padding: 2px 12px;
}
.dialother.checked > .ctxmenu-mark {
  visibility: visible;
}
.dialother .input {
  width: 9ch;
  min-width: 0;
}
.ctxmenu-item[aria-disabled="true"],
.dialother .input[aria-disabled="true"] {
  color: var(--muted);
  cursor: default;
}
</style>
