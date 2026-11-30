import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateways.title": "Gateway",
  "digipeater.gateways.add_label": "Nuovo gateway",
  "digipeater.gateways.first": "Prima radio",
  "digipeater.gateways.second": "Seconda radio",
  "digipeater.gateways.add": "Aggiungi",
  "digipeater.gateways.remove": "Rimuovi il gateway tra {first} e {second}",
  "digipeater.sender_path": "Percorso per un mittente",
  "digipeater.wide.caution":
    "Ampio è pensato per una stazione con un’ottima portata: un’antenna alta e una vista ampia.",
  "digipeater.wide.keep": "Mantieni Ampio",
  "digipeater.wide.back": "Torna a Riempimento",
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
  "digipeater.reason.trapped": "Il suo percorso chiedeva {hops} salti: inoltrato una volta, il resto esaurito",
  "digipeater.reason.internet": "Non inoltrato: veniva da Internet",
  "digipeater.reason.duplicate": "Non inoltrato: lo stesso pacchetto era in aria {sec} s fa",
  "digipeater.reason.position_soon":
    "Non inoltrato: la sua ultima posizione è partita {minutes} min fa ({every} min tra due posizioni)",
  "digipeater.reason.position_still":
    "Non inoltrato: non si è mossa di {distance} e la sua ultima posizione è partita {minutes} min fa ({every} min per una stazione ferma)",
  "digipeater.reason.kind_soon_weather":
    "Non inoltrato: il suo ultimo rapporto meteo è partito {minutes} min fa ({every} min tra l’uno e l’altro)",
  "digipeater.reason.kind_soon_status":
    "Non inoltrato: il suo ultimo stato è partito {minutes} min fa ({every} min tra l’uno e l’altro)",
  "digipeater.reason.kind_soon_telemetry":
    "Non inoltrato: la sua ultima telemetria è partita {minutes} min fa ({every} min tra l’una e l’altra)",
  "digipeater.reason.kind_soon_object":
    "Non inoltrato: questo oggetto è partito {minutes} min fa ({every} min tra l’uno e l’altro)",
  "digipeater.reason.kind_soon_item":
    "Non inoltrato: questo item è partito {minutes} min fa ({every} min tra l’uno e l’altro)",
  "digipeater.reason.kind_soon_other":
    "Non inoltrato: il suo ultimo pacchetto di questo tipo è partito {minutes} min fa ({every} min tra l’uno e l’altro)",
  "digipeater.reason.not_sent": "Non inoltrato",
  "digipeater.reason.station_full": "Non inoltrato: {call} ha avuto la sua parte per ora",
  "digipeater.reason.unreadable": "Non inoltrato: non era leggibile",
  "digipeater.reason.query": "Non inoltrato: a una richiesta risponde la stazione che la sente",
  "digipeater.reason.for_us": "Non inoltrato: un messaggio per questa stazione",
  "digipeater.reason.burst": "Non inoltrato: la radio aveva inviato il massimo di una raffica",
  "digipeater.reason.budget": "Non inoltrato: la radio aveva inoltrato il massimo in 5 minuti",
  "digipeater.reason.repeats": "Non inoltrato: la radio aveva ripetuto il massimo in 5 minuti",
  "digipeater.reason.share":
    "Non inoltrato: la quota di messaggi o conferme della stazione in 5 minuti era già partita",
  "digipeater.reason.floor":
    "Non inoltrato: un pacchetto della stazione che non è un messaggio è partito entro il minimo della radio",
  "digipeater.reason.too_long": "Non inoltrato: {bytes} byte, la radio ne porta {most}",
  "digipeater.reason.busy":
    "Non inoltrato: la radio è stata in trasmissione o occupata troppo a lungo, o un altro frame attendeva",
  "digipeater.reason.displaced": "Non inoltrato: un frame di un gateway ha preso il suo posto",
  "digipeater.reason.heard_again": "Non inoltrato: si è sentita prima la copia di un’altra stazione",
};
