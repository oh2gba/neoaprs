<script setup lang="ts">
// The people who may mail the station (useEmail `people`), in a fold of the Email tab (`open`; `folded` reports it)
// that opens above its heading, which so stays where it is, with
// its (i) beside the heading (EmailPane, never a button inside the fold's heading); each with the shortcut name,
// the address, Copy for the text that tells them how to mail the station (lib/email.ts `mailInstructions`) and a
// remove button that asks twice; under them one row (SendOnRow.vue): the two fields, the way the message to the
// gateway goes (`choices`, `way`; a pick is `way`) and Add. The gateway answers "name added." and the row
// says so; until then it waits.
import { computed, onBeforeUnmount, ref, watch } from "vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import IconButton from "@/components/IconButton.vue";
import SendOnRow from "@/components/SendOnRow.vue";
import TwoWords from "@/components/TwoWords.vue";
import { useSure } from "@/composables/useSure";
import { t } from "@/i18n";
import { canAddPerson, mailInstructions, type MailPerson } from "@/lib/email";
import { copyText } from "@/lib/clipboard";
import type { SendChoice } from "@/lib/sendon";

const props = withDefaults(
  defineProps<{
    people: readonly MailPerson[];
    call: string;
    connected: boolean;
    open?: boolean;
    choices?: readonly SendChoice[];
    way?: string;
  }>(),
  { open: undefined, choices: () => [], way: "" },
);
const emit = defineEmits<{
  add: [name: string, address: string];
  remove: [name: string];
  folded: [open: boolean];
  way: [value: string];
}>();

const name = ref("");
const address = ref("");
const sure = useSure<string>();
const copied = ref<string | null>(null);
let timer: ReturnType<typeof setTimeout> | undefined;
onBeforeUnmount(() => clearTimeout(timer));

const shown = ref(props.open === true);
watch(
  () => props.open,
  (open) => {
    if (open) shown.value = true;
  },
);

function folded(open: boolean): void {
  shown.value = open;
  emit("folded", open);
}

const ready = computed(() => props.connected && canAddPerson(name.value, address.value));

function submit(): void {
  if (!ready.value) return;
  emit("add", name.value.trim(), address.value.trim());
  name.value = "";
  address.value = "";
}

async function copy(person: MailPerson): Promise<void> {
  if (!(await copyText(mailInstructions(person, props.call)))) return;
  copied.value = person.name;
  clearTimeout(timer);
  timer = setTimeout(() => (copied.value = null), 2000);
}
</script>

<template>
  <div class="mail-people">
    <div v-show="shown" class="mail-people-body">
      <ul v-if="people.length > 0" class="people" :aria-label="t('email.people')">
        <li v-for="person in people" :key="person.name" class="person">
          <span class="person-name mono">{{ person.name }}</span>
          <span class="person-address mono">{{ person.address }}</span>
          <span v-if="!person.added" class="person-state muted">{{ t("email.people.waiting") }}</span>
          <span class="grow" />
          <button type="button" class="btn small" @click="copy(person)">
            <TwoWords :second="copied === person.name">
              <template #first>{{ t("email.people.copy") }}</template>
              <template #second>{{ t("email.people.copied") }}</template>
            </TwoWords>
          </button>
          <IconButton
            kind="delete"
            :armed="sure.armed.value === person.name"
            :label="t('email.people.remove', { name: person.name })"
            @click="sure.press(person.name, () => emit('remove', person.name))"
          />
        </li>
      </ul>
      <form class="person-add" :aria-label="t('email.people.add')" @submit.prevent="submit">
        <SendOnRow :choices="choices" :model-value="way" @update:model-value="emit('way', $event)">
          <template #lead>
            <input
              v-model="name"
              class="input mono"
              type="text"
              :aria-label="t('email.people.name')"
              :placeholder="t('email.people.name')"
              autocomplete="off"
              spellcheck="false"
            />
            <input
              v-model="address"
              class="input mono"
              type="text"
              :aria-label="t('email.field.address')"
              :placeholder="t('email.field.address')"
              autocomplete="off"
              spellcheck="false"
            />
          </template>
          <button type="submit" class="btn" :disabled="!ready">{{ t("email.people.add") }}</button>
        </SendOnRow>
      </form>
    </div>
    <DisclosureBox class="upfold" :title="t('email.people')" :open="open" @folded="folded" />
  </div>
</template>
