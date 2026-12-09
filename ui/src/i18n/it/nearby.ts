// The Nearby tab: the digipeaters, voice frequencies, iGates and stations heard direct around us.
export const nearby = {
  "nearby.digipeaters": "Digipeater",
  "nearby.voice": "Frequenze in fonia",
  "nearby.igates": "iGate",
  "nearby.direct": "Ricevute in diretta",
  "nearby.none_yet": "ancora nessuna",
  "nearby.details": "Dettagli",
  "nearby.repeated": { one: "{n} pacchetto ripetuto", other: "{n} pacchetti ripetuti" },
  "nearby.symbol_only": "simbolo di digipeater",
  "nearby.not_heard": "nessun suo pacchetto ricevuto",
  "nearby.range_phg": "portata PHG {distance}",
  "nearby.range": "portata {distance}",
  "nearby.reported_by": "segnalato da {call}",
  "nearby.gated": { one: "{n} pacchetto passato da internet", other: "{n} pacchetti passati da internet" },
  "nearby.igate_says": "dice di essere un iGate",
  "nearby.igate_symbol": "simbolo di iGate",
  "nearby.direct_last": "ultima ricezione in diretta {when}",
  "nearby.explain.ask.title": "Chiedi chi c’è in giro",
  "nearby.explain.ask.line1": "Una breve domanda parte via radio verso le stazioni che ti sentono.",
  "nearby.explain.ask.line2":
    "Scegli a chi chiedere: a tutti, agli iGate o alle stazioni meteo. Chi risponde compare sulla mappa e in {stations}.",
  "nearby.explain.ask.picture": "La tua stazione {call} invia ?APRS? via radio, e le stazioni intorno rispondono.",
  "nearby.explain.digipeaters.title": "I digipeater ti portano più lontano",
  "nearby.explain.digipeaters.word": "digipeater",
  "nearby.explain.digipeaters.line1":
    "Un digipeater ripete i tuoi pacchetti, così raggiungono stazioni che la tua antenna da sola non raggiunge.",
  "nearby.explain.digipeaters.line2":
    "L’elenco mostra i digipeater che la tua radio ha ricevuto, i più vicini per primi.",
  "nearby.explain.digipeaters.picture":
    "La tua stazione {call} trasmette, un digipeater ripete il pacchetto e Q1ABC lo riceve.",
  "nearby.explain.voice.title": "Dove chiamare in fonia",
  "nearby.explain.voice.line1":
    "Stazioni e oggetti, come i ripetitori, possono indicare una frequenza in fonia su cui chiamarli.",
  "nearby.explain.voice.line2": "L’elenco mostra queste frequenze, le più vicine per prime.",
  "nearby.explain.voice.picture": "Q1ABC invia 145.600MHz, e l’elenco mostra Q1ABC con 145.600 MHz.",
  "nearby.explain.igates.title": "Gli iGate collegano radio e Internet",
  "nearby.explain.igates.line1":
    "Un iGate passa a Internet ciò che riceve via radio. Alcuni passano anche messaggi di ritorno alla radio.",
  "nearby.explain.igates.line2": "Con un iGate a portata, stazioni lontane ti vedono su Internet.",
  "nearby.explain.igates.picture":
    "La tua stazione {call} trasmette via radio, e l’iGate Q7IGT-1 passa il pacchetto a Internet.",
  "nearby.explain.direct.title": "Ricevute dalla tua antenna",
  "nearby.explain.direct.line1":
    "Queste stazioni hanno raggiunto la tua radio in diretta, senza un digipeater in mezzo.",
  "nearby.explain.direct.line2": "Le più vicine vengono prima; la più lontana mostra fin dove riceve la tua antenna.",
  "nearby.explain.direct.picture": "La tua stazione {call} riceve Q1ABC in diretta, senza un digipeater in mezzo.",
  "nearby.ask": "Chiedi intorno",
  "nearby.ask_kind_label": "Cosa chiedere",
  "nearby.ask_kind.aprs": "Chi c’è",
  "nearby.ask_kind.igate": "iGate",
  "nearby.ask_kind.wx": "Stazioni meteo",
  "nearby.ask_button": "Chiedi",
  "nearby.ask_title": "Invia {query} una volta, via radio",
  "nearby.ask_wait": "Chiesto un attimo fa: di nuovo tra {seconds} s",
  "nearby.ask_refused": "Non inviato: {reason}",
  "nearby.ask_sent.aprs": "Chiesto chi c’è alle {time} via {path}; le risposte arrivano sulla mappa e in Stazioni",
  "nearby.ask_sent.igate": "Chiesto agli iGate alle {time} via {path}; le risposte arrivano sulla mappa e in Stazioni",
  "nearby.ask_sent.wx":
    "Chiesto alle stazioni meteo alle {time} via {path}; le risposte arrivano sulla mappa e in Stazioni",
  "nearby.ask_sent_own.aprs": "Chiesto chi c’è alle {time}; le risposte arrivano sulla mappa e in Stazioni",
  "nearby.ask_sent_own.igate": "Chiesto agli iGate alle {time}; le risposte arrivano sulla mappa e in Stazioni",
  "nearby.ask_sent_own.wx": "Chiesto alle stazioni meteo alle {time}; le risposte arrivano sulla mappa e in Stazioni",
  "nearby.ask_new_counting": {
    "=0": "In ascolto di stazioni silenziose nei {min} minuti prima…",
    one: "{n} stazione silenziosa nei {min} minuti prima ha parlato da allora…",
    other: "{n} stazioni silenziose nei {min} minuti prima hanno parlato da allora…",
  },
  "nearby.ask_new": {
    "=0": "Nessuna stazione silenziosa nei {min} minuti prima ha parlato nei {after} minuti dopo",
    one: "{n} stazione silenziosa nei {min} minuti prima ha parlato nei {after} minuti dopo",
    other: "{n} stazioni silenziose nei {min} minuti prima hanno parlato nei {after} minuti dopo",
  },
  "nearby.ask_new_title":
    "{calls}. Per lo più risposte, probabilmente; conta anche una stazione il cui beacon è caduto in quei minuti.",
  "nearby.ask_new_note":
    "Stazioni ricevute via radio dopo la richiesta e non nei {min} minuti prima. Per lo più risposte, probabilmente; conta anche un beacon caduto allora.",
};
