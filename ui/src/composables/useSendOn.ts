// Send on, one pattern for everything that goes to no station in particular: the beacon and the
// status, Ask around and Local info, bound to the radios' settings (`radio/<id>/<field>`); and
// `useDraftSendOn`, the same list bound to a draft that the thing's Save or Post applies. While
// several radios that are on can send, the list (SendOnRow.vue: an entry per radio, then "All
// radios"; lib/sendon.ts `setChoices`) shows the set in force. A pick bound to the settings is
// applied at once for every radio that is there and can send, on or off, and waits for the daemon
// like a draft. The daemon's refusal is the row's one line, which the next pick takes away.
import { computed, type ComputedRef } from "vue";
import { ableToSend, inForce, pickedSet, setChoices, type SendChoice } from "@/lib/sendon";
import { useDaemonContext } from "@/composables/useDaemonContext";
import type { Radios } from "@/composables/useRadios";
import { radioValueOf, type SendOnField } from "@/lib/beaconstatus";
import type { PageRadio, RadioId } from "@/lib/radios";

/** A Send on list: its entries (none while fewer than two radios can send), the entry chosen, the
 * radios the thing goes out on, and a pick. */
export interface SendOnList {
  choices: ComputedRef<SendChoice[]>;
  value: ComputedRef<string>;
  radios: ComputedRef<PageRadio[]>;
  pick: (value: string) => void;
}

export interface SendOn extends SendOnList {
  error: ComputedRef<string>;
}

type ListRadios = Pick<Radios, "severalSenders" | "senders" | "all">;

const text = (on: boolean): string => (on ? "true" : "false");

export function useSendOn(field: SendOnField, radios: ListRadios): SendOn {
  const { config, settings } = useDaemonContext();
  const keyOf = (id: RadioId): string => `radio/${id}/${field}`;
  const able = computed(() => ableToSend(radios.all.value));
  /** Whether a radio's setting is on, as it is being edited. */
  function set(radio: PageRadio): boolean {
    const key = keyOf(radio.id);
    const draft = settings.draft[key];
    return (
      (draft === "true" || draft === "false"
        ? draft
        : (radioValueOf(config.value, key) ?? String(radio.row.choices[field]))) === "true"
    );
  }
  const own = computed(() => able.value.filter(set).map((radio) => radio.id));
  const list = computed(() =>
    setChoices(radios.severalSenders.value ? radios.senders.value : [], able.value, own.value),
  );
  const on = computed(() =>
    radios.severalSenders.value
      ? radios.senders.value.filter((radio) => own.value.includes(radio.id))
      : [...radios.senders.value],
  );
  const error = computed(
    () => able.value.map((radio) => settings.errors[keyOf(radio.id)] ?? "").find((reason) => reason !== "") ?? "",
  );
  function pick(value: string): void {
    const chosen = pickedSet(value, able.value, own.value);
    for (const radio of able.value) delete settings.errors[keyOf(radio.id)];
    settings.change(Object.fromEntries(able.value.map((radio) => [keyOf(radio.id), text(chosen.includes(radio.id))])));
  }
  return {
    choices: computed(() => list.value.choices),
    value: computed(() => list.value.value),
    radios: on,
    error,
    pick,
  };
}

/**
 * Send on bound to a draft, applied by the form's own Save or Post: `own` is the draft's set, `set`
 * takes the set after a pick.
 */
export function useDraftSendOn(
  own: () => readonly RadioId[],
  set: (ids: RadioId[]) => void,
  radios: ListRadios,
): SendOnList {
  const able = computed(() => ableToSend(radios.all.value));
  const list = computed(() => setChoices(radios.severalSenders.value ? radios.senders.value : [], able.value, own()));
  const on = computed(() => {
    const shown = inForce(
      own(),
      radios.senders.value.map((radio) => radio.id),
    );
    return radios.senders.value.filter((radio) => shown.includes(radio.id));
  });
  function pick(value: string): void {
    set(pickedSet(value, able.value, own()));
  }
  return {
    choices: computed(() => list.value.choices),
    value: computed(() => list.value.value),
    radios: on,
    pick,
  };
}
