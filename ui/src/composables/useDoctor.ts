// The check of this computer (`doctor_run`, Settings → Help): asks the daemon to run what
// `neoaprs doctor` prints and keeps the answer the daemon sends this page (`doctor_result`). The
// button waits while the check runs; a new run forgets the result of the last.
import { inject, shallowRef, watch } from "vue";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useCommandInFlight } from "@/composables/useInFlight";
import type { DoctorResultMessage } from "@/protocol/protocol";

export function useDoctor() {
  const context = inject(DAEMON_KEY, null);
  const answer = () => context?.doctorResult.value ?? null;
  const flight = useCommandInFlight("doctor_run", answer);
  const report = shallowRef<DoctorResultMessage | null>(null);
  let asked = false;
  watch(answer, (message) => {
    if (message !== null && asked) report.value = message;
  });

  function run(): boolean {
    if (flight.busy.value || context === null) return false;
    report.value = null;
    asked = true;
    return flight.run(() => context.send({ cmd: "doctor_run" }));
  }

  return { running: flight.busy, report, run };
}

/** The result as `neoaprs doctor` prints it, for the clipboard. */
export function doctorText(report: DoctorResultMessage): string {
  return [report.header, ...report.lines.flatMap(doctorLines), report.summary].join("\n") + "\n";
}

/** One finding in the doctor's own lines: the status and the text, then the fix under it. */
function doctorLines(line: DoctorResultMessage["lines"][number]): string[] {
  const status = (line.status === "fail" ? "FAIL" : line.status).padEnd(5);
  return line.fix ? [`${status} ${line.text}`, `      fix: ${line.fix}`] : [`${status} ${line.text}`];
}
