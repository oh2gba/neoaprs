// What Plan a test holds while the Skeds tab is there: the operator's own last unsent values, a past
// day moved to today (the next half hour while nothing was changed). A post waits here for the daemon,
// so a dialog closed meanwhile cannot post it twice. Also the days and the suggested dials, and the ask for a fresh list of dials
// (`frequencies`), at most once a minute and, when the socket is not open yet, as soon as it opens.
import { computed, reactive, ref, watch } from "vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCommandInFlight } from "@/composables/useInFlight";
import { useRadios } from "@/composables/useRadios";
import { calendarDayText, clockZone, dayOf, useUtc } from "@/lib/format";
import { OTHER_DIAL, boardDial, dayChoices, draftOn, postCommand, startDraft, type SkedDraft } from "@/lib/skeds";
import type { PageRadio } from "@/lib/radios";

/** The types whose modem is Mercury. */
const MERCURY = ["mercury", "mercury-own", "dummy-hf"];

/** A radio's dial as the board writes it: what its control reads, else the operator's last choice. */
function dialOfRadio(radio: PageRadio): string | null {
  const hz = radio.row.rig?.hz ?? Number(radio.settings["dial"] ?? "");
  return Number.isFinite(hz) && hz > 0 ? boardDial(hz) : null;
}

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
  const radios = useRadios();
  /** The dial of the first Mercury radio that is on, in the order of the boxes, that has one. */
  const own = computed(
    () =>
      radios.enabled.value
        .filter((radio) => MERCURY.includes(radio.type))
        .map(dialOfRadio)
        .find((dial) => dial !== null) ?? null,
  );
  const draft = reactive(startDraft(now.value, frequencies.value, own.value));
  function show(values: SkedDraft): void {
    Object.assign(draft, values);
  }
  /** Whether the operator changed the own values: until then they are made again at each open. */
  let changed = false;
  /** Whether a dial was chosen or filled: the first suggested one stands in until then. */
  let chosen = false;
  /** The day the draft holds stays a choice while it is before today (the day turned meanwhile). */
  const days = computed(() => {
    const list = dayChoices(now.value);
    if (list[0] !== undefined && draft.day < list[0].value && /^\d{4}-\d{2}-\d{2}$/.test(draft.day))
      list.unshift({ value: draft.day, label: calendarDayText(draft.day) });
    return list;
  });

  // The clock turned between UTC and the viewer's time: the same instants, written on the new one.
  watch(useUtc, (_, was) => show(draftOn(draft, clockZone(was))));

  watch([frequencies, own], ([list, dial]) => {
    if (chosen || (list[0] === undefined && dial === null)) return;
    const start = startDraft(now.value, list, dial);
    draft.typed = start.typed;
    draft.dial = start.dial;
  });

  /** The operator changed a field of the dialog. */
  function touch(): void {
    changed = true;
  }

  function choose(value: string): void {
    chosen = true;
    touch();
    draft.typed = value === OTHER_DIAL;
    draft.dial = value === OTHER_DIAL ? "" : value;
  }

  /** Before the dialog opens by its button: the own values, a past day moved to today. */
  function openOwn(): void {
    const today = dayOf(now.value);
    if (!changed) {
      const fresh = startDraft(now.value, frequencies.value, own.value);
      show(chosen ? { ...fresh, dial: draft.dial, typed: draft.typed } : fresh);
    } else if (draft.day < today) draft.day = today;
  }

  // What was posted, until the daemon has it; the note it carried is cleared then.
  const asked = ref<{ from: string; to: string; dial: string; note: string } | null>(null);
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
      if (draft.note.trim() === sent.note) draft.note = "";
      posted.value += 1;
    },
  );

  /** Post the draft once; false when it is not valid or a post waits. */
  function post(ready: boolean): boolean {
    const command = postCommand(draft, now.value);
    if (command === null || !ready) return false;
    const sent = posting.run(() => send(command));
    if (sent) asked.value = { ...command };
    return sent;
  }

  const refresh = useDialsAsk();

  return { draft, days, frequencies, choose, touch, openOwn, refresh, post, busy: posting.busy, posted };
}

export type SkedForm = ReturnType<typeof useSkedForm>;
