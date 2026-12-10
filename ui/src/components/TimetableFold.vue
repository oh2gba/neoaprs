<script setup lang="ts">
// A radio's timetable (`radio/<id>/timetable`, lib/timetable.ts), a row of its box that opens (DisclosureBox, as
// Spectrum, PSK Reporter and Terminal), for a radio whose frequency its control sets. Rows of a time on the page's
// clock and a frequency in MHz, each with a remove; the frequency opens the radio's menu of frequencies (DialMenu, its
// frequencies and Other only), whose choice sets the row; Add time; then the day bar, which shows which frequency holds
// when with a line at now, and its (i). A finished field stores the whole timetable when every row is right; a wrong
// field is marked and nothing is stored. The rows stay where they were typed until the box is shown again; a row keeps
// its UTC time until its time is typed anew, and the fields are shown again when the clock's offset changes.
import { computed, ref, watch } from "vue";
import DialMenu from "@/components/DialMenu.vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import IconButton from "@/components/IconButton.vue";
import TabInfo from "@/components/TabInfo.vue";
import type { Settings } from "@/composables/useSettings";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { t } from "@/i18n";
import { exactMhzText, hzOfMhz, rowDial } from "@/lib/dial";
import { clockZone, zoneText } from "@/lib/format";
import type { PageRadio } from "@/lib/radios";
import { boxIds, inputId } from "@/lib/settingsradio";
import {
  DAY_MIN,
  dayStretches,
  draftsOf,
  hzOfField,
  nextTime,
  nowMinute,
  offsetNow,
  readDrafts,
  reshown,
  rowsOf,
  textOf,
  utcMinuteOf,
  type TimetableDraft,
} from "@/lib/timetable";
import { LIMITS } from "@/protocol/lists";

const props = defineProps<{ radio: PageRadio; settings: Settings; form: SettingsFormState }>();
const ids = boxIds();
const { now, frequencies } = useDaemonContext();
const key = computed(() => `radio/${props.radio.id}/timetable`);
const stored = computed(() => props.settings.draft[key.value] ?? "");
const zone = computed(() => clockZone());

const drafts = ref<TimetableDraft[]>(draftsOf(rowsOf(stored.value), now.value, zone.value));
const read = computed(() => readDrafts(drafts.value, now.value, zone.value));
/** The fields that were left wrong; a field being typed is not marked until it is finished. */
const marked = ref<Set<string>>(new Set());
const wrong = (part: "time" | "mhz", i: number): boolean =>
  marked.value.has(`${part}${i}`) && (part === "time" ? read.value.wrongTime[i] : read.value.wrongMhz[i]) === true;

// another page, or the clock's setting, changed the stored timetable: the fields show it again
watch([stored, zone], ([text]) => {
  const mine = read.value.rows;
  if (mine === null || textOf(mine) !== text) {
    drafts.value = draftsOf(rowsOf(text), now.value, zone.value);
    marked.value = new Set();
  }
});

// summer time began or ended: the kept times are shown at the new offset
watch(
  () => offsetNow(now.value, zone.value),
  () => {
    drafts.value = reshown(drafts.value, now.value, zone.value);
  },
);

