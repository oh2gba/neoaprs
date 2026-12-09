// The scenes of the box headings' and some fields' (i) on the tabs (TabInfo): for each its
// heading, title, two lines, spoken description and one picture drawn as shapes in a frame 300 wide (ScenePicture).
// A text has the width it may take (`max`); one drawn wider is squeezed to it, so that no word of any language is
// clipped. The station's own call is the operator's; the others are the help pictures' example calls. A shape with a
// `motion` moves or lights in a loop (styles/helppictures.css); without motion it stands where it is drawn.
import { CALLS } from "@/help/calls";
import { arrow, waves } from "@/help/draw";
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";

export const SCENES = [
  "email.write",
  "email.mail",
  "email.people",
  "nearby.ask",
  "nearby.digipeaters",
  "nearby.voice",
  "nearby.igates",
  "nearby.direct",
  "bulletins.board",
  "bulletins.kind",
  "bulletins.sent_for",
  "bulletins.group",
  "objects.add",
  "objects.qru",
  "objects.request",
  "mystation.station",
  "mystation.beacon",
  "mystation.status",
  "repeating.digipeater",
  "settings.path",
  "settings.timetable",
  "messages.neo",
] as const;
export type SceneName = (typeof SCENES)[number];

/** The loop a shape follows in Neo's scene: what is asked, what the server adds, the answer, the owner reading. */
export type Motion = "asked" | "added" | "answer" | "reads";
/** A box of the picture: a station or a gateway (`card`), a frame round several, a piece of map, a lit card. */
export interface Box {
  kind: "box";
  look: "card" | "frame" | "map" | "glow";
  x: number;
  y: number;
  w: number;
  h: number;
  motion?: Motion;
}
/** Strokes: arrows, masts, envelopes, pins, a tick; `look` is the help pictures' classes. */
interface Stroke {
  kind: "stroke";
  look: string;
  d: string;
}
/** A text centred on x (or starting at x): a call or code in the monospace font (`label`), or a word of the
 * page's language (`word`). */
export interface Text {
  kind: "text";
  font: "label" | "word";
  x: number;
  y: number;
  text: string;
  max: number;
  start?: boolean;
}
/** What is sent, in a pill as wide as its text, from its left edge at x: the frame's code, or a chip with a word of
 * the page's language, orange while it travels out (`travel`), in the accent when it comes back (`accent`). */
export interface Pill {
  kind: "pill";
  x: number;
  y: number;
  text: string;
  max: number;
  chip?: "travel" | "accent";
  motion?: Motion;
}
export type Shape = Box | Stroke | Text | Pill;

export interface Scene {
  height: number;
  shapes: Shape[];
}

export const FRAME_WIDTH = 300;
export const PILL_HEIGHT = 18;
const CARD_H = 30;
const CALL_W = 80;

const box = (x: number, y: number, w: number, h = CARD_H, look: Box["look"] = "card"): Box => ({
  kind: "box",
  look,
  x,
  y,
  w,
  h,
});
const stroke = (d: string, look = "hp-flow"): Stroke => ({ kind: "stroke", look, d });
const label = (x: number, y: number, text: string, max: number, start = false): Text => ({
  kind: "text",
  font: "label",
  x,
  y,
  text,
  max,
  start,
});
const word = (x: number, y: number, text: string, max: number, start = false): Text => ({
  kind: "text",
  font: "word",
  x,
  y,
  text,
  max,
  start,
});
const pill = (x: number, y: number, text: string, max = FRAME_WIDTH - x - 12): Pill => ({
  kind: "pill",
  x,
  y,
  text,
  max,
});
/** A chip of a word that moves with `motion`: orange, but the answer in the accent. */
const chip = (x: number, y: number, text: string, motion: Motion): Pill => ({
  ...pill(x, y, text, NEO_CHIP),
  chip: motion === "answer" ? "accent" : "travel",
  motion,
});
/** A card with a call or code in its middle. */
const named = (x: number, y: number, w: number, text: string): Shape[] => [
  box(x, y, w),
  label(x + w / 2, y + 20, text, w - 8),
];
/** An antenna whose foot is at (x, y). */
const mast = (x: number, y: number): Stroke => stroke(`M${x} ${y}v-16M${x - 6} ${y - 16}l6 7 6-7`, "hp-dim");
/** A closed envelope, 36 by 15, from (x, y). */
const envelope = (x: number, y: number): Stroke => stroke(`M${x} ${y}h36v15h-36zM${x} ${y}l18 8 18-8`, "hp-dim");
/** A map pin whose point is at (x, y). */
const pin = (x: number, y: number): Stroke => stroke(`M${x} ${y}c-7-9-7-15 0-15s7 6 0 15z`, "hp-wash");
const tick = (x: number, y: number): Stroke => stroke(`M${x} ${y}l5 5 10-10`, "hp-ok");
/** A board of a station that shows a bulletin: a card, the slot and a line of text. */
const board = (x: number, y: number, slot: string, w = 62): Shape[] => [
  box(x, y, w, 34),
  label(x + w / 2, y + 15, slot, w - 8),
  stroke(`M${x + 8} ${y + 24}h${w - 16}`, "hp-dim hp-dash"),
];
/** A clock whose middle is at (x, y). */
const clock = (x: number, y: number): Stroke =>
  stroke(`M${x - 9} ${y}a9 9 0 1 0 18 0a9 9 0 1 0-18 0M${x} ${y - 6}v6l4 3`, "hp-dim");
