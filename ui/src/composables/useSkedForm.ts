// What the form of the box Tests holds: the operator's own last values while Sked is open, a past day moved to
// today when it opens again (the next half hour while nothing was changed). A post waits here for the daemon, so a
// form closed meanwhile cannot post it twice; when the daemon has it, the note clears and `posted` counts it. The
// form opens on the dial of the first Mercury radio that is on and has one, else on the first suggested dial
// (topic `frequencies`).
import { computed, reactive, ref, watch } from "vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCommandInFlight } from "@/composables/useInFlight";
import { useRadios } from "@/composables/useRadios";
import { OTHER_DIAL } from "@/lib/dials";
import { calendarDayText, clockZone, dayOf, useUtc } from "@/lib/format";
import { boardDial, dayChoices, draftOn, postCommand, startDraft, type SkedDraft } from "@/lib/skeds";

export function useSkedForm() {
  const { skeds, frequencies: suggested, now, send } = useDaemonContext();
  const frequencies = computed(() => suggested.value?.frequencies ?? []);
  const radios = useRadios();
  const own = computed(
    () =>
      radios.enabled.value
        .filter((radio) => radio.kind === "hf")
        .map((radio) => (radio.row.rig?.hz ? boardDial(radio.row.rig.hz) : null))
        .find((dial) => dial !== null) ?? null,
  );
  const draft = reactive(startDraft(now.value, frequencies.value, own.value));
  const show = (values: SkedDraft): void => void Object.assign(draft, values);
  /** Until the operator changes a field the values are made again at each open. */
  let changed = false;
  /** Until a dial is chosen or typed the suggested one stands in. */
  let chosen = false;
  /** The day the draft holds stays a choice while it is before today (the day turned meanwhile). */
  const days = computed(() => {
    const list = dayChoices(now.value);
    if (list[0] !== undefined && draft.day < list[0].value && /^\d{4}-\d{2}-\d{2}$/.test(draft.day))
      list.unshift({ value: draft.day, label: calendarDayText(draft.day) });
    return list;
  });

  // The clock turned between UTC and local time: the same instants, written on the new one.
  watch(useUtc, (_, was) => show(draftOn(draft, clockZone(was))));

  watch([frequencies, own], ([list, dial]) => {
    if (chosen || (list[0] === undefined && dial === null)) return;
    const start = startDraft(now.value, list, dial);
    draft.typed = start.typed;
    draft.dial = start.dial;
  });

  function touch(): void {
    changed = true;
  }

  function choose(value: string): void {
    chosen = true;
    touch();
    draft.typed = value === OTHER_DIAL;
    draft.dial = value === OTHER_DIAL ? "" : value;
  }

  /** Before the form opens: the own values, a past day moved to today. */
  function openOwn(): void {
    const today = dayOf(now.value);
    if (!changed) {
      const fresh = startDraft(now.value, frequencies.value, own.value);
      show(chosen ? { ...fresh, dial: draft.dial, typed: draft.typed } : fresh);
    } else if (draft.day < today) draft.day = today;
  }

  const asked = ref<{ from: string; to: string; dial: string; note: string } | null>(null);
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
      changed = false;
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

  return { draft, days, frequencies, choose, touch, openOwn, post, busy: posting.busy, posted };
}

export type SkedForm = ReturnType<typeof useSkedForm>;
