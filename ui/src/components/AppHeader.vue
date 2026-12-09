<script setup lang="ts">
// The top line: the title link and the Masterclass link beside it, the "no call set" button, the status
// marks (lib/pills.ts, each a button that opens where it is set) with the count of unseen messages in their row,
// drawn before them (not on a phone, whose tab bar always carries it on the Messages and Email tabs or More; its room is
// kept while there are none, two digits wide, at the row's free side, so that nothing moves when it comes and no
// gap shows), the RX only switch and,
// last, Help & feedback (a button with the word, opening Neo's conversation in Messages; with `help` "mail",
// while contact with the project's server is off, the project's e-mail address as a mail link in its place, and with
// null, before the settings are known, neither); on a phone
// those words are in the tab bar's More menu (lib/layout.ts `wordsInHeader`), and so they are wherever they
// would cost a mark (`wordsFolded`). The switch never folds. The call and the version are shown in Settings,
// not here. The marks keep their order; when the row is too narrow the ones `foldAway` names are not drawn
// and a radio's mark with its frequency (DialMark) is drawn short. Their widths come from a hidden copy of the row, each form of
// each mark, measured whenever it or the room changes, before the frame is painted.
import { PROJECT_URL } from "@/lib/links";
import { PROJECT_MAIL, PROJECT_MAIL_LINK, type HelpWay } from "@/lib/projectserver";
import { masterclassUrl } from "@/lib/masterclass";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import DialMark from "@/components/DialMark.vue";
import TagMark from "@/components/TagMark.vue";
import MessageGlyph from "@/components/MessageGlyph.vue";
import RxSwitch from "@/components/RxSwitch.vue";
import { wordsFolded } from "@/composables/useHeaderWords";
import { useViewport } from "@/composables/useViewport";
import { locale, t } from "@/i18n";
import { wordsInHeader } from "@/lib/layout";
import { foldAway, type HeaderPill, type PillTarget } from "@/lib/pills";
import type { SendWhat } from "@/lib/dial";
import { radioFocus } from "@/lib/pills";
import type { RadioId } from "@/lib/radios";
import type { RxSwitch as RxSwitchState } from "@/lib/rxswitch";
import { unreadText } from "@/lib/unread";

const props = defineProps<{
  /** The station call from the settings; null until the daemon has reported it. */
  call: string | null;
  unread: number;
  /** The marks before the count. */
  pills?: readonly HeaderPill[];
  /** The RX only switch; null until the daemon has sent the settings. */
  rx?: RxSwitchState | null;
  /** Help & feedback (Neo, the default), the project's e-mail address while Neo is not offered, null for neither. */
  help?: HelpWay;
}>();
const emit = defineEmits<{
  messages: [];
  setup: [];
  open: [target: PillTarget, focus: string];
  transmit: [on: boolean];
  /** Help & feedback: Neo's conversation. */
  neo: [];
  /** A frequency chosen in a radio's menu, in Hz. */
  dial: [radio: RadioId, hz: number];
  /** Timetable ticked in a radio's menu: the radio follows its timetable again. */
  timetable: [radio: RadioId];
  /** Beacon now or Send status now from a radio's menu, on that radio only. */
  send: [radio: RadioId, what: SendWhat];
}>();

const { size, width } = useViewport();
const roomy = computed(() => wordsInHeader(size.value, width.value));
const words = computed(() => roomy.value && !wordsFolded.value);
/** The words' widths with their gaps, measured while they are drawn. */
const wordRoom = ref(0);
// another language has other words: they are drawn again to be measured
watch([locale, () => props.help], () => (wordsFolded.value = false));
/** Under this width a frequency may also be drawn to the 10 kHz. */
const NARROW = 390;
/** The widest count whose room the header keeps. */
const COUNT_ROOM = "99";
const head = ref<HTMLElement | null>(null);
const row = ref<HTMLElement | null>(null);
const copy = ref<HTMLElement | null>(null);
const folded = ref<ReadonlySet<HeaderPill["id"]>>(new Set());
const forms = ref<ReadonlyMap<HeaderPill["id"], number>>(new Map());
/** The forms of a mark the copy measures: the full one, and with a frequency the short and narrowest. */
const formsOf = (pill: HeaderPill): number[] => (pill.freq ? (width.value < NARROW ? [0, 1, 2] : [0, 1]) : [0]);

/** The marks' room: the row's and the words' together, less the words' while the marks fit beside them. */
function marksRoom(
  marks: readonly HeaderPill[],
  widths: number[][],
  header: HTMLElement,
  line: HTMLElement,
  gap: number,
) {
  if (words.value) {
    const between = parseFloat(getComputedStyle(header).columnGap) || 0;
    const drawn = [...header.querySelectorAll<HTMLElement>(":scope > .headword")];
    wordRoom.value = drawn.reduce((sum, word) => sum + word.getBoundingClientRect().width + between, 0);
  }
  const count = line.querySelector<HTMLElement>(":scope > .headmail");
  const countRoom = count === null ? 0 : count.getBoundingClientRect().width + gap;
  const room = line.getBoundingClientRect().width + 0.01 - countRoom + (words.value ? wordRoom.value : 0);
  const give = roomy.value && wordRoom.value > 0 && foldAway(marks, widths, room - wordRoom.value, gap).hidden.size > 0;
  if (give !== wordsFolded.value) wordsFolded.value = give;
  return room - (roomy.value && !give ? wordRoom.value : 0);
}

