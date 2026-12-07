// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { email as source } from "@/i18n/en/email";
import type { Message } from "@/i18n/message";

export const email: Record<keyof typeof source, Message> = {
  "email.compose": "E-mail schrijven",
  "email.to": "Aan {address}",
  "email.from": "Van {address}",
  "email.checked": "E-mail opgehaald",

  "email.none": "Nog geen e-mail.",
  "email.list": "E-mail",
  "email.delete": "Verwijderen: {title}",

  "email.check": "E-mail ophalen",
  "email.checking": "Ophalen loopt al",

  "email.field.to": "Aan",
  "email.field.address": "E-mailadres",
  "email.field.text": "Tekst",
  "email.to_tip": "Het adres waar de mail naartoe gaat. Eerder gebruikte adressen verschijnen terwijl je typt.",
  "email.text_tip": "Wat er in de mail staat. De teller toont hoeveel tekens er in het bericht nog over zijn.",
  "email.used_before": "Eerder gebruikt",
  "email.forget": "{address} vergeten",
  "email.send": "Verzenden",

  "email.state.waiting": "Wacht op de radio",
  "email.state.sending": "Verzenden ({attempt} van {max})",
  "email.state.delivered": "Afgeleverd",
  "email.state.rejected": "Geweigerd",
  "email.state.cancelled": "Geannuleerd",
  "email.state.unconfirmed": "Verzonden, geen antwoord gehoord",
  "email.state.too_long_for_radio": "Te lang voor de radio",
  "email.not_confirmed": "Verzonden, geen antwoord gehoord",
  "email.internet": "Internet",
  "email.internet_down": "De internetverbinding is niet actief",
  "email.people": "Wie jou mag mailen",
  "email.people.name": "Naam",
  "email.people.add": "Toevoegen",
  "email.people.waiting": "Wacht op de gateway",
  "email.people.copy": "Tekst voor die persoon kopiëren",
  "email.people.copied": "Gekopieerd",
  "email.explain.write.title": "Je mail gaat via een gateway",
  "email.explain.write.line1":
    "Je station stuurt de mail naar de gateway EMAIL-2, die hem doorstuurt als gewone e-mail.",
  "email.explain.write.line2":
    'De gateway antwoordt niet altijd, dus bij een mail kan "{unconfirmed}" staan terwijl hij wel is aangekomen.',
  "email.explain.write.picture":
    "Je station {call} stuurt anna@example.org Hello naar de gateway EMAIL-2, die Hello mailt naar anna@example.org.",
  "email.explain.mail.title": "Mail die op je wacht",
  "email.explain.mail.line1":
    'Komt mail voor jou niet bij je station aan, dan bewaart de gateway hem. Druk op "{check}" om hem op te halen.',
  "email.explain.mail.line2": "De gateway bewaart hem 24 uur, dus haal je mail minstens één keer per dag op.",
  "email.explain.mail.picture":
    "Je station {call} stuurt get naar EMAIL-2, en de gateway stuurt de mail terug die hij tot 24 uur voor je bewaart.",
  "email.explain.people.title": "Wie jou mag schrijven",
  "email.explain.people.line1":
    "Alleen de mensen op deze lijst kunnen je station mailen. De gateway laat geen mail van anderen door.",
  "email.explain.people.line2":
    'Voeg iemand toe en druk dan op "{copy}": die tekst vertelt precies hoe die persoon je kan mailen.',
  "email.explain.people.picture":
    "Een mail van anna@example.org met userid:anna: erin gaat via EMAIL-2 naar je station {call}.",
  "email.people.remove": "{name} verwijderen",
  "email.people.instructions":
    "Om mijn radiostation {call} te mailen, stuur je een mail zoals hieronder (een gewoon antwoord op mijn mail komt niet door):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:jouw tekst\n\nSchrijf in de tekst van de mail: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
} as const;
