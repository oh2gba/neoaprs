import type { bulletins as en } from "@/i18n/en/bulletins";
import type { Message } from "@/i18n/message";

export const bulletins: Readonly<Record<keyof typeof en, Message>> = {
  "bulletins.section.announcement": "Annunci",
  "bulletins.section.bulletin": "Bollettini",
  "bulletins.section.group": "Messaggi di gruppo",
  "bulletins.section.nws": "Servizio meteo",

  "bulletins.empty": "Niente in bacheca.",
  "bulletins.delete_title": "Elimina (smetti di inviare)",
  "bulletins.delete_own": "Elimina il nostro bollettino {slot}",
  "bulletins.delete": "Elimina il bollettino {slot} di {sender}",
  "bulletins.to": "a",
  "bulletins.ours": "nostro",
  "bulletins.posted": "pubblicato {time}",
  "bulletins.heard_title": "ricevuto la prima volta {first}, l’ultima {last}",
  "bulletins.heard": { "=1": "ricevuto una volta, {span} fa", other: "ricevuto {n} volte, {span} fa" },

  "bulletins.post_label": "Pubblica un bollettino",
  "bulletins.kind": "Tipo",
  "bulletins.kind_name.bulletin": "Bollettino",
  "bulletins.kind_name.announcement": "Annuncio",
  "bulletins.kind_name.group": "Bollettino di gruppo",
  "bulletins.sent_for": "Inviato per",
  "bulletins.group": "Gruppo",
  "bulletins.group_placeholder": "Nome",
  "bulletins.text": "Testo",
  "bulletins.tip.hours": { one: "{n} ora", other: "{n} ore" },
  "bulletins.tip.days": { one: "{n} giorno", other: "{n} giorni" },
  "bulletins.explain.board.title": "Un messaggio per tutti",
  "bulletins.explain.board.example": "Net alle 19:00",
  "bulletins.explain.board.line1": "Ogni stazione che riceve un bollettino lo mostra nella sua bacheca.",
  "bulletins.explain.board.line2": "Usalo per gli orari del net, gli eventi e gli avvisi.",
  "bulletins.explain.board.picture":
    "La tua stazione {call} invia il bollettino BLN1, che compare nella bacheca di ogni stazione che lo riceve.",
  "bulletins.explain.kind.title": "Bollettino, annuncio, gruppo",
  "bulletins.explain.kind.line1": "Un bollettino è per adesso, un annuncio resta per giorni.",
  "bulletins.explain.kind.line2": "Un bollettino di gruppo porta il nome di un gruppo.",
  "bulletins.explain.kind.picture":
    "La tua stazione {call} invia BLN1 per un bollettino, BLNA per un annuncio e BLN3HAMS per un bollettino del gruppo HAMS.",
  "bulletins.explain.sent_for.title": "Per quanto tempo viene inviato",
  "bulletins.explain.sent_for.line1":
    "La tua stazione invia il bollettino più e più volte, così lo riceve anche chi si mette in ascolto più tardi.",
  "bulletins.explain.sent_for.line2": "Finito il tempo scelto qui, si ferma.",
  "bulletins.explain.sent_for.picture":
    "La tua stazione {call} invia BLN1 più e più volte, spesso all’inizio e poi meno, finché non passano le 4 ore.",
  "bulletins.explain.group.title": "Un bollettino per un gruppo",
  "bulletins.explain.group.line1": "Il nome del gruppo viaggia con il bollettino, come in BLN3HAMS.",
  "bulletins.explain.group.line2": "Le stazioni lo mostrano, a meno che l’operatore abbia scelto altri gruppi.",
  "bulletins.explain.group.picture":
    "La tua stazione {call} invia BLN3HAMS, che compare nella bacheca delle stazioni che seguono il gruppo HAMS.",
  "bulletins.post": "Pubblica",
};
