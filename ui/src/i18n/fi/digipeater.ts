// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateways.title": "Yhdyskäytävät",
  "digipeater.gateways.add_label": "Uusi yhdyskäytävä",
  "digipeater.gateways.first": "Ensimmäinen radio",
  "digipeater.gateways.second": "Toinen radio",
  "digipeater.gateways.add": "Lisää",
  "digipeater.gateways.remove": "Poista yhdyskäytävä radioiden {first} ja {second} väliltä",
  "digipeater.sender_path": "Reitti lähettäjälle",
  "digipeater.wide.caution":
    "Laaja on tarkoitettu asemalle, jonka kuuluvuus on erittäin hyvä: korkea antenni ja laaja näkymä.",
  "digipeater.wide.keep": "Pidä Laaja",
  "digipeater.wide.back": "Takaisin Täydentävään",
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
  "digipeater.log.path_in": "Kuultu reitti",
  "digipeater.log.path_out": "Lähetetty reitti",
  "digipeater.reason.trapped": "Sen reitti pyysi {hops} hyppyä: välitetty kerran, loput käytetty",
  "digipeater.reason.internet": "Ei välitetty: se tuli internetistä",
  "digipeater.reason.duplicate": "Ei välitetty: sama paketti oli ilmassa {sec} s sitten",
  "digipeater.reason.position_soon":
    "Ei välitetty: sen edellinen sijainti välitettiin {minutes} min sitten ({every} min sijaintien välillä)",
  "digipeater.reason.position_still":
    "Ei välitetty: se ei ole liikkunut {distance} ja sen edellinen sijainti välitettiin {minutes} min sitten ({every} min paikallaan olevalle asemalle)",
  "digipeater.reason.kind_soon_weather":
    "Ei välitetty: sen edellinen säätiedote välitettiin {minutes} min sitten ({every} min niiden välillä)",
  "digipeater.reason.kind_soon_status":
    "Ei välitetty: sen edellinen tilaviesti välitettiin {minutes} min sitten ({every} min niiden välillä)",
  "digipeater.reason.kind_soon_telemetry":
    "Ei välitetty: sen edellinen telemetria välitettiin {minutes} min sitten ({every} min niiden välillä)",
  "digipeater.reason.kind_soon_object":
    "Ei välitetty: tämä objekti välitettiin {minutes} min sitten ({every} min niiden välillä)",
  "digipeater.reason.kind_soon_item":
    "Ei välitetty: tämä kohde välitettiin {minutes} min sitten ({every} min niiden välillä)",
  "digipeater.reason.kind_soon_other":
    "Ei välitetty: sen edellinen samanlainen paketti välitettiin {minutes} min sitten ({every} min niiden välillä)",
  "digipeater.reason.not_sent": "Ei välitetty",
  "digipeater.reason.station_full": "Ei välitetty: {call} on saanut osuutensa toistaiseksi",
  "digipeater.reason.unreadable": "Ei välitetty: sitä ei voitu lukea",
  "digipeater.reason.query": "Ei välitetty: kyselyyn vastaa sen kuuleva asema",
  "digipeater.reason.for_us": "Ei välitetty: viesti tälle asemalle",
  "digipeater.reason.burst": "Ei välitetty: radio oli lähettänyt purskeen enimmäismäärän",
  "digipeater.reason.budget": "Ei välitetty: radio oli välittänyt enimmäismäärän 5 minuutissa",
  "digipeater.reason.repeats": "Ei välitetty: radio oli toistanut enimmäismäärän 5 minuutissa",
  "digipeater.reason.share": "Ei välitetty: aseman viesti- tai kuittausosuus 5 minuutissa oli käytetty",
  "digipeater.reason.floor": "Ei välitetty: aseman muu kuin viestipaketti lähti radion vähimmäisvälin sisällä",
  "digipeater.reason.too_long": "Ei välitetty: {bytes} tavua, radio välittää enintään {most}",
  "digipeater.reason.busy": "Ei välitetty: radio lähetti tai kanava oli varattu liian kauan, tai toinen kehys odotti",
  "digipeater.reason.displaced": "Ei välitetty: yhdyskäytävän kehys vei sen paikan",
  "digipeater.reason.heard_again": "Ei välitetty: toisen aseman kopio kuultiin ensin",
};
