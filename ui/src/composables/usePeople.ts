// The people who may mail the station, kept in the browser: the shortcut name at the gateway EMAIL-2 and the address
// it stands for. A person is set up when the gateway has answered "name added." (`confirm`).
import { shallowRef } from "vue";
import { parsePeople, type MailPerson } from "@/lib/email";
import { readStored, writeStored } from "@/lib/storage";

const KEY = "emailpeople";

export function usePeople() {
  const people = shallowRef<readonly MailPerson[]>(parsePeople(readStored(KEY)));

  function keep(list: readonly MailPerson[]): void {
    people.value = list;
    writeStored(KEY, JSON.stringify(list));
  }

  const now = (): MailPerson[] => parsePeople(readStored(KEY));
  const same = (a: string, b: string): boolean => a.toLowerCase() === b.toLowerCase();

  /** A person put on the list as waiting for the gateway's answer; the same name is replaced. */
  const add = (name: string, address: string): void =>
    keep([...now().filter((p) => !same(p.name, name)), { name, address, added: false }]);
  const remove = (name: string): void => keep(now().filter((p) => !same(p.name, name)));
  const confirm = (name: string): void => keep(now().map((p) => (same(p.name, name) ? { ...p, added: true } : p)));

  return { people, add, remove, confirm };
}
