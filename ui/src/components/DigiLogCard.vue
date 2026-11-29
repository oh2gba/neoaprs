<script setup lang="ts">
// The list of what was repeated and passed as a card over the map, opened from the map menu. It
// shows the same list as the Repeating tab (DigiLog) and behaves like the Packets card: closes with
// its cross or Esc, can be moved and resized, and is a bottom sheet on a phone.
import { ref } from "vue";
import CardSizer from "@/components/CardSizer.vue";
import DigiLog from "@/components/DigiLog.vue";
import IconButton from "@/components/IconButton.vue";
import { SIZE_KEYS, useCardSize } from "@/composables/useCardSize";
import { useFreeDrag } from "@/composables/useFreeDrag";
import { t } from "@/i18n";

const props = withDefaults(defineProps<{ movable?: boolean }>(), { movable: false });
const emit = defineEmits<{ close: [] }>();
const root = ref<HTMLElement | null>(null);
const drag = useFreeDrag(root, "repeatingplace", () => props.movable);
/** The smallest size at which the list stays readable. */
const LEAST = { width: 380, height: 240 };
const sizing = useCardSize(root, "repeatingsize", LEAST, drag, () => props.movable);
const listeners = { ...drag.on, keydown: (event: KeyboardEvent) => (drag.on.keydown(event), sizing.keydown(event)) };
</script>

<template>
  <section
    ref="root"
    class="card digilogcard"
    :class="{ moved: drag.moved.value, movable, sized: sizing.sized.value }"
    :style="{ ...drag.style.value, ...sizing.style.value }"
    :aria-keyshortcuts="movable ? SIZE_KEYS : undefined"
    :aria-label="t('digipeater.log.card_label')"
    v-on="listeners"
  >
    <header class="card-head" :title="movable ? t('station.card.size_title') : undefined">
      <div class="card-title">
        <span class="card-call"
          ><strong>{{ t("digipeater.log.title") }}</strong></span
        >
      </div>
      <IconButton kind="close" class="card-close" :label="t('iconbutton.close')" @click="emit('close')" />
    </header>
    <div class="card-body">
      <div class="scroll" tabindex="0"><DigiLog /></div>
    </div>
    <CardSizer :sizing="sizing" />
  </section>
</template>
