// A button that asks twice: the first press arms it ("sure?") and the second, within `ms`, does it
// (`null`: no time limit, for a question armed by an answer, via `arm`). A second press sooner than
// half a second after the first is the rest of a double-click and does nothing. The key says which
// button is armed; arming another disarms the first.
import { getCurrentScope, onScopeDispose, shallowRef } from "vue";

export const SURE_GAP_MS = 500;
let gapMs = SURE_GAP_MS;

/** Sets the least time between the two presses; the tests' presses come at once. */
export function setSureGap(ms: number): void {
  gapMs = ms;
}

export function useSure<K>(ms: number | null = 5000) {
  const armed = shallowRef<K | null>(null);
  let timer: ReturnType<typeof setTimeout> | undefined;
  let pressedAt = -Infinity;

  function disarm(): void {
    clearTimeout(timer);
    armed.value = null;
  }

  function arm(key: K): void {
    pressedAt = -Infinity;
    clearTimeout(timer);
    armed.value = key;
    if (ms !== null) timer = setTimeout(disarm, ms);
  }

  function press(key: K, act: () => void): void {
    if (armed.value === key) {
      if (performance.now() - pressedAt < gapMs) return;
      disarm();
      act();
      return;
    }
    arm(key);
    pressedAt = performance.now();
  }

  if (getCurrentScope()) onScopeDispose(() => clearTimeout(timer));
  return { armed, press, arm, disarm };
}
