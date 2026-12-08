<script setup lang="ts">
// The window of Check this computer (Settings → Help), with useDialogFocus keys: what
// `neoaprs doctor` prints, as it prints it, in mono: the first line, every finding with its fix
// under it, and the summary. It is the doctor's own English, with this computer's ports and paths:
// the one place of the page that shows them. Copy puts the text on the clipboard; Feedback closes
// this window and opens Neo's conversation (with `mail`, the project's e-mail address as a mail link in its
// place); Close. The window keeps its size while the check
// runs and when the result comes; the text scrolls inside it. A check that ended without a result
// (no answer in time, the connection lost, the run refused) says No answer.
import { computed, onBeforeUnmount, ref, useId } from "vue";
import IconButton from "@/components/IconButton.vue";
import TwoWords from "@/components/TwoWords.vue";
import { doctorText } from "@/composables/useDoctor";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { t } from "@/i18n";
import { copyText } from "@/lib/clipboard";
import { openTip } from "@/lib/infotip";
import { PROJECT_MAIL, PROJECT_MAIL_LINK } from "@/lib/projectserver";
import type { DoctorResultMessage } from "@/protocol/protocol";

const props = defineProps<{
  /** the result; null until it comes */
  report: DoctorResultMessage | null;
  /** whether the check runs */
  running: boolean;
  /** the button that opened the window, which gets the focus back */
  opener: HTMLElement | null;
  /** whether Feedback is offered (it opens Neo's conversation) */
  feedback?: boolean;
  /** the project's e-mail address instead of Feedback: Neo is not offered */
  mail?: boolean;
}>();
const emit = defineEmits<{ close: []; feedback: [] }>();

const titleId = useId();
const dialog = ref<HTMLElement | null>(null);
const keys = useDialogFocus(dialog, () => emit("close"), {
  first: () =>
    dialog.value?.querySelector<HTMLElement>(
      props.report === null ? ".logsdialog-foot .btn.primary" : ".logsdialog-foot button",
    ) ?? null,
  back: () => props.opener,
});
openTip.value = null;

/** Each finding with its status word as the doctor prints it, so that a warning and a failure are marked. */
const TONE = { ok: "doctor-ok", warn: "doctor-warn", fail: "doctor-fail" } as const;
const findings = computed(() =>
  (props.report?.lines ?? []).map((line) => ({
    ...line,
    word: line.status === "fail" ? "FAIL" : line.status,
    tone: TONE[line.status],
    fixLine: line.fix ? `fix: ${line.fix}` : "",
  })),
);

const copied = ref<"help.copy" | "help.copied" | "help.not_copied">("help.copy");
let timer: ReturnType<typeof setTimeout> | undefined;
async function copy(): Promise<void> {
  if (props.report === null) return;
  copied.value = (await copyText(doctorText(props.report))) ? "help.copied" : "help.not_copied";
  clearTimeout(timer);
  timer = setTimeout(() => (copied.value = "help.copy"), 2000);
}
onBeforeUnmount(() => clearTimeout(timer));

function press(event: PointerEvent): void {
  event.stopPropagation();
  if (event.target === event.currentTarget) emit("close");
}
</script>

<template>
  <div class="logsdialog-backdrop" title="" @pointerdown="press" @focusin.stop @keydown="keys.onKey">
    <section
      ref="dialog"
      class="logsdialog doctordialog"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      :aria-busy="running"
      tabindex="-1"
    >
      <header class="updatedialog-head">
        <h2 :id="titleId" class="logsdialog-title">{{ t("settings.help.doctor.title") }}</h2>
        <IconButton kind="close" :label="t('settings.explain.close')" @click="emit('close')" />
      </header>
      <div class="doctordialog-result mono" role="status" tabindex="0">
        <p v-if="report === null" class="doctordialog-whole">
          {{ running ? t("settings.help.checking") : t("settings.no_answer") }}
        </p>
        <template v-else>
          <p class="doctordialog-whole">{{ report.header }}</p>
          <template v-for="(line, n) in findings" :key="n">
            <span :class="['doctor-status', line.tone]">{{ line.word }}</span>
            <span class="doctor-text">{{ line.text }}</span>
            <template v-if="line.fix"
              ><span></span><span class="doctor-fix">{{ line.fixLine }}</span></template
            >
          </template>
          <p class="doctordialog-whole">{{ report.summary }}</p>
        </template>
      </div>
      <footer class="logsdialog-foot">
        <button type="button" class="btn" :disabled="report === null" @click="copy">
          <TwoWords :second="copied !== 'help.copy'"
            ><template #first>{{ t("help.copy") }}</template
            ><template #second
              ><TwoWords :second="copied === 'help.not_copied'"
                ><template #first>{{ t("help.copied") }}</template
                ><template #second>{{ t("help.not_copied") }}</template></TwoWords
              ></template
            ></TwoWords
          >
        </button>
        <a v-if="mail" class="btn" :href="PROJECT_MAIL_LINK">{{ PROJECT_MAIL }}</a>
        <button v-else-if="feedback" type="button" class="btn" @click="emit('feedback')">
          {{ t("settings.help.label") }}
        </button>
        <button type="button" class="btn primary" @click="emit('close')">{{ t("settings.explain.close") }}</button>
      </footer>
    </section>
  </div>
</template>
