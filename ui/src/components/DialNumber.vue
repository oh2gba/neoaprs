<script setup lang="ts">
// The number of a dial in MHz (`7.0541`, a comma too) under DialSelect. The row is always there, so
// that nothing moves: greyed with the chosen dial's number while a dial of the list is chosen, open for
// typing once Other is (`typed`). `number` is what the field shows; `commit` is the number finished on
// leaving the field or, with `apply`, on Enter; `wrong` marks a number that is no dial.
import { t } from "@/i18n";
import { confirms } from "@/lib/ime";

const props = withDefaults(
  defineProps<{
    id: string;
    number: string;
    typed: boolean;
    wrong?: boolean;
    disabled?: boolean;
    apply?: boolean;
  }>(),
  { wrong: false, disabled: false, apply: false },
);
const emit = defineEmits<{ "update:number": [text: string]; commit: [] }>();

function enter(event: KeyboardEvent): void {
  if (!props.apply || !confirms(event)) return;
  event.preventDefault();
  emit("commit");
}
</script>

<template>
  <div class="field" :class="{ invalid: wrong, disabled: disabled || !typed }">
    <label :for="id">{{ t("skeds.dial") }}</label>
    <div class="field-control">
      <input
        :id="id"
        :value="number"
        class="input mono"
        :class="{ invalid: wrong }"
        type="text"
        inputmode="decimal"
        autocomplete="off"
        spellcheck="false"
        :disabled="disabled || !typed"
        @input="emit('update:number', ($event.target as HTMLInputElement).value)"
        @blur="emit('commit')"
        @keydown.enter="enter"
      />
      <span class="unit muted">{{ t("dial.unit") }}</span>
    </div>
  </div>
</template>
