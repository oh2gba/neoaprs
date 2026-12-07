<script setup lang="ts">
// The box Tests of the conversation Sked, above its chat: the project's test board (topic `skeds`), the planned
// tests nearest first. Its head folds as every box's (SettingsGroup, kept in this browser for the tab and for a
// card apart), with the count of
// planned tests and at its right end the + that opens the form in the box (SkedForm) and closes it again; the form
// closes when the daemon has the test. A test of others has Join, which posts a sked of ours with the same times
// and dial; one we planned alone has Delete, one we joined Leave, both pressed twice; the button's room keeps the
// width of its longest word, so nothing moves when it changes. Under them Past tests, folded until opened (kept
// in this browser), newest first, each with the trash that takes it off this installation's list only. A closed
// board shows its tests without the + and Join, and so does one that takes tests only from approved installations
// while this one is not (the line to write under it says so). The board is asked for while the box is shown and the socket is
// open, at once and every 15 minutes (the daemon reads the server at most that often).
import { computed, getCurrentScope, onScopeDispose, ref, watch } from "vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import IconButton from "@/components/IconButton.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import SkedForm from "@/components/SkedForm.vue";
import SkedItem from "@/components/SkedItem.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useFieldId } from "@/composables/useFieldId";
import { useCommandInFlight } from "@/composables/useInFlight";
import { usePersistedFlag } from "@/composables/usePersisted";
import { useSkedForm } from "@/composables/useSkedForm";
import { useSure } from "@/composables/useSure";
import { t } from "@/i18n";
import { mayPostAs } from "@/lib/chat";
import { groups, hasCall, pastGroups, whenText, type SkedGroup } from "@/lib/skeds";

const ASK_EVERY_MS = 15 * 60_000;

const { skeds, call, now, send, connection } = useDaemonContext();
const idOf = useFieldId();
const sure = useSure<string>();
const shown = computed(() => groups(skeds.value?.rows ?? [], now.value));
const past = computed(() => pastGroups(skeds.value?.past ?? [], skeds.value?.rows ?? [], now.value));
const state = computed(() => skeds.value?.state ?? null);
/** "No tests planned" is said only of a board that was read or is closed, never of one that could not be. */
const listed = computed(() => state.value === "ok" || state.value === "closed");
const canPost = computed(() => state.value === "ok" && mayPostAs(call.value));
/** Closed to new tests: by the project, or until this installation is approved. */
const shut = computed(() => state.value === "closed" || (skeds.value?.registration ?? null) !== null);
const pastOpen = usePersistedFlag("settings.fold.sked-past", ["open", "folded"], false);

const joining = useCommandInFlight("sked_post", () => skeds.value?.rows);
const join = (g: SkedGroup): boolean =>
  joining.run(() => send({ cmd: "sked_post", from: g.from, to: g.to, dial: g.dial, note: "" }));
const remove = (g: SkedGroup): void => g.ours.forEach((row) => void send({ cmd: "sked_delete", id: row.id }));
/** Ours alone is Delete; ours among others' is Leave. */
const leaves = (g: SkedGroup): boolean => g.ours.length < g.rows.length;
const pastKey = (g: SkedGroup): string => `past:${g.key}`;
const removePast = (g: SkedGroup): void => void send({ cmd: "sked_past_delete", ids: g.rows.map((row) => row.id) });
/** The daemon takes off only what it tells as past: a test this page's clock already ended waits for it. */
const toldPast = computed(() => new Set((skeds.value?.past ?? []).map((row) => row.id)));
const deletable = (g: SkedGroup): boolean => g.rows.every((row) => toldPast.value.has(row.id));

const form = useSkedForm();
const planning = ref(false);
function plan(): void {
  if (!planning.value) form.openOwn();
  planning.value = !planning.value;
}
watch(form.posted, () => (planning.value = false));
watch(shut, (now) => now && (planning.value = false));

let timer: ReturnType<typeof setInterval> | undefined;
watch(
  connection,
  (open) => {
    clearInterval(timer);
    if (open !== "open") return;
    send({ cmd: "skeds_wanted" });
    timer = setInterval(() => void send({ cmd: "skeds_wanted" }), ASK_EVERY_MS);
  },
  { immediate: true },
);
if (getCurrentScope()) onScopeDispose(() => clearInterval(timer));
</script>

<template>
  <SettingsGroup :id="idOf('sked-tests')" class="sked-tests" :title="t('skeds.tests_title')" :show="planning">
    <template #legend>
      <span class="boxcount" :aria-label="t('skeds.count', { n: shown.length })">{{ shown.length }}</span>
      <IconButton
        v-if="!shut"
        kind="add"
        class="boxhead-end sked-add"
        :label="t('skeds.plan_label')"
        :aria-expanded="planning"
        @click="plan"
      />
    </template>
    <SkedForm v-if="planning" :form="form" @close="planning = false" />
    <p v-if="shown.length === 0 && listed" class="empty sked-empty">{{ t("skeds.empty") }}</p>
    <ul v-if="shown.length > 0" class="sked-list">
      <SkedItem v-for="g in shown" :key="g.key" :group="g" :now="now">
        <button
          v-if="g.ours.length > 0"
          type="button"
          class="btn small sked-act"
          :class="{ danger: sure.armed.value === g.key }"
          :aria-label="t(leaves(g) ? 'skeds.leave_label' : 'skeds.delete_label', { when: whenText(g.from, g.to) })"
          @click="sure.press(g.key, () => remove(g))"
        >
          <span :class="{ unseen: sure.armed.value === g.key || leaves(g) }">{{ t("skeds.delete") }}</span>
          <span :class="{ unseen: sure.armed.value === g.key || !leaves(g) }">{{ t("skeds.leave") }}</span>
          <span :class="{ unseen: sure.armed.value !== g.key }">{{ t("iconbutton.sure") }}</span>
          <span class="unseen">{{ t("skeds.join") }}</span>
        </button>
        <button
          v-else-if="!shut && !hasCall(g, call)"
          type="button"
          class="btn small sked-act"
          :disabled="!canPost || joining.busy.value"
          :aria-label="
            t('skeds.join_label', { calls: g.rows.map((r) => r.call).join(', '), when: whenText(g.from, g.to) })
          "
          @click="join(g)"
        >
          <span>{{ t("skeds.join") }}</span>
          <span class="unseen">{{ t("skeds.delete") }}</span>
          <span class="unseen">{{ t("skeds.leave") }}</span>
          <span class="unseen">{{ t("iconbutton.sure") }}</span>
        </button>
      </SkedItem>
    </ul>
    <DisclosureBox v-if="listed || past.length > 0" class="sked-past" :open="pastOpen" @folded="pastOpen = $event">
      <template #summary>
        {{ t("skeds.past_title") }}
        <span class="boxcount" :aria-label="t('skeds.past_count', { n: past.length })">{{ past.length }}</span>
      </template>
      <p v-if="past.length === 0" class="empty sked-empty">{{ t("skeds.past_empty") }}</p>
      <ul v-else class="sked-list sked-pastlist">
        <SkedItem v-for="g in past" :key="g.key" :group="g">
          <IconButton
            v-if="deletable(g)"
            kind="delete"
            :armed="sure.armed.value === pastKey(g)"
            :label="t('skeds.past_delete_label', { when: whenText(g.from, g.to) })"
            @click="sure.press(pastKey(g), () => removePast(g))"
          />
        </SkedItem>
      </ul>
    </DisclosureBox>
  </SettingsGroup>
</template>
