// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateway.title": "Yhdyskäytävä",
  "digipeater.state.off": "pois",
  "digipeater.gateway.radios": "Radiot",
  "digipeater.gateway.none": "Ei mitään",
  "digipeater.gateways.first": "Ensimmäinen radio",
  "digipeater.gateways.second": "Toinen radio",
  "digipeater.wide.caution":
    "Laaja on tarkoitettu asemalle, jonka kuuluvuus on erittäin hyvä: korkea antenni ja laaja näkymä.",
  "digipeater.wide.keep": "Pidä Laaja",
  "digipeater.wide.back": "Takaisin Täydentävään",
  "digipeater.explain.digipeater.title": "Digipiitteri",
  "digipeater.explain.digipeater.line1":
    "Digipiitteri kuulee paketin ja lähettää sen eteenpäin, jolloin se tavoittaa kauempana olevat asemat.",
  "digipeater.explain.digipeater.line2":
    "Se välittää paketin vain kerran, ja vain kun paketin polku pyytää digipiitteriä.",
  "digipeater.explain.digipeater.picture":
    "Q1ABC lähettää polulla WIDE1-1; asemasi {call} kuulee sen ja lähettää sen eteenpäin kauempana olevalle Q1CLB:lle.",
  "digipeater.log.title": "Toistetut ja välitetyt",
  "digipeater.log.card_label": "Toistetut ja välitetyt -kortti",
  "digipeater.log.empty": "Ei vielä toistettuja eikä välitettyjä.",
  "digipeater.log.time": "Aika",
  "digipeater.log.source": "Asema",
  "digipeater.log.what": "Laji",
  "digipeater.log.radios": "Radiot",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Kuittaus",
  "digipeater.what.reject": "Hylkäys",
  "digipeater.what.bulletin": "Tiedote",
  "digipeater.log.path_in": "Kuultu polku",
  "digipeater.log.path_out": "Lähetetty polku",
  "digipeater.reason.trapped":
    "Sen polku pyysi {hops} hyppyä: välitetty kerran, eikä seuraavalle asemalle jäänyt hyppyjä",
  "digipeater.reason.internet": "Ei välitetty: se tuli internetistä",
  "digipeater.reason.duplicate": "Ei välitetty: sama paketti kuultiin tai lähetettiin {sec} s sitten",
  "digipeater.reason.position_soon":
    "Ei välitetty: sen sijainti välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.position_still":
    "Ei välitetty: se liikkui alle {distance}, ja sen sijainti välitettiin {minutes} min sitten (yksi {every} min välein, kun se on paikallaan)",
  "digipeater.reason.kind_soon_weather":
    "Ei välitetty: sen säätiedote välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.kind_soon_status":
    "Ei välitetty: sen tilaviesti välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.kind_soon_telemetry":
    "Ei välitetty: sen telemetria välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.kind_soon_object":
    "Ei välitetty: tämä objekti välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.kind_soon_item":
    "Ei välitetty: tämä itemi välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.kind_soon_other":
    "Ei välitetty: sen samanlainen paketti välitettiin {minutes} min sitten (yksi {every} min välein)",
  "digipeater.reason.not_sent": "Ei välitetty",
  "digipeater.reason.station_full": "Ei välitetty: asemalta {call} on välitetty toistaiseksi tarpeeksi paketteja",
  "digipeater.reason.unreadable": "Ei välitetty: sitä ei voitu lukea",
  "digipeater.reason.query": "Ei välitetty: se on kysely",
  "digipeater.reason.for_us": "Ei välitetty: viesti oli tälle asemalle",
  "digipeater.reason.burst": "Ei välitetty: radio oli juuri lähettänyt useita paketteja peräkkäin",
  "digipeater.reason.budget": "Ei välitetty: radio oli välittänyt tarpeeksi paketteja viimeisen 5 minuutin aikana",
  "digipeater.reason.repeats": "Ei välitetty: radio oli toistanut tarpeeksi paketteja viimeisen 5 minuutin aikana",
  "digipeater.reason.share":
    "Ei välitetty: tämän aseman viestejä tai kuittauksia oli välitetty tarpeeksi viimeisen 5 minuutin aikana",
  "digipeater.reason.floor": "Ei välitetty: tämän aseman toinen paketti välitettiin vähän aikaa sitten",
  "digipeater.reason.too_long": "Ei välitetty: paketti on {bytes} tavua, radio ottaa enintään {most}",
  "digipeater.reason.busy":
    "Ei välitetty: radio ei ehtinyt lähettää sitä ajoissa, tai toinen paketti odotti jo radiota",
  "digipeater.reason.displaced": "Ei välitetty: sen sijaan lähti yhdyskäytävän paketti",
  "digipeater.reason.heard_again": "Ei välitetty: toinen asema välitti sen ensin",
};
