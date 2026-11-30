import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick, ref } from "vue";
import { useHeightGrip, type HeightGrip } from "@/composables/useHeightGrip";

const KEY = "NeoAPRS.testheight";
let grip: HeightGrip;
let on = true;
let room: number | null = 400;
let edge: "top" | "bottom" = "bottom";
const rem = 16;

const Box = defineComponent({
  setup() {
    const el = ref<HTMLElement | null>(null);
    grip = useHeightGrip(el, "testheight", 6 * rem, { el, measure: () => room }, () => on, edge);
    return () => h("div", { ref: el, style: grip.style.value, class: "box" });
  },
});

function sized(height: number): HTMLElement {
  const wrapper = mount(Box, { attachTo: document.body });
  const el = wrapper.find(".box").element as HTMLElement;
  el.getBoundingClientRect = () => ({ height }) as DOMRect;
  return el;
}

const pointer = (type: string, clientY: number): PointerEvent =>
  Object.assign(new MouseEvent(type, { clientY, button: 0 }), { pointerId: 1 }) as unknown as PointerEvent;
const key = (k: string, over: Partial<KeyboardEventInit> = {}): KeyboardEvent =>
  new KeyboardEvent("keydown", { key: k, ctrlKey: true, altKey: true, cancelable: true, ...over });

beforeEach(() => {
  localStorage.clear();
  on = true;
  room = 400;
  edge = "bottom";
});

