<script setup lang="ts">
// The Skeds tab: the board of when stations will be on the air (the project's board, read by the
// daemon: topic `skeds`), nearest first, and under it the past tests, newest first, in a group that
// folds as a Settings group does, folded until opened (kept in this browser). Skeds with the same times and dial are one row (lib/skeds.ts, SkedItem).
// A row with a sked of ours has Delete (two presses); other rows have Join, which posts a sked with
// the same times and dial. That column keeps its width and Join is off, not gone, while a post is not
// possible or one waits; a refusal is the page's toast. A past test has the trash there (two presses), which takes it off this installation's
// list only (`sked_past_delete`). The past tests are the last thing of the pane, at its foot just
// above the chat, which never covers them: open, they show four tests and scroll inside for more, and
// a tall chat is shorter while they are open (ChatBox `keep`); the board's skeds scroll inside what is
// left above them. A past test that goes or comes while they are open moves nothing above it (the room
// over them keeps its height until they fold again). An unreachable board shows the skeds and past tests last read; a closed board shows them without Plan a test, its room kept. At the top, under the about
// line, is the button Plan a test, in the first screen whatever the board holds; it opens the form as
// a dialog (SkedCompose; its values are kept here, useSkedForm). At the bottom is the chat (ChatBox).
// The dialog never opens by itself: a board that closes closes it.
import { computed, ref, watch, type ComponentPublicInstance } from "vue";
import IconButton from "@/components/IconButton.vue";
import ChatBox from "@/components/ChatBox.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import SkedCompose from "@/components/SkedCompose.vue";
import SkedItem from "@/components/SkedItem.vue";
import TabHelp from "@/components/TabHelp.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCommandInFlight } from "@/composables/useInFlight";
import { useSkedForm } from "@/composables/useSkedForm";
import { useResized } from "@/composables/useResized";
import { useSure } from "@/composables/useSure";
import { useViewport } from "@/composables/useViewport";
import { t } from "@/i18n";
import { groups, hasCall, mayPostAs, pastGroups, whenText, type SkedGroup } from "@/lib/skeds";

const { skeds, call, now, send } = useDaemonContext();
const sure = useSure<string>();
const shown = computed(() => groups(skeds.value?.rows ?? [], now.value));
const past = computed(() => pastGroups(skeds.value?.past ?? [], skeds.value?.rows ?? [], now.value));
const state = computed(() => skeds.value?.state ?? null);
/**
 * The empty board is said only where the board was read or is closed: an unreachable board is not
 * "empty".
 */
const listed = computed(() => state.value === "ok" || state.value === "closed");
const canPost = computed(() => state.value === "ok" && mayPostAs(call.value));
const remove = (g: SkedGroup): void => g.ours.forEach((row) => void send({ cmd: "sked_delete", id: row.id }));
const pastKey = (g: SkedGroup): string => `past:${g.key}`;
const removePast = (g: SkedGroup): void => void send({ cmd: "sked_past_delete", ids: g.rows.map((row) => row.id) });
/** The daemon takes off what it tells as past: a board row this device's clock already ended waits for it. */
const toldPast = computed(() => new Set((skeds.value?.past ?? []).map((row) => row.id)));
const deletable = (g: SkedGroup): boolean => g.rows.every((row) => toldPast.value.has(row.id));
const joining = useCommandInFlight("sked_post", () => skeds.value?.rows);
const join = (g: SkedGroup): boolean =>
  joining.run(() => send({ cmd: "sked_post", from: g.from, to: g.to, dial: g.dial, note: "" }));
const form = useSkedForm();
const planning = ref(false);
/** The button that opened the dialog, which gets the focus back. */
const opener = ref<HTMLElement | null>(null);
function plan(event: Event): void {
  form.openOwn();
  opener.value = event.currentTarget instanceof HTMLElement ? event.currentTarget : null;
  planning.value = true;
}
function closed(): void {
  planning.value = false;
}
watch(state, (now) => now === "closed" && closed());

/** The room over the past tests, its height kept (null while it fills) from when a past test went or
 * came while they were open until they fold. */
