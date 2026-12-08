<script setup lang="ts">
// What a device on the network sees before it is let in: an access key field and a button. A
// wrong key is reported under the field; the right one gets a session and the page opens. `closed`
// (no key is taken: network access is off) leaves the field out and says to open the page from NeoAPRS.
import { onMounted, ref } from "vue";
import { t } from "@/i18n";
import { login } from "@/lib/access";

withDefaults(defineProps<{ closed?: boolean }>(), { closed: false });
const emit = defineEmits<{ opened: [] }>();
const key = ref("");
const error = ref("");
const busy = ref(false);
const field = ref<HTMLInputElement | null>(null);

onMounted(() => field.value?.focus());

async function submit(): Promise<void> {
  if (busy.value || key.value.trim() === "") return;
  busy.value = true;
  error.value = await login(key.value);
  busy.value = false;
  if (error.value === "") emit("opened");
}
</script>

<template>
  <p v-if="closed" class="keyscreen" role="status">{{ t("settings.key_screen.from_neoaprs") }}</p>
  <form v-else class="keyscreen" novalidate @submit.prevent="submit">
    <input
      id="access-key"
      ref="field"
      v-model="key"
      class="input"
      type="text"
      name="key"
      autocomplete="off"
      autocapitalize="none"
      spellcheck="false"
      :placeholder="t('settings.key_screen.placeholder')"
      :aria-label="t('settings.key_screen.label')"
      :aria-invalid="error !== ''"
      @input="error = ''"
    />
    <button class="btn primary" type="submit" :disabled="busy || key.trim() === ''">
      {{ t("settings.key_screen.open") }}
    </button>
    <p v-if="error" class="field-error" role="alert">{{ error }}</p>
  </form>
</template>
