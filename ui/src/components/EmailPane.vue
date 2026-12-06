<script setup lang="ts">
// The Email tab: a mail list laid out like the Bulletins tab. Check email (`get`) asks the
// gateway to resend the mail it kept. While there is more than one way for a mail to leave (several sending radios,
// or a radio and the Internet while it carries), a Send on list chooses it (setting `email/radio`, applied at once;
// "0" is the Internet): a mail goes out on that way and no other. Two group boxes: Mail, with the tab's (i) beside
// its title, Check email and Send on, the list (EmailList), which takes the height, and under it the people who may
// mail the station (EmailPeople), folded until opened and remembered by this browser; and the compose box
// (EmailCompose), always at the bottom. Everything goes as messages to EMAIL-2 (composables/useEmail.ts).
import { computed, useId } from "vue";
import EmailCompose from "@/components/EmailCompose.vue";
import EmailList from "@/components/EmailList.vue";
import EmailPeople from "@/components/EmailPeople.vue";
import InfoTip from "@/components/InfoTip.vue";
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
/** The list's id, which the label Send on points at. */
const listId = useId();
/** The box's title, which names it. */
const titleId = useId();
const peopleOpen = usePersistedFlag("settings.fold.email-people", ["open", "folded"], false);
/** The way the list shows: the one the setting names (or the one just picked), else the one in force. */
const shown = computed(() => {
  if (choices.value.some((one) => one.value === chosen.value)) return chosen.value;
  const now = way.value;
  return now === null ? "" : now.kind === "internet" ? INTERNET_CHOICE : String(now.radio.id);
});

/** A way picked in the list is stored at once; it reverts when the daemon refuses it. */
function pick(event: Event): void {
  if (event.target instanceof HTMLSelectElement) settings.change({ [KEY]: event.target.value });
}
const checking = computed(() => checkingMail(props.thread));
const away = computed(() => offline.value ?? (checking.value ? t("email.checking") : undefined));
</script>

<template>
  <div class="mailpane">
    <fieldset class="mailbox" :aria-labelledby="titleId">
      <legend class="boxhead">
        <span :id="titleId">{{ t("email.list") }}</span>
        <InfoTip :label="t('email.about')">
          <span class="info-line">{{ t("email.about_gateway", { unconfirmed: t("email.state.unconfirmed") }) }}</span>
          <span class="info-line">{{ t("email.about_check", { check: t("email.check") }) }}</span>
        </InfoTip>
      </legend>
      <div class="mail-bar">
        <button type="button" class="btn" :disabled="away !== undefined" :title="away" @click="emit('get')">
          {{ t("email.check") }}
        </button>
        <div v-if="choices.length > 0" class="pathbox mail-radio">
          <label :for="listId" class="path-label">{{ t("radio.send_on") }}</label>
          <select :id="listId" class="input" :value="shown" @change="pick">
            <option v-for="one in choices" :key="one.value" :value="one.value">{{ one.name }}</option>
          </select>
        </div>
      </div>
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
      <EmailPeople
        :people="people"
        :call="status?.call ?? ''"
        :connected="offline === undefined"
        :open="peopleOpen"
        @folded="peopleOpen = $event"
        @add="(name, address) => emit('addPerson', name, address)"
        @remove="emit('removePerson', $event)"
      />
    </fieldset>
    <EmailCompose
      :connected="offline === undefined"
      :offline="offline"
      :addresses="addresses"
      :names="people.map((person) => person.name)"
      @send="(to, text) => emit('send', to, text)"
      @forget="emit('forget', $event)"
    />
  </div>
</template>
