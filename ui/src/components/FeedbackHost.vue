<script setup lang="ts">
// The Send feedback / logs window of the page, mounted once in App and opened through useFeedback
// (the top bar's button, the doctor window). Send has the daemon send the words and the file (or
// the words alone) to the project, which answers with a reference (useSupportLogs); the window
// shows that, or why it was not sent, and stays open until closed. Kept here until a send worked:
// the words, the address for a reply and whether the file is on. The downloaded file is kept from
// the download to the Send of that opening, and for a retry after a failed send; a window closed
// without sending forgets it, so a later Send uses fresh logs.
import { ref, watch } from "vue";
import SendLogsDialog from "@/components/SendLogsDialog.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useFeedback } from "@/composables/useFeedback";
import { useSupportLogs } from "@/composables/useSupportLogs";

const feedback = useFeedback();
const { call, connection, version, panel } = useDaemonContext();
const given = { call, connection, daemonVersion: version, panelWidth: panel.width };
const logs = useSupportLogs(given);
/**
 * The window file's download and what the window says of it, held here so that it is the same one
 * at the next opening while it runs and after a failed send.
 */
const download = useSupportLogs(given);
const draft = ref("");
const email = ref("");
const attached = ref(true);
/**
 * The file the daemon made for the latest download from the open window, by its full name: Send
 * names it. A download that ends while the window is closed is saved and not named.
 */
const made = ref<string | null>(null);
watch(
  download.saved,
  (saved) => {
    if (feedback?.open.value) made.value = saved ?? made.value;
  },
  { flush: "sync" },
);

/** At an opening the window names only the file Send will name, and no earlier outcome. */
watch(
  () => feedback?.open.value,
  (open) => {
    if (!open) return;
    if (!logs.sending.value) logs.clear();
    if (!download.running.value && (made.value === null || download.problem.value !== "")) download.clear();
  },
  { flush: "sync" },
);

function close(): void {
  feedback?.closeFeedback();
  made.value = null;
}

/** New words after a send that worked take its reference away, so that Send is there again. */
function write(text: string): void {
  if (text !== draft.value && logs.sentRef.value !== null) logs.clear();
  draft.value = text;
}

async function send(note: string, withFile: boolean, address: string): Promise<void> {
  await logs.send(note, withFile ? (made.value ?? true) : false, address);
  if (logs.sentRef.value === null) return;
  draft.value = "";
  email.value = "";
  attached.value = true;
  made.value = null;
  download.clear();
}
</script>

<template>
  <Teleport v-if="feedback?.open.value" to="body">
    <SendLogsDialog
      :draft="draft"
      :email="email"
      :attached="attached"
      :download="download"
      :result="logs"
      :call="call"
      :opener="feedback.opener.value"
      @draft="write"
      @email="email = $event"
      @attached="attached = $event"
      @send="send"
      @close="close"
    />
  </Teleport>
</template>