function store(): void {
  const rows = read.value.rows;
  if (rows !== null && textOf(rows) !== stored.value) props.form.choose({ [key.value]: textOf(rows) });
}
function finish(part: "time" | "mhz", i: number): void {
  marked.value = new Set([...marked.value, `${part}${i}`]);
  const draft = drafts.value[i];
  if (part === "time" && draft !== undefined && draft.minute === undefined) {
    const minute = utcMinuteOf(draft.time, now.value, zone.value);
    if (minute !== null) drafts.value = drafts.value.map((d, at) => (at === i ? { ...d, minute } : d));
  }
  store();
}
function edit(i: number, part: "time" | "mhz", text: string): void {
  drafts.value = drafts.value.map((draft, at) => {
    if (at !== i) return draft;
    if (part === "mhz") return { ...draft, mhz: text };
    return { time: text, mhz: draft.mhz };
  });
}
/** The row whose frequency menu is open, where it opens, and the row's frequency controls. */
const menuOf = ref<number | null>(null);
const menuAt = ref({ x: 0, y: 0 });
const mhzButtons = ref<HTMLElement[]>([]);
/** The row a choice is for: the menu says it closes before it says what was chosen. */
let menuRow: number | null = null;
const menuDials = computed(() => {
  const draft = menuOf.value === null ? undefined : drafts.value[menuOf.value];
  if (draft === undefined) return [];
  return [rowDial(props.radio, frequencies.value?.frequencies ?? [], hzOfMhz(draft.mhz))];
});
function openMenu(i: number): void {
  const box = mhzButtons.value[i]?.getBoundingClientRect();
  menuAt.value = { x: box?.left ?? 0, y: (box?.bottom ?? 0) + 4 };
  menuOf.value = i;
  menuRow = i;
}
function toggleMenu(i: number): void {
  if (menuOf.value === i) menuOf.value = null;
  else openMenu(i);
}
function menuKey(event: KeyboardEvent, i: number): void {
  if (event.key !== "ArrowDown" || menuOf.value === i) return;
  event.preventDefault();
  openMenu(i);
}
/** A press on the frequency while its menu is open closes it by the click alone. */
function pressMenu(event: PointerEvent, i: number): void {
  if (menuOf.value === i) event.stopPropagation();
}
/** A frequency of the menu: the row takes it and is stored as a finished field. */
function chooseMhz(hz: number): void {
  const i = menuRow;
  if (i === null || drafts.value[i] === undefined) return;
  edit(i, "mhz", exactMhzText(hz));
  finish("mhz", i);
}
function remove(i: number): void {
  drafts.value = drafts.value.filter((_, at) => at !== i);
  marked.value = new Set();
  store();
}
/** A new row at the next free hour, on the frequency the radio is on, else the last row's. */
function add(): void {
  const hz = props.radio.row.rig?.hz ?? null;
  const last = drafts.value[drafts.value.length - 1];
  const mhz = hz !== null ? exactMhzText(hz) : (last?.mhz ?? "");
  const time = nextTime(drafts.value, now.value, zone.value);
  const minute = utcMinuteOf(time, now.value, zone.value);
  drafts.value = [...drafts.value, minute === null ? { time, mhz } : { time, mhz, minute }];
  store();
}
const full = computed(() => drafts.value.length >= LIMITS.radio.timetableMax);

const rows = computed(() => rowsOf(stored.value));
const stretches = computed(() => dayStretches(rows.value, now.value, zone.value));
const nowAt = computed(() => (nowMinute(now.value, zone.value) / DAY_MIN) * 100);
const zoneWord = computed(() => zoneText(now.value, zone.value));
const HOURS = [0, 6, 12, 18, 24];
const fieldId = (part: string, i: number): string => ids(`${inputId(key.value)}-${part}-${i}`);
</script>

