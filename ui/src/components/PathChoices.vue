<script setup lang="ts">
// The digipeaters the path builder offers: those heard, or those seen next to the last named one
// (`after`). One line each: the call, then how many packets it repeated or how many stations it
// was seen next to, when it was last heard direct and how far it is. A click picks it; `off` turns
// the list off (two named already). The list has a fixed height and scrolls.
import { computed } from "vue";
import { t } from "@/i18n";
import { ageText, NONE } from "@/lib/format";
import type { HopChoice } from "@/lib/pathbuilder";
import { distanceWithUnit } from "@/lib/units";

const props = defineProps<{ choices: HopChoice[]; after: string | null; now: number; off: boolean }>();
const emit = defineEmits<{ pick: [call: string] }>();

const heading = computed(() =>
  props.after === null ? t("pathbuilder.heard") : t("pathbuilder.next_to", { call: props.after }),
);
const facts = (choice: HopChoice): string =>
  [String(choice.count), choice.at === null ? NONE : ageText(choice.at, props.now), distanceWithUnit(choice.km)].join(
    " · ",
  );
</script>

<template>
  <section class="pathbuild-choices">
    <h3 class="pathbuild-heading">{{ heading }}</h3>
    <ul class="pathbuild-list" :aria-label="heading">
      <li v-for="choice in choices" :key="choice.call">
        <button type="button" class="pathbuild-choice" :disabled="off" @click="emit('pick', choice.call)">
          <span class="mono pathbuild-call">{{ choice.call }}</span>
          <span class="pathbuild-facts">{{ facts(choice) }}</span>
        </button>
      </li>
      <li v-if="choices.length === 0" class="pathbuild-none muted">{{ NONE }}</li>
    </ul>
  </section>
</template>