/** A house, the symbol of a fixed station, standing on (x, y). */
const house = (x: number, y: number): Stroke => stroke(`M${x - 8} ${y}v-9l8-7 8 7v9z`, "hp-card");
/** A piece of map with a road, framed. */
const map = (x: number, y: number, w: number, h: number): Shape[] => [
  box(x, y, w, h, "map"),
  stroke(`M${x + 2} ${y + h * 0.75}Q${x + w * 0.45} ${y + h * 0.3} ${x + w - 2} ${y + h * 0.6}`, "hp-road"),
  box(x, y, w, h, "frame"),
];

const MAIL_TO = "anna@example.org";
const SHORTCUT = "anna";
const OBJECT = "REPEATER";
const GROUP = "RP2M";
const STATUS = "145.500MHz QRV";
const NEO_HOST = "neo.oh2gba.eu";
// the timetable's two frequencies, at night and by day
const TIMETABLE_NIGHT = "3.585";
const TIMETABLE_DAY = "7.041";
// Neo's package: its chips' left edge at your NeoAPRS, the server and the AI, its five rows, a chip's word's room
const NEO_AT = [2, 112, 210] as const;
const NEO_ROW = (row: number): number => 2 + row * 21;
const NEO_CHIP = 74;
// what goes with a line, one chip a row from the third: the line, the settings, the logs
const NEO_ASKED = ["messages.explain.neo.your_line", "tab.settings", "messages.explain.neo.logs"] as const;

type Draw = (call: string) => Scene;