<template>
  <DisclosureBox class="timetablefold" :title="t('settings.timetable.box')">
    <ul v-if="drafts.length > 0" class="timetable-rows" :aria-label="t('settings.timetable.box')">
      <li v-for="(draft, i) in drafts" :key="i" class="timetable-row">
        <input
          :id="fieldId('time', i)"
          :value="draft.time"
          class="input mono timetable-time"
          :class="{ invalid: wrong('time', i) }"
          :aria-invalid="wrong('time', i)"
          :aria-label="t('settings.timetable.time')"
          type="text"
          inputmode="numeric"
          autocomplete="off"
          spellcheck="false"
          @input="edit(i, 'time', ($event.target as HTMLInputElement).value)"
          @blur="finish('time', i)"
          @keydown.enter.prevent="finish('time', i)"
        />
        <span class="unit muted">{{ zoneWord }}</span>
        <button
          :id="fieldId('mhz', i)"
          :ref="(el) => (mhzButtons[i] = el as HTMLElement)"
          type="button"
          class="input mono timetable-mhz"
          :class="{ invalid: wrong('mhz', i) }"
          :aria-invalid="wrong('mhz', i)"
          :aria-label="`${t('skeds.frequency')} ${draft.mhz} ${t('dial.unit')}`"
          aria-haspopup="menu"
          :aria-expanded="menuOf === i"
          @click="toggleMenu(i)"
          @keydown="menuKey($event, i)"
          @pointerdown="pressMenu($event, i)"
        >
          {{ draft.mhz }}
        </button>
        <span class="unit muted">{{ t("dial.unit") }}</span>
        <IconButton kind="delete" :label="t('settings.timetable.remove', { time: draft.time })" @click="remove(i)" />
      </li>
    </ul>
    <Teleport v-if="menuOf !== null && menuDials.length > 0" to="body">
      <DialMenu
        :dials="menuDials"
        :x="menuAt.x"
        :y="menuAt.y"
        :trigger="mhzButtons[menuOf] ?? null"
        :label="t('skeds.frequency')"
        row
        :read="hzOfField"
        @close="menuOf = null"
        @choose="(_, hz) => chooseMhz(hz)"
      />
    </Teleport>
    <div class="timetable-add">
      <button :id="ids(`${inputId(key)}-add`)" type="button" class="btn" :disabled="full" @click="add">
        {{ t("settings.timetable.add") }}
      </button>
    </div>
    <div class="timetable-day">
      <div class="daybar-wrap">
        <div class="daybar" role="img" :aria-label="t('settings.timetable.day')">
          <span
            v-for="stretch in stretches"
            :key="`${stretch.from}-${stretch.hz}`"
            class="daybar-part"
            :class="`tone${stretch.tone}`"
            :style="{
              left: `${(stretch.from / DAY_MIN) * 100}%`,
              width: `${((stretch.to - stretch.from) / DAY_MIN) * 100}%`,
            }"
            ><span class="daybar-mhz mono">{{ exactMhzText(stretch.hz) }}</span></span
          >
          <span class="daybar-now" :style="{ left: `${nowAt}%` }"></span>
        </div>
        <div class="daybar-hours mono muted" aria-hidden="true">
          <span v-for="hour in HOURS" :key="hour" :style="{ left: `${(hour / 24) * 100}%` }">{{
            String(hour).padStart(2, "0")
          }}</span>
        </div>
      </div>
      <TabInfo scene="settings.timetable" />
    </div>
  </DisclosureBox>
</template>

<style scoped>
.timetable-rows {
  display: grid;
  gap: 6px;
  margin: 0 0 8px;
  padding: 0;
  list-style: none;
}
/* the field of MHz gives way on a narrow box, so that a row never widens it */
.timetable-row {
  display: grid;
  grid-template-columns: 7ch auto minmax(0, 11ch) auto auto;
  justify-content: start;
  align-items: center;
  gap: 6px;
}
.timetable-row .input {
  width: 100%;
  min-width: 0;
}
/* the frequency is a button in the field's shape: its text where a field's would be, cut rather than widened */
.timetable-mhz {
  overflow: hidden;
  text-align: left;
  white-space: nowrap;
  cursor: pointer;
}
.timetable-row .unit {
  white-space: nowrap;
}
.timetable-add {
  margin-bottom: 10px;
}
.timetable-day {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}
.daybar-wrap {
  flex: 1;
  min-width: 0;
}
.daybar {
  position: relative;
  height: 24px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--input-bg);
  overflow: hidden;
}
.daybar-part {
  position: absolute;
  top: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border-right: 1px solid var(--bg);
}
.daybar-mhz {
  overflow: hidden;
  font-size: 11px;
  white-space: nowrap;
  text-overflow: clip;
}
.tone0 {
  background: var(--hf-soft-bg);
  color: var(--hf-soft-fg);
}
.tone1 {
  background: var(--info-soft-bg);
  color: var(--info-soft-fg);
}
.tone2 {
  background: var(--ok-soft-bg);
  color: var(--ok-soft-fg);
}
.tone3 {
  background: var(--lora-soft-bg);
  color: var(--lora-soft-fg);
}
.daybar-now {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  margin-left: -1px;
  background: var(--accent);
}
.daybar-hours {
  position: relative;
  height: 16px;
  font-size: 11px;
}
.daybar-hours > span {
  position: absolute;
  transform: translateX(-50%);
}
.daybar-hours > span:first-child {
  transform: none;
}
.daybar-hours > span:last-child {
  transform: translateX(-100%);
}
</style>
