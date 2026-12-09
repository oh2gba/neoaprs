// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { bulletins as source } from "@/i18n/en/bulletins";
import type { Message } from "@/i18n/message";

export const bulletins: Record<keyof typeof source, Message> = {
  "bulletins.section.announcement": "Ilmoitukset",
  "bulletins.section.bulletin": "Tiedotteet",
  "bulletins.section.group": "Ryhmätiedotteet",
  "bulletins.section.nws": "Sääpalvelu",

  "bulletins.empty": "Ilmoitustaululla ei ole mitään.",
  "bulletins.delete_title": "Poista (lopeta lähetys)",
  "bulletins.delete_own": "Poista oma tiedotteemme {slot}",
  "bulletins.delete": "Poista tiedote {slot}, lähettäjä {sender}",
  "bulletins.to": "vastaanottaja",
  "bulletins.ours": "omamme",
  "bulletins.posted": "julkaistu {time}",
  "bulletins.heard_title": "kuultu ensin {first}, viimeksi {last}",
  "bulletins.heard": { "=1": "kuultu kerran, {span} sitten", other: "kuultu {n} kertaa, {span} sitten" },

  "bulletins.post_label": "Julkaise tiedote",
  "bulletins.kind": "Laji",
  "bulletins.kind_name.bulletin": "Tiedote",
  "bulletins.kind_name.announcement": "Ilmoitus",
  "bulletins.kind_name.group": "Ryhmätiedote",
  "bulletins.sent_for": "Lähetysaika",
  "bulletins.group": "Ryhmä",
  "bulletins.group_placeholder": "Nimi",
  "bulletins.text": "Teksti",
  "bulletins.tip.hours": { one: "{n} tunti", other: "{n} tuntia" },
  "bulletins.tip.days": { one: "{n} päivä", other: "{n} päivää" },
  "bulletins.explain.board.title": "Viesti kaikille",
  "bulletins.explain.board.example": "Verkko klo 19",
  "bulletins.explain.board.line1": "Jokainen tiedotteen kuuleva asema näyttää sen ilmoitustaulullaan.",
  "bulletins.explain.board.line2": "Kerro sillä verkkojen ajat, tapahtumat ja varoitukset.",
  "bulletins.explain.board.picture":
    "Asemasi {call} lähettää tiedotteen BLN1, ja se näkyy jokaisen sen kuulevan aseman ilmoitustaululla.",
  "bulletins.explain.kind.title": "Tiedote, ilmoitus, ryhmä",
  "bulletins.explain.kind.line1": "Tiedote on tätä hetkeä varten, ilmoitus pysyy päiviä.",
  "bulletins.explain.kind.line2": "Ryhmätiedotteessa on ryhmän nimi.",
  "bulletins.explain.kind.picture":
    "Asemasi {call} lähettää BLN1 tiedotteena, BLNA ilmoituksena ja BLN3HAMS ryhmän HAMS tiedotteena.",
  "bulletins.explain.sent_for.title": "Kuinka kauan se lähetetään",
  "bulletins.explain.sent_for.line1":
    "Asemasi lähettää tiedotteen yhä uudelleen, jotta myöhemmin kuuntelemaan tulleetkin saavat sen.",
  "bulletins.explain.sent_for.line2": "Kun tässä valittu aika on kulunut, lähetys loppuu.",
  "bulletins.explain.sent_for.picture":
    "Asemasi {call} lähettää BLN1:n yhä uudelleen, ensin tiheään ja sitten harvemmin, kunnes 4 tuntia on kulunut.",
  "bulletins.explain.group.title": "Tiedote ryhmälle",
  "bulletins.explain.group.line1": "Ryhmän nimi kulkee tiedotteen mukana, kuten BLN3HAMS.",
  "bulletins.explain.group.line2": "Asemat näyttävät sen, ellei niiden käyttäjä ole valinnut muita ryhmiä.",
  "bulletins.explain.group.picture":
    "Asemasi {call} lähettää BLN3HAMS:n, ja se näkyy ryhmää HAMS seuraavien asemien ilmoitustaululla.",
  "bulletins.post": "Julkaise",
} as const;
