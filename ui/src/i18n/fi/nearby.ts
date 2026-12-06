// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { nearby as source } from "@/i18n/en/nearby";
import type { Message } from "@/i18n/message";

export const nearby: Record<keyof typeof source, Message> = {
  "nearby.digipeaters": "Digipeaterit",
  "nearby.digipeaters_help": "Asemat, jotka toistivat kuulemiamme paketteja, ja asemat, joilla on digipeaterisymboli.",
  "nearby.digipeaters_tip_label": "Tietoa kantamasta",
  "nearby.digipeaters_tip":
    "Digipeateri toistaa kuulemansa. Sen ympyrän sisällä olevat asemat kuuluvat sille, ulkopuoliset eivät.",
  "nearby.voice": "Puhetaajuudet",
  "nearby.voice_help": "Asemat, kohteet ja itemit, jotka ilmoittivat kutsutaajuuden.",
  "nearby.igates": "iGatet",
  "nearby.igates_help":
    "Asemat, jotka tuovat paketteja internetistä ilmaan, ilmoittivat olevansa iGate tai joilla on iGate-symboli.",
  "nearby.igates_tip_label": "Tietoa iGateista",
  "nearby.igates_tip": "iGate välittää paketteja radion ja internetin välillä, jotta kaukaiset asemat näkevät sinut.",
  "nearby.direct": "Kuultu suoraan",
  "nearby.direct_help": "Asemat, jotka kuultiin ilman välissä olevaa digipeateria: simplex-kantaman asemat.",
  "nearby.none_yet": "ei vielä",
  "nearby.details": "Tiedot",
  "nearby.repeated": { one: "{n} paketti toistettu", other: "{n} pakettia toistettu" },
  "nearby.symbol_only": "digipeaterisymboli",
  "nearby.not_heard": "omaa pakettia ei kuultu",
  "nearby.range_phg": "PHG-kantama {distance}",
  "nearby.range": "kantama {distance}",
  "nearby.reported_by": "ilmoittanut {call}",
  "nearby.gated": { one: "{n} paketti välitetty internetistä", other: "{n} pakettia välitetty internetistä" },
  "nearby.igate_says": "ilmoittaa olevansa iGate",
  "nearby.igate_symbol": "iGate-symboli",
  "nearby.direct_last": "viimeksi kuultu suoraan {when}",
  "nearby.ask": "Kysy ympäriltä",
  "nearby.ask_tip_label": "Tietoa ympäriltä kysymisestä",
  "nearby.ask_tip":
    "Lähettää yhden kyselyn radiolla. Asemat vastaavat sijainnillaan, iGatet toiminnallaan, sääasemat säällään.",
  "nearby.ask_kind_label": "Mitä kysytään",
  "nearby.ask_radio_label": "Radio",
  "nearby.ask_kind.aprs": "Ketä on lähellä",
  "nearby.ask_kind.igate": "iGatet",
  "nearby.ask_kind.wx": "Sääasemat",
  "nearby.ask_button": "Kysy",
  "nearby.ask_title": "Lähetä {query} kerran radiolla",
  "nearby.ask_wait": "Kysytty hetki sitten: uudelleen {seconds} s kuluttua",
  "nearby.ask_help": "Pyytää radiokantaman asemia ilmoittautumaan.",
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
