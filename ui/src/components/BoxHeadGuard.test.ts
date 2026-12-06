// Every box of the page has one head: the title, the tab's (i) beside it, then the count of what is in the box
// (.boxcount); the right end of a head holds only an action (.boxhead-end, Messages' +), and a foot line only its
// action. Read from the components' sources, so that a box added later keeps it.
import { readdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const sources = readdirSync(__dirname)
  .filter((file) => file.endsWith(".vue"))
  .map((file) => ({ file, text: readFileSync(resolve(__dirname, file), "utf8") }));
const legends = sources.flatMap(({ file, text }) =>
  [...text.matchAll(/<legend[\s\S]*?<\/legend>/g)].map((match) => ({ file, legend: match[0] })),
);

describe("the head of a box", () => {
  it("has its count in .boxcount after the title and the (i), never muted words of its own", () => {
    const counts = legends.filter(({ legend }) => legend.includes("boxcount"));
    expect([...new Set(counts.map(({ file }) => file))].sort()).toEqual([
      "BulletinsPane.vue",
      "ConversationList.vue",
      "NearbyPane.vue",
      "ObjectsPane.vue",
      "ObjectsQru.vue",
      "PacketsLog.vue",
      "StationsTable.vue",
    ]);
    for (const { file, legend } of counts) {
      const at = legend.indexOf("boxcount");
      expect(legend.lastIndexOf("<InfoTip", at) <= at && !legend.slice(at).includes("<InfoTip"), file).toBe(true);
    }
    expect(legends.filter(({ legend }) => /class="muted"/.test(legend)).map(({ file }) => file)).toEqual([]);
  });

  it("keeps its right end for an action, and no foot line has a count", () => {
    for (const { file, legend } of legends)
      expect(/boxhead-end[^>]*boxcount|boxcount[^>]*boxhead-end/.test(legend), file).toBe(false);
    expect(sources.filter(({ text }) => text.includes("footcount")).map(({ file }) => file)).toEqual([]);
  });
});
