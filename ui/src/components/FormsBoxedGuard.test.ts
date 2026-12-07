// A form of fields is a group box (a fieldset with a legend) on every tab. The forms of the page
// are the components with a `<form>`; each is listed here with where its box is, so that a form
// added later has to say how it is boxed. The chat line under a conversation (ComposeBar
// `inline`) is a line, not a form of fields, and the dialogs are boxes themselves.
import { readdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const COMPONENTS = resolve(__dirname);

const FORMS: Record<string, string> = {
  "ComposeBar.vue":
    "the box of every form of the Bulletins, Email and Objects tabs: a fieldset with its legend unless it is `inline` (the chat line)",
  "EmailPeople.vue":
    "the people who may email you in the Email tab: the fold is the box, the two fields and Add are its last line",
  "SettingsForm.vue": "the Settings and My station tabs: a fieldset for each group",
  "DigipeaterPane.vue": "the Repeating tab: a fieldset for each group (SettingsGroup), as the Settings tab",
  "SetupGuide.vue": "a dialog: the panel is the box, the steps are its pages",
  "NewMessageDialog.vue": "a dialog: New conversation of the Messages tab, the dialog is the box",
  "KeyScreen.vue": "the gate before the page: one field and its button on the whole screen",
  "SkedForm.vue": "the form of the box Tests in the conversation Sked: inside that box's fieldset (SkedTests)",
  "StationQuery.vue":
    "the operator's own query in the station panel of the Stations tab: one field and its button in a line, inside the panel's group box",
};

describe("every form of fields is a group box", () => {
  const forms = readdirSync(COMPONENTS)
    .filter((file) => file.endsWith(".vue") && /<form[\s>]/.test(readFileSync(resolve(COMPONENTS, file), "utf8")))
    .sort();

  it("is known: a component with a <form> says here where its box is", () => {
    expect(forms).toEqual(Object.keys(FORMS).sort());
  });

  it("has a fieldset and a legend in ComposeBar for what is not the chat line, and in SettingsForm", () => {
    const bar = readFileSync(resolve(COMPONENTS, "ComposeBar.vue"), "utf8");
    expect(bar).toMatch(/inline \? 'div' : 'fieldset'/);
    expect(bar).toMatch(/<legend v-if="!inline"[ >]/);
    expect(readFileSync(resolve(COMPONENTS, "SettingsForm.vue"), "utf8")).toContain("<SettingsGroup");
    expect(readFileSync(resolve(COMPONENTS, "SettingsGroup.vue"), "utf8")).toMatch(/<fieldset[\s\S]*<legend[ >]/);
  });
});
