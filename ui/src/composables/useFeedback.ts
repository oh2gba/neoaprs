// The one Send feedback / logs window of the page (FeedbackHost): App provides it, the top bar's
// button and the doctor window open it. `opener` gets the focus back when it closes.
import { inject, provide, ref, shallowReadonly, shallowRef, type InjectionKey } from "vue";

export function makeFeedback() {
  const open = ref(false);
  const opener = shallowRef<HTMLElement | null>(null);
  return {
    open: shallowReadonly(open),
    opener: shallowReadonly(opener),
    openFeedback(from: HTMLElement | null = null): void {
      opener.value = from;
      open.value = true;
    },
    closeFeedback(): void {
      open.value = false;
    },
  };
}

export type Feedback = ReturnType<typeof makeFeedback>;

export const FEEDBACK_KEY: InjectionKey<Feedback> = Symbol("feedback");

export function provideFeedback(feedback: Feedback = makeFeedback()): Feedback {
  provide(FEEDBACK_KEY, feedback);
  return feedback;
}

/** The page's feedback window; null in a part mounted without the page. */
export function useFeedback(): Feedback | null {
  return inject(FEEDBACK_KEY, null);
}
