<script setup lang="ts">
// A radio's mark of the top bar (lib/pills.ts `dials`): a button that opens its menu (DialMenu) under it, the
// same for every radio type. Where the frequency is set here it has the radio's name and a frequency part in
// the room of "000.000" in tabular figures, so that a new frequency moves nothing; in the short form the
// frequency alone, the name in its accessible name. Enter, Space or Arrow Down opens the menu; Escape gives the focus back.
import { ref } from "vue";
import DialMenu from "@/components/DialMenu.vue";
import TagMark from "@/components/TagMark.vue";
import { t } from "@/i18n";
import type { SendWhat } from "@/lib/dial";
import type { HeaderPill } from "@/lib/pills";
import type { RadioId } from "@/lib/radios";

defineProps<{ pill: HeaderPill; form: number }>();
const emit = defineEmits<{
  choose: [radio: RadioId, hz: number];
  timetable: [radio: RadioId];
  settings: [radio: RadioId | null];
  send: [radio: RadioId, what: SendWhat];
}>();

const mark = ref<InstanceType<typeof TagMark> | null>(null);
const open = ref(false);
const at = ref({ x: 0, y: 0 });
const element = (): HTMLElement | null => (mark.value?.$el as HTMLElement | undefined) ?? null;

function show(): void {
  const box = element()?.getBoundingClientRect();
  at.value = { x: box?.left ?? 0, y: (box?.bottom ?? 0) + 4 };
  open.value = true;
}
function toggle(): void {
  if (open.value) open.value = false;
  else show();
}
function key(event: KeyboardEvent): void {
  if (event.key !== "ArrowDown" || open.value) return;
  event.preventDefault();
  show();
}
/** A press on the mark while its menu is open closes it by the click alone. */
function press(event: PointerEvent): void {
  if (open.value) event.stopPropagation();
}
</script>

<template>
  <TagMark
    ref="mark"
    as="button"
    :tone="pill.tone"
    :class="['headpill', 'dialmark', `pill-${pill.id}`]"
    :title="t(pill.title, pill.titleValues)"
    :aria-label="pill.freq?.label ?? t(pill.label ?? pill.text, pill.textValues)"
    aria-haspopup="menu"
    :aria-expanded="open"
    @click="toggle"
    @keydown="key"
    @pointerdown="press"
    ><template v-if="pill.freq"
      ><span v-if="form === 0" class="dialname">{{ t(pill.text, pill.textValues) }}</span
      ><span class="dialfreq" :class="{ muted: pill.freq.muted, tiny: form === 2 }">{{
        form === 2 ? pill.freq.tiny : pill.freq.text
      }}</span></template
    ><template v-else>{{ t(pill.text, pill.textValues) }}</template></TagMark
  >
  <Teleport v-if="open" to="body">
    <DialMenu
      :dials="pill.dials ?? []"
      :x="at.x"
      :y="at.y"
      :trigger="element()"
      :label="pill.freq?.label ?? t(pill.label ?? pill.text, pill.textValues)"
      @close="open = false"
      @choose="(radio, hz) => emit('choose', radio, hz)"
      @timetable="(radio) => emit('timetable', radio)"
      @settings="(radio) => emit('settings', radio)"
      @send="(radio, what) => emit('send', radio, what)"
    />
  </Teleport>
</template>
