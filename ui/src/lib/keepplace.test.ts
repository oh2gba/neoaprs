import { afterEach, describe, expect, it } from "vitest";
import { keepPlace } from "@/lib/keepplace";

/** Let `el` report `top` and `top + height` as the edges of its box. */
function placeAt(el: Element, top: number, height = 20): void {
  el.getBoundingClientRect = () => ({ top, bottom: top + height }) as DOMRect;
}

function list(parent: HTMLElement, count: number): HTMLElement[] {
  return Array.from({ length: count }, () => parent.appendChild(document.createElement("div")));
}

/** A list in the page (a row put back must be in it), its top at 100. */
function listBox(): HTMLElement {
  const box = document.body.appendChild(document.createElement("div"));
  placeAt(box, 100, 200);
  return box;
}

afterEach(() => document.body.replaceChildren());

describe("keepPlace", () => {
  it("puts the first row in view back where it stood after rows came above it", () => {
    const box = listBox();
    const [above, first] = list(box, 2);
    placeAt(above, 70);
    placeAt(first, 95);
    const back = keepPlace(box);
    placeAt(first, 135);
    back();
    expect(box.scrollTop).toBe(40);
  });

  it("takes the rows from `rows` when they are not the list's own children, as a table's body", () => {
    const box = listBox();
    const table = box.appendChild(document.createElement("table"));
    placeAt(table, 0, 400);
    const body = table.appendChild(document.createElement("tbody"));
    const [above, first] = list(body, 2);
    placeAt(above, 70);
    placeAt(first, 95);
    const back = keepPlace(box, body);
    placeAt(first, 135);
    back();
    expect(box.scrollTop).toBe(40);
  });

  it("takes the list's own children when `rows` is null", () => {
    const box = listBox();
    const [above, first] = list(box, 2);
    placeAt(above, 70);
    placeAt(first, 95);
    const back = keepPlace(box, null);
    placeAt(first, 135);
    back();
    expect(box.scrollTop).toBe(40);
  });

  it("does nothing for no list, or when no row is in view", () => {
    expect(() => keepPlace(null)()).not.toThrow();
    const box = listBox();
    placeAt(list(box, 1)[0], 50);
    keepPlace(box)();
    expect(box.scrollTop).toBe(0);
  });
});
