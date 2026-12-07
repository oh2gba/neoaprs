import type { DOMWrapper } from "@vue/test-utils";
import { flushPromises } from "@vue/test-utils";

/** Opens the pop-up of an (i) (ExplainInfo), reads its title, its picture's description and its lines, and closes it
 * with the cross. */
export async function readExplain(
  toggle: DOMWrapper<Element>,
): Promise<{ title: string; picture: string; lines: string[] }> {
  await toggle.trigger("click");
  await flushPromises();
  const dialog = document.querySelector<HTMLElement>("[role='dialog']");
  const title = document.getElementById(dialog?.getAttribute("aria-labelledby") ?? "")?.textContent ?? "";
  const picture = dialog?.querySelector("svg[role='img']")?.getAttribute("aria-label") ?? "";
  const lines = [...(dialog?.querySelectorAll("p") ?? [])].map((p) => p.textContent ?? "");
  dialog?.querySelector<HTMLButtonElement>(".xbtn")?.click();
  await flushPromises();
  return { title, picture, lines };
}