function fold(): void {
  const marks = props.pills ?? [];
  if (!row.value || !copy.value || !head.value || marks.length === 0) {
    wordsFolded.value = false;
    return;
  }
  const widths = marks.map((): number[] => []);
  for (const mark of copy.value.children)
    widths[Number((mark as HTMLElement).dataset["at"])]?.push(mark.getBoundingClientRect().width);
  const gap = parseFloat(getComputedStyle(row.value).columnGap) || 0;
  const next = foldAway(marks, widths, marksRoom(marks, widths, head.value, row.value, gap), gap);
  const same = next.hidden.size === folded.value.size && [...next.hidden].every((id) => folded.value.has(id));
  if (!same) folded.value = next.hidden;
  if ([...next.forms].some(([id, form]) => forms.value.get(id) !== form)) forms.value = next.forms;
}

let sizes: ResizeObserver | null = null;
watch([() => props.pills, width], fold, { flush: "post" });
watch([row, copy], ([shown, hidden]) => {
  sizes?.disconnect();
  if (typeof ResizeObserver !== "function" || !shown || !hidden) return;
  sizes = new ResizeObserver(fold);
  sizes.observe(shown);
  sizes.observe(hidden);
});
onMounted(fold);
onBeforeUnmount(() => sizes?.disconnect());
</script>

<template>
  <header ref="head" class="appheader">
    <span v-if="pills?.length" ref="copy" class="headpills-copy" aria-hidden="true">
      <template v-for="(pill, at) in pills" :key="pill.id">
        <TagMark v-for="form in formsOf(pill)" :key="form" :tone="pill.tone" :data-at="at"
          ><span v-if="form === 0 || !pill.freq">{{ t(pill.text, pill.textValues) }}</span
          ><span v-if="pill.freq" class="dialfreq" :class="{ tiny: form === 2 }">{{
            form === 2 ? pill.freq.tiny : pill.freq.text
          }}</span></TagMark
        >
      </template>
    </span>
    <h1>
      <a class="brand" :href="PROJECT_URL" target="_blank" rel="noopener" :title="t('header.project_title')"
        >Neo<b>APRS</b></a
      ><span class="beta">{{ t("header.beta") }}</span>
    </h1>
    <a
      v-if="words"
      class="headword headmasterclass"
      :href="masterclassUrl(locale)"
      target="_blank"
      rel="noopener noreferrer"
      >{{ t("header.masterclass") }}</a
    >
    <button v-if="call === ''" type="button" class="nocall" :title="t('header.no_call_title')" @click="emit('setup')">
      <span class="nocall-text">{{ t("header.no_call") }}</span>
    </button>
    <span v-if="pills?.length || size !== 'phone'" ref="row" class="headpills">
      <template v-for="pill in (pills ?? []).filter((one) => !folded.has(one.id))" :key="pill.id">
        <DialMark
          v-if="pill.dials?.length"
          :pill="pill"
          :form="forms.get(pill.id) ?? 0"
          @choose="(radio, hz) => emit('dial', radio, hz)"
          @timetable="(radio) => emit('timetable', radio)"
          @settings="
            (radio) =>
              pill.target !== null && emit('open', pill.target, radio === null ? pill.focus : radioFocus({ id: radio }))
          "
          @send="(radio, what) => emit('send', radio, what)"
        />
        <TagMark
          v-else
          :as="pill.target === null ? 'span' : 'button'"
          :tone="pill.tone"
          :class="['headpill', `pill-${pill.id}`]"
          :title="t(pill.title, pill.titleValues)"
          :aria-label="pill.label === undefined ? undefined : t(pill.label, pill.textValues)"
          :role="pill.target === null ? 'status' : undefined"
          @click="pill.target !== null && emit('open', pill.target, pill.focus)"
          >{{ t(pill.text, pill.textValues) }}</TagMark
        >
      </template>
      <TagMark
        v-if="size !== 'phone'"
        as="button"
        class="badge headmail"
        :class="{ 'headmail-off': unread === 0 }"
        :title="unread > 0 ? t('header.unread_open', { n: unread }) : undefined"
        :aria-hidden="unread === 0 || undefined"
        :tabindex="unread === 0 ? -1 : undefined"
        @click="unread > 0 && emit('messages')"
      >
        <MessageGlyph :size="16" />
        <span class="twowords"
          ><span>{{ unread }}</span
          ><span class="twowords-off" aria-hidden="true">{{ COUNT_ROOM }}</span></span
        ><span v-if="unread > 0" class="sr-only"> {{ unreadText(unread) }}</span>
      </TagMark>
    </span>
    <RxSwitch
      v-if="rx"
      :rx="rx"
      @transmit="emit('transmit', $event)"
      @open="(target, focus) => emit('open', target, focus)"
    />
    <a v-if="words && help === 'mail'" class="btn headword headhelp" :href="PROJECT_MAIL_LINK">{{ PROJECT_MAIL }}</a>
    <button v-else-if="words && help !== null" type="button" class="btn headword headhelp" @click="emit('neo')">
      {{ t("header.help") }}
    </button>
  </header>
</template>
