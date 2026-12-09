// What is new in the running version, in the update dialog's notes form: opened from Settings,
// Update check, and from the line shown once after an update, with the notes of every version after
// the one updated from. The daemon says which version it was updated from (`before`, "" when it does
// not know); the browser remembers the last version it saw. A first visit, or a version older than the
// remembered one, only remembers; the line stays until dismissed or its notes are opened, and then
// that version is remembered. Without storage there is no line at all. The notes go back to the older
// of the two versions; Settings' notes to the daemon's, else this version's alone.
import { ref, watch, type Ref } from "vue";
import { compareVersions, isVersion } from "@/lib/releasenotes";
import { readStored, writeStored } from "@/lib/storage";

const SEEN = "seen-version";

interface NotesWanted {
  version: string;
  since: string;
}

export function useWhatsNew(version: Readonly<Ref<string>>, before: Readonly<Ref<string>> = ref("")) {
  const updatedFrom = ref<string | null>(null);
  const open = ref<NotesWanted | null>(null);

  /** The version if it is one and older than the running one, else null. */
  const older = (other: string | null): string | null =>
    other !== null && isVersion(other) && isVersion(version.value) && compareVersions(version.value, other) > 0
      ? other
      : null;
  /** The older of two versions, either missing. */
  const oldest = (a: string | null, b: string | null): string | null =>
    a === null ? b : b === null || compareVersions(a, b) <= 0 ? a : b;

  watch(
    [version, before],
    ([now]) => {
      if (!isVersion(now)) return;
      const seen = older(readStored(SEEN));
      if (seen !== null) updatedFrom.value = oldest(seen, older(before.value));
      else {
        updatedFrom.value = null;
        writeStored(SEEN, now);
      }
    },
    { immediate: true },
  );

  function dismiss(): void {
    updatedFrom.value = null;
    writeStored(SEEN, version.value);
  }
  function show(): void {
    open.value = { version: version.value, since: older(before.value) ?? "" };
  }
  function showUpdate(): void {
    const since = updatedFrom.value ?? older(before.value) ?? "";
    dismiss();
    open.value = { version: version.value, since };
  }
  function close(): void {
    open.value = null;
  }
  return { updatedFrom, open, show, showUpdate, dismiss, close };
}
