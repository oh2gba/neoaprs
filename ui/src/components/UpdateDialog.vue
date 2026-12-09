<script setup lang="ts">
// "NeoAPRS 0.7.0 is available": a centred dialog over a dimmed page (the whole screen on a
// phone), opened by the header's Update mark, the phone's header badge and the Settings tab's
// Check now. It shows the current version and what is new (the version page note and the
// release notes, which the daemon supplies on `release_notes`; between this version and the new
// one, in a scrolling box; the GitHub release page is offered if they cannot be fetched). Then
// the update itself: **Update now** where the daemon can do it (the topic `update` says so: the
// Windows installer, an AppImage) with progress, Cancel while downloading and the problem in
// words on failure; and the manual steps for the way this copy was installed (lib/update.ts,
// UpdateSteps), folded under Update now, also after a failure, since opening by themselves
// would move the dialog.
// The Update now box keeps its shape in every state so nothing moves under the pointer: a line
// for what is going on (sized for the longest text of every state in nine languages: two
// lines, three on a phone) and below it a row as high as a button, holding the button, or the
// bar and Cancel, or nothing (styles/help.css). Focus goes into the dialog and stays; Escape,
// the cross and a click beside it close it, which does not stop an update.
// In its notes form (`notesOnly`, composables/useWhatsNew.ts), opened from Settings → Update
// check and from the line shown once after an update, it shows "What's new in NeoAPRS 0.12.0"
// and only the notes of the running version, or with `since` of every version after that one
// up to it (the daemon reads them from the changelog); no version page note, no update, no
// steps; the release page is offered when the notes cannot be fetched. That form blocks nothing:
// a window at the bottom left beside the work (a sheet at the bottom on a phone, under the top bar
// and the tabs), no dimmed page, the focus free to leave it; it takes the focus when it opens, gives
// it back on closing unless it is elsewhere, and closes by its cross or Escape while the focus is in it.
// Both forms are moved by their head where they are `movable` (not on a phone), as the cards over the map are
// (useFreeDrag), and stay where they were put.
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import IconButton from "@/components/IconButton.vue";
import UpdateSteps from "@/components/UpdateSteps.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { useFreeDrag } from "@/composables/useFreeDrag";
import { useCommandInFlight } from "@/composables/useInFlight";
import { noteBlocks } from "@/lib/releasenotes";
import { problemText, progressText, releaseNotes, updateHelp, updateRunning } from "@/lib/update";

const props = defineProps<{ version: string; notesOnly?: boolean; since?: string; movable?: boolean }>();
const {
  install,
  version: installed,
  status,
  selfUpdate,
  connection,
  send,
  releaseNotes: notesAnswer,
} = useDaemonContext();
const emit = defineEmits<{ close: [] }>();

const steps = computed(() => updateHelp(install.value, props.version));
const note = computed(() => (props.notesOnly ? "" : (status.value?.update?.message ?? "")));
/** The daemon's answer for this version and this `since`: null while it has not come. */
const notes = computed(() =>
  notesAnswer.value?.version === props.version && notesAnswer.value.since === (props.since ?? "")
    ? notesAnswer.value
    : null,
);
/** The sections to show, each as blocks; with several, each is headed by its version. */
const sections = computed(() =>
  (notes.value?.sections ?? []).map((section) => ({ version: section.version, blocks: noteBlocks(section.text) })),
);
/** The daemon can update itself: Update now is offered (and stays while one runs). */
const running = computed(() => updateRunning(selfUpdate.value));
const offered = computed(() => selfUpdate.value?.supported === true || running.value);
const progress = computed(() =>
  selfUpdate.value ? progressText(selfUpdate.value, install.value?.kind, connection.value === "open") : null,
);
const failed = computed(() => (selfUpdate.value?.state === "error" ? selfUpdate.value : null));
const cancellable = computed(
  () => selfUpdate.value?.state === "downloading" || selfUpdate.value?.state === "verifying",
);

const dialog = ref<HTMLElement | null>(null);
const drag = useFreeDrag(dialog, "updateplace", () => props.movable === true, ".updatedialog-head");
const keys = props.notesOnly
  ? useBesideFocus()
  : useDialogFocus(dialog, () => emit("close"), {
      first: () => dialog.value?.querySelector<HTMLElement>(".updatedialog-go") ?? null,
    });

/** The notes form's keys: Escape inside it closes it; the focus goes in at the start and back at the end. */
function useBesideFocus() {
  let before: Element | null = null;
  onMounted(() => {
    before = document.activeElement;
    dialog.value?.focus();
  });
  onBeforeUnmount(() => {
    const focused = document.activeElement;
    const free = focused === null || focused === document.body || (dialog.value?.contains(focused) ?? false);
    if (free && before instanceof HTMLElement && before.isConnected) before.focus();
  });
  return {
    onKey(event: KeyboardEvent): void {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      event.stopPropagation();
      emit("close");
    },
  };
}

