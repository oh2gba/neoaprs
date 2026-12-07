<script setup lang="ts">
// One test of the box Tests, the same among the planned and the past tests: when it is on the page's clock with
// its zone (and how long until it, for a planned one), the dial and the calls, and the note on one line with the
// whole text in the title. The column on the right holds the test's button (the slot) and keeps its width.
import TagMark from "@/components/TagMark.vue";
import { t } from "@/i18n";
import { inText, noteOf, whenText, type SkedGroup } from "@/lib/skeds";

defineProps<{ group: SkedGroup; now?: number }>();
</script>

<template>
  <li class="sked" :class="{ mine: group.ours.length > 0 }">
    <div class="sked-main">
      <p class="sked-when">
        <strong>{{ whenText(group.from, group.to) }}</strong>
        <template v-if="now !== undefined">
          {{ " " }}<span class="muted sked-in">{{ inText(group.from, now) }}</span>
        </template>
      </p>
      <p class="sked-line">
        <span class="mono sked-dial">{{ group.dial }}</span>
        <span v-for="r in group.rows" :key="r.id" class="sked-call">
          <strong class="mono">{{ r.call }}</strong>
          <TagMark v-if="r.ours" tone="outline">{{ t("skeds.ours") }}</TagMark>
        </span>
      </p>
      <p v-if="noteOf(group) !== ''" class="sked-note muted" :title="noteOf(group)">{{ noteOf(group) }}</p>
    </div>
    <div class="sked-actions">
      <slot />
    </div>
  </li>
</template>
