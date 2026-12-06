// A list of a fixed height behind a status row's arrow (IgateSent.vue, PskReported.vue), newest last:
// followed to its end as lines come unless scrolled up, kept still where it was scrolled up, and at
// its end when the box is opened.
import { nextTick, watch, type Ref } from "vue";
import { keepPlace } from "@/lib/keepplace";

const FOLLOW_SLACK_PX = 24;

export function useFollowedLog(log: Readonly<Ref<HTMLElement | null>>, lines: () => unknown, open: () => boolean) {
  watch(lines, async () => {
    const box = log.value;
    if (!box) return;
    const atEnd = box.scrollHeight - box.scrollTop - box.clientHeight <= FOLLOW_SLACK_PX;
    const back = atEnd ? null : keepPlace(box);
    await nextTick();
    if (atEnd) box.scrollTop = box.scrollHeight;
    else back?.();
  });

  watch(open, async (now) => {
    if (!now) return;
    await nextTick();
    if (log.value) log.value.scrollTop = log.value.scrollHeight;
  });
}
