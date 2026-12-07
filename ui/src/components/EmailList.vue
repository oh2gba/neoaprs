<script setup lang="ts">
// The Email tab's list: every message to and from the gateway EMAIL-2, newest first, so that the newest mail is
// next to the box to write in above it. It fills the height the tab leaves and scrolls. Rows after `freshAfter` (a message id) are new.
// `offline` is why a mail cannot go now; Retry is off with it as its title.
import { computed } from "vue";
import EmailRow from "@/components/EmailRow.vue";
import { useNow } from "@/composables/useNow";
import { t } from "@/i18n";
import { mailItems } from "@/lib/mailitems";
import type { MailPerson } from "@/lib/email";
import type { MessageRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    thread: readonly MessageRow[];
    freshAfter?: number;
    heardDirect?: ReadonlySet<string>;
    people?: readonly MailPerson[];
    offline?: string;
  }>(),
  {
    people: () => [],
    freshAfter: Number.MAX_SAFE_INTEGER,
    heardDirect: () => new Set<string>(),
    offline: undefined,
  },
);
const emit = defineEmits<{ retry: [id: number]; cancel: [id: number]; delete: [id: number] }>();
const now = useNow(30000);
const items = computed(() => mailItems(props.thread, props.people).reverse());
</script>

<template>
  <div class="maillist-wrap">
    <p v-if="items.length === 0" class="empty">{{ t("email.none") }}</p>
    <ul v-else class="maillist" :aria-label="t('email.list')">
      <EmailRow
        v-for="item in items"
        :key="item.row.id"
        :item="item"
        :fresh="item.row.state === 'received' && item.row.id > freshAfter"
        :now="now"
        :heard-direct="heardDirect"
        :offline="offline"
        @retry="emit('retry', $event)"
        @cancel="emit('cancel', $event)"
        @delete="emit('delete', $event)"
      />
    </ul>
  </div>
</template>