const room = ref<HTMLElement | null>(null);
const roomHeight = ref<number | null>(null);
watch(
  () => past.value.map((g) => g.key).join(" "),
  () => {
    const list = pastList.value;
    if (list && list.getClientRects().length > 0 && room.value)
      roomHeight.value = room.value.getBoundingClientRect().height;
  },
  { flush: "pre" },
);
function folding(event: Event): void {
  if (event.target instanceof Element && event.target.closest(".sked-past .groupfold")) roomHeight.value = null;
}

const PAST_SHOWN = 4;
const { size } = useViewport();
const pastGroup = ref<ComponentPublicInstance | null>(null);
const pastBox = computed(() => (pastGroup.value?.$el instanceof HTMLElement ? pastGroup.value.$el : null));
const pastList = ref<HTMLElement | null>(null);
/** The past tests' list at most four tests high on a desktop, measured from the rows (while it is
 * shown); null for all. */
const pastCap = ref<number | null>(null);
function capPast(): void {
  const list = pastList.value;
  if (list && list.getClientRects().length === 0) return;
  const fourth = list?.children[PAST_SHOWN - 1];
  const capped = size.value !== "phone" && list && fourth && list.children.length > PAST_SHOWN;
  pastCap.value = capped
    ? Math.ceil(fourth.getBoundingClientRect().bottom - list.getBoundingClientRect().top + list.scrollTop)
    : null;
}
useResized(pastList, capPast);
watch([past, size], capPast, { flush: "post" });
</script>

<template>
  <div class="boardwrap skedswrap">
    <TabHelp :label="t('skeds.about_label')">
      <span class="info-line">{{ t("skeds.about1") }}</span>
      <span class="info-line">{{ t("skeds.about2") }}</span>
    </TabHelp>
    <div class="sked-planbar" :class="{ held: state === 'closed' }" :inert="state === 'closed' || undefined">
      <button type="button" class="btn primary sked-plan" @click="plan">{{ t("skeds.post_label") }}</button>
    </div>
    <div class="boardpane" @click.capture="folding">
      <p v-if="shown.length === 0 && listed" class="empty">{{ t("skeds.empty") }}</p>
      <ul v-if="shown.length > 0" class="board">
        <SkedItem v-for="g in shown" :key="g.key" :group="g" :now="now">
          <IconButton
            v-if="g.ours.length > 0"
            kind="delete"
            :title="t('skeds.delete_title')"
            :armed="sure.armed.value === g.key"
            :label="t('skeds.delete_label', { when: whenText(g.from, g.to) })"
            @click="sure.press(g.key, () => remove(g))"
          />
          <button
            v-else-if="state !== 'closed' && !hasCall(g, call)"
            type="button"
            class="btn small"
            :disabled="!canPost || joining.busy.value"
            :title="t('skeds.join_title')"
            :aria-label="
              t('skeds.join_label', { calls: g.rows.map((r) => r.call).join(', '), when: whenText(g.from, g.to) })
            "
            @click="join(g)"
          >
            {{ t("skeds.join") }}
          </button>
        </SkedItem>
      </ul>
      <div
        ref="room"
        class="sked-room"
        :style="roomHeight === null ? undefined : { flex: 'none', height: `${roomHeight}px` }"
      ></div>
      <SettingsGroup
        v-if="listed || past.length > 0"
        id="skeds-past"
        ref="pastGroup"
        class="board-section sked-past"
        :title="t('skeds.past_title')"
        closed
      >
        <p v-if="past.length === 0" class="empty">{{ t("skeds.past_empty") }}</p>
        <ul
          v-else
          ref="pastList"
          class="board sked-pastlist"
          :style="pastCap === null ? undefined : { maxHeight: `${pastCap}px` }"
        >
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
      </SettingsGroup>
    </div>
    <Teleport v-if="planning && state !== 'closed'" to="body">
      <SkedCompose :form="form" :opener="opener" @close="closed" />
    </Teleport>
    <ChatBox :keep="pastBox" />
  </div>
</template>
