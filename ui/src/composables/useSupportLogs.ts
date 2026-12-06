// Download logs: asks the daemon for the support file with this page's facts in the request
// (lib/support.ts), saves it as a download and keeps the file name or the reason there is none,
// waiting while it works.
import { ref, shallowRef, type Ref } from "vue";
import { pageErrors } from "@/lib/pageerrors";
import type { Connection } from "@/lib/hub";
import { pageInfo, requestBundle, saveFile } from "@/lib/support";
import { t } from "@/i18n";

export interface SupportGiven {
  call: Readonly<Ref<string | null>>;
  connection: Readonly<Ref<Connection>>;
  daemonVersion: Readonly<Ref<string>>;
  panelWidth: Readonly<Ref<number>>;
}

const PROBLEMS = {
  access: "settings.help.problem.access",
  busy: "settings.help.problem.busy",
  unreachable: "settings.help.problem.unreachable",
  failed: "settings.help.problem.failed",
} as const;

export function useSupportLogs(given: SupportGiven, fetcher: typeof fetch = (...args) => fetch(...args)) {
  const running = ref(false);
  const saved = shallowRef<string | null>(null);
  const problem = ref("");

  const info = () =>
    pageInfo({
      panelWidth: given.panelWidth.value,
      connection: given.connection.value,
      daemonVersion: given.daemonVersion.value,
      errors: pageErrors.entries(),
    });

  function clear(): void {
    saved.value = null;
    problem.value = "";
  }

  async function collect(): Promise<void> {
    if (running.value) return;
    clear();
    running.value = true;
    try {
      const bundle = await requestBundle(info(), given.call.value, fetcher);
      if (bundle.ok) {
        saveFile(bundle.blob, bundle.filename);
        saved.value = bundle.filename;
      } else {
        problem.value = t(PROBLEMS[bundle.problem], { status: bundle.status });
      }
    } catch {
      problem.value = t(PROBLEMS.failed, { status: 0 });
    } finally {
      running.value = false;
    }
  }

  return { running, saved, problem, collect, clear };
}