const DRAWN: Record<SceneName, Draw> = {
  "email.write": (call) => ({
    height: 64,
    shapes: [
      pill(2, 2, `${MAIL_TO} Hello`),
      ...named(2, 30, CALL_W, call),
      stroke(arrow(84, 45, 110, 45)),
      ...named(112, 30, 76, "EMAIL-2"),
      stroke(arrow(190, 45, 216, 45)),
      box(218, 30, CALL_W),
      envelope(240, 37),
    ],
  }),
  "email.mail": (call) => ({
    height: 94,
    shapes: [
      pill(88, 14, "get", 24),
      ...named(2, 34, CALL_W, call),
      stroke(arrow(84, 42, 120, 42)),
      stroke(arrow(120, 56, 84, 56)),
      box(122, 22, 176, 70, "frame"),
      ...named(130, 34, 72, "EMAIL-2"),
      envelope(220, 30),
      envelope(230, 46),
      word(248, 84, t("bulletins.tip.hours", { n: 24 }), 96),
    ],
  }),
  "email.people": (call) => ({
    height: 90,
    shapes: [
      label(2, 20, MAIL_TO, 200, true),
      box(2, 30, CALL_W),
      envelope(24, 37),
      pill(2, 68, `userid:${SHORTCUT}:`, 150),
      stroke(arrow(84, 45, 110, 45)),
      ...named(112, 30, 76, "EMAIL-2"),
      stroke(arrow(190, 45, 216, 45)),
      ...named(218, 30, CALL_W, call),
      tick(250, 14),
    ],
  }),
  "nearby.ask": (call) => ({
    height: 90,
    shapes: [
      ...named(2, 30, CALL_W, call),
      pill(88, 8, "?APRS?", 60),
      stroke(arrow(84, 45, 146, 45)),
      ...(
        [
          [168, CALLS.digipeater, 48],
          [226, CALLS.igate, 48],
          [280, CALLS.other, 36],
        ] as const
      ).flatMap(([x, other, max]) => [mast(x, 56), label(x, 70, other, max)]),
      stroke("M168 76v8M226 76v8M280 76v8H42", "hp-flow hp-dash"),
      stroke(arrow(42, 84, 42, 63), "hp-flow hp-dash"),
    ],
  }),
  "nearby.digipeaters": (call) => ({
    height: 88,
    shapes: [
      stroke("M110 44a40 40 0 1 0 80 0a40 40 0 1 0-80 0z", "hp-wash"),
      ...named(2, 29, CALL_W, call),
      stroke(arrow(84, 44, 124, 44)),
      mast(150, 50),
      word(150, 66, t("nearby.explain.digipeaters.word"), 72),
      stroke(arrow(176, 44, 216, 44)),
      ...named(218, 29, CALL_W, CALLS.other),
    ],
  }),
  "nearby.voice": () => ({
    height: 76,
    shapes: [
      mast(30, 52),
      stroke(waves(30, 36, -90, 2, 8, 5), "hp-dim"),
      label(30, 68, CALLS.other, 52),
      pill(62, 14, `${CALLS.repeater}MHz`, 100),
      stroke(arrow(56, 44, 176, 44)),
      box(178, 24, 120, 44),
      label(238, 41, CALLS.other, 112),
      label(238, 59, `${CALLS.repeater} MHz`, 112),
    ],
  }),
  "nearby.igates": (call) => ({
    height: 88,
    shapes: [
      ...named(2, 29, CALL_W, call),
      stroke(arrow(84, 44, 124, 44)),
      mast(150, 54),
      label(150, 72, CALLS.igate, 52),
      stroke(arrow(176, 44, 214, 44)),
      stroke("M230 58A12 12 0 0 1 234 35A17 17 0 0 1 266 30A16 16 0 0 1 278 58Z", "hp-card"),
      word(254, 80, t("email.internet"), 88),
    ],
  }),
  "nearby.direct": (call) => ({
    height: 74,
    shapes: [
      mast(30, 52),
      stroke(waves(30, 36, -90, 2, 8, 5), "hp-dim"),
      label(30, 68, CALLS.other, 52),
      stroke(arrow(56, 40, 216, 40)),
      ...named(218, 25, CALL_W, call),
    ],
  }),
  "bulletins.board": (call) => ({
    height: 98,
    shapes: [
      pill(2, 4, `BLN1 ${t("bulletins.explain.board.example")}`, 150),
      ...named(2, 34, CALL_W, call),
      stroke(arrow(84, 49, 126, 49)),
      stroke(arrow(126, 49, 166, 25)),
      stroke(arrow(126, 49, 234, 49)),
      stroke(arrow(126, 49, 166, 73)),
      ...board(168, 4, "BLN1"),
      ...board(236, 32, "BLN1"),
      ...board(168, 60, "BLN1"),
    ],
  }),
  "bulletins.kind": (call) => ({
    height: 96,
    shapes: [
      ...named(2, 33, CALL_W, call),
      stroke(arrow(84, 48, 116, 16)),
      stroke(arrow(84, 48, 116, 48)),
      stroke(arrow(84, 48, 116, 80)),
      pill(120, 7, "BLN1", 70),
      pill(120, 39, "BLNA", 70),
      pill(120, 71, "BLN3HAMS", 70),
      word(202, 20, t("bulletins.kind_name.bulletin"), 96, true),
      word(202, 52, t("bulletins.kind_name.announcement"), 96, true),
      word(202, 84, t("bulletins.kind_name.group"), 96, true),
    ],
  }),
  "bulletins.sent_for": (call) => ({
    height: 80,
    shapes: [
      pill(92, 6, "BLN1", 50),
      ...named(2, 25, CALL_W, call),
      stroke("M84 40H262"),
      stroke("M100 32v16M112 32v16M136 32v16M184 32v16M232 32v16", "hp-flow"),
      stroke("M262 26v28", "hp-flow"),
      word(262, 70, t("bulletins.tip.hours", { n: 4 }), 68),
    ],
  }),
  "bulletins.group": (call) => ({
    height: 98,
    shapes: [
      pill(2, 4, "BLN3HAMS", 80),
      ...named(2, 34, CALL_W, call),
      stroke(arrow(84, 49, 184, 25)),
      stroke(arrow(84, 49, 184, 73)),
      ...board(188, 8, "BLN3HAMS", 86),
      ...board(188, 56, "BLN3HAMS", 86),
    ],
  }),
  "objects.add": (call) => ({
    height: 92,
    shapes: [
      pill(2, 6, OBJECT, 100),
      ...named(2, 34, CALL_W, call),
      stroke(arrow(84, 49, 148, 49)),
      ...map(152, 8, 146, 80),
      pin(225, 52),
      label(225, 72, OBJECT, 136),
    ],
  }),
  "objects.qru": (call) => ({
    height: 92,
    shapes: [
      pill(88, 6, "QRU INFO", 66),
      ...named(2, 32, CALL_W, call),
      stroke(arrow(84, 40, 158, 40)),
      mast(180, 56),
      label(180, 72, CALLS.server, 40),
      stroke(arrow(158, 54, 84, 54), "hp-flow hp-dash"),
      pill(88, 62, `${GROUP}(3)`, 62),
      ...map(206, 10, 92, 72),
      pin(236, 52),
      pin(270, 40),
    ],
  }),
  "objects.request": (call) => ({
    height: 90,
    shapes: [
      mast(30, 56),
      label(30, 72, CALLS.other, 52),
      pill(60, 8, `QRU ${GROUP}`, 80),
      stroke(arrow(56, 40, 176, 40)),
      ...named(178, 32, CALL_W, call),
      stroke("M260 47h12", "hp-dim hp-dash"),
      pin(282, 56),
      stroke(arrow(176, 54, 56, 54)),
      pill(64, 62, OBJECT, 80),
    ],
  }),
  "mystation.station": (call) => ({
    height: 92,
    shapes: [
      box(2, 8, 130, 76, "frame"),
      label(67, 32, call, 120),
      pin(45, 70),
      house(89, 70),
      stroke(arrow(136, 46, 168, 46)),
      ...map(172, 8, 126, 76),
      house(235, 50),
      label(235, 72, call, 116),
    ],
  }),
  "mystation.beacon": (call) => ({
    height: 92,
    shapes: [
      ...named(2, 34, CALL_W, call),
      clock(115, 28),
      stroke(arrow(84, 49, 146, 49)),
      ...map(150, 8, 148, 80),
      pin(224, 50),
      label(224, 72, call, 136),
    ],
  }),
  "mystation.status": (call) => ({
    height: 80,
    shapes: [
      pill(88, 6, STATUS, 120),
      ...named(2, 40, CALL_W, call),
      stroke(arrow(84, 55, 176, 55)),
      box(178, 30, 120, 46),
      label(238, 48, call, 112),
      label(238, 66, STATUS, 112),
    ],
  }),
  "repeating.digipeater": (call) => ({
    height: 88,
    shapes: [
      mast(30, 56),
      label(30, 72, CALLS.other, 52),
      pill(60, 8, CALLS.fillIn, 70),
      stroke(arrow(56, 45, 108, 45)),
      ...named(110, 30, CALL_W, call),
      stroke(arrow(192, 45, 244, 45)),
      mast(270, 56),
      label(270, 72, CALLS.server, 52),
    ],
  }),
  "settings.path": (call) => ({
    height: 90,
    shapes: [
      pill(2, 6, CALLS.fillIn, 76),
      ...named(2, 34, CALL_W, call),
      stroke(arrow(84, 49, 132, 49)),
      mast(150, 58),
      label(150, 74, CALLS.digipeater, 60),
      stroke(arrow(168, 49, 216, 49)),
      ...named(218, 34, CALL_W, CALLS.other),
    ],
  }),
  "settings.timetable": () => ({
    height: 92,
    shapes: [
      label(80, 11, "06:00", 40),
      label(220, 11, "18:00", 40),
      box(10, 14, 70, 26),
      stroke("M80 14h140v26h-140z", "hp-wash"),
      box(220, 14, 70, 26),
      label(45, 31, TIMETABLE_NIGHT, 62),
      label(150, 31, TIMETABLE_DAY, 62),
      label(255, 31, TIMETABLE_NIGHT, 62),
      stroke("M185 10v34", "hp-flow"),
      stroke(arrow(185, 46, 185, 58)),
      ...named(125, 60, 120, `${TIMETABLE_DAY} MHz`),
    ],
  }),
  "messages.neo": () => ({
    height: 199,
    shapes: [
      chip(NEO_AT[1], NEO_ROW(0), t("messages.explain.neo.manual"), "added"),
      chip(NEO_AT[1], NEO_ROW(1), t("messages.explain.neo.source"), "added"),
      ...NEO_ASKED.map((id, i) => chip(NEO_AT[0], NEO_ROW(2 + i), t(id), "asked")),
      chip(NEO_AT[2], NEO_ROW(4), t("messages.explain.neo.answer"), "answer"),
      box(2, 113, 84),
      word(44, 132, t("messages.explain.neo.neoaprs"), 76),
      stroke("M86 128H112M208 128H227", "hp-flow hp-dash"),
      ...named(112, 113, 96, NEO_HOST),
      stroke("M226 145A12 12 0 0 1 230 122A17 17 0 0 1 262 117A16 16 0 0 1 274 145Z", "hp-card"),
      word(250, 137, t("messages.explain.neo.ai"), 40),
      stroke("M160 143v12", "hp-flow hp-dash"),
      box(70, 155, 180, 40),
      { ...box(70, 155, 180, 40, "glow"), motion: "reads" },
      word(160, 171, t("messages.explain.neo.reader1"), 170),
      word(160, 187, t("messages.explain.neo.reader2"), 170),
    ],
  }),
};

