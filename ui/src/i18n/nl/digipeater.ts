// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateway.title": "Gateway",
  "digipeater.state.off": "uit",
  "digipeater.gateway.radios": "Radio's",
  "digipeater.gateway.none": "Geen",
  "digipeater.gateways.first": "Eerste radio",
  "digipeater.gateways.second": "Tweede radio",
  "digipeater.wide.caution":
    "Wide is bedoeld voor een station met een heel goed bereik: een hoge antenne en een wijds uitzicht.",
  "digipeater.wide.keep": "Wide houden",
  "digipeater.wide.back": "Terug naar Fill-in",
  "digipeater.explain.digipeater.title": "De digipeater",
  "digipeater.explain.digipeater.line1":
    "Een digipeater hoort een pakket en zendt het opnieuw uit, zodat het stations verder weg bereikt.",
  "digipeater.explain.digipeater.line2":
    "Hij zendt een pakket één keer door, en alleen als het pad om een digipeater vraagt.",
  "digipeater.explain.digipeater.picture":
    "Q1ABC zendt met WIDE1-1; je station {call} hoort het en zendt het door naar Q1CLB verderop.",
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
  "digipeater.reason.trapped":
    "Het pad vroeg {hops} hops: één keer herhaald, zonder hops over voor het volgende station",
  "digipeater.reason.internet": "Niet doorgestuurd: het kwam van internet",
  "digipeater.reason.duplicate": "Niet doorgestuurd: hetzelfde pakket werd {sec} s geleden gehoord of verzonden",
  "digipeater.reason.position_soon":
    "Niet doorgestuurd: de positie werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.position_still":
    "Niet doorgestuurd: het is minder dan {distance} verplaatst en de positie werd {minutes} min geleden doorgestuurd (één per {every} min zolang het stilstaat)",
  "digipeater.reason.kind_soon_weather":
    "Niet doorgestuurd: het weerbericht werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.kind_soon_status":
    "Niet doorgestuurd: de status werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.kind_soon_telemetry":
    "Niet doorgestuurd: de telemetrie werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.kind_soon_object":
    "Niet doorgestuurd: dit object werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.kind_soon_item":
    "Niet doorgestuurd: dit item werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.kind_soon_other":
    "Niet doorgestuurd: een pakket van deze soort van dit station werd {minutes} min geleden doorgestuurd (één per {every} min)",
  "digipeater.reason.not_sent": "Niet doorgestuurd",
  "digipeater.reason.station_full": "Niet doorgestuurd: er zijn voorlopig genoeg pakketten van {call} doorgestuurd",
  "digipeater.reason.unreadable": "Niet doorgestuurd: het was niet leesbaar",
  "digipeater.reason.query": "Niet doorgestuurd: het is een vraag",
  "digipeater.reason.for_us": "Niet doorgestuurd: het bericht was voor dit station",
  "digipeater.reason.burst": "Niet doorgestuurd: de radio had net een aantal pakketten achter elkaar verzonden",
  "digipeater.reason.budget": "Niet doorgestuurd: de radio had de laatste 5 minuten genoeg pakketten doorgestuurd",
  "digipeater.reason.repeats": "Niet doorgestuurd: de radio had de laatste 5 minuten genoeg pakketten herhaald",
  "digipeater.reason.share":
    "Niet doorgestuurd: de laatste 5 minuten waren genoeg berichten of acks van dit station doorgestuurd",
  "digipeater.reason.floor": "Niet doorgestuurd: kort geleden werd al een ander pakket van dit station doorgestuurd",
  "digipeater.reason.too_long": "Niet doorgestuurd: het pakket is {bytes} bytes, de radio neemt er hoogstens {most}",
  "digipeater.reason.busy":
    "Niet doorgestuurd: de radio kon het niet op tijd verzenden, of er wachtte al een ander pakket op de radio",
  "digipeater.reason.displaced": "Niet doorgestuurd: een pakket van een gateway ging in zijn plaats",
  "digipeater.reason.heard_again": "Niet doorgestuurd: een ander station stuurde het eerder door",
};
