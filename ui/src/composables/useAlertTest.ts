// The Test buttons of the computer's alert: the one of the Command asks the daemon to run the saved
// command (`alert_test`), the one of the Notification to show the pop-up (`popup_test`); each keeps
// its own answer (`alert_result` says which it is). The button waits while a test runs (up to 20 s)
// and the Command's is disabled while the field differs from what is saved; the answer goes with
// the next edit.
import { computed, ref, watch, type Ref } from "vue";
import { t } from "@/i18n";
import type { Toast } from "@/composables/useDaemon";
import { endWithTheSocket } from "@/composables/useInFlight";
import type { Connection } from "@/lib/hub";
import { reasonOf } from "@/lib/settings";
import type { AlertResultMessage, Command } from "@/protocol/protocol";

export const ALERT_KEY = "messages/alert_command";

/**
 * How the command ended, in words; an outcome the page has no words for counts by whether it went
 * well.
 */
export function outcomeText(message: AlertResultMessage): string {
  if (message.test === "popup")
    return t(message.outcome === "ran" ? "settings.popup_test.ran" : "settings.popup_test.failed");
  if (message.outcome === "ran") return t("settings.alert_test.ran");
  if (message.outcome === "timeout") return t("settings.alert_test.timeout", { seconds: message.seconds });
  if (message.outcome === "no_start") return t("settings.alert_test.no_start");
  if (message.outcome !== "exit") return t(message.ok ? "settings.alert_test.ran" : "error.failed");
  return message.line
    ? t("settings.alert_test.exit_line", { status: message.status, line: message.line })
    : t("settings.alert_test.exit", { status: message.status });
}

interface AlertOutcome {
  ok: boolean;
  text: string;
}

export function useAlertTest(
  alertResult: Ref<AlertResultMessage | null>,
  lastError: Ref<Toast | null>,
  send: (command: Command) => boolean,
  draft: Readonly<Record<string, string>>,
  saved: Ref<string | undefined>,
  connection?: Readonly<Ref<Connection>>,
  test: AlertResultMessage["test"] = "command",
) {
  const running = ref(false);
  const result = ref<AlertOutcome | null>(null);
  const stale = computed(() => (draft[ALERT_KEY] ?? "") !== (saved.value ?? ""));

  const cmd = test === "command" ? "alert_test" : "popup_test";
  watch(alertResult, (message) => {
    if (!message || !running.value || message.test !== test) return;
    running.value = false;
    result.value = { ok: message.ok, text: outcomeText(message) };
  });
  watch(lastError, (toast) => {
    if (!toast || !running.value || toast.cmd !== cmd) return;
    running.value = false;
    result.value = { ok: false, text: reasonOf(toast) };
  });
  watch(
    () => draft[ALERT_KEY],
    () => (result.value = null),
  );
  endWithTheSocket(connection, () => (running.value = false));

  function run(): void {
    if (running.value || stale.value) return;
    result.value = null;
    running.value = send({ cmd });
  }

  return { running, result, stale, test: run };
}
