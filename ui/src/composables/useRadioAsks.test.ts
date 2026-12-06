import { afterEach, describe, expect, it, vi } from "vitest";
import { effectScope, ref } from "vue";
import { useRadioAsks } from "@/composables/useRadioAsks";
import type { Connection } from "@/lib/hub";
import type { Command } from "@/protocol/protocol";
import { NOW } from "@/test/fixtures";

afterEach(() => vi.useRealTimers());

describe("useRadioAsks", () => {
  it("asks again for more seconds 300 ms after the last ask, also when the device's clock was set back meanwhile", () => {
    vi.useFakeTimers({ now: NOW });
    const sent: Command[] = [];
    const wants = ref(60);
    const scope = effectScope();
    scope.run(() => {
      const asks = useRadioAsks(
        "radio_scope",
        (command) => sent.push(command) > 0,
        ref<Connection>("open"),
        ref(true),
        () => null,
      );
      asks.look(
        () => true,
        () => 1,
        () => wants.value,
      );
    });
    expect(sent).toEqual([{ cmd: "radio_scope", radio: 1, on: true, seconds: 60 }]);
    vi.setSystemTime(NOW - 3600_000);
    wants.value = 120;
    vi.advanceTimersByTime(300);
    expect(sent.at(-1)).toEqual({ cmd: "radio_scope", radio: 1, on: true, seconds: 120 });
    scope.stop();
  });
});
