// Neo, the help and feedback conversation of the Messages tab, held by the page shell as Sked is so
// that a line being written survives a change of tab: the lines oldest first (topic `neo`), whether a
// line can be said, the text being written and Send, and the count of Neo's lines not seen yet. A line
// is seen while the conversation is in front of the user (`viewing`), which also asks the daemon to
// read the chat now (`neo_look`); the newest id seen is kept in the browser, and in a browser with none
// the lines of the first read count as seen. Send goes with the page's
// language and facts, and keeps the text until the topic has the line (one more line of the user); a
// refusal or a closed socket leaves it as it was. A refusal is no toast (lib/settinglinks.ts): past the day's
// lines (`neo.day`) a line of ours says so in the conversation (`full`) until a line is taken again. A line
// refused because the server takes lines only from approved installations (`registration.needed`) goes back
// into the box; `registration` is where this installation stands then (null when nothing is in the way).
// `locked`: the server keeps this chat for an earlier installation's key, and nothing more is read or said.
import { computed, ref, watch, type Ref } from "vue";
import type { Toast } from "@/composables/useDaemon";
import { locale } from "@/i18n";
import { neoLineText } from "@/lib/neo";
import type { Connection } from "@/lib/hub";
import { readStored, writeStored } from "@/lib/storage";
import type { Command, NeoLineRow, NeoState } from "@/protocol/protocol";

const KEY = "neoseen";

interface NeoParts {
  neoState: Readonly<Ref<NeoState | null>>;
  lastError: Readonly<Ref<Toast | null>>;
  connection: Readonly<Ref<Connection>>;
  send: (command: Command) => boolean;
}

/** The line as it goes: white space made single spaces, trimmed. */
export function neoText(text: string): string {
  return text.replace(/\s+/g, " ").trim();
}

function storedSeen(): number | null {
  const text = readStored(KEY);
  const kept = Number(text);
  return text !== null && Number.isSafeInteger(kept) && kept >= 0 ? kept : null;
}

const userLines = (lines: readonly NeoLineRow[]): number => lines.filter((line) => line.sender === "user").length;

export function useNeo(
  parts: NeoParts,
  viewing: Readonly<Ref<boolean>>,
  page: () => Record<string, unknown>,
  announce: (text: string) => void = () => undefined,
) {
  const lines = computed<readonly NeoLineRow[]>(() => parts.neoState.value?.lines ?? []);
  const canSay = computed(() => parts.neoState.value?.can_say === true);
  const registration = computed(() => parts.neoState.value?.registration ?? null);
  const locked = computed(() => parts.neoState.value?.state === "key");
  const draft = ref("");
  let typed = "";
  // the line on its way until the topic has it, the daemon refuses it, or the socket closes
  const pending = ref<string | null>(null);
  const busy = computed(() => pending.value !== null);
  const full = ref(false);
  let usersBefore = 0;

  const seen = ref(storedSeen());
  // the lines are the server's as read now, not the empty ones before the first read
  const read = computed(() => parts.neoState.value?.state === "ok");
  const newest = computed(() => Math.max(0, ...lines.value.filter((l) => l.sender === "neo").map((l) => l.id)));
  function see(): void {
    const top = newest.value;
    if (top !== seen.value && (seen.value === null || top > seen.value || read.value)) {
      seen.value = top;
      writeStored(KEY, String(top));
    }
  }
  watch(
    [viewing, newest, read],
    ([showing, top]) => {
      // the server's ids started again (its file was made anew): the old mark would hide every new line
      if (showing || (read.value && (seen.value === null || top < seen.value))) see();
    },
    { immediate: true },
  );
  watch(viewing, (showing) => showing && parts.send({ cmd: "neo_look" }), { immediate: true });
  // a reply that comes while the page is open tells as a message does; what the first read brings is not new
  let told: number | null = null;
  watch(
    [newest, read],
    ([top, reading]) => {
      if (!reading) return;
      if (told !== null && top > told && !viewing.value) {
        const line = lines.value.find((l) => l.sender === "neo" && l.id === top);
        if (line !== undefined) announce(neoLineText(line));
      }
      told = top;
    },
    { immediate: true },
  );
  const unread = computed(() =>
    viewing.value ? 0 : lines.value.filter((line) => line.sender === "neo" && line.id > (seen.value ?? 0)).length,
  );

  /** Send the line; false when there is nothing to say, a line is on its way, or it cannot go. */
  function say(): boolean {
    const text = neoText(draft.value);
    if (text === "" || busy.value || !canSay.value) return false;
    usersBefore = userLines(lines.value);
    typed = draft.value;
    if (!parts.send({ cmd: "neo_say", text: draft.value, lang: locale.value, page: page() })) return false;
    pending.value = text;
    return true;
  }

  watch(lines, (now) => {
    const said = pending.value;
    if (said === null || userLines(now) <= usersBefore) return;
    if (neoText(draft.value) === said) draft.value = "";
    pending.value = null;
    full.value = false;
  });
  watch(parts.lastError, (toast) => {
    if (toast?.cmd !== "neo_say") return;
    pending.value = null;
    if (toast.code === "neo.day") full.value = true;
    if (toast.code === "registration.needed" && draft.value === "") draft.value = typed;
  });
  watch(parts.connection, (now) => {
    if (now !== "open") pending.value = null;
  });

  return { lines, canSay, registration, locked, draft, busy, full, unread, say };
}

export type NeoModel = ReturnType<typeof useNeo>;
