<script setup lang="ts">
// Ask around, the first box of the Nearby tab: one general APRS query to the stations in radio
// range (the daemon's services/generalask.py), in one row (SendOnRow.vue): the query chosen in plain
// words, the radio it goes on (while several can send; the choice is remembered) and **Ask**. Two quiet lines of fixed height follow:
// what was asked, when and by what path, and how many stations that had been quiet for ten minutes
// spoke in the two minutes after. The query goes once on the chosen radio, by its path. Ask is
// off, with the reason in its title, in RX only, while the radio is not connected and for the
// minute after a query of the same kind on it.
import { computed, ref, watch } from "vue";
import SendOnRow from "@/components/SendOnRow.vue";
import TabInfo from "@/components/TabInfo.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCommandInFlight } from "@/composables/useInFlight";
import { usePersisted, usePersistedText } from "@/composables/usePersisted";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { errorReason } from "@/i18n/errortext";
import { GENERAL_KINDS, askLines, generalWait, queryOf } from "@/lib/askaround";
import { radioChoices, radiosBlockedReason, radiosNamed } from "@/lib/sendon";

const { general, receiveOnly, send, lastError, now } = useDaemonContext();
const radios = useRadios();
const { told, byId, named, senders, severalSenders: several } = radios;
const kind = usePersisted("ask.kind", GENERAL_KINDS[0] ?? "aprs", GENERAL_KINDS);
const picked = usePersistedText("ask.radio", "", 12);
/** The radio the query goes on: the one chosen while it can send, else the first that can. */
const chosen = computed(() => senders.value.find((radio) => String(radio.id) === picked.value) ?? senders.value[0]);
/** The radios the query goes on: the chosen one while several can send, else the one that can. */
const on = computed(() => (several.value && chosen.value !== undefined ? [chosen.value] : senders.value));
/** The Send on list: an entry per radio that can send while several can. */
const choices = computed(() => (several.value ? radioChoices(senders.value) : []));
const refusal = ref("");

/** The wait of a kind is per radio; Ask waits for every radio the query would go on. */
const wait = computed(() =>
  generalWait(
    general.value,
    kind.value,
    on.value.map((radio) => radio.id),
    now.value,
  ),
);
/** Why nothing may go: no radio of it is connected, or none exist; undefined until radios are
 * known. */
const offline = computed(() => radiosBlockedReason(on.value, named, told.value));
/** Why Ask is off, undefined when it may go. */
const why = computed(() => {
  if (receiveOnly.value) return t("error.transmit.off");
  return offline.value ?? (wait.value > 0 ? t("nearby.ask_wait", { seconds: wait.value }) : undefined);
});
/** The two lines; the first names the radios the latest query went on where radios are named. */
const lines = computed(() => {
  const found = askLines(general.value, refusal.value, now.value);
  const name = found.refused ? "" : radiosNamed(general.value?.asked.at(-1)?.radios ?? [], byId, named);
  return name === "" ? found : { ...found, line: t("radio.line", { name, line: found.line }) };
});

watch(lastError, (toast) => {
  if (toast?.cmd === "general_query") refusal.value = errorReason(toast, radios);
});
watch(
  () => general.value?.asked.at(-1)?.at,
  () => (refusal.value = ""),
);

const asking = useCommandInFlight("general_query", () => general.value?.asked.at(-1)?.at);

function ask(): void {
  if (why.value !== undefined) return;
  refusal.value = "";
  const radio = several.value ? chosen.value?.id : undefined;
  asking.run(() =>
    send(
      radio === undefined
        ? { cmd: "general_query", kind: kind.value }
        : { cmd: "general_query", kind: kind.value, radio },
    ),
  );
}
</script>

<template>
  <fieldset class="nearby-section nearby-ask">
    <legend class="boxhead nearby-head">
      <span>{{ t("nearby.ask") }}</span>
      <TabInfo scene="nearby.ask" />
    </legend>
    <SendOnRow
      id="ask-send-on"
      class="ask-row"
      :choices="choices"
      :model-value="String(chosen?.id ?? '')"
      @update:model-value="picked = $event"
    >
      <template #lead>
        <select v-model="kind" class="input ask-kind" :aria-label="t('nearby.ask_kind_label')" :title="queryOf(kind)">
          <option v-for="k in GENERAL_KINDS" :key="k" :value="k" :title="queryOf(k)">
            {{ t(`nearby.ask_kind.${k}`) }}
          </option>
        </select>
      </template>
      <button
        type="button"
        class="btn"
        :disabled="why !== undefined || asking.busy.value"
        :title="why || t('nearby.ask_title', { query: queryOf(kind) })"
        @click="ask"
      >
        {{ t("nearby.ask_button") }}
      </button>
    </SendOnRow>
    <p class="ask-line" :class="lines.refused ? 'warn' : 'muted'" :title="lines.title || undefined">{{ lines.line }}</p>
    <p class="ask-line muted" :title="lines.countTitle || undefined">{{ lines.count }}</p>
  </fieldset>
</template>
