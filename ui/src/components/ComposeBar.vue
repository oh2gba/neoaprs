<script setup lang="ts">
// The form box used on every tab that has a form: a fieldset with `label` as legend and the fields
// in the default slot, the last of them the row that sends (SendOnRow.vue: the radio, the button
// and the counter). The slot `legend` goes beside the title (the tab's (i)).
// `inline` is the chat line under a conversation: no box or legend, one growing field, then the
// counter (LeftCounter, room kept for `leftMax`) and the button (slot `buttons`). The focused
// field is scrolled into view so that a phone keyboard does not hide it. The form emits `submit`.
import LeftCounter from "@/components/LeftCounter.vue";

defineProps<{ label: string; left?: number; leftMax?: number; leftTitle?: string; inline?: boolean }>();
const emit = defineEmits<{ submit: [] }>();

/** Wait for the on-screen keyboard, then scroll the focused field into view (the page is 100dvh
 * high). */
function seen(event: FocusEvent): void {
  const field = event.target;
  if (field instanceof HTMLElement) window.setTimeout(() => field.scrollIntoView?.({ block: "nearest" }), 300);
}
</script>

<template>
  <form
    class="composebar"
    :class="{ boxed: !inline }"
    :aria-label="label"
    @submit.prevent="emit('submit')"
    @focusin="seen"
  >
    <component :is="inline ? 'div' : 'fieldset'" class="composebox">
      <legend v-if="!inline" class="boxhead">
        <span>{{ label }}</span><slot name="legend" />
      </legend>
      <div class="composebar-fields" :class="{ grow: inline }"><slot /></div>
      <div v-if="inline || $slots.buttons || left !== undefined" class="composebar-foot">
        <LeftCounter v-if="left !== undefined" :left="left" :max="leftMax ?? Math.max(left, 0)" :title="leftTitle" />
        <slot name="buttons" />
      </div>
    </component>
  </form>
</template>