// asked when the dialog opens, or when the socket opens if it was closed then (the daemon restarting)
watch(
  connection,
  (state) => {
    if (state === "open" && notes.value === null)
      send(
        props.since
          ? { cmd: "release_notes", version: props.version, since: props.since }
          : { cmd: "release_notes", version: props.version },
      );
  },
  { immediate: true },
);

/** Update now waits for the daemon to say the update started, so a second press does not ask again. */
const updating = useCommandInFlight("update_now", () => selfUpdate.value?.state);
const updateNow = (): boolean => updating.run(() => send({ cmd: "update_now", version: props.version }));
const cancel = (): boolean => send({ cmd: "update_cancel" });
</script>

<template>
  <div
    :class="notesOnly ? 'updatedialog-beside' : 'updatedialog-backdrop'"
    @pointerdown.self="!notesOnly && emit('close')"
    @keydown="keys.onKey"
  >
    <section
      ref="dialog"
      class="updatedialog"
      :class="{ moved: drag.moved.value, movable }"
      :style="drag.style.value"
      role="dialog"
      :aria-modal="notesOnly ? undefined : 'true'"
      aria-labelledby="updatedialog-title"
      tabindex="-1"
      v-on="drag.on"
    >
      <header class="updatedialog-head">
        <div class="updatedialog-titles">
          <h2 id="updatedialog-title">
            {{ t(notesOnly ? "help.update.notes_title" : "help.update.title", { version }) }}
          </h2>
          <p v-if="notesOnly && since" class="muted updatedialog-installed">
            {{ t("help.update.notes_since", { version: since }) }}
          </p>
          <p v-else-if="!notesOnly && installed" class="muted updatedialog-installed">
            {{ t("help.update.installed", { version: installed }) }}
          </p>
        </div>
        <IconButton kind="close" :label="t('help.close')" @click="emit('close')" />
      </header>
      <section class="updatedialog-news">
        <h3 v-if="!notesOnly">{{ t("help.update.news") }}</h3>
        <p v-if="note">{{ note }}</p>
        <div v-if="sections.length > 0" class="updatedialog-notes">
          <template v-for="section in sections" :key="section.version">
            <h4 v-if="sections.length > 1">{{ section.version }}</h4>
            <template v-for="(block, index) in section.blocks" :key="index">
              <h5 v-if="block.kind === 'heading'">
                <template v-for="(part, i) in block.parts" :key="i">{{ part.text }}</template>
              </h5>
              <ul v-else-if="block.kind === 'bullet'">
                <li>
                  <template v-for="(part, i) in block.parts" :key="i"
                    ><strong v-if="part.bold">{{ part.text }}</strong
                    ><code v-else-if="part.code">{{ part.text }}</code
                    ><template v-else>{{ part.text }}</template></template
                  >
                </li>
              </ul>
              <p v-else>
                <template v-for="(part, i) in block.parts" :key="i"
                  ><strong v-if="part.bold">{{ part.text }}</strong
                  ><code v-else-if="part.code">{{ part.text }}</code
                  ><template v-else>{{ part.text }}</template></template
                >
              </p>
            </template>
          </template>
        </div>
        <template v-else-if="notes !== null">
          <p class="muted">{{ t("help.update.news_failed") }}</p>
          <a class="btn" :href="releaseNotes(version)" target="_blank" rel="noopener noreferrer">{{
            t("help.update.news_link", { version })
          }}</a>
        </template>
        <p v-else class="muted" role="status">{{ t("help.update.news_loading") }}</p>
      </section>
      <template v-if="!notesOnly">
        <section v-if="offered" class="updatedialog-now">
          <p class="updatedialog-state" :class="{ 'updatedialog-problem': failed }" :role="failed ? 'alert' : 'status'">
            {{ progress ?? (failed ? problemText(failed.problem) : "") }}
          </p>
          <div class="updatedialog-act">
            <template v-if="progress">
              <progress
                v-if="selfUpdate?.state === 'downloading'"
                max="100"
                :value="selfUpdate.percent ?? undefined"
              ></progress>
              <button v-if="cancellable" type="button" class="btn" @click="cancel">
                {{ t("help.update.cancel") }}
              </button>
            </template>
            <button
              v-else
              type="button"
              class="btn primary updatedialog-go"
              :disabled="updating.busy.value"
              @click="updateNow"
            >
              {{ t(failed ? "help.update.retry" : "help.update.now") }}
            </button>
          </div>
        </section>
        <details v-if="offered" class="updatedialog-hand">
          <summary>{{ t("help.update.by_hand") }}</summary>
          <UpdateSteps :steps="steps" />
        </details>
        <section v-else class="updatedialog-hand">
          <h3>{{ t("help.update.steps") }}</h3>
          <UpdateSteps :steps="steps" />
        </section>
      </template>
    </section>
  </div>
</template>
