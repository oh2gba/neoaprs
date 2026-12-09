import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateway.title": "Gateway",
  "digipeater.state.off": "spento",
  "digipeater.gateway.radios": "Radio",
  "digipeater.gateway.none": "Nessuna",
  "digipeater.gateways.first": "Prima radio",
  "digipeater.gateways.second": "Seconda radio",
  "digipeater.wide.caution":
    "Ampio è pensato per una stazione con un’ottima portata: un’antenna alta e una vista ampia.",
  "digipeater.wide.keep": "Mantieni Ampio",
  "digipeater.wide.back": "Torna a Riempimento",
  "digipeater.explain.digipeater.title": "Il digipeater",
  "digipeater.explain.digipeater.line1":
    "Un digipeater riceve un pacchetto e lo ritrasmette, così raggiunge stazioni più lontane.",
  "digipeater.explain.digipeater.line2":
    "Ritrasmette un pacchetto una sola volta, e solo quando il suo percorso chiede un digipeater.",
  "digipeater.explain.digipeater.picture":
    "Q1ABC trasmette con WIDE1-1; la tua stazione {call} lo riceve e lo ritrasmette verso Q1CLB, più lontano.",
  "digipeater.log.title": "Ripetuti e passati",
  "digipeater.log.card_label": "Scheda dei ripetuti e passati",
  "digipeater.log.empty": "Ancora nulla ripetuto o passato.",
  "digipeater.log.time": "Ora",
  "digipeater.log.source": "Stazione",
  "digipeater.log.what": "Tipo",
  "digipeater.log.radios": "Radio",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Ack",
  "digipeater.what.reject": "Rifiuto",
  "digipeater.what.bulletin": "Bollettino",
  "digipeater.log.path_in": "Percorso ricevuto",
  "digipeater.log.path_out": "Percorso inviato",
  "digipeater.reason.trapped":
    "Il suo percorso chiedeva {hops} salti: inoltrato una volta, senza salti rimasti per la stazione successiva",
  "digipeater.reason.internet": "Non inoltrato: veniva da Internet",
  "digipeater.reason.duplicate": "Non inoltrato: lo stesso pacchetto è stato sentito o inviato {sec} s fa",
  "digipeater.reason.position_soon":
    "Non inoltrato: la sua posizione è stata inoltrata {minutes} min fa (una ogni {every} min)",
  "digipeater.reason.position_still":
    "Non inoltrato: si è mossa meno di {distance} e la sua posizione è stata inoltrata {minutes} min fa (una ogni {every} min finché è ferma)",
  "digipeater.reason.kind_soon_weather":
    "Non inoltrato: il suo rapporto meteo è stato inoltrato {minutes} min fa (uno ogni {every} min)",
  "digipeater.reason.kind_soon_status":
    "Non inoltrato: il suo stato è stato inoltrato {minutes} min fa (uno ogni {every} min)",
  "digipeater.reason.kind_soon_telemetry":
    "Non inoltrato: la sua telemetria è stata inoltrata {minutes} min fa (una ogni {every} min)",
  "digipeater.reason.kind_soon_object":
    "Non inoltrato: questo oggetto è stato inoltrato {minutes} min fa (uno ogni {every} min)",
  "digipeater.reason.kind_soon_item":
    "Non inoltrato: questo item è stato inoltrato {minutes} min fa (uno ogni {every} min)",
  "digipeater.reason.kind_soon_other":
    "Non inoltrato: un suo pacchetto di questo tipo è stato inoltrato {minutes} min fa (uno ogni {every} min)",
  "digipeater.reason.not_sent": "Non inoltrato",
  "digipeater.reason.station_full": "Non inoltrato: per ora sono stati inoltrati abbastanza pacchetti di {call}",
  "digipeater.reason.unreadable": "Non inoltrato: non era leggibile",
  "digipeater.reason.query": "Non inoltrato: è una richiesta",
  "digipeater.reason.for_us": "Non inoltrato: il messaggio era per questa stazione",
  "digipeater.reason.burst": "Non inoltrato: la radio aveva appena inviato diversi pacchetti di fila",
  "digipeater.reason.budget": "Non inoltrato: la radio aveva inoltrato abbastanza pacchetti negli ultimi 5 minuti",
  "digipeater.reason.repeats": "Non inoltrato: la radio aveva ripetuto abbastanza pacchetti negli ultimi 5 minuti",
  "digipeater.reason.share":
    "Non inoltrato: negli ultimi 5 minuti erano stati inoltrati abbastanza messaggi o conferme di questa stazione",
  "digipeater.reason.floor": "Non inoltrato: poco fa è stato inoltrato un altro pacchetto di questa stazione",
  "digipeater.reason.too_long": "Non inoltrato: il pacchetto è di {bytes} byte, la radio ne accetta al massimo {most}",
  "digipeater.reason.busy":
    "Non inoltrato: la radio non ha potuto inviarlo in tempo, o un altro pacchetto la stava già aspettando",
  "digipeater.reason.displaced": "Non inoltrato: al suo posto è partito un pacchetto di un gateway",
  "digipeater.reason.heard_again": "Non inoltrato: un’altra stazione l’ha inoltrato per prima",
};
