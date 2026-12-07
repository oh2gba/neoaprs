// The Internet chat, the conversation Sked of the Messages tab, held by the page shell so that a line
// being written survives a change of tab: the lines oldest first, the state, the text being written and
// Send, and the count of lines of others not seen yet. A line is seen while the chat is in front of the
// user (`viewing`); the newest id seen is kept in
// the browser, and in a browser with none the first lines count as seen. Send keeps the text until
// the daemon's answer is the line itself (a newer line of ours), even one that comes after Send was
// offered again; a refusal or a closed socket leaves it as it was. The same text is not sent again
// while its line is still on its way. New lines of others (`chat_fresh`, which the daemon sends only while its notification
// is on) go to the browser's alert unless the chat is in front. `mark` is what the chat's head shows
// of the connection to the server: "ok" after a read went well, "offline" while trying or failing,
// null while the chat is off or closed. `registration` is where this installation stands while the server
// takes lines only from approved ones (null when it does not).
import { computed, onScopeDispose, getCurrentScope, ref, watch, type Ref } from "vue";
import type { Toast } from "@/composables/useDaemon";
import { chatLines, chatText, newestId, unseenCount } from "@/lib/chat";
import type { Connection } from "@/lib/hub";
import { readStored, writeStored } from "@/lib/storage";
import type { ChatFreshMessage, ChatLineRow, ChatState, Command } from "@/protocol/protocol";

const KEY = "chatseen";
/** The longest a line waits for its answer before Send is offered again for another text; the text stays. */
const SAY_WAIT_MS = 20_000;

interface ChatParts {
  chatState: Readonly<Ref<ChatState | null>>;
  chatLines: Readonly<Ref<ReadonlyMap<string, ChatLineRow> | null>>;
  chatFresh: Readonly<Ref<ChatFreshMessage | null>>;
  lastError: Readonly<Ref<Toast | null>>;
  connection: Readonly<Ref<Connection>>;
  send: (command: Command) => boolean;
}

function storedSeen(): number | null {
  const kept = Number(readStored(KEY));
  return Number.isSafeInteger(kept) && kept > 0 ? kept : null;
}

export function useChat(
  parts: ChatParts,
  viewing: Readonly<Ref<boolean>>,
  announce: (fresh: ChatFreshMessage) => void,
) {
  const lines = computed(() => chatLines(parts.chatLines.value?.values() ?? []));
  const state = computed(() => parts.chatState.value?.state ?? null);
  const why = computed(() => parts.chatState.value?.why ?? null);
  const registration = computed(() => parts.chatState.value?.registration ?? null);
  const mark = computed<"ok" | "offline" | null>(() =>
    state.value === "ok" ? "ok" : state.value === "offline" || state.value === "connecting" ? "offline" : null,
  );
  const draft = ref("");
  const waiting = ref(false);
  // the line on its way until the daemon answers, refuses, or the socket closes
  const pending = ref<string | null>(null);
  const busy = computed(() => waiting.value || (pending.value !== null && chatText(draft.value) === pending.value));
  // the newest id of ours when the line was sent: the line said is a newer one
  let oursBefore = 0;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const seen = ref<number | null>(storedSeen());
  function see(): void {
    const top = newestId(lines.value);
    const kept = storedSeen();
    const high = Math.max(kept ?? 0, seen.value ?? 0);
    // the server's ids started again (its file was made anew): the old mark would hide every new line
    const mark = top !== null && top < high ? top : Math.max(top ?? 0, high);
    if (mark > 0 && mark !== seen.value) {
      seen.value = mark;
      writeStored(KEY, String(mark));
    }
  }
  watch(
    [viewing, lines],
    ([showing, now]) => {
      if (parts.chatLines.value === null) return;
      const top = newestId(now);
      if (showing || (seen.value === null && now.length > 0) || (top !== null && top < (seen.value ?? 0))) see();
    },
    { immediate: true },
  );
  const unread = computed(() => (viewing.value ? 0 : unseenCount(lines.value, seen.value)));

  function land(): void {
    clearTimeout(timer);
    waiting.value = false;
    pending.value = null;
  }

  /** Send the line; false when there is nothing to say, a line is on its way, or the socket is closed. */
  function say(): boolean {
    const text = chatText(draft.value);
    if (text === "" || busy.value || !parts.send({ cmd: "chat_say", text: draft.value })) return false;
    pending.value = text;
    oursBefore = Math.max(0, ...lines.value.filter((row) => row.ours).map((row) => row.id));
    waiting.value = true;
    clearTimeout(timer);
    timer = setTimeout(() => (waiting.value = false), SAY_WAIT_MS);
    return true;
  }

  watch(lines, (now) => {
    const said = pending.value;
    if (said === null) return;
    if (now.some((row) => row.ours && row.id > oursBefore)) {
      if (chatText(draft.value) === said) draft.value = "";
      land();
    }
  });
  watch(parts.lastError, (toast) => toast?.cmd === "chat_say" && land());
  watch(parts.connection, (now) => now !== "open" && land());
  watch(parts.chatFresh, (message) => message && !viewing.value && announce(message));
  if (getCurrentScope()) onScopeDispose(() => clearTimeout(timer));

  return { lines, state, why, registration, mark, draft, busy, unread, say };
}

export type ChatModel = ReturnType<typeof useChat>;
