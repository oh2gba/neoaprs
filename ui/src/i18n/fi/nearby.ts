// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { nearby as source } from "@/i18n/en/nearby";
import type { Message } from "@/i18n/message";

export const nearby: Record<keyof typeof source, Message> = {
  "nearby.digipeaters": "Digipiitterit",
  "nearby.voice": "Puhetaajuudet",
  "nearby.igates": "iGatet",
  "nearby.direct": "Kuultu suoraan",
  "nearby.none_yet": "ei vielä",
  "nearby.details": "Tiedot",
  "nearby.repeated": { one: "{n} paketti toistettu", other: "{n} pakettia toistettu" },
  "nearby.symbol_only": "digipiitterisymboli",
  "nearby.not_heard": "omaa pakettia ei kuultu",
  "nearby.range_phg": "PHG-kantama {distance}",
  "nearby.range": "kantama {distance}",
  "nearby.reported_by": "ilmoittanut {call}",
  "nearby.gated": { one: "{n} paketti välitetty internetistä", other: "{n} pakettia välitetty internetistä" },
  "nearby.igate_says": "ilmoittaa olevansa iGate",
  "nearby.igate_symbol": "iGate-symboli",
  "nearby.direct_last": "viimeksi kuultu suoraan {when}",
  "nearby.explain.ask.title": "Kysy, keitä on kuulolla",
  "nearby.explain.ask.line1": "Yksi lyhyt kysymys lähtee radiolla asemille, jotka kuulevat sinut.",
  "nearby.explain.ask.line2":
    "Valitse, keneltä kysyt: kaikilta, iGateilta tai sääasemilta. Vastanneet asemat näkyvät kartalla ja kohdassa {stations}.",
  "nearby.explain.ask.picture": "Asemasi {call} lähettää ?APRS? radiolla, ja ympärillä olevat asemat vastaavat.",
  "nearby.explain.digipeaters.title": "Digipiitterit vievät sinut kauemmas",
  "nearby.explain.digipeaters.word": "digipiitteri",
  "nearby.explain.digipeaters.line1":
    "Digipiitteri toistaa pakettisi, jolloin ne tavoittavat asemia, joihin oma antennisi ei yllä.",
  "nearby.explain.digipeaters.line2": "Lista näyttää digipiitterit, jotka radiosi on kuullut, lähimmät ensin.",
  "nearby.explain.digipeaters.picture": "Asemasi {call} lähettää, digipiitteri toistaa paketin ja Q1ABC kuulee sen.",
  "nearby.explain.voice.title": "Millä taajuudella kutsua puheella",
  "nearby.explain.voice.line1":
    "Asemat ja objektit, kuten toistimet, voivat kertoa puhetaajuuden, jolla niitä kutsutaan.",
  "nearby.explain.voice.line2": "Lista näyttää nämä taajuudet, lähimmät ensin.",
  "nearby.explain.voice.picture": "Q1ABC lähettää 145.600MHz, ja lista näyttää Q1ABC:n taajuudella 145.600 MHz.",
  "nearby.explain.igates.title": "iGatet yhdistävät radion ja internetin",
  "nearby.explain.igates.line1":
    "iGate välittää radiolla kuulemansa internetiin. Jotkin lähettävät myös viestejä takaisin radiolla.",
  "nearby.explain.igates.line2": "Kun iGate on kuuluvuusalueella, kaukaisetkin asemat näkevät sinut internetissä.",
  "nearby.explain.igates.picture": "Asemasi {call} lähettää radiolla, ja iGate Q7IGT-1 välittää paketin internetiin.",
  "nearby.explain.direct.title": "Oman antennisi kuulemat",
  "nearby.explain.direct.line1": "Nämä asemat tavoittivat radiosi suoraan, ilman digipiitteriä välissä.",
  "nearby.explain.direct.line2": "Lähimmät ovat ensin; kaukaisin näyttää, kuinka kauas oma antennisi kuulee.",
  "nearby.explain.direct.picture": "Asemasi {call} kuulee Q1ABC:n suoraan, ilman digipiitteriä välissä.",
  "nearby.ask": "Kysy ympäriltä",
  "nearby.ask_kind_label": "Mitä kysytään",
  "nearby.ask_kind.aprs": "Ketä on lähellä",
  "nearby.ask_kind.igate": "iGatet",
  "nearby.ask_kind.wx": "Sääasemat",
  "nearby.ask_button": "Kysy",
  "nearby.ask_title": "Lähetä {query} kerran radiolla",
  "nearby.ask_wait": "Kysytty hetki sitten: uudelleen {seconds} s kuluttua",
  "nearby.ask_refused": "Ei lähetetty: {reason}",
  "nearby.ask_sent.aprs":
    "Kysyttiin, ketä on lähellä, klo {time} polulla {path}; vastaukset tulevat kartalle ja Asemat-välilehdelle",
  "nearby.ask_sent.igate":
    "Kysyttiin iGateja klo {time} polulla {path}; vastaukset tulevat kartalle ja Asemat-välilehdelle",
  "nearby.ask_sent.wx":
    "Kysyttiin sääasemia klo {time} polulla {path}; vastaukset tulevat kartalle ja Asemat-välilehdelle",
  "nearby.ask_sent_own.aprs":
    "Kysyttiin, ketä on lähellä, klo {time}; vastaukset tulevat kartalle ja Asemat-välilehdelle",
  "nearby.ask_sent_own.igate": "Kysyttiin iGateja klo {time}; vastaukset tulevat kartalle ja Asemat-välilehdelle",
  "nearby.ask_sent_own.wx": "Kysyttiin sääasemia klo {time}; vastaukset tulevat kartalle ja Asemat-välilehdelle",
  "nearby.ask_new_counting": {
    "=0": "Kuunnellaan asemia, jotka olivat hiljaa edeltävät {min} minuuttia…",
    one: "{n} edeltävät {min} minuuttia hiljaa ollut asema on sen jälkeen puhunut…",
    other: "{n} edeltävät {min} minuuttia hiljaa ollutta asemaa on sen jälkeen puhunut…",
  },
  "nearby.ask_new": {
    "=0": "Yksikään edeltävät {min} minuuttia hiljaa ollut asema ei puhunut seuraavien {after} minuutin aikana",
    one: "{n} edeltävät {min} minuuttia hiljaa ollut asema puhui seuraavien {after} minuutin aikana",
    other: "{n} edeltävät {min} minuuttia hiljaa ollutta asemaa puhui seuraavien {after} minuutin aikana",
  },
  "nearby.ask_new_title":
    "{calls}. Useimmat ovat todennäköisesti vastauksia; myös asema, jonka oma majakka osui näihin minuutteihin, lasketaan.",
  "nearby.ask_new_note":
    "Radiolla kyselyn jälkeen kuullut asemat, joita ei ollut kuultu edeltävinä {min} minuuttina. Useimmat ovat todennäköisesti vastauksia; silloin osunut majakkakin lasketaan.",
};
