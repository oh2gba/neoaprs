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
  "email.about": "Sulle email",
  "email.about_gateway":
    "La posta passa per il gateway internet EMAIL-2, quindi una mail può mostrare {unconfirmed} anche se è arrivata.",
  "email.about_check": "{check} chiede al gateway la posta che ha tenuto per te (24 ore).",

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
  "email.state.unconfirmed": "Inviata, nessuna risposta sentita",
  "email.state.too_long_for_radio": "Troppo lunga per la radio",
  "email.not_confirmed": "Inviata, nessuna risposta sentita",
  "email.internet": "Internet",
  "email.internet_down": "La connessione a Internet non è attiva",
  "email.people": "Chi può scriverti",
  "email.people.name": "Nome",
  "email.people.add": "Aggiungi",
  "email.people.waiting": "In attesa del gateway",
  "email.people.copy": "Copia il testo per la persona",
  "email.people.copied": "Copiato",
  "email.people.remove": "Rimuovi {name}",
  "email.people.instructions":
    "Per scrivere alla mia stazione radio {call}, manda una email così (una semplice risposta alla mia email non arriva):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:il tuo testo\n\nNel corpo della email scrivi: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
};
