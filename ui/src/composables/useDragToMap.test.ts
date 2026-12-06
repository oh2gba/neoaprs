import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h } from "vue";
import { HOLD_MS, useDragToMap } from "@/composables/useDragToMap";

let dropped: string[] = [];
let clicked = 0;
let allowed = true;
let map: HTMLElement;
let row: HTMLElement;

function pointer(type: string, x: number, y: number, pointerType = "mouse"): PointerEvent {
  const event = new MouseEvent(type, { bubbles: true, clientX: x, clientY: y, button: 0 }) as PointerEvent;
  Object.defineProperties(event, { pointerId: { value: 1 }, pointerType: { value: pointerType } });
  return event;
}

beforeEach(() => {
  vi.useFakeTimers();
  dropped = [];
  clicked = 0;
  allowed = true;
  map = document.createElement("div");
  map.className = "mapwrap";
  document.body.append(map);
  document.elementFromPoint = (x: number) => (x > 500 ? map : document.body);
  const wrapper = mount(
    defineComponent({
      setup() {
        const drag = useDragToMap(
          (id) => dropped.push(id),
          () => allowed,
        );
        return () =>
          h("button", {
            onPointerdown: (e: PointerEvent) => drag.down(e, "OH2AAA", "OH2AAA"),
            onClick: () => clicked++,
          });
      },
    }),
    { attachTo: document.body },
  );
  row = wrapper.element as HTMLElement;
});

afterEach(() => {
  vi.useRealTimers();
  document.body.innerHTML = "";
});

function release(x: number, y: number): void {
  window.dispatchEvent(pointer("pointerup", x, y));
  row.dispatchEvent(new MouseEvent("click", { bubbles: true }));
}

describe("a conversation dragged onto the map", () => {
  it("is dropped there when a mouse moves it over the map, with a label of its name meanwhile, and no click", () => {
    row.dispatchEvent(pointer("pointerdown", 10, 10));
    window.dispatchEvent(pointer("pointermove", 300, 20));
    expect(document.querySelector(".dragtomap")?.textContent).toBe("OH2AAA");
    window.dispatchEvent(pointer("pointermove", 600, 30));
    release(600, 30);
    expect(dropped).toEqual(["OH2AAA"]);
    expect(clicked).toBe(0);
    expect(document.querySelector(".dragtomap")).toBeNull();
  });

  it("is not dropped when let go elsewhere, and a plain click still opens it", () => {
    row.dispatchEvent(pointer("pointerdown", 10, 10));
    window.dispatchEvent(pointer("pointermove", 300, 20));
    release(300, 20);
    expect(dropped).toEqual([]);
    row.dispatchEvent(pointer("pointerdown", 10, 10));
    release(10, 10);
    expect(clicked).toBe(1);
  });

  it("on touch drags only after the finger was held still; a plain swipe is the list's scroll", () => {
    row.dispatchEvent(pointer("pointerdown", 10, 10, "touch"));
    window.dispatchEvent(pointer("pointermove", 10, 80, "touch"));
    window.dispatchEvent(pointer("pointermove", 600, 80, "touch"));
    release(600, 80);
    expect(dropped).toEqual([]);
    row.dispatchEvent(pointer("pointerdown", 10, 10, "touch"));
    vi.advanceTimersByTime(HOLD_MS + 10);
    const scroll = new Event("touchmove", { cancelable: true });
    window.dispatchEvent(pointer("pointermove", 600, 80, "touch"));
    window.dispatchEvent(scroll);
    expect(scroll.defaultPrevented).toBe(true);
    release(600, 80);
    expect(dropped).toEqual(["OH2AAA"]);
  });

  it("does nothing where no card may be made (a phone)", () => {
    allowed = false;
    row.dispatchEvent(pointer("pointerdown", 10, 10));
    window.dispatchEvent(pointer("pointermove", 600, 20));
    release(600, 20);
    expect([dropped, document.querySelector(".dragtomap")]).toEqual([[], null]);
  });
});
