// The calls offered while an @ is typed in the chat's field (ChatBox): an @ at the start of the
// field or after a space, the calls of the chat's lines that begin with what follows it, and the
// field with the chosen one put in as "@CALL ".
import type { ChatLineRow } from "@/protocol/protocol";

/** The most calls offered at once. */
export const MENTIONS_MAX = 8;

/** An @ being typed: where it stands in the field and what follows it up to the caret. */
export interface Mention {
  start: number;
  prefix: string;
}

const TYPED = /(?:^|\s)@([^\s@]*)$/u;

/** The @ the caret is in, or null. */
export function mentionAt(text: string, caret: number): Mention | null {
  const found = TYPED.exec(text.slice(0, caret));
  if (!found) return null;
  const prefix = found[1] ?? "";
  return { start: caret - prefix.length - 1, prefix };
}

/** The calls of the lines that begin with `prefix` (any case), newest first, each once, ours left out. */
export function mentionCalls(lines: readonly ChatLineRow[], prefix: string, own: string | null): string[] {
  const wanted = prefix.toUpperCase();
  const seen = new Set([own?.toUpperCase() ?? ""]);
  const calls: string[] = [];
  for (let i = lines.length - 1; i >= 0 && calls.length < MENTIONS_MAX; i--) {
    const line = lines[i];
    if (!line || line.ours) continue;
    const name = line.call.toUpperCase();
    if (seen.has(name) || !name.startsWith(wanted)) continue;
    seen.add(name);
    calls.push(line.call);
  }
  return calls;
}

/** The field with `call` in place of the typed @ and the whole word it begins, and where the caret goes. */
export function putMention(
  text: string,
  mention: Mention,
  caret: number,
  call: string,
): { text: string; caret: number } {
  const put = `@${call} `;
  const head = text.slice(0, mention.start) + put;
  return {
    text:
      head +
      text
        .slice(caret)
        .replace(/^[^\s@]*/u, "")
        .replace(/^ /, ""),
    caret: head.length,
  };
}
