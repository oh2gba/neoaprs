<script setup lang="ts">
// A scene of a gateway's pop-up (PairInfo). A station on the first radio sends with the path as it
// is typed over it; the gateway, your station under its call, is between the two radios. With the
// gateway's call in the path the packet crosses to the second radio, its path as sent under it and
// a tick; with `stopped` the path does not name the call and the way to the second radio is
// crossed out. Drawn in the help pictures' style (styles/helppictures.css), 300 wide so that its
// words keep their size in the dialog of a phone; a radio's name is cut to fit its box (never in
// the dialog's title).
import { computed } from "vue";
import HelpLabel from "@/help/HelpLabel.vue";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";

const props = defineProps<{ first: string; second: string; call: string; stopped?: boolean }>();
const NAME_MAX = 11;
const cut = (name: string): string => (name.length > NAME_MAX ? `${name.slice(0, NAME_MAX - 1)}…` : name);
const a = computed(() => cut(props.first));
const b = computed(() => cut(props.second));
/** The path as the sender types it, and as the gateway sends it on. */
const typed = computed(() => (props.stopped ? "WIDE2-1" : `${props.call},WIDE2-1`));
const sent = computed(() => `${props.call}*,WIDE2-1`);
/** A pill as wide as its text: 7 px a character of the 11 px label, and room at each side. */
const pill = (text: string): number => text.length * 7 + 10;
</script>

<template>
  <svg
    class="hp pairpic"
    :class="stopped ? 'pairpic-stays' : 'pairpic-crosses'"
    :viewBox="stopped ? '0 0 300 60' : '0 0 300 84'"
    role="img"
    :aria-label="
      stopped
        ? t('settings.pair.explain.picture_stop', { first, call })
        : t('settings.pair.explain.picture', { first, second, call })
    "
  >
    <rect class="hp-solid" x="2" y="2" :width="pill(typed)" height="18" rx="4" />
    <HelpLabel :x="7" :y="15" :text="typed" start />
    <rect class="hp-card" x="2" y="26" width="86" height="30" rx="6" />
    <text class="hp-word hp-word-strong" x="45" y="46">{{ a }}</text>
    <path class="hp-flow" :d="arrow(90, 41, 112, 41)" />
    <rect class="hp-frame" x="114" y="26" width="72" height="30" rx="8" />
    <HelpLabel :x="150" :y="45" :text="call" />
    <g :class="{ 'hp-faded': stopped }">
      <rect class="hp-card" x="212" y="26" width="86" height="30" rx="6" />
      <text class="hp-word hp-word-strong" x="255" y="46">{{ b }}</text>
    </g>
    <template v-if="stopped">
      <path class="hp-dim hp-dash" :d="arrow(188, 41, 210, 41)" />
      <path class="hp-bad" d="M193 35l10 12m0-12l-10 12" />
    </template>
    <template v-else>
      <path class="hp-flow" :d="arrow(188, 41, 210, 41)" />
      <path class="hp-ok" d="M264 13l5 5 10-10" />
      <rect class="hp-solid" :x="298 - pill(sent)" y="62" :width="pill(sent)" height="18" rx="4" />
      <HelpLabel :x="303 - pill(sent)" :y="75" :text="sent" start />
    </template>
  </svg>
</template>
