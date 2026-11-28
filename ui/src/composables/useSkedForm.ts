// What Plan a test holds while the Skeds tab is there. Opened by its button the dialog has the
// operator's own last unsent values, a past day moved to today (the next half hour while nothing was
// changed); opened by Join it has that test's day, times and dial and an empty note, dropped when it
// closes unposted. A post waits here for the daemon, so a dialog closed meanwhile cannot post it
// twice. Also the days and the suggested dials, and the ask for a fresh list of dials
// (`frequencies`), at most once a minute and, when the socket is not open yet, as soon as it opens.
import { computed, reactive, ref, watch } from "vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCommandInFlight } from "@/composables/useInFlight";
import { dayText } from "@/i18n";
import {
  OTHER_DIAL,
  dayChoices,
  numberOfDial,
  postCommand,
  startDraft,
  utcDay,
  type SkedDraft,
  type SkedGroup,
} from "@/lib/skeds";

const ASK_EVERY_MS = 60_000;

/** Ask for a fresh list of dials, at most once a minute; when the socket is not open, once it opens. */
function useDialsAsk(): () => void {
  const { send, connection } = useDaemonContext();
  let asked = Number.NEGATIVE_INFINITY;
  let missed = false;
  function refresh(): void {
    if (connection.value !== "open") {
      missed = true;
      return;
    }
    const at = Date.now();
    if (at - asked < ASK_EVERY_MS) return;
    asked = at;
    send({ cmd: "frequencies" });
  }
  watch(connection, (state) => {
    if (state !== "open" || !missed) return;
    missed = false;
    refresh();
  });
  return refresh;
}

export function useSkedForm() {
  const { skeds, now, send } = useDaemonContext();
  const frequencies = computed(() => skeds.value?.frequencies ?? []);
  /** What the dialog shows: the operator's own values, or a Join's. */
  const draft = reactive(startDraft(now.value, frequencies.value));
  /** The operator's own values while a Join's are shown; null while they are the ones shown. */
  let own: SkedDraft | null = null;
  /** Whether the operator changed the own values: until then they are made again at each open. */
  let changed = false;
  /** Whether a dial was chosen or filled: the first suggested one stands in until then. */
  let chosen = false;
  /** The day the draft holds stays a choice while it is before today (a joined test that still runs). */
  const days = computed(() => {
    const list = dayChoices(now.value);
    if (list[0] !== undefined && draft.day < list[0].value && /^\d{4}-\d{2}-\d{2}$/.test(draft.day))
      list.unshift({ value: draft.day, label: dayText(new Date(`${draft.day}T00:00:00Z`), true) });
    return list;
  });

  watch(frequencies, (list) => {
    if (chosen || own !== null || list[0] === undefined) return;
    draft.typed = false;
    draft.dial = list[0].dial;
  });

  /** The operator changed a field of the dialog. */
  function touch(): void {
    if (own === null) changed = true;
  }

  function choose(value: string): void {
    if (own === null) chosen = true;
    touch();
    draft.typed = value === OTHER_DIAL;
    draft.dial = value === OTHER_DIAL ? "" : value;
  }

  function show(values: SkedDraft): void {
    Object.assign(draft, values);
  }

  /** Before the dialog opens by its button: the own values, a past day moved to today. */
  function openOwn(): void {
    if (own !== null) {
      show(own);
      own = null;
    }
    const today = utcDay(now.value);
    if (!changed) {
      const fresh = startDraft(now.value, frequencies.value);
      show(chosen ? { ...fresh, dial: draft.dial, typed: draft.typed } : fresh);
    } else if (draft.day < today) draft.day = today;
  }

  /** The day, the times and the dial of a test of the board, an empty note; a dial not suggested is
   * Other's number. */
  function fill(group: SkedGroup): void {
    own ??= { ...draft };
    const clock = (iso: string): string => new Date(Date.parse(iso)).toISOString().slice(11, 16);
    const typed = !frequencies.value.some((f) => f.dial === group.dial);
    show({
      day: utcDay(Date.parse(group.from)),
      from: clock(group.from),
      to: clock(group.to),
      typed,
      dial: typed ? numberOfDial(group.dial) : group.dial,
      note: "",
    });
  }

  /** After the dialog closed: a Join's values are dropped. */
  function close(): void {
    if (own === null) return;
    show(own);
    own = null;
  }

  // What was posted, until the daemon has it; the note it carried is cleared then, and a Join's values go.
  const asked = ref<{ from: string; to: string; dial: string; note: string; joined: boolean } | null>(null);
  /** Counts the posts the daemon has: the dialog closes at each. */
  const posted = ref(0);
  const posting = useCommandInFlight("sked_post", () => skeds.value?.rows);
  watch(
    () =>
      asked.value === null
        ? undefined
        : skeds.value?.rows.find(
            (r) => r.ours && r.from === asked.value?.from && r.to === asked.value?.to && r.dial === asked.value?.dial,
          ),
    (row) => {
      const sent = asked.value;
      if (sent === null || row === undefined) return;
      asked.value = null;
      if (sent.joined) close();
      else {
        const kept = own ?? draft;
        if (kept.note.trim() === sent.note) kept.note = "";
      }
      posted.value += 1;
    },
  );

  /** Post the draft once; false when it is not valid or a post waits. */
  function post(ready: boolean): boolean {
    const command = postCommand(draft, now.value);
    if (command === null || !ready) return false;
    const sent = posting.run(() => send(command));
    if (sent) asked.value = { ...command, joined: own !== null };
    return sent;
  }

  const refresh = useDialsAsk();

  return { draft, days, frequencies, choose, touch, fill, openOwn, close, refresh, post, busy: posting.busy, posted };
}

export type SkedForm = ReturnType<typeof useSkedForm>;
