// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { bulletins as source } from "@/i18n/en/bulletins";
import type { Message } from "@/i18n/message";

export const bulletins: Record<keyof typeof source, Message> = {
  "bulletins.section.announcement": "Aankondigingen",
  "bulletins.section.bulletin": "Bulletins",
  "bulletins.section.group": "Groepsberichten",
  "bulletins.section.nws": "Weerdienst",

  "bulletins.empty": "Niets op het bord.",
  "bulletins.delete_title": "Verwijderen (niet meer verzenden)",
  "bulletins.delete_own": "Ons bulletin {slot} verwijderen",
  "bulletins.delete": "Bulletin {slot} van {sender} verwijderen",
  "bulletins.to": "aan",
  "bulletins.ours": "van ons",
  "bulletins.posted": "geplaatst op {time}",
  "bulletins.heard_title": "voor het eerst gehoord op {first}, het laatst op {last}",
  "bulletins.heard": { "=1": "één keer gehoord, {span} geleden", other: "{n} keer gehoord, {span} geleden" },

  "bulletins.post_label": "Bulletin plaatsen",
  "bulletins.kind": "Soort",
  "bulletins.kind_name.bulletin": "Bulletin",
  "bulletins.kind_name.announcement": "Aankondiging",
  "bulletins.kind_name.group": "Groepsbulletin",
  "bulletins.sent_for": "Verzonden gedurende",
  "bulletins.group": "Groep",
  "bulletins.group_placeholder": "Naam",
  "bulletins.text": "Tekst",
  "bulletins.tip.hours": { one: "{n} uur", other: "{n} uur" },
  "bulletins.tip.days": { one: "{n} dag", other: "{n} dagen" },
  "bulletins.explain.board.title": "Een bericht aan iedereen",
  "bulletins.explain.board.example": "Ronde om 19:00",
  "bulletins.explain.board.line1": "Elk station dat een bulletin hoort, zet het op zijn bord.",
  "bulletins.explain.board.line2": "Gebruik het om ronden, evenementen en waarschuwingen aan te kondigen.",
  "bulletins.explain.board.picture":
    "Je station {call} stuurt het bulletin BLN1, en het staat op het bord van elk station dat het hoort.",
  "bulletins.explain.kind.title": "Bulletin, aankondiging, groep",
  "bulletins.explain.kind.line1": "Een bulletin is voor nu, een aankondiging blijft dagen staan.",
  "bulletins.explain.kind.line2": "Een groepsbulletin draagt de naam van een groep.",
  "bulletins.explain.kind.picture":
    "Je station {call} stuurt BLN1 voor een bulletin, BLNA voor een aankondiging en BLN3HAMS voor een bulletin van de groep HAMS.",
  "bulletins.explain.sent_for.title": "Hoe lang het wordt verzonden",
  "bulletins.explain.sent_for.line1":
    "Je station zendt het bulletin steeds opnieuw uit, zodat wie later luistert het ook krijgt.",
  "bulletins.explain.sent_for.line2": "Als de hier gekozen tijd om is, stopt het.",
  "bulletins.explain.sent_for.picture":
    "Je station {call} zendt BLN1 steeds opnieuw uit, eerst vaak en daarna minder vaak, tot de 4 uur om zijn.",
  "bulletins.explain.group.title": "Een bulletin voor een groep",
  "bulletins.explain.group.line1": "De naam van de groep gaat mee met het bulletin, zoals in BLN3HAMS.",
  "bulletins.explain.group.line2": "Stations tonen het, tenzij hun operator andere groepen koos.",
  "bulletins.explain.group.picture":
    "Je station {call} stuurt BLN3HAMS, en het staat op het bord van de stations die de groep HAMS volgen.",
  "bulletins.post": "Plaatsen",
} as const;
