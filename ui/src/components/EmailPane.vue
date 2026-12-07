<script setup lang="ts">
// The Email tab, three group boxes: the box to write in (EmailCompose) with the tab's (i) beside its title; Mail with
// Check email as its first row and the list (EmailList), which takes the height; and the people who may mail the
// station (EmailPeople), folded until opened and remembered by this browser. Everything for the gateway goes one way,
// so the three rows that send (SendOnRow.vue) show the same Send on list while a mail has more than one way to leave
// (setting `email/radio`, applied at once; "0" is the Internet).
import { computed, useId } from "vue";
import EmailCompose from "@/components/EmailCompose.vue";
import EmailList from "@/components/EmailList.vue";
import EmailPeople from "@/components/EmailPeople.vue";
import TabInfo from "@/components/TabInfo.vue";
import SendOnRow from "@/components/SendOnRow.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { usePersistedFlag } from "@/composables/usePersisted";
import { useRadios } from "@/composables/useRadios";
import { radioBlockedReason } from "@/lib/compose";
import { internetCarries } from "@/lib/messages";
import { INTERNET_CHOICE, checkingMail, mailWay, type MailPerson } from "@/lib/email";
import type { MessageRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    thread: readonly MessageRow[];
    addresses: readonly string[];
    people?: readonly MailPerson[];
    freshAfter?: number;
  }>(),
  {
    freshAfter: Number.MAX_SAFE_INTEGER,
    people: () => [],
  },
);
const { heardDirect, settings, igate, status } = useDaemonContext();
const emit = defineEmits<{
  send: [to: string, text: string];
  forget: [name: string];
  get: [];
  retry: [id: number];
  cancel: [id: number];
  delete: [id: number];
  addPerson: [name: string, address: string];
  removePerson: [name: string];
}>();

/** The setting that holds the email radio's id, or "0" for the Internet. */
const KEY = "email/radio";
const radios = useRadios();
/** The radio email goes on, as the daemon reports it; null while no sending radio is on or the Internet is the way. */
const mail = computed(() => radios.email.value);
const named = computed(() => mail.value !== null && radios.named(mail.value.id));
const carries = computed(() => internetCarries(igate.value));
const chosen = computed(() => settings.draft[KEY] ?? "");
/** How a mail leaves now, as the daemon decides it; null while there is no way. */
const way = computed(() => mailWay(chosen.value, mail.value, radios.senders.value.length, carries.value));
/** Why email cannot go: the Internet does not carry, or no radio to send on, or its link is down; undefined when it can. */
const offline = computed(() =>
  way.value?.kind === "internet"
    ? carries.value
      ? undefined
      : t("email.internet_down")
    : radioBlockedReason(mail.value, named.value),
);
/** The Internet is offered while it carries, and while it is the choice. */
const internetListed = computed(() => carries.value || chosen.value === INTERNET_CHOICE);
/** The ways offered in the list: every sending radio, and the Internet; none while there is only one way. */
const choices = computed(() => {
  const ways = [
    ...radios.senders.value.map((radio) => ({ value: String(radio.id), name: radio.name })),
    ...(internetListed.value ? [{ value: INTERNET_CHOICE, name: t("email.internet") }] : []),
  ];
  return ways.length > 1 ? ways : [];
});
/** The box's title, which names it. */
const titleId = useId();
const peopleOpen = usePersistedFlag("settings.fold.email-people", ["open", "folded"], false);
/** The way the list shows: the one the setting names (or the one just picked), else the one in force. */
const shown = computed(() => {
  if (choices.value.some((one) => one.value === chosen.value)) return chosen.value;
  const now = way.value;
  return now === null ? "" : now.kind === "internet" ? INTERNET_CHOICE : String(now.radio.id);
});

/** A way picked in a list is stored at once; it reverts when the daemon refuses it. */
function pick(value: string): void {
  settings.change({ [KEY]: value });
}
const checking = computed(() => checkingMail(props.thread));
const away = computed(() => offline.value ?? (checking.value ? t("email.checking") : undefined));
</script>

<template>
  <div class="mailpane">
    <EmailCompose
      :connected="offline === undefined"
      :offline="offline"
      :addresses="addresses"
      :names="people.map((person) => person.name)"
      :choices="choices"
      :way="shown"
      @send="(to, text) => emit('send', to, text)"
      @forget="emit('forget', $event)"
      @way="pick"
    >
      <template #legend><TabInfo scene="email.write" /></template>
    </EmailCompose>
    <fieldset class="mailbox" :aria-labelledby="titleId">
      <legend class="boxhead">
        <span :id="titleId">{{ t("email.list") }}</span>
        <TabInfo scene="email.mail" />
      </legend>
      <SendOnRow class="mail-check-row" :choices="choices" :model-value="shown" @update:model-value="pick">
        <button type="button" class="btn mail-check" :disabled="away !== undefined" :title="away" @click="emit('get')">
          {{ t("email.check") }}
        </button>
      </SendOnRow>
      <EmailList
        :thread="thread"
        :people="people"
        :fresh-after="freshAfter"
        :heard-direct="heardDirect"
        :offline="offline"
        @retry="emit('retry', $event)"
        @cancel="emit('cancel', $event)"
        @delete="emit('delete', $event)"
      />
    </fieldset>
    <fieldset class="peoplebox">
      <span class="peoplebox-info"><TabInfo scene="email.people" /></span>
      <EmailPeople
        :people="people"
        :call="status?.call ?? ''"
        :connected="offline === undefined"
        :open="peopleOpen"
        :choices="choices"
        :way="shown"
        @folded="peopleOpen = $event"
        @way="pick"
        @add="(name, address) => emit('addPerson', name, address)"
        @remove="emit('removePerson', $event)"
      />
    </fieldset>
  </div>
</template>
