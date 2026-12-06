// The clock the page's ages are held against, the station's (lib/pageclock.ts): one ref that moves
// every `every` ms while mounted.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { stationNow } from "@/lib/pageclock";

export function useNow(every = 5000) {
  const now = ref(stationNow());
  let timer: ReturnType<typeof setInterval> | undefined;
  onMounted(() => {
    now.value = stationNow();
    timer = setInterval(() => (now.value = stationNow()), every);
  });
  onBeforeUnmount(() => clearInterval(timer));
  return now;
}
