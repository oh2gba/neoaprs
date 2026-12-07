import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick, ref, shallowRef } from "vue";
import { useStationCards } from "@/composables/useStationCards";
import type { Layout } from "@/composables/useLayout";
import type { StationRow } from "@/protocol/protocol";
import { station } from "@/test/fixtures";

describe("useStationCards: a card opened alone", () => {
  it("tells so for a marker and a table row picked without Ctrl, and closes its cards when the other kind opens", async () => {
    const stations = shallowRef<ReadonlyMap<string, StationRow>>(
      new Map(["OH2ZWA", "OH2ZWB"].map((call) => [call, station(call)] as const)),
    );
    const layout = { capacity: ref(4), phone: ref(false), showMap: vi.fn() } as unknown as Layout;
    const alone = vi.fn();
    const other = ref(false);
    let cards!: ReturnType<typeof useStationCards>;
    const wrapper = mount(
      defineComponent({
        setup() {
          cards = useStationCards(
            stations,
            () => true,
            layout,
            () => false,
            ref(true),
            () => false,
            { close: alone, open: () => other.value },
          );
          return () => h("div");
        },
      }),
    );
    cards.onMarker("OH2ZWA");
    expect(alone).toHaveBeenCalledTimes(1);
    cards.onMarker("OH2ZWB", true);
    cards.onRow("OH2ZWB", true);
    cards.onMarker(null);
    expect(alone).toHaveBeenCalledTimes(1);
    cards.onRow("OH2ZWB");
    expect(alone).toHaveBeenCalledTimes(2);
    expect(cards.open.value.length).toBeGreaterThan(0);
    other.value = true;
    await nextTick();
    expect(cards.open.value).toEqual([]);
    wrapper.unmount();
  });
});
