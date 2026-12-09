import type { email as en } from "@/i18n/en/email";
import type { Message } from "@/i18n/message";

export const email: Readonly<Record<keyof typeof en, Message>> = {
  "email.compose": "Scrivi un’email",
  "email.to": "A {address}",
  "email.from": "Da {address}",
  "email.checked": "Email controllata",

  "email.none": "Ancora nessuna email.",
  "email.list": "Email",
  "email.delete": "Elimina: {title}",

  "email.check": "Controlla email",
  "email.checking": "Controllo già in corso",

  "email.field.to": "A",
  "email.field.address": "Indirizzo email",
  "email.field.text": "Testo",
  "email.to_tip": "L’indirizzo a cui va l’email. Quelli usati prima compaiono mentre scrivi.",
  "email.text_tip": "Il testo dell’email. Il contatore mostra quanti caratteri restano nel messaggio.",
  "email.used_before": "Usati in precedenza",
  "email.forget": "Dimentica {address}",
  "email.send": "Invia",

  "email.state.waiting": "In attesa della radio",
  "email.state.sending": "Invio ({attempt} di {max})",
  "email.state.delivered": "Consegnata",
  "email.state.rejected": "Rifiutata",
  "email.state.cancelled": "Annullata",
  "email.state.unconfirmed": "Inviata, nessuna risposta ricevuta",
  "email.state.too_long_for_radio": "Troppo lunga per la radio",
  "email.not_confirmed": "Inviata, nessuna risposta ricevuta",
  "email.internet": "Internet",
  "email.internet_down": "La connessione a Internet non è attiva",
  "email.people": "Chi può scriverti",
  "email.people.name": "Nome",
  "email.people.add": "Aggiungi",
  "email.people.waiting": "In attesa del gateway",
  "email.people.copy": "Copia il testo per la persona",
  "email.people.copied": "Copiato",
  "email.explain.write.title": "La tua posta passa per un gateway",
  "email.explain.write.line1":
    "La tua stazione invia la mail al gateway EMAIL-2, che la inoltra come una normale email.",
  "email.explain.write.line2":
    'Il gateway non sempre risponde, quindi una mail può mostrare "{unconfirmed}" anche se è arrivata.',
  "email.explain.write.picture":
    "La tua stazione {call} invia anna@example.org Hello al gateway EMAIL-2, che manda Hello per email ad anna@example.org.",
  "email.explain.mail.title": "Posta che ti aspetta",
  "email.explain.mail.line1":
    'Quando una mail per te non raggiunge la tua stazione, il gateway la tiene. Premi "{check}" per riceverla.',
  "email.explain.mail.line2": "Il gateway la tiene per 24 ore, quindi controlla almeno una volta al giorno.",
  "email.explain.mail.picture":
    "La tua stazione {call} invia get a EMAIL-2, e il gateway rimanda la posta che ha tenuto per te, fino a 24 ore.",
  "email.explain.people.title": "Chi può scriverti",
  "email.explain.people.line1":
    "Solo le persone di questo elenco possono scrivere alla tua stazione. Il gateway non fa passare la posta di altri.",
  "email.explain.people.line2":
    'Aggiungi una persona, poi premi "{copy}": il testo le dice esattamente come scriverti.',
  "email.explain.people.picture":
    "Una mail da anna@example.org con dentro userid:anna: passa per EMAIL-2 fino alla tua stazione {call}.",
  "email.people.remove": "Rimuovi {name}",
  "email.people.instructions":
    "Per scrivere alla mia stazione radio {call}, manda una email così (una semplice risposta alla mia email non arriva):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:il tuo testo\n\nNel corpo della email scrivi: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
};