/** The width of a text as the 12 px fonts draw it, until it is measured: 7.3 px a character of the monospace
 * label, 6.6 of a word, 12 a wide one (CJK). */
export function guessWidth(text: string, font: Text["font"]): number {
  return [...text].reduce((sum, c) => sum + (c.charCodeAt(0) > 0x2e80 ? 12 : font === "label" ? 7.3 : 6.6), 0);
}

/** The ids of a scene's texts, by its tab: `email.explain.write.title` and the like. */
const IDS: Record<string, (rest: string) => string> = {
  email: (rest) => `email.explain.${rest}`,
  nearby: (rest) => `nearby.explain.${rest}`,
  bulletins: (rest) => `bulletins.explain.${rest}`,
  objects: (rest) => `objects.explain.${rest}`,
  mystation: (rest) => `beacon.explain.${rest}`,
  repeating: (rest) => `digipeater.explain.${rest}`,
  settings: (rest) => `settings.explain.${rest}`,
  messages: (rest) => `messages.explain.${rest}`,
};
const idOf = (scene: SceneName, part: "title" | "line1" | "line2" | "picture"): MessageId => {
  const [tab = "", name = ""] = scene.split(".");
  return IDS[tab]?.(`${name}.${part}`) as MessageId;
};

/** The box heading a scene's (i) stands beside, which names the (i) for a screen reader ("About Mail"). */
const HEADINGS: Record<SceneName, MessageId> = {
  "email.write": "email.compose",
  "email.mail": "email.list",
  "email.people": "email.people",
  "nearby.ask": "nearby.ask",
  "nearby.digipeaters": "nearby.digipeaters",
  "nearby.voice": "nearby.voice",
  "nearby.igates": "nearby.igates",
  "nearby.direct": "nearby.direct",
  "bulletins.board": "tab.bulletins",
  "bulletins.kind": "bulletins.kind",
  "bulletins.sent_for": "bulletins.sent_for",
  "bulletins.group": "bulletins.group",
  "objects.add": "objects.form.new",
  "objects.qru": "objects.qru",
  "objects.request": "objects.field.on_request",
  "mystation.station": "settings.group.station",
  "mystation.beacon": "settings.group.beacon",
  "mystation.status": "settings.group.status",
  "repeating.digipeater": "settings.group.digi",
  "settings.path": "settings.path.label",
  "settings.timetable": "settings.timetable.box",
  "messages.neo": "messages.neo_title",
};

export interface SceneTexts {
  label: string;
  title: string;
  lines: string[];
  picture: string;
}

/** The words of a scene's pop-up in the page's language; `call` is the station's own. */
export function sceneTexts(scene: SceneName, call: string): SceneTexts {
  const values = {
    call,
    unconfirmed: t("email.state.unconfirmed"),
    check: t("email.check"),
    copy: t("email.people.copy"),
    stations: t("tab.stations"),
  };
  return {
    label: t("settings.about", { label: t(HEADINGS[scene]) }),
    title: t(idOf(scene, "title")),
    lines: [t(idOf(scene, "line1"), values), t(idOf(scene, "line2"), values)],
    picture: t(idOf(scene, "picture"), values),
  };
}

/** The picture of a scene with the station's own call. */
export const sceneOf = (scene: SceneName, call: string): Scene => DRAWN[scene](call);
