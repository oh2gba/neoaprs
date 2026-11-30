// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateways.title": "Gateways",
  "digipeater.gateways.add_label": "Nieuwe gateway",
  "digipeater.gateways.first": "Eerste radio",
  "digipeater.gateways.second": "Tweede radio",
  "digipeater.gateways.add": "Toevoegen",
  "digipeater.gateways.remove": "De gateway tussen {first} en {second} verwijderen",
  "digipeater.sender_path": "Pad voor een afzender",
  "digipeater.wide.caution":
    "Breed is bedoeld voor een station met een heel goed bereik: een hoge antenne en een wijds uitzicht.",
  "digipeater.wide.keep": "Breed houden",
  "digipeater.wide.back": "Terug naar Opvulling",
  "digipeater.log.title": "Herhaald en doorgegeven",
  "digipeater.log.card_label": "Kaart van herhaald en doorgegeven",
  "digipeater.log.empty": "Nog niets herhaald of doorgegeven.",
  "digipeater.log.time": "Tijd",
  "digipeater.log.source": "Station",
  "digipeater.log.what": "Soort",
  "digipeater.log.radios": "Radio's",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Ack",
  "digipeater.what.reject": "Weigering",
  "digipeater.what.bulletin": "Bulletin",
  "digipeater.log.path_in": "Pad gehoord",
  "digipeater.log.path_out": "Pad verzonden",
  "digipeater.reason.trapped": "Het pad vroeg {hops} sprongen: één keer doorgestuurd, de rest opgebruikt",
  "digipeater.reason.internet": "Niet doorgestuurd: het kwam van internet",
  "digipeater.reason.duplicate": "Niet doorgestuurd: hetzelfde pakket was {sec} s geleden in de lucht",
  "digipeater.reason.position_soon":
    "Niet doorgestuurd: de vorige positie ging {minutes} min geleden door ({every} min tussen posities)",
  "digipeater.reason.position_still":
    "Niet doorgestuurd: het is geen {distance} verplaatst en de vorige positie ging {minutes} min geleden door ({every} min voor een station dat stilstaat)",
  "digipeater.reason.kind_soon_weather":
    "Niet doorgestuurd: het vorige weerbericht ging {minutes} min geleden door ({every} min ertussen)",
  "digipeater.reason.kind_soon_status":
    "Niet doorgestuurd: de vorige status ging {minutes} min geleden door ({every} min ertussen)",
  "digipeater.reason.kind_soon_telemetry":
    "Niet doorgestuurd: de vorige telemetrie ging {minutes} min geleden door ({every} min ertussen)",
  "digipeater.reason.kind_soon_object":
    "Niet doorgestuurd: dit object ging {minutes} min geleden door ({every} min ertussen)",
  "digipeater.reason.kind_soon_item":
    "Niet doorgestuurd: dit item ging {minutes} min geleden door ({every} min ertussen)",
  "digipeater.reason.kind_soon_other":
    "Niet doorgestuurd: het vorige pakket van deze soort ging {minutes} min geleden door ({every} min ertussen)",
  "digipeater.reason.not_sent": "Niet doorgestuurd",
  "digipeater.reason.station_full": "Niet doorgestuurd: {call} heeft voorlopig zijn deel gehad",
  "digipeater.reason.unreadable": "Niet doorgestuurd: het was niet leesbaar",
  "digipeater.reason.query": "Niet doorgestuurd: een vraag wordt beantwoord door het station dat haar hoort",
  "digipeater.reason.for_us": "Niet doorgestuurd: een bericht aan dit station",
  "digipeater.reason.burst": "Niet doorgestuurd: de radio had het meeste verzonden dat hij in één keer verzendt",
  "digipeater.reason.budget": "Niet doorgestuurd: de radio had in 5 minuten het meeste doorgestuurd",
  "digipeater.reason.repeats": "Niet doorgestuurd: de radio had in 5 minuten het meeste herhaald",
  "digipeater.reason.share":
    "Niet doorgestuurd: het deel berichten of ontvangstbevestigingen van het station in 5 minuten was verzonden",
  "digipeater.reason.floor":
    "Niet doorgestuurd: een pakket van het station dat geen bericht is ging binnen de minimale pauze van de radio uit",
  "digipeater.reason.too_long": "Niet doorgestuurd: {bytes} bytes, de radio draagt er {most}",
  "digipeater.reason.busy": "Niet doorgestuurd: de radio zond of was te lang bezet, of een ander frame wachtte",
  "digipeater.reason.displaced": "Niet doorgestuurd: een frame van een gateway nam zijn plaats in",
  "digipeater.reason.heard_again": "Niet doorgestuurd: de kopie van een ander station werd eerst gehoord",
};
