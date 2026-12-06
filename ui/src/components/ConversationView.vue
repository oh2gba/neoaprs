<script setup lang="ts">
// One conversation of the Messages tab: a header (back arrow on a narrow page, the call, the
// radio's tag where several radios are on, "Route", and "Key" while encrypted messages are on),
// the bubbles (ConversationThread) and the compose box (MessageCompose). The radio is the one
// the daemon says the messages go on (composables/useStationRadio.ts). An overheard pair has no
// Route or compose box. The page remounts it per conversation (`key`).
import { computed, onMounted, ref } from "vue";
import ConversationThread from "@/components/ConversationThread.vue";
import CopyMenu from "@/components/CopyMenu.vue";
import InfoTip from "@/components/InfoTip.vue";
import KeyMenu from "@/components/KeyMenu.vue";
import MessageCompose from "@/components/MessageCompose.vue";
import RouteMenu from "@/components/RouteMenu.vue";
import TagMark from "@/components/TagMark.vue";
import { t } from "@/i18n";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { useStationRadio } from "@/composables/useStationRadio";
import { radioTone } from "@/lib/channels";
import { conversationName, isOverheard, overheardPair, replyTo, textByPath } from "@/lib/messages";
import { LIMITS } from "@/protocol/lists";
import type { MessageRow } from "@/protocol/protocol";

const props = defineProps<{
  selected: string;
  /** one column at a time: the header has the way back to the list */
  narrow: boolean;
  thread: readonly MessageRow[];
}>();
const text = defineModel<string>("text", { default: "" });
const emit = defineEmits<{
  back: [];
  send: [to: string, text: string, locked: boolean];
  retry: [id: number];
  cancel: [id: number];
  delete: [id: number];
}>();
const { heardDirect, heardPaths, keys, stations } = useDaemonContext();
/** The station's row; null for a call nothing is known of. */
const row = computed(() => stations.value.get(props.selected) ?? null);
/** The radio the messages to the station go on, and its Route. */
const {
  over,
  named,
  offline,
  shown,
  paths,
  fallback,
  choices,
  choice,
  auto,
  fixed,
  pathShown,
  radioId,
  rfOnly,
  setRfOnly,
  reply,
  textMax: radioMax,
  textRoom,
  setPath,
  clearPath,
  choose,
} = useStationRadio(
  () => props.selected,
  () => row.value,
  () => props.thread,
);
/** The tags that reserve the radio tag's width: its own first, then every other radio, stacked
 * with the others hidden (`.twowords`), so that the call and Route do not move. */
const radios = useRadios();
const room = computed(() =>
  over.value === null ? [] : [over.value, ...radios.senders.value.filter((radio) => radio.id !== over.value?.id)],
);
/** The station's position says it takes no messages and it never sent one, so a message may go
 * unread. */
const mayNot = computed(() => row.value?.may_not_message === true);
/** The path typed in Route: the counter takes what it costs at once, before the daemon is told. */
const typed = ref("");
const textMax = computed(() => {
  const left = textByPath(textRoom.value, typed.value);
  return left === undefined ? radioMax.value : left === null ? null : Math.max(0, left);
});

const root = ref<HTMLElement | null>(null);
const bubbles = ref<InstanceType<typeof ConversationThread> | null>(null);
/** Sends, and takes a list scrolled up to its end, where the message sent comes. */
function sent(to: string, body: string, locked: boolean): void {
  emit("send", to, body, locked);
  void bubbles.value?.toNewest();
}
const heard = computed(() => isOverheard(props.selected));
/** A message of ours on its way over the Internet connection (to an internet service): no radio, no path. */
const internet = computed(() =>
  props.thread.some((m) => m.internet_now && (m.state === "sending" || m.state === "queued")),
);
/** An internet service: the header keeps the Internet tag's room, and Route's while it is hidden. */
const service = computed(
  () => internet.value || (LIMITS.message.services as readonly string[]).includes(props.selected),
);
/** The station's key for the Key menu, and whether a message to it can be locked. */
const theirs = computed(() => keys.of(replyTo(props.selected)));
const lockable = computed(() => keys.canLock(replyTo(props.selected)));
const encryption = __ENCRYPTION__;
/** The copy menu of the title: the call, or both calls of an overheard pair. */
const copy = useCopyMenu(() =>
  (overheardPair(props.selected) ?? [props.selected]).map((text) => ({ kind: "call" as const, text })),
);

onMounted(() => {
  if (props.narrow) root.value?.focus({ preventScroll: true });
});
</script>

<template>
  <section
    ref="root"
    class="convo"
    tabindex="-1"
    :aria-label="t('messages.conversation_with', { name: conversationName(selected) })"
  >
    <header class="convo-head">
      <button
        v-if="narrow"
        type="button"
        class="convo-back"
        :aria-label="t('messages.back_label')"
        :title="t('messages.back')"
        @click="emit('back')"
      >
        <span aria-hidden="true">‹</span>
      </button>
      <h3 class="convo-title copysource" v-on="copy.on.value">
        <template v-if="heard">{{ t("messages.overheard_title", { name: conversationName(selected) }) }}</template>
        <template v-else>{{ selected }}</template>
      </h3>
      <span v-if="!heard && (service || (named && over))" class="convo-radio">
        <span class="twowords"
          ><span v-if="service" :class="{ 'twowords-off': !internet }" :aria-hidden="!internet"
            ><TagMark tone="info">{{ t("channel.is") }}</TagMark></span
          ><template v-if="named && over"
            ><span
              v-for="radio in room"
              :key="radio.id"
              :class="{ 'twowords-off': internet || radio.id !== over.id }"
              :aria-hidden="internet || radio.id !== over.id"
              ><TagMark
                :tone="radioTone(radio)"
                :title="!internet && radio.id === over.id ? t('messages.radio_title', { name: radio.name }) : undefined"
                >{{ radio.name }}</TagMark
              ></span
            ></template
          ></span
        >
      </span>
      <RouteMenu
        v-if="!heard && shown"
        :key="selected"
        :inert="internet || undefined"
        :call="selected"
        :paths="paths"
        :fallback-path="fallback"
        :rf-only="rfOnly"
        :radio-id="radioId"
        :heard="heardPaths.get(selected) ?? null"
        :radios="choices"
        :choice="choice"
        :auto="auto"
        :fixed="fixed"
        :path-shown="pathShown"
        :reply="reply"
        :room="textRoom"
        @draft="typed = $event"
        @path="setPath"
        @clear-path="clearPath"
        @set-rf-only="setRfOnly"
        @radio="choose"
      />
      <KeyMenu
        v-if="encryption && !heard && keys.on.value"
        :key="`key-${selected}`"
        :call="replyTo(selected)"
        :theirs="theirs"
        :offline="offline"
        @send-key="keys.sendKey"
        @forget="keys.forget"
      />
    </header>
    <ConversationThread
      ref="bubbles"
      :thread="thread"
      :peer="selected"
      :heard-direct="heardDirect"
      :offline="offline"
      @retry="emit('retry', $event)"
      @cancel="emit('cancel', $event)"
      @delete="emit('delete', $event)"
    />
    <p v-if="!heard && mayNot" class="convo-maynot problem" role="note">
      {{ t("messages.may_not_message") }}
      <InfoTip :label="t('messages.may_not_message_label')">{{ t("messages.may_not_message_help") }}</InfoTip>
    </p>
    <MessageCompose
      v-if="!heard"
      v-model:text="text"
      :to="[replyTo(selected)]"
      :connected="offline === undefined"
      :offline="offline"
      :lockable="lockable"
      :max="textMax"
      @send="sent"
    />
    <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
  </section>
</template>