describe("useHeightGrip", () => {
  it("has no height of its own until one is chosen", () => {
    sized(144);
    expect(grip.style.value).toBeUndefined();
  });

  it("takes the remembered height, clamped to the least and the room; one that does not parse is ignored", async () => {
    localStorage.setItem(KEY, "250");
    sized(144);
    expect(grip.style.value).toEqual({ height: "250px" });
    localStorage.setItem(KEY, "9000");
    sized(144);
    await nextTick();
    expect(grip.style.value).toEqual({ height: "400px" });
    localStorage.setItem(KEY, "20");
    sized(144);
    expect(grip.style.value).toEqual({ height: "96px" });
    localStorage.setItem(KEY, "tall");
    sized(144);
    expect(grip.style.value).toBeUndefined();
  });

  it("follows a drag of the grip and writes the height only when the pointer comes up", async () => {
    sized(144);
    grip.down(pointer("pointerdown", 500));
    grip.handle.pointermove(pointer("pointermove", 560));
    await nextTick();
    expect(grip.style.value).toEqual({ height: "204px" });
    expect(localStorage.getItem(KEY)).toBeNull();
    grip.handle.pointerup(pointer("pointerup", 560));
    expect(localStorage.getItem(KEY)).toBe("204");
  });

  it("ends a drag whose pointer is lost, and takes a new pointer after one that never came up", async () => {
    sized(144);
    grip.down(pointer("pointerdown", 500));
    grip.handle.pointermove(pointer("pointermove", 520));
    grip.handle.lostpointercapture(pointer("lostpointercapture", 520));
    expect(document.body.classList.contains("card-sizing")).toBe(false);
    expect(localStorage.getItem(KEY)).toBe("164");
    grip.down(pointer("pointerdown", 500));
    const other = Object.assign(new MouseEvent("pointerdown", { clientY: 500, button: 0 }), { pointerId: 2 });
    grip.down(other as unknown as PointerEvent);
    const moved = Object.assign(new MouseEvent("pointermove", { clientY: 540 }), { pointerId: 2 });
    grip.handle.pointermove(moved as unknown as PointerEvent);
    await nextTick();
    expect(grip.style.value).toEqual({ height: "184px" });
  });

  it("stays between the least and the room while dragged", () => {
    sized(144);
    grip.down(pointer("pointerdown", 500));
    grip.handle.pointermove(pointer("pointermove", 100));
    expect(grip.style.value).toEqual({ height: "96px" });
    grip.handle.pointermove(pointer("pointermove", 2000));
    expect(grip.style.value).toEqual({ height: "400px" });
  });

  it("on the upper edge is taller dragged up and by Ctrl+Alt+Up, shorter dragged down and by Down", async () => {
    edge = "top";
    sized(144);
    grip.down(pointer("pointerdown", 500));
    grip.handle.pointermove(pointer("pointermove", 440));
    await nextTick();
    expect(grip.style.value).toEqual({ height: "204px" });
    grip.handle.pointermove(pointer("pointermove", 520));
    await nextTick();
    expect(grip.style.value).toEqual({ height: "124px" });
    grip.handle.pointerup(pointer("pointerup", 520));
    expect(localStorage.getItem(KEY)).toBe("124");
    grip.keydown(key("ArrowUp"));
    expect(localStorage.getItem(KEY)).toBe("160");
    grip.keydown(key("ArrowDown"));
    grip.keydown(key("ArrowDown"));
    expect(localStorage.getItem(KEY)).toBe("128");
  });

  it("is a rem taller or shorter by Ctrl+Alt+Down and Up, and kept at once", () => {
    sized(144);
    const down = key("ArrowDown");
    grip.keydown(down);
    expect(down.defaultPrevented).toBe(true);
    expect(localStorage.getItem(KEY)).toBe("160");
    grip.keydown(key("ArrowUp"));
    grip.keydown(key("ArrowUp"));
    expect(localStorage.getItem(KEY)).toBe("128");
  });

  it("leaves other keys and the sideways arrows alone", () => {
    sized(144);
    for (const other of [key("ArrowLeft"), key("ArrowDown", { ctrlKey: false }), key("ArrowDown", { metaKey: true })]) {
      grip.keydown(other);
      expect(other.defaultPrevented).toBe(false);
    }
    expect(localStorage.getItem(KEY)).toBeNull();
  });

  it("does nothing and gives no height where it is off (a phone)", () => {
    localStorage.setItem(KEY, "250");
    on = false;
    sized(144);
    expect(grip.style.value).toBeUndefined();
    grip.down(pointer("pointerdown", 500));
    grip.handle.pointermove(pointer("pointermove", 560));
    grip.keydown(key("ArrowDown"));
    expect(localStorage.getItem(KEY)).toBe("250");
  });

  describe("with a box it leaves room for and its own height", () => {
    const observed = new Map<Element, ResizeObserverCallback>();
    class Observer {
      constructor(private readonly callback: ResizeObserverCallback) {}
      observe(el: Element): void {
        observed.set(el, this.callback);
      }
      unobserve(): void {}
      disconnect(): void {}
    }
    const resized = (el: Element): void => observed.get(el)?.([], {} as ResizeObserver);
    const also = document.createElement("div");
    const Kept = defineComponent({
      setup() {
        const el = ref<HTMLElement | null>(null);
        const room = { el, measure: () => room_, also: ref<Element | null>(also) };
        grip = useHeightGrip(el, "testheight", 6 * rem, room, () => on, "top", 9 * rem);
        return () => h("div", { ref: el, style: grip.style.value, class: "box" });
      },
    });
    let room_: number | null = 400;
    beforeEach(() => {
      observed.clear();
      room_ = 400;
      vi.stubGlobal("ResizeObserver", Observer);
    });
    afterEach(() => vi.unstubAllGlobals());

    it("is shorter while the room is less, and has the height chosen back when the room comes back", async () => {
      localStorage.setItem(KEY, "300");
      mount(Kept, { attachTo: document.body });
      await nextTick();
      expect(grip.style.value).toEqual({ height: "300px" });
      room_ = 200;
      resized(also);
      expect(grip.style.value).toEqual({ height: "200px" });
      room_ = 400;
      resized(also);
      expect(grip.style.value).toEqual({ height: "300px" });
      expect(localStorage.getItem(KEY)).toBe("300");
    });

    it("keeps its own height when none is chosen, and is held to a room that is less, never under the least", async () => {
      mount(Kept, { attachTo: document.body });
      await nextTick();
      expect(grip.style.value).toBeUndefined();
      room_ = 120;
      resized(also);
      expect(grip.style.value).toEqual({ height: "120px" });
      room_ = 40;
      resized(also);
      expect(grip.style.value).toEqual({ height: "96px" });
      room_ = 500;
      resized(also);
      expect(grip.style.value).toBeUndefined();
    });
  });
});
