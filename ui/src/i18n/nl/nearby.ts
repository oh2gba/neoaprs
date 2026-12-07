// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { nearby as source } from "@/i18n/en/nearby";
import type { Message } from "@/i18n/message";

export const nearby: Record<keyof typeof source, Message> = {
  "nearby.digipeaters": "Digipeaters",
  "nearby.voice": "Spraakfrequenties",
  "nearby.igates": "iGates",
  "nearby.direct": "Direct gehoord",
  "nearby.none_yet": "nog geen",
  "nearby.details": "Details",
  "nearby.repeated": { one: "{n} pakket herhaald", other: "{n} pakketten herhaald" },
  "nearby.symbol_only": "digipeater-symbool",
  "nearby.not_heard": "geen eigen pakket gehoord",
  "nearby.range_phg": "PHG-bereik {distance}",
  "nearby.range": "bereik {distance}",
  "nearby.reported_by": "gemeld door {call}",
  "nearby.gated": { one: "{n} pakket vanaf internet doorgegeven", other: "{n} pakketten vanaf internet doorgegeven" },
  "nearby.igate_says": "noemt zich een iGate",
  "nearby.igate_symbol": "iGate-symbool",
  "nearby.direct_last": "laatst direct gehoord {when}",
  "nearby.explain.ask.title": "Vraag wie er in de lucht is",
  "nearby.explain.ask.line1": "Eén korte vraag gaat via de radio naar de stations die je horen.",
  "nearby.explain.ask.line2":
    "Kies wie je vraagt: iedereen, de iGates of de weerstations. Wie antwoordt, verschijnt op de kaart en in {stations}.",
  "nearby.explain.ask.picture": "Je station {call} stuurt ?APRS? via de radio, en de stations in de buurt antwoorden.",
  "nearby.explain.digipeaters.title": "Digipeaters brengen je verder",
  "nearby.explain.digipeaters.word": "digipeater",
  "nearby.explain.digipeaters.line1":
    "Een digipeater herhaalt je pakketten, zodat ze stations bereiken die je eigen antenne niet haalt.",
  "nearby.explain.digipeaters.line2":
    "De lijst toont de digipeaters die je radio heeft gehoord, de dichtstbijzijnde eerst.",
  "nearby.explain.digipeaters.picture":
    "Je station {call} zendt, een digipeater herhaalt het pakket en Q1ABC hoort het.",
  "nearby.explain.voice.title": "Waar je per spraak roept",
  "nearby.explain.voice.line1":
    "Stations en objecten, zoals repeaters, kunnen een spraakfrequentie geven waarop je ze roept.",
  "nearby.explain.voice.line2": "De lijst toont die frequenties, de dichtstbijzijnde eerst.",
  "nearby.explain.voice.picture": "Q1ABC stuurt 145.600MHz, en de lijst toont Q1ABC met 145.600 MHz.",
  "nearby.explain.igates.title": "iGates verbinden radio en internet",
  "nearby.explain.igates.line1":
    "Een iGate geeft wat hij via de radio hoort door aan het internet. Sommige geven ook berichten terug naar de radio.",
  "nearby.explain.igates.line2": "Met een iGate binnen bereik zien stations ver weg je op het internet.",
  "nearby.explain.igates.picture":
    "Je station {call} zendt via de radio, en de iGate Q7IGT-1 geeft het pakket door aan het internet.",
  "nearby.explain.direct.title": "Gehoord door je eigen antenne",
  "nearby.explain.direct.line1": "Deze stations bereikten je radio rechtstreeks, zonder digipeater ertussen.",
  "nearby.explain.direct.line2": "De dichtstbijzijnde staan eerst; de verste laat zien hoe ver je eigen antenne hoort.",
  "nearby.explain.direct.picture": "Je station {call} hoort Q1ABC rechtstreeks, zonder digipeater ertussen.",
  "nearby.ask": "Rondvraag",
  "nearby.ask_kind_label": "Wat je vraagt",
  "nearby.ask_kind.aprs": "Alle stations",
  "nearby.ask_kind.igate": "iGates",
  "nearby.ask_kind.wx": "Weerstations",
  "nearby.ask_button": "Vragen",
  "nearby.ask_title": "{query} één keer via de radio verzenden",
  "nearby.ask_wait": "Net gevraagd: opnieuw over {seconds} s",
  "nearby.ask_refused": "Niet verzonden: {reason}",
  "nearby.ask_sent.aprs":
    "Om {time} via {path} gevraagd wie er in de buurt is; de antwoorden verschijnen op de kaart en in Stations",
  "nearby.ask_sent.igate":
    "Om {time} via {path} de iGates gevraagd; de antwoorden verschijnen op de kaart en in Stations",
  "nearby.ask_sent.wx":
    "Om {time} via {path} de weerstations gevraagd; de antwoorden verschijnen op de kaart en in Stations",
  "nearby.ask_sent_own.aprs":
    "Om {time} gevraagd wie er in de buurt is; de antwoorden verschijnen op de kaart en in Stations",
  "nearby.ask_sent_own.igate": "Om {time} de iGates gevraagd; de antwoorden verschijnen op de kaart en in Stations",
  "nearby.ask_sent_own.wx": "Om {time} de weerstations gevraagd; de antwoorden verschijnen op de kaart en in Stations",
  "nearby.ask_new_counting": {
    "=0": "Luisteren naar stations die de {min} minuten ervoor stil waren…",
    one: "{n} station dat de {min} minuten ervoor stil was, heeft zich sindsdien laten horen…",
    other: "{n} stations die de {min} minuten ervoor stil waren, hebben zich sindsdien laten horen…",
  },
  "nearby.ask_new": {
    "=0": "Geen station dat de {min} minuten ervoor stil was, liet zich in de {after} minuten erna horen",
    one: "{n} station dat de {min} minuten ervoor stil was, liet zich in de {after} minuten erna horen",
    other: "{n} stations die de {min} minuten ervoor stil waren, lieten zich in de {after} minuten erna horen",
  },
  "nearby.ask_new_title":
    "{calls}. De meeste zijn waarschijnlijk antwoorden; een station dat toevallig in die minuten zijn eigen baken verzond, telt ook mee.",
  "nearby.ask_new_note":
    "Stations die na de vraag via de radio gehoord zijn, maar in de {min} minuten ervoor niet. De meeste zijn waarschijnlijk antwoorden; een baken dat toevallig toen binnenkwam, telt ook mee.",
};
