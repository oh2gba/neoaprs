// The people who may mail the station, kept by the station (topic `email_people`): the shortcut name at the gateway
// EMAIL-2 and the address it stands for. The daemon tells the gateway and marks a person added on its answer. A list
// this browser kept itself (before 0.40.0) is handed to the station once and then dropped.
import { computed, type Ref } from "vue";
import { canAddPerson, parsePeople, type MailPerson } from "@/lib/email";
import { whenLoaded } from "@/lib/firststart";
import { readStored, removeStored } from "@/lib/storage";
import type { Command, EmailPerson } from "@/protocol/protocol";

const KEY = "emailpeople";

export function usePeople(
  table: ReadonlyMap<string, EmailPerson>,
  send: (command: Command) => boolean,
  loaded?: Readonly<Ref<boolean>>,
) {
  const people = computed<readonly MailPerson[]>(() =>
    [...table.values()].sort((a, b) => a.name.localeCompare(b.name)),
  );

  const add = (name: string, address: string): void => {
    if (canAddPerson(name, address)) send({ cmd: "email_person_add", name: name.trim(), address: address.trim() });
  };
  const remove = (name: string): void => void send({ cmd: "email_person_remove", name });

  if (loaded)
    whenLoaded(loaded, () => {
      const kept = readStored(KEY);
      if (kept === null) return;
      const old = parsePeople(kept);
      if (old.length === 0 || send({ cmd: "email_people_take", people: old })) removeStored(KEY);
    });

  return { people, add, remove };
}
