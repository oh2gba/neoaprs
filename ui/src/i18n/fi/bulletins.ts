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
  "bulletins.tip.sent_for": "Kuinka kauan julkaisua toistetaan, ensimmäisestä paketista laskien.",
  "bulletins.tip.group1":
    "Nimi on osa osoitetta, kuten BLN3HAMS, joten jokainen asema kuulee tiedotteen ja näyttää sen, ellei sen käyttäjä ole valinnut näytettäväksi muita ryhmiä.",
  "bulletins.tip.group2": "NeoAPRS näyttää jokaisen kuulemansa ryhmän tiedotteet kohdassa Ryhmätiedotteet.",
  "bulletins.tip.text1": "Enintään {max} merkkiä, tulostettavia, ei yhtään näistä: {forbidden}.",
  "bulletins.tip.text_repeat": "Se lähtee yhdessä radiopaketissa, jota toistetaan kohdassa Lähetysaika valitun ajan.",
  "bulletins.explain.board.title": "Viesti kaikille",
  "bulletins.explain.board.example": "Verkko klo 19",
  "bulletins.explain.board.line1":
    "Tiedote on yksi viesti kaikille. Se näkyy jokaisen sen kuulevan aseman ilmoitustaululla.",
  "bulletins.explain.board.line2": "Kerro sillä verkkojen ajat, tapahtumat ja varoitukset.",
  "bulletins.explain.board.picture":
    "Asemasi {call} lähettää tiedotteen BLN1, ja se näkyy jokaisen sen kuulevan aseman ilmoitustaululla.",
  "bulletins.explain.kind.title": "Tiedote, ilmoitus, ryhmä",
  "bulletins.explain.kind.line1":
    "Tiedote on asialle, joka on tärkeä nyt, ilmoitus asialle, joka pysyy voimassa päiviä. Molemmat tavoittavat kaikki.",
  "bulletins.explain.kind.line2":
    "Ryhmätiedotteessa on ryhmän nimi. Asemat näyttävät sen, ellei niiden käyttäjä ole valinnut muita ryhmiä.",
  "bulletins.explain.kind.picture":
    "Asemasi {call} lähettää BLN1 tiedotteena, BLNA ilmoituksena ja BLN3HAMS ryhmän HAMS tiedotteena.",
  "bulletins.post": "Julkaise",
} as const;
